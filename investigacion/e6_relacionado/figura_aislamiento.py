"""Figura 06-1: espera de Draw (p50/p95) por condición, a partir de aislamiento.csv.
Uso (desde la raíz): python investigacion/e6_relacionado/figura_aislamiento.py
"""
import csv
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
filas = list(csv.DictReader(open(os.path.join(AQUI, "aislamiento.csv"), encoding="utf-8")))
conds = ["normal", "crash", "congelar"]
etiquetas = {"normal": "normal", "crash": "crash inyectado\n(cuadro 120)", "congelar": "congelamiento inyectado\n(cuadro 120)"}

fig, ax = plt.subplots(figsize=(6.4, 3.4), dpi=110)
for i, c in enumerate(conds):
    fs = [f for f in filas if f["condicion"] == c and f["espera_draw_p95_ms"]]
    p50 = [float(f["espera_draw_p50_ms"]) for f in fs]
    p95 = [float(f["espera_draw_p95_ms"]) for f in fs]
    ax.scatter([i - 0.12] * len(p50), p50, color="#2a6f97", s=28, label="p50" if i == 0 else None, zorder=3)
    ax.scatter([i + 0.12] * len(p95), p95, color="#c8553d", s=28, marker="s", label="p95" if i == 0 else None, zorder=3)
ax.axhline(25, color="#555", ls="--", lw=1)
ax.text(2.45, 25.6, "tope de espera\nen código (25 ms)", ha="right", va="bottom", fontsize=7.5, color="#555")
ax.axhline(1000 / 60, color="#999", ls=":", lw=1)
ax.text(-0.45, 1000 / 60 + 0.5, "periodo de Draw a 60/s (16,7 ms)", fontsize=7.5, color="#777")
ax.set_xticks(range(len(conds)))
ax.set_xticklabels([etiquetas[c] for c in conds], fontsize=8)
ax.set_ylabel("espera dentro de Draw (ms)")
ax.set_ylim(0, 40)
ax.set_xlim(-0.5, 2.5)
ax.legend(fontsize=8, loc="upper left")
ax.set_title("Tiempo que el hilo del anfitrión pasa en Draw (3 repeticiones por condición)", fontsize=9)
ax.grid(axis="y", alpha=0.3)
fig.tight_layout()
dest = os.path.join(RAIZ, "docs", "articulos", "figuras", "06_espera_draw.png")
fig.savefig(dest)
print(dest, os.path.getsize(dest))
