"""Experimento E5.3-E5.7: análisis de las validaciones de v1 (figurativa) y v2 (abstracta).

Uso (desde la raíz del repo):
    python investigacion/e5_generos/analizar.py <miniaturas_v1> <miniaturas_v2> <presets_v1> [<presets_v2>]

  <miniaturas_vX>: carpeta "miniaturas" que dejó correr_validacion.py (BMP 320x180, cuadro a 2/3
                   de la señal "ritmo").
  <presets_v1>:    carpeta presets_projectK del respaldo de la versión 1.
  <presets_v2>:    por defecto presets_projectK de la raíz.

Lee resultados_v1.jsonl y resultados_v2_r*.jsonl de esta carpeta. Escribe aquí:
  tabla_generos_v2.csv, tabla_generos_v1.csv, v1_vs_v2.json, diversidad.json, determinismo.json,
  color_genero.csv, estructura.csv
y las figuras en docs/articulos/figuras/fig05_*.png.
Todo es determinista (semilla fija en las permutaciones).
"""
import colorsys
import csv
import glob
import json
import math
import os
import re
import sys

import numpy as np
from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
FIG = os.path.join(RAIZ, "docs", "articulos", "figuras")
GENEROS = ["Salsa", "Cumbia", "Reggaeton", "Regional Mexicano", "Rock", "Metal", "Electronica",
           "Hip-Hop", "Pop", "Jazz", "Clasica", "Ambient"]
METRICAS = ["reaccion", "movimiento", "brillo", "colorido", "con_imagen", "quemado", "ms"]
RNG = np.random.default_rng(20261203)
AZUL, NARANJA, GRIS, TINTA = "#257de0", "#f47230", "#666666", "#191919"


def genero_de(nombre):
    return nombre.split(" - ")[1]


def leer_jsonl(ruta):
    return [json.loads(l) for l in open(ruta, encoding="utf-8")]


def por_genero(res):
    g = {k: [] for k in GENEROS}
    for d in res:
        g[genero_de(d["preset"])].append(d)
    return g


def tabla(res, etiqueta):
    filas = []
    for gen, ds in por_genero(res).items():
        ok = [d for d in ds if d["estado"] == "ok"]
        f = {"genero": gen, "n": len(ds), "pasan": sum(d["pasa"] for d in ds)}
        for m in METRICAS:
            v = np.array([d["ritmo"][m] for d in ok]) if ok else np.array([np.nan])
            f[f"{m}_media"], f[f"{m}_min"], f[f"{m}_max"] = round(float(v.mean()), 4), round(float(v.min()), 4), round(float(v.max()), 4)
        for m in ["con_imagen", "movimiento", "reaccion"]:
            v = np.array([d["calma"][m] for d in ok])
            f[f"calma_{m}_media"] = round(float(v.mean()), 4)
            f[f"calma_{m}_min"] = round(float(v.min()), 4)
        filas.append(f)
    with open(os.path.join(AQUI, f"tabla_generos_{etiqueta}.csv"), "w", newline="", encoding="utf-8") as fo:
        w = csv.DictWriter(fo, fieldnames=list(filas[0].keys()))
        w.writeheader()
        w.writerows(filas)
    return filas


def permutacion(a, b, n=10000):
    a, b = np.asarray(a), np.asarray(b)
    obs = b.mean() - a.mean()
    todo = np.concatenate([a, b])
    cuenta = 0
    for _ in range(n):
        RNG.shuffle(todo)
        cuenta += abs(todo[len(a):].mean() - todo[:len(a)].mean()) >= abs(obs) - 1e-12
    return float(obs), (cuenta + 1) / (n + 1)


def cliff_delta(a, b):
    a, b = np.asarray(a)[:, None], np.asarray(b)[None, :]
    return float(((b > a).sum() - (b < a).sum()) / (a.size * b.size))


