"""Artículo 04 - inyección de fallas: ¿qué detecta realmente el banco de pruebas?

Toma un preset propio que pasa todos los criterios y genera variantes con defectos conocidos
(shader roto, ecuación rota, archivo vacío, basura binaria, NaN, imagen negra, imagen quemada, imagen
estática). Corre validar.py sobre ellas y tabula qué detecta y cómo.

Uso (desde la raíz):
    python investigacion/e4_probador/inyeccion_fallas.py <carpeta_temporal>
Escribe investigacion/e4_probador/inyeccion_fallas.csv
"""
import csv
import json
import os
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
BASE = os.path.join(RAIZ, "presets_projectK", "Ambient", "projectK - Ambient - Deriva de Plasma.milk")


def variantes(txt):
    v = {}
    v["00_control"] = txt
    v["01_comp_sintaxis"] = txt.replace("comp_3=`    ret = tex2D(sampler_main, uv).xyz*1.05;",
                                        "comp_3=`    ret = tex2D(sampler_main, uv).xyz*1.05")       # sin ';'
    v["02_comp_variable_inexistente"] = txt.replace("uv).xyz*1.05;", "uv).xyz*no_existe;")
    v["03_warp_tipo_incorrecto"] = txt.replace("warp_8=`    float v = n1*0.3 + n2*0.4 + n3*0.3;",
                                               "warp_8=`    float v = float3(n1, n2, n3);")
    v["04_ecuacion_sintaxis"] = txt.replace("per_frame_9=q7 = 0.6 + 0.9*q1; zoom = 1.008 + 0.01*q1;",
                                            "per_frame_9=q7 = 0.6 + 0.9*q1; zoom = 1.008 + ;")
    v["05_ecuacion_funcion_inexistente"] = txt.replace("zoom = 1.008 + 0.01*q1;", "zoom = 1.008 + nofunc(q1);")
    v["06_division_por_cero"] = txt.replace("zoom = 1.008 + 0.01*q1;", "zoom = 1.008 + 0.01*q1/(q1-q1);")
    v["07_archivo_vacio"] = ""
    v["08_basura"] = "\x00\x01\xff garbage \x7f" * 50
    v["09_negro"] = txt.replace("comp_3=`    ret = tex2D(sampler_main, uv).xyz*1.05;", "comp_3=`    ret = 0.0;")
    v["10_quemado"] = txt.replace("comp_3=`    ret = tex2D(sampler_main, uv).xyz*1.05;", "comp_3=`    ret = 1.0;")
    v["11_estatico"] = txt.replace("comp_3=`    ret = tex2D(sampler_main, uv).xyz*1.05;",
                                   "comp_3=`    ret = float3(uv.x, uv.y*0.5, 0.4);")
    v["12_parpadeo_ciego"] = txt.replace("comp_3=`    ret = tex2D(sampler_main, uv).xyz*1.05;",
                                         "comp_3=`    ret = float3(uv.x, 0.3, 0.5)*(0.6 + 0.4*sin(time*20.0));")
    # Sordo pero AL TEMPO: pulso de brillo a exactamente 124 BPM (2*pi*124/60 = 12.98525 rad/s), con el
    # máximo en cada golpe del bombo, sin leer el audio. Prueba de falso positivo de `reaccion`.
    v["13_pulso_sordo_al_tempo"] = txt.replace("comp_3=`    ret = tex2D(sampler_main, uv).xyz*1.05;",
                                               "comp_3=`    ret = float3(uv.x, 0.3, 0.5)*(0.6 + 0.4*cos(time*12.98525));")
    for k, s in v.items():
        if k != "00_control" and k not in ("07_archivo_vacio", "08_basura") and s == txt:
            raise SystemExit(f"la variante {k} no cambió nada")
    return v


def main():
    tmp = os.path.abspath(sys.argv[1])
    carp = os.path.join(tmp, "variantes")
    os.makedirs(carp, exist_ok=True)
    txt = open(BASE, encoding="latin-1").read()
    for k, s in variantes(txt).items():
        with open(os.path.join(carp, k + ".milk"), "w", encoding="latin-1", newline="\n") as f:
            f.write(s)
    p = subprocess.run([sys.executable, os.path.join(RAIZ, "herramientas", "validar.py"), carp, "--salida",
                        os.path.join(tmp, "val"), "--sin-hoja"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       text=True, errors="replace")
    with open(os.path.join(tmp, "validar_stdout.txt"), "w", encoding="utf-8") as f:
        f.write(p.stdout)
    filas = []
    for l in open(os.path.join(tmp, "val", "resultados.jsonl"), encoding="utf-8"):
        d = json.loads(l)
        r, c = d["ritmo"], d["calma"]
        filas.append([d["preset"][:-5], d["estado"], d["motivo"], int(d["pasa"]), r["brillo"], r["con_imagen"],
                      r["quemado"], r["movimiento"], r["reaccion"], c["con_imagen"], r["ms"], " | ".join(d["fallas"])])
    with open(os.path.join(AQUI, "inyeccion_fallas.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["variante", "estado", "motivo", "pasa", "brillo", "con_imagen", "quemado", "movimiento",
                    "reaccion", "calma_con_imagen", "ms", "fallas"])
        w.writerows(filas)
    for x in filas:
        print(x)


if __name__ == "__main__":
    main()
