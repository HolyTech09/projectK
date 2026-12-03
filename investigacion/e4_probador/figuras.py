"""Artículo 04 - figuras. Uso (desde la raíz):
    python investigacion/e4_probador/figuras.py <carpeta_barrido>
Lee investigacion/e4_probador/{clasicos,propios}.csv, seleccion_reaccion.csv y <carpeta_barrido>/barrido.csv
(y sus BMP). Escribe docs/articulos/figuras/fig04_*.png
"""
import csv
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
FIG = os.path.join(RAIZ, "docs", "articulos", "figuras")
AZUL, NARANJA, TINTA, GRIS = "#2a6fdb", "#e07b00", "#222222", "#999999"
plt.rcParams.update({"font.size": 8, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": GRIS, "axes.labelcolor": TINTA, "xtick.color": TINTA, "ytick.color": TINTA})


def leer(n):
    return list(csv.DictReader(open(os.path.join(AQUI, n), encoding="utf-8")))


def distribuciones():
    cl = [r for r in leer("clasicos.csv") if r["estado"] == "ok"]
    pr = [r for r in leer("propios.csv") if r["estado"] == "ok"]
    paneles = [("ritmo_brillo", [(0.06, ">="), (0.75, "<=")], False), ("ritmo_con_imagen", [(0.25, ">=")], False),
               ("ritmo_quemado", [(0.20, "<=")], False), ("ritmo_colorido", [], False),
               ("ritmo_movimiento", [(0.004, ">=")], True), ("ritmo_reaccion", [(0.35, ">=")], False),
               ("calma_con_imagen", [(0.15, ">=")], False), ("ritmo_ms", [(4.0, "<=")], False)]
    fig, ax = plt.subplots(2, 4, figsize=(9, 4.2))
    for a, (k, lims, logx) in zip(ax.flat, paneles):
        x = np.array([float(r[k]) for r in cl])
        y = np.array([float(r[k]) for r in pr])
        if logx:
            lo = 1e-4   # valores menores (incluido 0) se agrupan en la primera barra
            bins = np.logspace(np.log10(lo), np.log10(max(x.max(), y.max())), 40)
            a.set_xscale("log")
            x, y = np.clip(x, lo, None), np.clip(y, lo, None)
        else:
            bins = np.linspace(min(x.min(), y.min()), max(x.max(), y.max()), 40)
        a.hist(x, bins=bins, weights=np.full(len(x), 1 / len(x)), color=AZUL, alpha=0.55, label=f"clásicos (n={len(x)})")
        a.hist(y, bins=bins, weights=np.full(len(y), 1 / len(y)), histtype="step", lw=1.6, color=NARANJA, label=f"propios (n={len(y)})")
        for v, op in lims:
            a.axvline(v, color=TINTA, lw=1, ls="--")
        a.set_title(k.replace("_", ".", 1), fontsize=8, color=TINTA)
    ax.flat[0].legend(frameon=False, fontsize=7, loc="upper right")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "fig04_1_distribuciones.png"), dpi=110)
    plt.close(fig)


def barrido(carpeta):
    sel = leer("seleccion_reaccion.csv")
    datos = {}
    for r in csv.DictReader(open(os.path.join(carpeta, "barrido.csv"), encoding="utf-8")):
        datos.setdefault(r["preset"], []).append((float(r["t"]), float(r["luma_media"])))
    beat = 60 / 124
    fig, ax = plt.subplots(3, 4, figsize=(9, 5.2), sharex=True)
    for a, s in zip(ax.flat, sel):
        p = s["preset"][:-5]
        t, l = np.array(sorted(datos.get(p, []))).T if datos.get(p) else (np.array([]), np.array([]))
        for k in range(8, 14):
            if t.size and t.min() - 0.1 <= k * beat <= t.max() + 0.1:
                a.axvline(k * beat, color=GRIS, lw=0.8, ls=":")
        a.plot(t, l, color=AZUL, lw=1.6, marker="o", ms=2.5)
        a.set_title(f"q{float(s['cuantil']):.2f}  r={float(s['reaccion']):.2f}\n{p[:30]}", fontsize=6.5, color=TINTA)
        a.tick_params(labelsize=6)
    for a in ax[-1]:
        a.set_xlabel("t (s)")
    fig.text(0.005, 0.5, "luminancia media del cuadro", rotation=90, va="center", fontsize=7)
    fig.tight_layout(rect=(0.015, 0, 1, 1))
    fig.savefig(os.path.join(FIG, "fig04_2_barrido_reaccion.png"), dpi=110)
    plt.close(fig)

    # Miniaturas: 62 ms después del golpe 8 (F236) y medio tiempo después (F248), por preset
    w, h, rot = 160, 90, 24
    hoja = Image.new("RGB", (4 * (2 * w + 6), 3 * (h + rot)), (250, 250, 250))
    dib = ImageDraw.Draw(hoja)
    for i, s in enumerate(sel):
        p = s["preset"][:-5]
        x0, y0 = (i % 4) * (2 * w + 6), (i // 4) * (h + rot)
        for j, F in enumerate((236, 248)):
            bmp = os.path.join(carpeta, f"F{F}", p + ".bmp")
            if os.path.exists(bmp):
                hoja.paste(Image.open(bmp).convert("RGB").resize((w, h)), (x0 + j * w, y0 + rot))
        dib.text((x0 + 2, y0 + 1), f"q{float(s['cuantil']):.2f} r={float(s['reaccion']):.2f} {p[:34]}", fill=(20, 20, 20))
        dib.text((x0 + 2, y0 + 12), "golpe+62ms | golpe+262ms", fill=(110, 110, 110))
    hoja.quantize(colors=128, method=Image.Quantize.MEDIANCUT).save(os.path.join(FIG, "fig04_3_miniaturas_reaccion.png"), optimize=True)


def main():
    os.makedirs(FIG, exist_ok=True)
    distribuciones()
    if len(sys.argv) > 1:
        barrido(sys.argv[1])


if __name__ == "__main__":
    main()