# ---------------------------------------------------------------- color y estructura de miniaturas
NB = 24


def rasgos_imagen(ruta):
    im = Image.open(ruta).convert("RGB")
    a = np.asarray(im, dtype=np.float32) / 255.0
    mx, mn = a.max(axis=2), a.min(axis=2)
    v = mx
    s = np.where(mx > 1e-6, (mx - mn) / np.maximum(mx, 1e-6), 0)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    d = np.maximum(mx - mn, 1e-6)
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) / 6.0
    peso = s * v * (v > 0.06)
    hist, _ = np.histogram(h, bins=NB, range=(0, 1), weights=peso)
    tot = hist.sum()
    hist = hist / tot if tot > 0 else np.full(NB, 1.0 / NB)
    vivos = v > 0.06
    sat = float(s[vivos].mean()) if vivos.any() else 0.0
    ang = h * 2 * math.pi
    c, sn = float((np.cos(ang) * peso).sum()), float((np.sin(ang) * peso).sum())
    tono = (math.degrees(math.atan2(sn, c)) % 360) if (c or sn) else float("nan")
    conc = math.hypot(c, sn) / tot if tot > 0 else 0.0   # 1 = un solo tono, 0 = tonos repartidos
    lum = np.asarray(im.convert("L").resize((32, 18), Image.BILINEAR), dtype=np.float32).ravel()
    return hist, sat, tono, conc, lum


def cargar_miniaturas(carpeta, nombres):
    out = {}
    for n in nombres:
        p = os.path.join(carpeta, n[:-5] + ".bmp")
        if os.path.exists(p):
            out[n] = rasgos_imagen(p)
    return out


def d_tv(p, q):   # distancia de variación total entre histogramas (0..1)
    return 0.5 * float(np.abs(p - q).sum())


def d_corr(a, b):  # 1 - correlación de Pearson de las miniaturas 32x18 en luminancia
    a, b = a - a.mean(), b - b.mean()
    den = math.sqrt(float((a * a).sum() * (b * b).sum()))
    return 1.0 - (float((a * b).sum()) / den if den > 0 else 0.0)


def intra_inter(vecs, gens, dist):
    n = len(vecs)
    D = np.zeros((n, n))
    for i in range(n):
        for j in range(i + 1, n):
            D[i, j] = D[j, i] = dist(vecs[i], vecs[j])
    gens = np.array(gens)
    mismo = gens[:, None] == gens[None, :]
    tri = np.triu(np.ones((n, n), bool), 1)
    intra, inter = D[mismo & tri], D[~mismo & tri]
    return D, float(intra.mean()), float(inter.mean())


def loo_centroide(X, gens, k_perm=1000):
    """Clasificación de género 'deja uno fuera' por centroide más cercano (L1). Devuelve acierto y p."""
    X, gens = np.asarray(X), np.array(gens)

    def acierto(etq):
        S = np.array([X[etq == g].sum(axis=0) for g in GENEROS])
        N = np.array([(etq == g).sum() for g in GENEROS], float)
        idx = np.array([GENEROS.index(g) for g in etq])
        ok = 0
        for i in range(len(X)):
            Si, Ni = S.copy(), N.copy()
            Si[idx[i]] -= X[i]
            Ni[idx[i]] -= 1
            C = Si / np.maximum(Ni, 1)[:, None]
            d = np.abs(C - X[i]).sum(axis=1)
            d[Ni == 0] = np.inf
            ok += int(d.argmin() == idx[i])
        return ok / len(X)

    obs = acierto(gens.copy())
    nulos = []
    for _ in range(k_perm):
        p = gens.copy()
        RNG.shuffle(p)
        nulos.append(acierto(p))
    nulos = np.array(nulos)
    return obs, float(((nulos >= obs).sum() + 1) / (k_perm + 1)), float(nulos.mean())


