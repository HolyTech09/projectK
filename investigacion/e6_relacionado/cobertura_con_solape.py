"""Cobertura de audio corregida por solape (revisión del artículo 06).

La "cobertura estimada" que escribe el plugin (src/medicion.cpp) es 512 / (p50 del intervalo entre
Draw * 44,1 kHz): supone que cada Draw aporta 512 muestras nuevas. Pero el mismo reporte cuenta las
capturas que se solapan con la anterior y su solape medio. Aquí se descuenta ese solape:

    muestras_nuevas = (solapadas + sin_solape) * 512 - solapadas * solape_medio
    cobertura_corregida = muestras_nuevas / (15 s * 44100)

(15 s = INTERVALO_REPORTE_MS de medicion.cpp; en las corridas hubo 60,0 Draw/s, 900 por ventana.)
Es una estimación: el solape medio está redondeado a muestras enteras en la bitácora.

Uso (desde la raíz): python investigacion/e6_relacionado/cobertura_con_solape.py [csv_bitacoras]
Escribe investigacion/e6_relacionado/cobertura_con_solape.csv.
"""
import csv
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
entrada = sys.argv[1] if len(sys.argv) > 1 else "aislamiento_bitacoras.csv"
filas = []
for f in csv.DictReader(open(os.path.join(AQUI, entrada), encoding="utf-8")):
    if not f.get("capturas_solapadas"):
        continue
    sol, med, sin = int(f["capturas_solapadas"]), int(f["solape_medio_muestras"]), int(f["capturas_sin_solape"])
    nuevas = (sol + sin) * 512 - sol * med
    filas.append({"condicion": f["condicion"], "rep": f["rep"], "draws_comparados": sol + sin,
                  "pct_draws_solapados": round(100 * sol / (sol + sin), 1),
                  "cobertura_plugin_pct": f["cobertura_pct"],
                  "cobertura_corregida_pct": round(100 * nuevas / (15 * 44100), 1)})
salida = os.path.join(AQUI, "cobertura_con_solape.csv")
with open(salida, "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(filas[0].keys()))
    w.writeheader()
    w.writerows(filas)
for x in filas:
    print(x)
