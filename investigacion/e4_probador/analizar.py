"""Artículo 04 - análisis de los resultados del banco de pruebas.

Uso (desde la raíz):
    python investigacion/e4_probador/analizar.py <carpeta_exp> [<val_final_abs/resultados.jsonl>]
<carpeta_exp> es la salida de correr_experimentos.py. Escribe en investigacion/e4_probador/:
    clasicos.csv, propios.csv  (métricas por preset, ritmo y calma, y fallas)
    resumen.json               (todas las cifras que cita el artículo)
"""
import csv
import hashlib
import json
import os
import re
import sys
from collections import Counter

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(AQUI)), "herramientas"))
from validar import CRITERIOS  # noqa: E402  (mismos umbrales que usa el proyecto)

METRICAS = ["brillo", "con_imagen", "quemado", "colorido", "movimiento", "reaccion", "ms"]
PRESETS = os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "AIMP", "Plugins", "aimp_projectM", "presets")


VACIO = {k: 0.0 for k in METRICAS}


def cargar(jsonl, sub=""):
    """Carga un .jsonl del probador (o de validar.py) y recalcula fallas/pasa con CRITERIOS.
    Se recalcula para tratar igual las filas de validar.py y las de completar.py (que no pasan por
    validar.py). La detección de errores de shader/ecuación de validar.py se conserva si existe."""
    out = []
    for l in open(jsonl, encoding="utf-8"):
        d = json.loads(l)
        d["sub"] = sub
        for s in ("ritmo", "calma"):
            if not d.get(s):
                d[s] = dict(VACIO)
        err = [f for f in d.get("fallas", []) if f.startswith("error de shader")]
        f = [] if d["estado"] == "ok" else [f"{d['estado']}: {d.get('motivo', '')}"]
        f += err
        if d["estado"] == "ok":
            f += [f"{s}.{k}" for s, k, op, lim in CRITERIOS if falla_crit(d, s, k, op, lim)]
        d["fallas"], d["pasa"] = f, not f
        out.append(d)
    return out


def pct(x, qs=(5, 25, 50, 75, 95)):
    x = np.asarray(x, float)
    return {"n": int(x.size), "media": round(float(x.mean()), 4), **{f"p{q}": round(float(np.percentile(x, q)), 4) for q in qs},
            "min": round(float(x.min()), 4), "max": round(float(x.max()), 4)}


def falla_crit(d, senal, k, op, lim):
    v = d[senal][k]
    return (op == ">=" and v < lim) or (op == "<=" and v > lim)


def errores(d):
    return [f for f in d.get("fallas", []) if f.startswith("error de shader")]


def categoria_error(texto):
    t = texto.lower()
    if "shader" in t or "glsl" in t or "hlsl" in t or "compil" in t:
        return "shader"
    if "parse" in t or "equation" in t or "expression" in t or "syntax" in t:
        return "ecuacion"
    return "otro"


def spearman(a, b):
    ra = np.argsort(np.argsort(a)).astype(float)
    rb = np.argsort(np.argsort(b)).astype(float)
    return float(np.corrcoef(ra, rb)[0, 1])


def poblacion(datos):
    ok = [d for d in datos if d["estado"] == "ok"]
    r = {"total": len(datos), "estados": dict(Counter(d["estado"] for d in datos)),
         "con_error_shader_ecuacion": sum(1 for d in datos if errores(d)),
         "pasan_todo": sum(1 for d in datos if d.get("pasa")),
         "dist": {s: {k: pct([d[s][k] for d in ok]) for k in METRICAS} for s in ("ritmo", "calma")},
         "falla_criterio": {}}
    for s, k, op, lim in CRITERIOS:
        n = sum(1 for d in ok if falla_crit(d, s, k, op, lim))
        r["falla_criterio"][f"{s}.{k} {op} {lim}"] = {"n": n, "pct_de_ok": round(100 * n / max(1, len(ok)), 1)}
    # Pasan todos los criterios numéricos (ignorando errores de shader/ecuación)
    r["pasan_numericos"] = sum(1 for d in ok if not any(falla_crit(d, *c) for c in CRITERIOS))
    r["pasan_numericos_salvo_ms"] = sum(1 for d in ok if not any(falla_crit(d, *c) for c in CRITERIOS if c[1] != "ms"))
    # Número de criterios numéricos fallados por preset
    r["n_criterios_fallados"] = dict(sorted(Counter(sum(falla_crit(d, *c) for c in CRITERIOS) for d in ok).items()))
    return r


