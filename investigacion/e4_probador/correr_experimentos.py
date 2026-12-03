"""Artículo 04 - corre todos los experimentos del banco de pruebas (probador.exe / validar.py).

Uso (desde la raíz del proyecto):
    python investigacion/e4_probador/correr_experimentos.py <carpeta_salida> [fase ...]

Fases (por omisión todas, en este orden):
    clasicos  - validar.py sobre cada subcarpeta de los 1910 presets clásicos (miniaturas incluidas)
    propios   - validar.py sobre presets_projectK/ dos veces (repetibilidad del conjunto propio)
    repe      - probador.exe dos veces sobre una muestra fija de 60 presets clásicos (semilla 4)
    resol     - probador.exe sobre presets_projectK/ a 640x360 (sensibilidad a la resolución)
    dur       - probador.exe sobre presets_projectK/ con --segundos 12 (sensibilidad a la duración)

Las rutas de AIMP (presets y texturas) son las de una instalación estándar en %ProgramFiles%.
Todo se ejecuta en serie: nunca dos probadores a la vez, para no contaminar la métrica `ms`.
"""
import json
import os
import random
import subprocess
import sys
import time

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PROBADOR = os.path.join(RAIZ, "build", "probador.exe")
VALIDAR = os.path.join(RAIZ, "herramientas", "validar.py")
AIMP = os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "AIMP", "Plugins", "aimp_projectM")
PRESETS = os.path.join(AIMP, "presets")
TEXTURAS = os.path.join(AIMP, "textures")
PROPIOS = os.path.join(RAIZ, "presets_projectK")


def log(salida, msg):
    with open(os.path.join(salida, "bitacora.txt"), "a", encoding="utf-8") as f:
        f.write(time.strftime("%H:%M:%S ") + msg + "\n")


def validar(carpeta, destino, salida, etiqueta):
    t = time.time()
    p = subprocess.run([sys.executable, VALIDAR, carpeta, "--salida", destino, "--sin-hoja"],
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
    with open(os.path.join(destino, "validar_stdout.txt"), "w", encoding="utf-8") as f:
        f.write(p.stdout)
    log(salida, f"{etiqueta}: rc={p.returncode} {time.time() - t:.1f}s")


def probador(args, jsonl, salida, etiqueta):
    t = time.time()
    p = subprocess.run([PROBADOR, jsonl, TEXTURAS] + args, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, text=True, errors="replace")
    with open(jsonl + ".stdout.txt", "w", encoding="utf-8") as f:
        f.write(p.stdout)
    log(salida, f"{etiqueta}: rc={p.returncode} {time.time() - t:.1f}s")


def muestra_fija(n=60, semilla=4):
    todos = []
    for r, _, fs in os.walk(PRESETS):
        todos += [os.path.join(r, f) for f in fs if f.lower().endswith(".milk")]
    todos.sort()
    return random.Random(semilla).sample(todos, n)


def main():
    salida = os.path.abspath(sys.argv[1])
    fases = sys.argv[2:] or ["clasicos", "propios", "repe", "resol", "dur"]
    os.makedirs(salida, exist_ok=True)
    if "clasicos" in fases:
        for sub in sorted(os.listdir(PRESETS)):
            validar(os.path.join(PRESETS, sub), os.path.join(salida, "clasicos", sub), salida, "clasicos/" + sub)
    if "propios" in fases:
        for k in (1, 2):
            validar(PROPIOS, os.path.join(salida, f"propios_{k}"), salida, f"propios_{k}")
    if "repe" in fases:
        m = muestra_fija()
        with open(os.path.join(salida, "muestra_repe.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(os.path.relpath(x, PRESETS) for x in m))
        for k in (1, 2):
            probador(m, os.path.join(salida, f"repe_{k}.jsonl"), salida, f"repe_{k}")
    if "resol" in fases:
        probador([PROPIOS, "--ancho", "640", "--alto", "360"], os.path.join(salida, "propios_640.jsonl"), salida, "resol")
    if "dur" in fases:
        probador([PROPIOS, "--segundos", "12"], os.path.join(salida, "propios_12s.jsonl"), salida, "dur")
    log(salida, "FIN")


if __name__ == "__main__":
    main()
