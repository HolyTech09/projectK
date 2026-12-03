"""Analiza las corridas de correr.py y escribe resumen_corridas.csv, resumen.json y las figuras.

  python investigacion/e1_robustez/analizar.py --trabajo <carpeta_temporal>

Definiciones (sobre el CSV por Draw de anfitrion.py):
  arranque      tiempo hasta el primer Draw que entrega imagen (no relleno negro).
  cambio        Draw cuyo CRC del lienzo difiere del Draw anterior (AIMP recibio algo nuevo).
  atasco        intervalo > 150 ms entre cambios consecutivos; atascos separados por < 300 ms se
                funden (el aviso de texto que pinta el plugin produce un cambio aislado en medio).
  recuperacion  fin del atasco principal (el atasco mas largo tras fundir): primer cambio de CRC
                despues de el.
  cuadros perdidos  Draws dentro del atasco (AIMP mostro un cuadro repetido o negro).
"""
import argparse
import csv
import glob
import json
import os
import re
import statistics as st
import zlib

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.abspath(os.path.join(AQUI, "..", ".."))
FIG = os.path.join(RAIZ, "docs", "articulos", "figuras")
CRC_CERO = zlib.crc32(bytes(640 * 360 * 4))


def pct(v, p):
    if not v:
        return None
    v = sorted(v)
    k = round(p / 100 * (len(v) - 1))
    return v[k]


def leer(csvp):
    with open(csvp, encoding="utf-8") as f:
        r = list(csv.DictReader(f))
    # "sin cuadro" = lienzo exactamente en ceros (FillRect negro del plugin antes del primer cuadro o tras
    # reiniciar el hilo). El campo "negro" del CSV (97 % de bytes en cero) confunde presets oscuros.
    return [(int(x["draw"]), float(x["t_ms"]), float(x["draw_ms"]), int(x["crc"]), int(int(x["crc"]) == CRC_CERO))
            for x in r]


def analizar(filas):
    arr = next((i for i, x in enumerate(filas) if not x[4]), None)
    res = {"draws": len(filas)}
    if arr is None:
        res["arranque_ms"] = None
        return res
    res["arranque_ms"] = round(filas[arr][1], 1)
    pre = [x[2] for x in filas[:arr]]
    res["draw_arranque_p50"], res["draw_arranque_max"] = pct(pre, 50), max(pre) if pre else None
    cambios = [i for i in range(arr, len(filas)) if filas[i][3] != filas[i - 1][3]]
    atascos = []
    for a, b in zip(cambios, cambios[1:]):
        if filas[b][1] - filas[a][1] > 150:
            atascos.append([a, b])
    fund = []
    for s in atascos:
        if fund and filas[s[0]][1] - filas[fund[-1][1]][1] < 300:
            fund[-1][1] = s[1]
        else:
            fund.append(list(s))
    res["atascos_150ms"] = len(fund)
    if cambios and filas[-1][1] - filas[cambios[-1]][1] > 150:  # atasco abierto al terminar la corrida
        res["atasco_final_ms"] = round(filas[-1][1] - filas[cambios[-1]][1], 1)
        cola = [x[2] for x in filas[cambios[-1] + 1:]]
        res["draw_atasco_final_p50"], res["draw_atasco_final_max"] = pct(cola, 50), max(cola)
    principal = max(fund, key=lambda s: filas[s[1]][1] - filas[s[0]][1]) if fund else None
    dentro = set()
    if principal:
        a, b = principal
        dentro = set(range(a + 1, b))
        en = [filas[i][2] for i in dentro]
        dur = filas[b][1] - filas[a][1]
        res.update({
            "atasco_inicio_s": round(filas[a][1] / 1000, 2),
            "atasco_ms": round(dur, 1),
            "cuadros_perdidos": len(dentro),
            "cuadros_negros_en_atasco": sum(filas[i][4] for i in dentro),
            "draw_atasco_p50": pct(en, 50), "draw_atasco_p99": pct(en, 99), "draw_atasco_max": max(en) if en else None,
            "draws_por_s_en_atasco": round(len(dentro) / (dur / 1000), 1) if dur else None,
            "draw_max_en_borde": max(filas[i][2] for i in range(max(a - 2, 0), min(b + 3, len(filas)))),
        })
    est = [filas[i][2] for i in range(arr, len(filas)) if i not in dentro]
    res.update({
        "draw_estable_p50": pct(est, 50), "draw_estable_p99": pct(est, 99), "draw_estable_max": max(est),
        "draw_estable_media": round(st.mean(est), 3), "draw_estable_n": len(est),
        "draw_estable_frac_gt_16_7ms": round(sum(1 for x in est if x > 16.7) / len(est), 4),
        "draw_global_max": max(x[2] for x in filas),
    })
    tot = filas[-1][1] - filas[arr][1]
    res["cambios_por_s_estable"] = round((len(cambios) - (0 if not principal else 0)) / (tot / 1000), 1) if tot else None
    return res


EVENTOS = re.compile(r"(CRASH|CONGELADO|abandonado|Presets cargados|Demasiados|no se pudo|Hilo de render|Finalize|Aviso)", re.I)


