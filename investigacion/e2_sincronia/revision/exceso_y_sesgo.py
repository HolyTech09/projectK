"""Cálculos de la revisión del artículo 02 (sin simulador nuevo).

1. Exceso esperado de audio_delay_ms: E[I^2] / (2 E[I]) con los intervalos entre cuadros medidos
   (t >= 5 s) de las corridas bpm120_r* (Draw 60/s, D = 0). Es el valor esperado de la parte
   "sobrante" cuando el instante ahora - D cae al azar dentro de un intervalo entre capturas.
2. Peso del sesgo de tempo log-gaussiano de Ellis (2007): W = exp(-0.5 * (log2(bpm/120) / 1.4)^2).

Uso (desde la raíz del repositorio):
    python investigacion/e2_sincronia/revision/exceso_y_sesgo.py --trabajo %TEMP%\\exp_e2_sincronia
"""
import argparse
import glob
import json
import math
import os

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trabajo", required=True)
    a = ap.parse_args()
    out = {"exceso_ms": {}, "sesgo_ellis": {}}
    for d in sorted(glob.glob(os.path.join(a.trabajo, "corridas", "bpm120_r*"))):
        x = np.genfromtxt(os.path.join(d, "perfil", "aimp_projectK", "niveles.csv"), delimiter=",", names=True)
        t = x["t_ms"][x["t_ms"] >= 5000]
        i = np.diff(t)
        out["exceso_ms"][os.path.basename(d)] = {
            "media_I": round(float(i.mean()), 2), "cv": round(float(i.std() / i.mean()), 3),
            "E_I2_sobre_2E_I": round(float((i * i).mean() / (2 * i.mean())), 2)}
    for bpm in (85.06, 120.0, 170.0, 190.0, 95.0):
        out["sesgo_ellis"][str(bpm)] = round(math.exp(-0.5 * (math.log2(bpm / 120.0) / 1.4) ** 2), 3)
    with open(os.path.join(AQUI, "exceso_y_sesgo.json"), "w") as f:
        json.dump(out, f, indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
