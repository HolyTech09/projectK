"""Replica independiente (revision del articulo 01): resume una segunda tanda de corridas sin
sobrescribir resumen.json ni las figuras.

  python investigacion/e1_robustez/correr.py --trabajo <tmp2> --reps 1 --solo anfitrion \
      --escenarios normal,crash,congelar,congelar_fin
  python investigacion/e1_robustez/replicacion.py --trabajo <tmp2>

Escribe replicacion_revision.json con las mismas metricas de analizar.py y los eventos clave de la
bitacora (rutas reemplazadas por <TRABAJO>).
"""
import argparse
import glob
import json
import os
import re

import analizar as A

CLAVES = ["finalize_ms", "arranque_ms", "draw_estable_p50", "draw_estable_p99", "draw_estable_max",
          "atasco_ms", "cuadros_perdidos", "draw_atasco_p50", "draw_atasco_max", "draws_por_s_en_atasco",
          "draw_max_en_borde", "atasco_final_ms", "draw_atasco_final_max", "cambios_por_s_estable"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trabajo", required=True)
    a = ap.parse_args()
    trabajo = os.path.abspath(a.trabajo)
    out = {}
    for d in sorted(glob.glob(os.path.join(trabajo, "corridas", "*"))):
        p = os.path.join(d, "draws.csv")
        if not os.path.exists(p):
            continue
        r = A.analizar(A.leer(p))
        txt = open(os.path.join(d, "salida.txt"), encoding="utf-8", errors="replace").read()
        m = re.search(r'"finalize_ms": ([\d.]+)', txt)
        if m:
            r["finalize_ms"] = float(m.group(1))
        ev = A.eventos(os.path.join(d, "perfil", "aimp_projectK", "bitacora.txt"), trabajo)
        fila = {k: r.get(k) for k in CLAVES if r.get(k) is not None}
        fila["eventos"] = [e for e in ev if re.search(r"CRASH|CONGELADO|abandonado|cargados", e)]
        out[os.path.basename(d)] = fila
    dst = os.path.join(A.AQUI, "replicacion_revision.json")
    with open(dst, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != "eventos"} for k, v in out.items()}, indent=1))


if __name__ == "__main__":
    main()