def comparar(a, b, claves=("ritmo", "calma")):
    """Diferencias absolutas máximas y medias entre dos corridas del mismo conjunto."""
    ia = {d["preset"]: d for d in a if d["estado"] == "ok"}
    ib = {d["preset"]: d for d in b if d["estado"] == "ok"}
    comunes = sorted(set(ia) & set(ib))
    res = {"n": len(comunes), "estados_distintos": sum(1 for p in set(x["preset"] for x in a) & set(x["preset"] for x in b)
                                                       if next(x for x in a if x["preset"] == p)["estado"] != next(x for x in b if x["preset"] == p)["estado"])}
    for s in claves:
        for k in METRICAS:
            x = np.array([ia[p][s][k] for p in comunes])
            y = np.array([ib[p][s][k] for p in comunes])
            dif = np.abs(x - y)
            e = {"max_abs": round(float(dif.max()), 4), "media_abs": round(float(dif.mean()), 5),
                 "identicos": int((dif == 0).sum()), "spearman": round(spearman(x, y), 4)}
            if k == "ms":
                e["media_x"], e["media_y"] = round(float(x.mean()), 3), round(float(y.mean()), 3)
            res[f"{s}.{k}"] = e
    # Cambios de veredicto (criterios numéricos)
    cambia = [p for p in comunes if any(falla_crit(ia[p], *c) for c in CRITERIOS) != any(falla_crit(ib[p], *c) for c in CRITERIOS)]
    cambia_sin_ms = [p for p in comunes if any(falla_crit(ia[p], *c) for c in CRITERIOS if c[1] != "ms") !=
                     any(falla_crit(ib[p], *c) for c in CRITERIOS if c[1] != "ms")]
    res["veredicto_cambia"] = cambia
    res["veredicto_cambia_sin_ms"] = cambia_sin_ms
    return res


def a_csv(datos, ruta):
    with open(ruta, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["subcarpeta", "preset", "estado", "pasa", "n_err_shader_ec"] +
                   [f"{s}_{k}" for s in ("ritmo", "calma") for k in METRICAS] + ["fallas"])
        for d in datos:
            w.writerow([d["sub"], d["preset"], d["estado"], int(bool(d.get("pasa"))), len(errores(d))] +
                       [d[s][k] for s in ("ritmo", "calma") for k in METRICAS] +
                       [" | ".join(f for f in d.get("fallas", []) if not f.startswith("error de shader"))])


