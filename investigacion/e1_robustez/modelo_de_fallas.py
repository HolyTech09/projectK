"""Datos para el modelo de fallas y la comparacion con el diseno ingenuo.

  python investigacion/e1_robustez/modelo_de_fallas.py --crear-muestra <trabajo>\\muestra_clasicos
  build\\probador.exe <trabajo>\\probador_clasicos.jsonl "<AIMP>\\Plugins\\aimp_projectM\\textures" \
      <trabajo>\\muestra_clasicos --segundos 1.5 --ancho 640 --alto 360
  python investigacion/e1_robustez/modelo_de_fallas.py --jsonl <trabajo>\\probador_clasicos.jsonl

La muestra es determinista: 1 de cada 5 .milk clasicos en orden de ruta completa (382 de 1910).
La del articulo se hizo con PowerShell (Sort-Object FullName, orden cultural, sin distinguir
mayusculas); --crear-muestra ordena por codigo de caracter y puede elegir otros archivos:
  $all = gci "<AIMP>\\Plugins\\aimp_projectM\\presets" -Recurse -Filter *.milk | Sort-Object FullName
  $i=0; foreach ($f in $all) { if ($i % 5 -eq 0) { Copy-Item -LiteralPath $f.FullName `
      -Destination (Join-Path $m ("{0:D4}_{1}" -f $i, $f.Name)) }; $i++ }

Escribe modelo_de_fallas.json: estados del probador (ok / no_carga / crash_carga / crash_render),
percentiles del costo medio de render+lectura por preset (lo que el hilo de AIMP pagaria por cuadro
si dibujara el mismo) y cuantos .milk comparten nombre de archivo (la lista negra usa el nombre).
"""
import argparse
import collections
import json
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
AIMP_PM = os.environ.get("AIMP_PROJECTM", r"C:\Program Files\AIMP\Plugins\aimp_projectM")


def pct(v, p):
    v = sorted(v)
    return round(v[round(p / 100 * (len(v) - 1))], 2) if v else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jsonl")
    ap.add_argument("--crear-muestra")
    a = ap.parse_args()
    if a.crear_muestra:
        import shutil
        todos = sorted(os.path.join(r, n) for r, _, fs in os.walk(os.path.join(AIMP_PM, "presets"))
                       for n in fs if n.lower().endswith(".milk"))
        os.makedirs(a.crear_muestra, exist_ok=True)
        for i, p in enumerate(todos):
            if i % 5 == 0:
                shutil.copy2(p, os.path.join(a.crear_muestra, "%04d_%s" % (i, os.path.basename(p))))
        return
    filas = [json.loads(l) for l in open(a.jsonl, encoding="utf-8") if l.strip()]
    estados = collections.Counter(f["estado"] for f in filas)
    ms = [max(f["ritmo"]["ms"], f["calma"]["ms"]) for f in filas if f["estado"] == "ok" and f.get("ritmo")]
    motivos = collections.Counter((f.get("motivo") or "")[:60] for f in filas if f["estado"] != "ok")

    nombres = collections.Counter()
    for raiz, _, archivos in os.walk(os.path.join(AIMP_PM, "presets")):
        for n in archivos:
            if n.lower().endswith(".milk"):
                nombres[n.lower()] += 1
    rep = {n: c for n, c in nombres.items() if c > 1}
    out = {
        "presets_probados": len(filas),
        "estados": dict(estados),
        "motivos_no_ok_top": motivos.most_common(8),
        "ms_render_lectura_640x360_por_preset": {
            "n": len(ms), "p50": pct(ms, 50), "p90": pct(ms, 90), "p99": pct(ms, 99), "max": round(max(ms), 2),
            "frac_gt_16_7": round(sum(x > 16.7 for x in ms) / len(ms), 4),
            "frac_gt_25": round(sum(x > 25 for x in ms) / len(ms), 4)},
        "milk_clasicos": sum(nombres.values()),
        "nombres_repetidos": len(rep),
        "archivos_con_nombre_repetido": sum(rep.values()),
        "max_copias_mismo_nombre": max(rep.values()) if rep else 0,
    }
    with open(os.path.join(AQUI, "modelo_de_fallas.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
