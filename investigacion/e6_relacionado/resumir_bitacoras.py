"""Extrae de las bitácoras de aislamiento_fallas.py los datos que el CSV principal no guarda:
intervalo entre Draw (p5/p50/p95), cobertura estimada, capturas solapadas con la anterior
(primer reporte de 15 s; delatan los Draw encadenados para recuperar el horario), fps del render, cargas de preset y
cuántos presets quedaron fuera por la lista negra (vs. líneas escritas en lista_negra.txt).

Uso (desde la raíz): python investigacion/e6_relacionado/resumir_bitacoras.py <dir_temporal> [csv_salida]
Escribe investigacion/e6_relacionado/aislamiento_bitacoras.csv (o csv_salida) (sin rutas ni nombres de usuario).
"""
import csv
import os
import re
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
tmp = os.path.abspath(sys.argv[1])
filas = []
for d in sorted(os.listdir(tmp)):
    b = os.path.join(tmp, d, "perfil", "aimp_projectK", "bitacora.txt")
    if not os.path.exists(b):
        continue
    t = open(b, encoding="utf-8", errors="replace").read()
    cond, rep = d.rsplit("_", 1)
    a = re.search(r"intervalo ms p5=([\d.]+) p50=([\d.]+) p95=([\d.]+).*?cobertura estimada a 44.1 kHz (\d+)%", t)
    rnd = re.search(r"\[render\] ([\d.]+) fps \| render ms p50=([\d.]+) p95=([\d.]+) max=([\d.]+) \| cargas de preset (\d+) \(ms p50=(\d+) max=(\d+)\)", t)
    sol = re.search(r"capturas: solapadas (\d+) \(media (\d+) muestras\), repetidas (\d+), sin solape (\d+)", t)
    omit = [int(x) for x in re.findall(r"omitidos por lista negra: (\d+)", t)]
    ln = os.path.join(tmp, d, "perfil", "aimp_projectK", "lista_negra.txt")
    lineas = sum(1 for _ in open(ln, encoding="utf-8")) if os.path.exists(ln) else 0
    culpables = re.findall(r"(?:CRASH atrapado.*?|CONGELADO:.*?)Preset: .*[\\/](.+?\.milk)", t)
    filas.append({
        "condicion": cond, "rep": rep,
        "draw_intervalo_p5_ms": a.group(1) if a else "", "draw_intervalo_p50_ms": a.group(2) if a else "",
        "draw_intervalo_p95_ms": a.group(3) if a else "", "cobertura_pct": a.group(4) if a else "",
        "render_fps": rnd.group(1) if rnd else "", "render_ms_p50": rnd.group(2) if rnd else "",
        "render_ms_p95": rnd.group(3) if rnd else "", "render_ms_max": rnd.group(4) if rnd else "",
        "cargas_preset": rnd.group(5) if rnd else "", "carga_ms_max": rnd.group(7) if rnd else "",
        "capturas_solapadas": sol.group(1) if sol else "", "solape_medio_muestras": sol.group(2) if sol else "",
        "capturas_sin_solape": sol.group(4) if sol else "",
        "lineas_lista_negra": lineas, "max_omitidos_por_lista": max(omit) if omit else 0,
        "preset_culpado": ";".join(culpables),
    })
with open(os.path.join(AQUI, sys.argv[2] if len(sys.argv) > 2 else "aislamiento_bitacoras.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(filas[0].keys()))
    w.writeheader()
    w.writerows(filas)
for x in filas:
    print(x)
