"""Revisión independiente del artículo 05: compara una corrida nueva de probador.exe sobre los
presets v2 con resultados_v2_r1.jsonl y aplica los mismos criterios que herramientas/validar.py.

Corrida nueva (desde la raíz, salida grande en %TEMP%):
    build\\probador.exe %TEMP%\\exp_e5_revision\\v2_rev.jsonl "<carpeta de texturas de projectM>" presets_projectK
Comparación:
    python investigacion/e5_generos/reproducir_revision.py %TEMP%/exp_e5_revision/v2_rev.jsonl
Escribe reproduccion_revision.json en esta carpeta.
"""
import json
import os
import statistics as st
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
CRITERIOS = [("ritmo", "con_imagen", ">=", 0.25), ("ritmo", "brillo", ">=", 0.06), ("ritmo", "brillo", "<=", 0.75),
             ("ritmo", "quemado", "<=", 0.20), ("ritmo", "movimiento", ">=", 0.004), ("ritmo", "reaccion", ">=", 0.35),
             ("calma", "con_imagen", ">=", 0.15), ("ritmo", "ms", "<=", 4.0)]
CLAVES = ["reaccion", "movimiento", "brillo", "colorido", "con_imagen", "quemado"]


def leer(ruta):
    return {json.loads(l)["preset"]: json.loads(l) for l in open(ruta, encoding="utf-8")}


def main():
    nuevo = leer(sys.argv[1])
    r1 = leer(os.path.join(AQUI, "resultados_v2_r1.jsonl"))
    comunes = sorted(set(nuevo) & set(r1))
    fallas = [(p, s, k) for p in comunes for s, k, op, lim in CRITERIOS
              if (nuevo[p][s][k] < lim if op == ">=" else nuevo[p][s][k] > lim) or nuevo[p]["estado"] != "ok"]
    out = {
        "presets_nuevos": len(nuevo), "comunes_con_r1": len(comunes),
        "pasan_criterios": len(comunes) - len({f[0] for f in fallas}), "fallas": fallas,
        "identicos_con_r1": sum(all(nuevo[p][s][m] == r1[p][s][m] for s in ("ritmo", "calma") for m in CLAVES)
                                for p in comunes),
        "max_dif_ritmo": {m: round(max(abs(nuevo[p]["ritmo"][m] - r1[p]["ritmo"][m]) for p in comunes), 4)
                          for m in CLAVES + ["ms"]},
        "reaccion_minima": min((nuevo[p]["ritmo"]["reaccion"], p) for p in comunes),
        "media_ritmo": {m: round(st.mean(nuevo[p]["ritmo"][m] for p in comunes), 4) for m in CLAVES + ["ms"]},
        "ms_max": max(nuevo[p]["ritmo"]["ms"] for p in comunes),
    }
    json.dump(out, open(os.path.join(AQUI, "reproduccion_revision.json"), "w", encoding="utf-8"),
              indent=1, ensure_ascii=False)
    print(json.dumps(out, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
