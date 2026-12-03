"""Experimento E5.1: valida un conjunto de presets con herramientas/validar.py (probador.exe real)
y copia el resultados.jsonl (pequeño) a esta carpeta con un nombre de etiqueta.

Uso (desde la raíz del repo):
    python investigacion/e5_generos/correr_validacion.py <carpeta_presets> <etiqueta> <carpeta_salida_temporal>

Ejemplos usados en el artículo 05:
    python investigacion/e5_generos/correr_validacion.py presets_projectK v2_r1 %TEMP%/exp_e5_generos/v2_r1
    python investigacion/e5_generos/correr_validacion.py <respaldo_v1>/presets_projectK v1 %TEMP%/exp_e5_generos/v1

La salida grande (miniaturas BMP, hoja.png) queda en la carpeta temporal; aquí solo se copia
resultados_<etiqueta>.jsonl. El tiempo total de la corrida se anota en tiempos.csv.
"""
import os
import shutil
import subprocess
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))


def main():
    if len(sys.argv) < 4:
        print(__doc__)
        return 2
    entrada, etiqueta, salida = sys.argv[1], sys.argv[2], os.path.abspath(sys.argv[3])
    t0 = time.time()
    proc = subprocess.run([sys.executable, os.path.join(RAIZ, "herramientas", "validar.py"), entrada,
                           "--salida", salida], cwd=RAIZ, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          text=True, errors="replace")
    dur = time.time() - t0
    ultimas = [l for l in proc.stdout.splitlines() if "pasan" in l]
    print("\n".join(ultimas) or proc.stdout[-2000:])
    shutil.copy(os.path.join(salida, "resultados.jsonl"), os.path.join(AQUI, f"resultados_{etiqueta}.jsonl"))
    with open(os.path.join(AQUI, "tiempos.csv"), "a", encoding="utf-8") as f:
        f.write(f"{etiqueta},{dur:.1f},{proc.returncode}\n")
    print(f"{etiqueta}: {dur:.1f} s, codigo {proc.returncode}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