# ---------------------------------------------------------------- código de los .milk
CLAVES_CODIGO = re.compile(r"^(per_frame_|per_pixel_|per_frame_init_|wave_\d+_per_|shape_\d+_per_|warp_|comp_)", re.I)


def leer_milk(ruta):
    lineas = open(ruta, encoding="latin-1").read().splitlines()
    cod, est = [], {"lineas_codigo": 0, "warp": 0, "comp": 0, "olas": 0, "figuras": 0}
    for l in lineas:
        if "=" not in l:
            continue
        k, v = l.split("=", 1)
        if CLAVES_CODIGO.match(k):
            est["lineas_codigo"] += 1
            v = v.lstrip("`")
            cod.append(v)
            if k.lower().startswith("warp_") and v.strip():
                est["warp"] = 1
            if k.lower().startswith("comp_") and v.strip():
                est["comp"] = 1
        m = re.match(r"wavecode_(\d+)_enabled", k)
        if m and v.strip() == "1":
            est["olas"] += 1
        m = re.match(r"shapecode_(\d+)_enabled", k)
        if m and v.strip() == "1":
            est["figuras"] += 1
    texto = " ".join(cod).lower()
    toks = re.findall(r"[a-z_][a-z_0-9]*|\d+\.?\d*|[^\s\w]", texto)
    toks = ["N" if t[0].isdigit() else t for t in toks]   # los números no cuentan como diferencia
    tejas = {tuple(toks[i:i + 5]) for i in range(max(0, len(toks) - 4))}
    return tejas, est


def jaccard(a, b):
    return 1.0 - (len(a & b) / len(a | b) if (a or b) else 1.0)


def milk_por_nombre(carpeta):
    return {os.path.basename(p): p for p in glob.glob(os.path.join(carpeta, "**", "*.milk"), recursive=True)}


# ---------------------------------------------------------------- figuras
def estilo(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#bbbbbb")
    ax.tick_params(colors=TINTA, labelsize=8)
    ax.grid(axis="x", color="#eeeeee", lw=0.8)
    ax.set_axisbelow(True)


def fig_metricas(v1, v2):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    g1, g2 = por_genero(v1), por_genero(v2)
    mets = [("reaccion", "reacción (r)", 0.35), ("movimiento", "movimiento", 0.004),
            ("brillo", "brillo", None), ("colorido", "colorido", None)]
    fig, axs = plt.subplots(1, 4, figsize=(11, 4.6), sharey=True)
    for ax, (m, tit, lim) in zip(axs, mets):
        for i, gen in enumerate(GENEROS):
            for ds, col, dy, mk in ((g1[gen], NARANJA, 0.17, "o"), (g2[gen], AZUL, -0.17, "o")):
                xs = [d["ritmo"][m] for d in ds if d["estado"] == "ok"]
                ax.scatter(xs, [i + dy] * len(xs), s=14, color=col, alpha=0.75, lw=0, marker=mk)
        if lim:
            ax.axvline(lim, color=GRIS, lw=1, ls="--")
        ax.set_title(tit, fontsize=9, color=TINTA)
        estilo(ax)
    axs[0].set_yticks(range(len(GENEROS)))
    axs[0].set_yticklabels(GENEROS, fontsize=8)
    axs[0].invert_yaxis()
    axs[0].scatter([], [], color=NARANJA, s=14, label="v1 figurativa")
    axs[0].scatter([], [], color=AZUL, s=14, label="v2 abstracta")
    fig.legend(loc="lower center", ncol=2, frameon=False, fontsize=8)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(os.path.join(FIG, "fig05_1_metricas_v1_v2.png"), dpi=110)
    plt.close(fig)


def fig_matiz(col1, col2):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axs = plt.subplots(1, 2, figsize=(10, 4.4), sharey=True)
    for ax, col, tit in ((axs[0], col1, "v1 figurativa"), (axs[1], col2, "v2 abstracta")):
        for i, gen in enumerate(GENEROS):
            h = col[gen]["hist"]
            h = h / max(h.max(), 1e-9)
            for b in range(NB):
                rgb = colorsys.hsv_to_rgb((b + 0.5) / NB, 0.85, 0.95)
                ax.add_patch(plt.Rectangle((b, i - 0.42 * h[b]), 0.92, 0.84 * h[b], color=rgb, lw=0))
        ax.set_xlim(0, NB)
        ax.set_ylim(len(GENEROS) - 0.5, -0.5)
        ax.set_xticks([0, 4, 8, 12, 16, 20, 24])
        ax.set_xticklabels(["0", "60", "120", "180", "240", "300", "360"], fontsize=8)
        ax.set_xlabel("tono (grados HSV)", fontsize=8, color=TINTA)
        ax.set_title(tit, fontsize=9, color=TINTA)
        estilo(ax)
        ax.grid(False)
    axs[0].set_yticks(range(len(GENEROS)))
    axs[0].set_yticklabels(GENEROS, fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "fig05_3_tono_por_genero.png"), dpi=110)
    plt.close(fig)