def main():
    exp = os.path.abspath(sys.argv[1])
    cl = []
    for sub in sorted(os.listdir(os.path.join(exp, "clasicos"))):
        for nombre in ("resultados.jsonl", "completar.jsonl"):
            j = os.path.join(exp, "clasicos", sub, nombre)
            if os.path.exists(j):
                cl += cargar(j, sub)
    # Huella del contenido de cada archivo: copias idénticas en distintas subcarpetas = réplica gratuita
    for d in cl:
        ruta = os.path.join(PRESETS, d["sub"], d["preset"])
        d["md5"] = hashlib.md5(open(ruta, "rb").read()).hexdigest() if os.path.exists(ruta) else ""
    prop = cargar(os.path.join(exp, "propios_1", "resultados.jsonl"), "presets_projectK")
    a_csv(cl, os.path.join(AQUI, "clasicos.csv"))
    a_csv(prop, os.path.join(AQUI, "propios.csv"))

    R = {"clasicos": poblacion(cl), "propios": poblacion(prop)}
    vistos, unicos = set(), []
    for d in cl:
        if d["md5"] not in vistos:
            vistos.add(d["md5"])
            unicos.append(d)
    R["clasicos_contenido_unico"] = poblacion(unicos)
    # Copias idénticas (mismo md5) medidas en procesos distintos: ¿dan los mismos números?
    grupos = {}
    for d in cl:
        if d["estado"] == "ok":
            grupos.setdefault(d["md5"], []).append(d)
    grupos = [g for g in grupos.values() if len(g) > 1]
    difs = {k: [] for k in METRICAS}
    for g in grupos:
        for k in METRICAS:
            v = [x["ritmo"][k] for x in g]
            difs[k].append(max(v) - min(v))
    R["copias_identicas"] = {"grupos": len(grupos), "archivos": sum(len(g) for g in grupos),
                             **{k: {"max_rango": round(max(v), 4), "grupos_identicos": sum(1 for x in v if x == 0)}
                                for k, v in difs.items()}}
    R["clasicos_por_subcarpeta"] = {s: {"n": sum(1 for d in cl if d["sub"] == s),
                                        "ok": sum(1 for d in cl if d["sub"] == s and d["estado"] == "ok"),
                                        "pasan": sum(1 for d in cl if d["sub"] == s and d.get("pasa")),
                                        "err_shader_ec": sum(1 for d in cl if d["sub"] == s and errores(d))}
                                    for s in sorted(set(d["sub"] for d in cl))}
    # Errores de shader/ecuación: categorías y mensajes más frecuentes
    cats, msgs = Counter(), Counter()
    for d in cl:
        for e in errores(d):
            cuerpo = e.split(": ", 1)[1]
            for parte in cuerpo.split(" | "):
                cats[categoria_error(parte)] += 1
                msgs[re.sub(r"\d+", "#", parte)[:110]] += 1
    R["errores_categorias_lineas"] = dict(cats)
    R["errores_mensajes_top"] = msgs.most_common(12)
    R["no_ok"] = [(d["sub"], d["preset"], d["estado"], d.get("motivo", "")[:120]) for d in cl if d["estado"] != "ok"]
    # Presets lentos
    ok = [d for d in cl if d["estado"] == "ok"]
    lentos = sorted(ok, key=lambda d: -d["ritmo"]["ms"])
    R["lentos_top12"] = [(d["sub"], d["preset"], d["ritmo"]["ms"]) for d in lentos[:12]]
    R["ms_mayor_4"] = sum(1 for d in ok if d["ritmo"]["ms"] > 4)
    R["ms_mayor_8"] = sum(1 for d in ok if d["ritmo"]["ms"] > 8)
    R["ms_mayor_16"] = sum(1 for d in ok if d["ritmo"]["ms"] > 16.7)
    # Correlaciones (Spearman) entre métricas, ritmo, clásicos ok
    R["spearman_ritmo"] = {f"{a}~{b}": round(spearman([d["ritmo"][a] for d in ok], [d["ritmo"][b] for d in ok]), 3)
                           for i, a in enumerate(METRICAS) for b in METRICAS[i + 1:]}
    R["spearman_reaccion_ritmo_vs_calma"] = round(spearman([d["ritmo"]["reaccion"] for d in ok], [d["calma"]["reaccion"] for d in ok]), 3)
    R["reaccion_negativa_o_cero"] = sum(1 for d in ok if d["ritmo"]["reaccion"] <= 0)
    R["reaccion_calma_mayor_ritmo"] = sum(1 for d in ok if d["calma"]["reaccion"] > d["ritmo"]["reaccion"])
    # Repetibilidad
    R["repe_propios_1_vs_2"] = comparar(prop, cargar(os.path.join(exp, "propios_2", "resultados.jsonl")))
    if len(sys.argv) > 2 and os.path.exists(sys.argv[2]):
        R["repe_propios_1_vs_val_final"] = comparar(prop, cargar(sys.argv[2]))
    if os.path.exists(os.path.join(exp, "repe_1.jsonl")):
        R["repe_muestra60"] = comparar(cargar(os.path.join(exp, "repe_1.jsonl")), cargar(os.path.join(exp, "repe_2.jsonl")))
        # Repetibilidad contra la corrida principal (otro proceso, otra hora, mismo binario)
        idx = {d["preset"]: d for d in cl}
        r1 = cargar(os.path.join(exp, "repe_1.jsonl"))
        R["repe_muestra60_vs_principal"] = comparar(r1, [idx[d["preset"]] for d in r1 if d["preset"] in idx])
    if os.path.exists(os.path.join(exp, "propios_640.jsonl")):
        R["resolucion_320_vs_640"] = comparar(prop, cargar(os.path.join(exp, "propios_640.jsonl")))
    if os.path.exists(os.path.join(exp, "propios_12s.jsonl")):
        R["duracion_6_vs_12"] = comparar(prop, cargar(os.path.join(exp, "propios_12s.jsonl")))
    with open(os.path.join(AQUI, "resumen.json"), "w", encoding="utf-8") as f:
        json.dump(R, f, ensure_ascii=False, indent=1)
    print(json.dumps({k: R[k] for k in ("clasicos", "propios")}, ensure_ascii=False)[:3000])


if __name__ == "__main__":
    main()
