"""Artículo 04 - elige 12 presets clásicos en cuantiles equiespaciados de ritmo.reaccion.
Uso (desde investigacion/e4_probador): python seleccionar.py  -> seleccion_reaccion.csv, seleccion_reaccion.txt"""
import csv
rows = [r for r in csv.DictReader(open("clasicos.csv", encoding="utf-8")) if r["estado"] == "ok"]
vistos, unicos = set(), []
for r in rows:  # una sola copia por nombre de archivo
    if r["preset"] not in vistos:
        vistos.add(r["preset"]); unicos.append(r)
unicos.sort(key=lambda r: float(r["ritmo_reaccion"]))
n = len(unicos)
with open("seleccion_reaccion.csv", "w", newline="", encoding="utf-8") as f, open("seleccion_reaccion.txt", "w", encoding="utf-8") as g:
    w = csv.writer(f); w.writerow(["cuantil", "subcarpeta", "preset", "reaccion", "movimiento", "brillo", "calma_reaccion"])
    for i in range(12):
        q = (i + 0.5) / 12
        r = unicos[int(q * n)]
        w.writerow([round(q, 3), r["subcarpeta"], r["preset"], r["ritmo_reaccion"], r["ritmo_movimiento"], r["ritmo_brillo"], r["calma_reaccion"]])
        g.write(r["subcarpeta"] + "\\" + r["preset"] + "\n")
print(open("seleccion_reaccion.csv", encoding="utf-8").read())
