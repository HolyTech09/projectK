"""Artículo 04 - resume el barrido de fase: ¿la luminancia del cuadro sigue al pulso de 124 BPM?
Para cada preset: rango relativo de luminancia y eta^2 = fracción de la varianza de la luminancia
explicada por la fase dentro del tiempo (4 bins de 1/4 de tiempo), tras quitar la tendencia lineal.
Uso (desde la raíz): python investigacion/e4_probador/analizar_barrido.py <carpeta_barrido>
Escribe investigacion/e4_probador/barrido_resumen.csv"""
import csv, os, sys
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__))
B = 60 / 124
sel = list(csv.DictReader(open(os.path.join(AQUI, "seleccion_reaccion.csv"), encoding="utf-8")))
d = {}
for r in csv.DictReader(open(os.path.join(sys.argv[1], "barrido.csv"), encoding="utf-8")):
    d.setdefault(r["preset"], []).append((float(r["t"]), float(r["luma_media"])))
filas = []
for s in sel:
    t, l = np.array(sorted(d[s["preset"][:-5]])).T
    l2 = l - np.polyval(np.polyfit(t, l, 1), t)
    fase = ((t % B) / B * 4).astype(int)
    tot = ((l2 - l2.mean()) ** 2).sum()
    entre = sum(((l2[fase == k].mean() - l2.mean()) ** 2) * (fase == k).sum() for k in range(4) if (fase == k).any())
    eta2 = entre / tot if tot > 0 else 0.0
    filas.append([s["cuantil"], s["preset"], float(s["reaccion"]), round(float(l.mean()), 4),
                  round(float((l.max() - l.min()) / max(l.mean(), 1e-6)), 3), round(float(eta2), 3), len(t)])
def rk(x): return np.argsort(np.argsort(x))
r = np.corrcoef(rk([f[2] for f in filas]), rk([f[5] for f in filas]))[0, 1]
with open(os.path.join(AQUI, "barrido_resumen.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["cuantil", "preset", "reaccion", "luma_media", "rango_rel", "eta2_fase", "n_cuadros"]); w.writerows(filas)
    w.writerow(["spearman_reaccion_vs_eta2", round(float(r), 3), "", "", "", "", ""])
for f in filas: print(f)
print("spearman reaccion~eta2:", round(float(r), 3))
