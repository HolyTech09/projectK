"""Artículo 04 - validación visual de la métrica `reaccion` sin modificar el probador.

El probador guarda como miniatura el cuadro f = floor(S*60)*2//3 de la señal "ritmo". Como el reloj
es simulado y la ejecución es determinista, correr el probador con distintas duraciones S equivale a
fotografiar UNA MISMA trayectoria en distintos instantes. Así se obtiene, para cada preset, la
luminancia de la imagen cuadro a cuadro a lo largo de 4 tiempos (124 BPM), sin tocar el código.

Uso (desde la raíz):
    python investigacion/e4_probador/barrido_fase.py <lista_presets.txt> <carpeta_salida>
lista_presets.txt: una ruta de .milk por línea (relativa a la carpeta de presets de AIMP o absoluta).
Escribe <carpeta_salida>/F<cuadro>/<preset>.bmp y <carpeta_salida>/barrido.csv
(preset, cuadro, t, luma_media).
"""
import csv
import os
import subprocess
import sys

import numpy as np
from PIL import Image

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PROBADOR = os.path.join(RAIZ, "build", "probador.exe")
AIMP = os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "AIMP", "Plugins", "aimp_projectM")
TEXTURAS = os.path.join(AIMP, "textures")
PRESETS = os.path.join(AIMP, "presets")
CUADROS = list(range(200, 318, 4))   # 200..316, pares: 117 cuadros = 1.95 s = ~4 tiempos a 124 BPM


def main():
    lista = [l.strip() for l in open(sys.argv[1], encoding="utf-8") if l.strip()]
    lista = [p if os.path.isabs(p) else os.path.join(PRESETS, p) for p in lista]
    salida = os.path.abspath(sys.argv[2])
    os.makedirs(salida, exist_ok=True)
    filas = []
    for F in CUADROS:
        C = 3 * F // 2                    # floor(C*2/3) == F para F par
        S = C / 60.0 + 1e-4               # evita que C*60 redondee hacia abajo
        d = os.path.join(salida, f"F{F}")
        subprocess.run([PROBADOR, os.path.join(d + ".jsonl"), TEXTURAS] + lista + ["--segundos", f"{S:.5f}",
                        "--miniaturas", d], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for p in lista:
            base = os.path.basename(p)[:-5]
            bmp = os.path.join(d, base + ".bmp")
            if not os.path.exists(bmp):
                continue
            a = np.asarray(Image.open(bmp).convert("RGB"), dtype=np.float64) / 255.0
            luma = float((a @ np.array([0.2126, 0.7152, 0.0722])).mean())
            filas.append((base, F, F / 60.0, round(luma, 5)))
        print(f"F={F} listo", flush=True)
    with open(os.path.join(salida, "barrido.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["preset", "cuadro", "t", "luma_media"])
        w.writerows(filas)


if __name__ == "__main__":
    main()
