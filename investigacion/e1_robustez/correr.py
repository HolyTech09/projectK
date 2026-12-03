"""Orquesta los experimentos del articulo 01 (robustez). Correr desde cualquier carpeta:

  python investigacion/e1_robustez/correr.py --trabajo <carpeta_temporal> [--reps 3] [--solo anfitrion|simulador]

Prepara un "Plugins\\aimp_projectK" de prueba en <trabajo> (copia del DLL + PDB de build\\ y uniones
a presets/texturas del plugin projectM instalado y a presets_projectK del repo), y corre cada
escenario en un proceso nuevo con perfil limpio (lista negra vacia):

  normal         40 s sin fallas
  crash          PROJECTK_PRUEBA_CRASH=900  (cuadro de render 900, ~15 s tras el primer cuadro)
  congelar       PROJECTK_PRUEBA_CONGELAR=900, 45 s (el vigia actua a los 10 s)
  congelar_fin   PROJECTK_PRUEBA_CONGELAR=600 y se llama Finalize 3 s despues de que la imagen se detiene
  sim_*          build\\simulador.exe con las mismas variables (su salida y su bitacora)

Las salidas crudas (CSV por Draw, bitacoras) quedan en <trabajo>\\corridas.
"""
import argparse
import os
import shutil
import subprocess
import sys

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
AIMP_PM = os.environ.get("AIMP_PROJECTM", r"C:\Program Files\AIMP\Plugins\aimp_projectM")

ESCENARIOS = {
    "normal": ({}, ["--segundos", "40"]),
    "crash": ({"PROJECTK_PRUEBA_CRASH": "900"}, ["--segundos", "40"]),
    "congelar": ({"PROJECTK_PRUEBA_CONGELAR": "900"}, ["--segundos", "45"]),
    "congelar_fin": ({"PROJECTK_PRUEBA_CONGELAR": "600"}, ["--segundos", "40", "--finalizar-en-atasco", "3"]),
}
SIM = {
    "sim_normal": {},
    "sim_crash": {"PROJECTK_PRUEBA_CRASH": "300"},
    "sim_congelar": {"PROJECTK_PRUEBA_CONGELAR": "300"},
}


def union(destino, origen):
    if not os.path.exists(destino):
        subprocess.run(["cmd", "/c", "mklink", "/J", destino, origen], check=True, capture_output=True)


def preparar(trabajo):
    pl = os.path.join(trabajo, "Plugins", "aimp_projectK")
    os.makedirs(pl, exist_ok=True)
    for f in ("aimp_projectK.dll", "aimp_projectK.pdb"):
        shutil.copy2(os.path.join(RAIZ, "build", f), pl)
    union(os.path.join(pl, "presets"), os.path.join(AIMP_PM, "presets"))
    union(os.path.join(pl, "textures"), os.path.join(AIMP_PM, "textures"))
    union(os.path.join(pl, "presets_projectK"), os.path.join(RAIZ, "presets_projectK"))
    return pl


def perfil_limpio(trabajo, nombre, debug_audio=0):
    p = os.path.join(trabajo, "corridas", nombre)
    shutil.rmtree(p, ignore_errors=True)
    d = os.path.join(p, "perfil", "aimp_projectK")
    os.makedirs(d)
    with open(os.path.join(RAIZ, "aimp_projectK.cfg"), encoding="utf-8") as f:
        cfg = f.read().replace("debug_audio=0", "debug_audio=%d" % debug_audio)
    with open(os.path.join(d, "aimp_projectK.cfg"), "w", encoding="utf-8") as f:
        f.write(cfg)
    return p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trabajo", required=True)
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--solo", default="")
    ap.add_argument("--escenarios", default="")
    a = ap.parse_args()
    a.trabajo = os.path.abspath(a.trabajo)  # normaliza "/" -> "\" (mklink /J no acepta "/")
    pl = preparar(a.trabajo)
    anfitrion = os.path.join(os.path.dirname(os.path.abspath(__file__)), "anfitrion.py")
    elegidos = a.escenarios.split(",") if a.escenarios else None

    if a.solo in ("", "anfitrion"):
        for r in range(1, a.reps + 1):
            for nom, (env_extra, args) in ESCENARIOS.items():
                if elegidos and nom not in elegidos:
                    continue
                p = perfil_limpio(a.trabajo, "%s_r%d" % (nom, r))
                env = dict(os.environ, **env_extra)
                cmd = [sys.executable, anfitrion, "--plugin", pl, "--perfil", os.path.join(p, "perfil"),
                       "--csv", os.path.join(p, "draws.csv")] + args
                res = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=180)
                with open(os.path.join(p, "salida.txt"), "w", encoding="utf-8") as f:
                    f.write(res.stdout + res.stderr)
                print(nom, r, res.returncode, res.stdout.strip()[-200:], flush=True)

    if a.solo in ("", "simulador"):
        sim = os.path.join(RAIZ, "build", "simulador.exe")
        for r in range(1, a.reps + 1):
            for nom, env_extra in SIM.items():
                if elegidos and nom not in elegidos:
                    continue
                p = perfil_limpio(a.trabajo, "%s_r%d" % (nom, r))
                env = dict(os.environ, **env_extra)
                cmd = [sim, os.path.join(pl, "aimp_projectK.dll"), os.path.join(p, "perfil"), p, "--segundos", "30"]
                res = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=240)
                with open(os.path.join(p, "salida.txt"), "w", encoding="utf-8") as f:
                    f.write(res.stdout + res.stderr)
                print(nom, r, res.returncode, res.stdout.strip().splitlines()[-1:] if res.stdout else "", flush=True)


if __name__ == "__main__":
    main()
