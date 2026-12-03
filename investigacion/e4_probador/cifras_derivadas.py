"""Artículo 04 - cifras citadas en el texto que NO están en resumen.json y se derivan de clasicos.csv/propios.csv
(añadido en la revisión independiente).

Uso (desde la raíz): python investigacion/e4_probador/cifras_derivadas.py
Necesita la colección clásica en %ProgramFiles%\\AIMP\\Plugins\\aimp_projectM\\presets (para el md5 de las copias).
Escribe investigacion/e4_probador/cifras_derivadas.json
"""
import csv
import hashlib
import json
import os
from collections import Counter, defaultdict

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
PRESETS = os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "AIMP", "Plugins", "aimp_projectM", "presets")


def leer(n):
    return list(csv.DictReader(open(os.path.join(AQUI, n), encoding="utf-8")))


def main():
    cl, pr = leer("clasicos.csv"), leer("propios.csv")
    ok = [r for r in cl if r["estado"] == "ok"]
    f = lambda r, k: float(r[k])
    fallas = lambda r: [x.strip() for x in r["fallas"].split("|") if x.strip()]
    R = {}
    R["pasan_sin_C6"] = sum(1 for r in ok if all(x == "ritmo.reaccion" for x in fallas(r)))
    R["reaccion_abs_menor_0.1"] = sum(abs(f(r, "ritmo_reaccion")) < 0.1 for r in ok)
    R["movimiento_cero"] = sum(f(r, "ritmo_movimiento") == 0 for r in ok)
    R["con_imagen_cero"] = sum(f(r, "ritmo_con_imagen") == 0 for r in ok)
    R["sensibilidad_C6"] = {str(u): sum(f(r, "ritmo_reaccion") >= u for r in ok) for u in (0.2, 0.25, 0.3, 0.35, 0.4, 0.45, 0.5)}
    R["propios_reaccion_ge_0.5"] = sum(f(r, "ritmo_reaccion") >= 0.5 for r in pr)
    R["propios_min"] = {k: min(f(r, k) for r in pr) for k in ("ritmo_reaccion", "ritmo_con_imagen", "calma_con_imagen", "calma_reaccion")}
    pasan = [r for r in cl if r["pasa"] == "1"]
    R["aprobados_con_calma_reaccion_lt_0.15"] = sum(f(r, "calma_reaccion") < 0.15 for r in pasan)
    unica = Counter(fallas(r)[0] for r in ok if len(fallas(r)) == 1)
    R["unica_falla"] = dict(unica)
    R["unica_falla_brillo_bajo_alto"] = [
        sum(1 for r in ok if fallas(r) == ["ritmo.brillo"] and f(r, "ritmo_brillo") < 0.06),
        sum(1 for r in ok if fallas(r) == ["ritmo.brillo"] and f(r, "ritmo_brillo") > 0.75)]
    g = defaultdict(list)
    for r in cl:
        ruta = None
        for raiz, _, fs in os.walk(os.path.join(PRESETS, r["subcarpeta"])):
            if r["preset"] in fs:
                ruta = os.path.join(raiz, r["preset"])
                break
        if ruta:
            g[hashlib.md5(open(ruta, "rb").read()).hexdigest()].append(r)
    grupos = [v for v in g.values() if len(v) > 1]
    gok = [v for v in grupos if all(x["estado"] == "ok" for x in v)]
    rng = [max(f(x, "ritmo_reaccion") for x in v) - min(f(x, "ritmo_reaccion") for x in v) for v in gok]
    R["copias"] = {"grupos": len(grupos), "grupos_ok": len(gok), "rango_mediana": round(float(np.median(rng)), 4),
                   "rango_p90": round(float(np.percentile(rng, 90)), 4), "rango_max": round(max(rng), 4),
                   "identicos": sum(x == 0 for x in rng),
                   "veredicto_distinto": sum(len({x["pasa"] for x in v}) > 1 for v in grupos)}
    with open(os.path.join(AQUI, "cifras_derivadas.json"), "w", encoding="utf-8") as fo:
        json.dump(R, fo, ensure_ascii=False, indent=1)
    print(json.dumps(R, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