def eventos(bit, trabajo):
    if not os.path.exists(bit):
        return []
    out = []
    for l in open(bit, encoding="utf-8", errors="replace"):
        if EVENTOS.search(l):
            l = l.strip().replace(trabajo, "<TRABAJO>")
            l = re.sub(r"[A-Z]:\\[^ |]*?\\(Plugins\\aimp_projectK)", r"<TRABAJO>\\\1", l)
            out.append(l)
    return out


def figuras(trabajo):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ejes = plt.subplots(3, 1, figsize=(8, 7.2), sharex=False)
    for ax, nom, tit in zip(ejes, ["normal_r1", "crash_r2", "congelar_r1"],  # crash_r1: su primer preset dio imagen negra 15 s
                            ["Sin fallas", "Crash inyectado (PROJECTK_PRUEBA_CRASH=900)",
                             "Congelamiento inyectado (PROJECTK_PRUEBA_CONGELAR=900)"]):
        p = os.path.join(trabajo, "corridas", nom, "draws.csv")
        if not os.path.exists(p):
            continue
        f = leer(p)
        t = [x[1] / 1000 for x in f]
        d = [x[2] for x in f]
        nuevo = [i for i in range(1, len(f)) if f[i][3] != f[i - 1][3] and not f[i][4]]
        ax.plot(t, d, lw=0.6, color="#1f5fa8", label="duración de Draw (ms)")
        ax.scatter([t[i] for i in nuevo], [-2] * len(nuevo), s=1, color="#2a9d5b", label="Draw con cuadro nuevo")
        ax.axhline(25, color="#c0392b", lw=0.8, ls="--", label="presupuesto de espera 25 ms")
        ax.axhline(1000 / 60, color="#888", lw=0.6, ls=":", label="periodo de 60 Hz (16,7 ms)")
        ax.set_title(tit, fontsize=9)
        ax.set_ylabel("ms", fontsize=8)
        ax.set_ylim(-5, max(40, min(max(d) * 1.1, 80)))
        ax.tick_params(labelsize=7)
    ejes[-1].set_xlabel("tiempo desde el primer Draw (s)", fontsize=8)
    ejes[0].legend(fontsize=6.5, loc="upper right", ncol=2)
    fig.tight_layout()
    os.makedirs(FIG, exist_ok=True)
    fig.savefig(os.path.join(FIG, "01_lineas_de_tiempo_draw.png"), dpi=110)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(6.5, 3.4))
    for esc, color in [("normal", "#1f5fa8"), ("crash", "#e08a1e"), ("congelar", "#c0392b")]:
        v = []
        for p in glob.glob(os.path.join(trabajo, "corridas", esc + "_r*", "draws.csv")):
            f = leer(p)
            arr = next((i for i, x in enumerate(f) if not x[4]), 0)
            v += [x[2] for x in f[arr:]]
        if not v:
            continue
        v.sort()
        ax.plot(v, [(i + 1) / len(v) for i in range(len(v))], color=color, label="%s (n=%d)" % (esc, len(v)))
    ax.axvline(25, color="#555", ls="--", lw=0.8)
    ax.set_xscale("log")
    ax.set_xlabel("duración de Draw (ms, escala log)", fontsize=8)
    ax.set_ylabel("fracción acumulada", fontsize=8)
    ax.legend(fontsize=7)
    ax.tick_params(labelsize=7)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "01_cdf_draw.png"), dpi=110)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trabajo", required=True)
    a = ap.parse_args()
    trabajo = os.path.abspath(a.trabajo)
    filas_csv, resumen = [], {}
    for d in sorted(glob.glob(os.path.join(trabajo, "corridas", "*"))):
        nom = os.path.basename(d)
        r = {"corrida": nom}
        sal = os.path.join(d, "salida.txt")
        txt = open(sal, encoding="utf-8", errors="replace").read() if os.path.exists(sal) else ""
        m = re.search(r'"finalize_ms": ([\d.]+)', txt)
        if m:
            r["finalize_ms"] = float(m.group(1))
        if os.path.exists(os.path.join(d, "draws.csv")):
            r.update(analizar(leer(os.path.join(d, "draws.csv"))))
        else:
            r["simulador"] = " | ".join(l.strip() for l in txt.splitlines() if l.startswith(("Ronda", "RESULTADO", "  ->")))
        ln = os.path.join(d, "perfil", "aimp_projectK", "lista_negra.txt")
        r["lista_negra"] = sum(1 for _ in open(ln, encoding="utf-8")) if os.path.exists(ln) else 0
        r["eventos"] = eventos(os.path.join(d, "perfil", "aimp_projectK", "bitacora.txt"), trabajo)
        resumen[nom] = r
        filas_csv.append({k: v for k, v in r.items() if k != "eventos"})
    claves = []
    for f in filas_csv:
        for k in f:
            if k not in claves:
                claves.append(k)
    with open(os.path.join(AQUI, "resumen_corridas.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=claves)
        w.writeheader()
        w.writerows(filas_csv)
    with open(os.path.join(AQUI, "resumen.json"), "w", encoding="utf-8") as f:
        json.dump(resumen, f, ensure_ascii=False, indent=1)
    figuras(trabajo)
    for f in filas_csv:
        print(f)


if __name__ == "__main__":
    main()