def fig_matriz(D, gens, nombre, titulo):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    gens = np.array(gens)
    M = np.zeros((12, 12))
    for a, ga in enumerate(GENEROS):
        for b, gb in enumerate(GENEROS):
            sa, sb = gens == ga, gens == gb
            sub = D[np.ix_(sa, sb)]
            if a == b:
                n = sub.shape[0]
                M[a, b] = sub[np.triu_indices(n, 1)].mean()
            else:
                M[a, b] = sub.mean()
    fig, ax = plt.subplots(figsize=(6.2, 5.4))
    im = ax.imshow(M, cmap="Blues")
    ax.set_xticks(range(12))
    ax.set_yticks(range(12))
    ax.set_xticklabels(GENEROS, rotation=60, ha="right", fontsize=7)
    ax.set_yticklabels(GENEROS, fontsize=7)
    for a in range(12):
        for b in range(12):
            ax.text(b, a, f"{M[a, b]:.2f}", ha="center", va="center", fontsize=5.5,
                    color="white" if M[a, b] > M.mean() + 0.5 * M.std() else TINTA)
    ax.set_title(titulo, fontsize=9, color=TINTA)
    fig.colorbar(im, ax=ax, shrink=0.8)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, nombre), dpi=110)
    plt.close(fig)
    return M


