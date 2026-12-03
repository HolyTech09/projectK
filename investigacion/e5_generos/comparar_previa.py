"""E5.3b: compara una validación anterior de v2 (la que se usó al cerrar los presets) con
resultados_v2_r1.jsonl de esta carpeta: diferencia máxima por métrica (salvo ms, que es tiempo real).

Uso: python investigacion/e5_generos/comparar_previa.py <resultados_previos.jsonl>
Escribe determinismo_vs_previa.json.
"""
import json
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
prev = {json.loads(l)["preset"]: json.loads(l) for l in open(sys.argv[1], encoding="utf-8")}
act = {json.loads(l)["preset"]: json.loads(l) for l in open(os.path.join(AQUI, "resultados_v2_r1.jsonl"), encoding="utf-8")}
comunes = sorted(set(prev) & set(act))
out = {"presets_previos": len(prev), "presets_actuales": len(act), "comunes": len(comunes)}
for sen in ("ritmo", "calma"):
    for m in ("reaccion", "movimiento", "brillo", "colorido", "con_imagen", "quemado"):
        out[f"max_dif_{sen}.{m}"] = max(abs(prev[p][sen][m] - act[p][sen][m]) for p in comunes)
json.dump(out, open(os.path.join(AQUI, "determinismo_vs_previa.json"), "w"), indent=1)
print(json.dumps(out, indent=1))
