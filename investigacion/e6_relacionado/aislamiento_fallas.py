"""Aislamiento de fallas del anfitrión (artículo 06, sección de lecciones).

Corre build/simulador.exe (simula AIMP cargando el DLL y llamando a Draw desde otro hilo a 60/s)
en tres condiciones, N repeticiones cada una, con debug_audio=1 para que el propio plugin escriba
en su bitácora cuánto esperó cada Draw:
  - normal      : sin fallas inyectadas;
  - crash       : PROJECTK_PRUEBA_CRASH=120  (acceso inválido en el cuadro 120 del render);
  - congelar    : PROJECTK_PRUEBA_CONGELAR=120 (Sleep(INFINITE) en el cuadro 120 del render).
Por defecto usa el DLL instalado en %ProgramFiles%\\AIMP\\Plugins\\aimp_projectK (mismo SHA-256 que
build\\aimp_projectK.dll, ver auditoria.json), porque desde ahí encuentra los presets y texturas.

Uso (desde la raíz):  python investigacion/e6_relacionado/aislamiento_fallas.py <dir_temporal> [N] [segundos] [csv_salida]
Escribe investigacion/e6_relacionado/aislamiento.csv (o csv_salida, p. ej. aislamiento_revision.csv). No correr con otros procesos pesados en paralelo.
"""
import csv
import os
import re
import shutil
import subprocess
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
SIM = os.path.join(RAIZ, "build", "simulador.exe")
DLL = os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "AIMP", "Plugins", "aimp_projectK",
                   "aimp_projectK.dll")
CONDICIONES = [("normal", {}), ("crash", {"PROJECTK_PRUEBA_CRASH": "120"}),
               ("congelar", {"PROJECTK_PRUEBA_CONGELAR": "120"})]


def main():
    tmp = os.path.abspath(sys.argv[1])
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    seg = sys.argv[3] if len(sys.argv) > 3 else "20"
    nombre_csv = sys.argv[4] if len(sys.argv) > 4 else "aislamiento.csv"
    filas = []
    for rep in range(1, n + 1):
        for nombre, env_extra in CONDICIONES:
            perfil = os.path.join(tmp, f"{nombre}_{rep}", "perfil")
            salida = os.path.join(tmp, f"{nombre}_{rep}", "salida")
            shutil.rmtree(os.path.dirname(perfil), ignore_errors=True)
            os.makedirs(os.path.join(perfil, "aimp_projectK"))
            os.makedirs(salida)
            with open(os.path.join(RAIZ, "aimp_projectK.cfg"), encoding="utf-8") as f:
                cfg = f.read().replace("debug_audio=0", "debug_audio=1")
            with open(os.path.join(perfil, "aimp_projectK", "aimp_projectK.cfg"), "w", encoding="utf-8") as f:
                f.write(cfg)
            env = dict(os.environ)
            for k in ("PROJECTK_PRUEBA_CRASH", "PROJECTK_PRUEBA_CONGELAR"):
                env.pop(k, None)
            env.update(env_extra)
            t0 = time.perf_counter()
            p = subprocess.run([SIM, DLL, perfil + "\\", salida + "\\", "--segundos", seg],
                               capture_output=True, text=True, env=env, errors="replace", timeout=300)
            pared = time.perf_counter() - t0
            bit = open(os.path.join(perfil, "aimp_projectK", "bitacora.txt"), encoding="utf-8", errors="replace").read()
            esperas = re.findall(r"espera en Draw ms p50=([\d.]+) p95=([\d.]+)", bit)
            drawps = re.findall(r"\[audio AIMP\] ([\d.]+) Draw/s", bit)
            rondas = re.findall(r"Ronda (\d): pixeles con imagen ([\d.]+)% / ([\d.]+)% \| cambio entre capturas ([\d.]+)", p.stdout)
            fila = {
                "condicion": nombre, "rep": rep, "codigo_salida": p.returncode,
                "resultado": "OK" if "RESULTADO: OK" in p.stdout else "revisar",
                "segundos_pared": round(pared, 1),
                "crash_atrapados": bit.count("CRASH atrapado"),
                "congelados_detectados": bit.count("CONGELADO:"),
                "hilos_abandonados": bit.count("Hilo de render abandonado"),
                "hilos_iniciados": bit.count("Hilo de render iniciado"),
                "draw_por_s_primer_reporte": drawps[0] if drawps else "",
                "espera_draw_p50_ms": esperas[0][0] if esperas else "",
                "espera_draw_p95_ms": esperas[0][1] if esperas else "",
                "ronda1_imagen_pct": rondas[0][2] if rondas else "",
                "ronda1_cambio": rondas[0][3] if rondas else "",
                "ronda2_imagen_pct": rondas[1][2] if len(rondas) > 1 else "",
                "ronda2_cambio": rondas[1][3] if len(rondas) > 1 else "",
            }
            filas.append(fila)
            print(fila, flush=True)
    with open(os.path.join(AQUI, nombre_csv), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0].keys()))
        w.writeheader()
        w.writerows(filas)


if __name__ == "__main__":
    main()