def mosaico(carpeta, nombres_por_gen, salida, w=96, h=54):
    cols = 8
    hoja = Image.new("RGB", (cols * w + 1, 12 * h + 1), (24, 24, 24))
    for i, gen in enumerate(GENEROS):
        for j, n in enumerate(sorted(nombres_por_gen[gen])[:cols]):
            p = os.path.join(carpeta, n[:-5] + ".bmp")
            if os.path.exists(p):
                hoja.paste(Image.open(p).convert("RGB").resize((w - 1, h - 1), Image.LANCZOS), (j * w + 1, i * h + 1))
    hoja.quantize(colors=128, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(salida, optimize=True)


# ---------------------------------------------------------------- principal
def main():
    if len(sys.argv) < 4:
        print(__doc__)
        return 2
    mini1, mini2, pres1 = sys.argv[1:4]
    pres2 = sys.argv[4] if len(sys.argv) > 4 else os.path.join(RAIZ, "presets_projectK")
    os.makedirs(FIG, exist_ok=True)
    v1 = leer_jsonl(os.path.join(AQUI, "resultados_v1.jsonl"))
    corridas = sorted(glob.glob(os.path.join(AQUI, "resultados_v2_r*.jsonl")))
    v2 = leer_jsonl(corridas[0])

    # E5.3 determinismo entre corridas de v2
    det = {"corridas": [os.path.basename(c) for c in corridas]}
    todas = [{d["preset"]: d for d in leer_jsonl(c)} for c in corridas]
    for m in METRICAS:
        difs = [abs(t[p]["ritmo"][m] - todas[0][p]["ritmo"][m]) for t in todas[1:] for p in todas[0]]
        det[f"max_dif_{m}"] = max(difs) if difs else None
    # (revisión) presets cuyas métricas (salvo ms) son idénticas en todas las corridas
    claves = [m for m in METRICAS if m != "ms"]
    iguales = [p for p in todas[0] if all(t[p][s][m] == todas[0][p][s][m]
                                          for t in todas[1:] for s in ("ritmo", "calma") for m in claves)]
    det["presets_identicos_entre_corridas"] = len(iguales)
    det["presets_que_varian"] = sorted(p for p in todas[0] if p not in iguales)
    ms_medias = [float(np.mean([d["ritmo"]["ms"] for d in t.values()])) for t in todas]
    det["ms_media_por_corrida"] = [round(x, 3) for x in ms_medias]
    det["ms_max_por_corrida"] = [max(d["ritmo"]["ms"] for d in t.values()) for t in todas]
    json.dump(det, open(os.path.join(AQUI, "determinismo.json"), "w"), indent=1)

    # E5.4 tablas y comparación v1 vs v2
    t1, t2 = tabla(v1, "v1"), tabla(v2, "v2")
    comp = {"v1_pasan": sum(d["pasa"] for d in v1), "v2_pasan": sum(d["pasa"] for d in v2),
            "v1_n": len(v1), "v2_n": len(v2), "metricas": {}}
    fallas_v1 = {}
    for d in v1:
        for f in d["fallas"]:
            clave = f.split("=")[0].split(":")[0]
            fallas_v1[clave] = fallas_v1.get(clave, 0) + 1
    comp["v1_fallas_por_criterio"] = fallas_v1
    for sen in ("ritmo", "calma"):
        for m in ["reaccion", "movimiento", "brillo", "colorido", "con_imagen", "quemado", "ms"]:
            a = [d[sen][m] for d in v1 if d["estado"] == "ok"]
            b = [d[sen][m] for d in v2 if d["estado"] == "ok"]
            dif, p = permutacion(a, b)
            comp["metricas"][f"{sen}.{m}"] = {"v1_media": round(float(np.mean(a)), 4), "v2_media": round(float(np.mean(b)), 4),
                                               "v1_mediana": round(float(np.median(a)), 4), "v2_mediana": round(float(np.median(b)), 4),
                                               "dif": round(dif, 4), "p_perm": round(p, 4), "cliff_delta": round(cliff_delta(a, b), 3)}
    # por género: cuántos géneros suben en cada métrica
    sube = {}
    for m in ["reaccion", "movimiento", "brillo", "colorido"]:
        sube[m] = sum(r2[f"{m}_media"] > r1[f"{m}_media"] for r1, r2 in zip(t1, t2))
    comp["generos_donde_v2_supera_a_v1"] = sube

    # E5.5 color y estructura de miniaturas
    nombres1 = [d["preset"] for d in v1]
    nombres2 = [d["preset"] for d in v2]
    r1, r2 = cargar_miniaturas(mini1, nombres1), cargar_miniaturas(mini2, nombres2)
    div = {}
    colores = {}
    for et, rs in (("v1", r1), ("v2", r2)):
        ns = sorted(rs)
        gens = [genero_de(n) for n in ns]
        H = [rs[n][0] for n in ns]
        L = [rs[n][4] for n in ns]
        Dh, ih, eh = intra_inter(H, gens, d_tv)
        Dl, il, el = intra_inter(L, gens, d_corr)
        acc_h, p_h, nulo_h = loo_centroide(H, gens)
        div[et] = {"n_miniaturas": len(ns),
                   "tono_intra": round(ih, 4), "tono_inter": round(eh, 4), "tono_razon_inter_intra": round(eh / ih, 3),
                   "forma_intra": round(il, 4), "forma_inter": round(el, 4), "forma_razon_inter_intra": round(el / il, 3),
                   "clasif_genero_por_tono_acierto": round(acc_h, 4), "clasif_p_perm": round(p_h, 4),
                   "clasif_acierto_medio_nulo": round(nulo_h, 4)}
        # clasificación por métricas del probador (z-score)
        res = {d["preset"]: d for d in (v1 if et == "v1" else v2)}
        X = np.array([[res[n]["ritmo"][m] for m in ("reaccion", "movimiento", "brillo", "colorido", "con_imagen")] +
                      [res[n]["calma"]["movimiento"], res[n]["calma"]["con_imagen"]] for n in ns])
        X = (X - X.mean(0)) / np.maximum(X.std(0), 1e-9)
        acc_m, p_m, nulo_m = loo_centroide(X, gens)
        div[et].update({"clasif_genero_por_metricas_acierto": round(acc_m, 4), "clasif_metricas_p_perm": round(p_m, 4),
                        "clasif_metricas_acierto_medio_nulo": round(nulo_m, 4)})
        # intra-género por género (tono y forma)
        porg = {}
        for g in GENEROS:
            idx = [i for i, x in enumerate(gens) if x == g]
            pares = [(a, b) for k, a in enumerate(idx) for b in idx[k + 1:]]
            porg[g] = {"tono_intra": round(float(np.mean([Dh[a, b] for a, b in pares])), 4),
                       "forma_intra": round(float(np.mean([Dl[a, b] for a, b in pares])), 4)}
        div[et]["por_genero"] = porg
        col = {}
        for g in GENEROS:
            sel = [rs[n] for n in ns if genero_de(n) == g]
            hist = np.mean([s[0] for s in sel], axis=0)
            ang = np.arange(NB) * (2 * math.pi / NB) + math.pi / NB
            c, s_ = float((hist * np.cos(ang)).sum()), float((hist * np.sin(ang)).sum())
            top = np.argsort(hist)[::-1][:3]
            col[g] = {"hist": hist, "tono_medio": round(math.degrees(math.atan2(s_, c)) % 360, 1),
                      "concentracion": round(math.hypot(c, s_), 3),
                      "saturacion_media": round(float(np.mean([s[1] for s in sel])), 3),
                      "tonos_top": [int(t * 360 / NB + 7.5) for t in top]}
        colores[et] = col
        if et == "v2":
            M = fig_matriz(Dh, gens, "fig05_4_distancia_tono_v2.png", "Distancia media de histogramas de tono (v2)")
            div[et]["matriz_diag_menor_que_fila"] = int(sum(M[i, i] < np.delete(M[i], i).mean() for i in range(12)))
            div[et]["matriz_tono"] = [[round(float(x), 3) for x in fila] for fila in M]
        else:
            M = fig_matriz(Dh, gens, "fig05_4b_distancia_tono_v1.png", "Distancia media de histogramas de tono (v1)")
            div[et]["matriz_diag_menor_que_fila"] = int(sum(M[i, i] < np.delete(M[i], i).mean() for i in range(12)))

    # E5.6 código
    m1, m2 = milk_por_nombre(pres1), milk_por_nombre(pres2)
    est_filas = []
    for et, mm in (("v1", m1), ("v2", m2)):
        ns = sorted(mm)
        gens = [genero_de(n) for n in ns]
        datos = [leer_milk(mm[n]) for n in ns]
        tejas = [d[0] for d in datos]
        Dc, ic, ec = intra_inter(tejas, gens, jaccard)
        div[et].update({"codigo_intra_jaccard_dist": round(ic, 4), "codigo_inter_jaccard_dist": round(ec, 4),
                        "codigo_razon": round(ec / ic, 3)})
        # par más parecido dentro de un género
        mejor = (2, None)
        for i in range(len(ns)):
            for j in range(i + 1, len(ns)):
                if gens[i] == gens[j] and Dc[i, j] < mejor[0]:
                    mejor = (Dc[i, j], (ns[i], ns[j]))
        div[et]["codigo_par_mas_parecido"] = {"dist": round(mejor[0], 4), "par": mejor[1]}
        for g in GENEROS:
            sel = [d[1] for n, d in zip(ns, datos) if genero_de(n) == g]
            est_filas.append({"version": et, "genero": g, "n": len(sel),
                              "lineas_codigo_media": round(float(np.mean([s["lineas_codigo"] for s in sel])), 1),
                              "con_warp": sum(s["warp"] for s in sel), "con_comp": sum(s["comp"] for s in sel),
                              "olas_media": round(float(np.mean([s["olas"] for s in sel])), 2),
                              "figuras_media": round(float(np.mean([s["figuras"] for s in sel])), 2)})
    with open(os.path.join(AQUI, "estructura.csv"), "w", newline="", encoding="utf-8") as fo:
        w = csv.DictWriter(fo, fieldnames=list(est_filas[0].keys()))
        w.writeheader()
        w.writerows(est_filas)

    # E5.7 caídas vs métricas (por género, n = 12; Spearman con rangos)
    caidas = {r["genero"]: r for r in csv.DictReader(open(os.path.join(AQUI, "caidas.csv"), encoding="utf-8"))}
    mapa = {"Salsa": "salsa", "Cumbia": "cumbia", "Reggaeton": "reggaeton", "Regional Mexicano": "regional",
            "Rock": "rock", "Metal": "metal", "Electronica": "electronica", "Hip-Hop": "hiphop", "Pop": "pop",
            "Jazz": "jazz", "Clasica": "clasica", "Ambient": "ambient"}

    def rangos(x):
        x = np.asarray(x, float)
        o = x.argsort()
        r = np.empty(len(x))
        r[o] = np.arange(len(x))
        for v in np.unique(x):   # empates: rango medio
            r[x == v] = r[x == v].mean()
        return r

    t12 = [float(caidas[mapa[g]]["t12_graves_s"]) for g in GENEROS]
    spear = {}
    for m in ["reaccion", "movimiento", "brillo", "colorido"]:
        y = [r[f"{m}_media"] for r in t2]
        spear[m] = round(float(np.corrcoef(rangos(t12), rangos(y))[0, 1]), 3)
    comp["spearman_t12graves_vs_media_genero_v2"] = spear

    json.dump(comp, open(os.path.join(AQUI, "v1_vs_v2.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    json.dump(div, open(os.path.join(AQUI, "diversidad.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    with open(os.path.join(AQUI, "color_genero.csv"), "w", newline="", encoding="utf-8") as fo:
        w = csv.writer(fo)
        w.writerow(["version", "genero", "tono_medio_grados", "concentracion", "saturacion_media", "tonos_top_grados"])
        for et in ("v1", "v2"):
            for g in GENEROS:
                c = colores[et][g]
                w.writerow([et, g, c["tono_medio"], c["concentracion"], c["saturacion_media"], " ".join(map(str, c["tonos_top"]))])

    fig_metricas(v1, v2)
    fig_matiz({g: colores["v1"][g] for g in GENEROS}, {g: colores["v2"][g] for g in GENEROS})
    pg1 = {g: [n for n in r1 if genero_de(n) == g] for g in GENEROS}
    pg2 = {g: [n for n in r2 if genero_de(n) == g] for g in GENEROS}
    mosaico(mini1, pg1, os.path.join(FIG, "fig05_0_mosaico_v1.png"))
    mosaico(mini2, pg2, os.path.join(FIG, "fig05_0_mosaico_v2.png"))
    print(json.dumps(comp, indent=1, ensure_ascii=False))
    print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != "por_genero"} for k, v in div.items()}, indent=1, ensure_ascii=False))
    print(json.dumps(det, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
