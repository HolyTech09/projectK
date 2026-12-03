"""Experimentos de sincronía audio-imagen con el simulador de AIMP (artículo 02).

Corre build\\simulador.exe con la DLL ya compilada bajo varias condiciones y guarda, por
corrida, niveles.csv (debug_audio=2), bitacora.txt y la salida de consola.

Uso (desde la raíz del repositorio):
    python investigacion/e2_sincronia/correr_simulador.py --trabajo <carpeta_temporal> [--reps 3] [--solo NOMBRE...]

No modifica build\\: copia la DLL a <trabajo>\\Plugins\\aimp_projectK\\ y crea un enlace
(junction) <trabajo>\\Plugins\\aimp_projectM -> carpeta del plugin projectM instalado, para que
la DLL encuentre presets y texturas igual que dentro de AIMP.
"""
import argparse
import os
import shutil
import subprocess
import sys
import time

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PM_INSTALADO = r"C:\Program Files\AIMP\Plugins\aimp_projectM"

# nombre: (argumentos del simulador, ajustes extra del cfg)
CONDICIONES = {
    "bpm95":            (["--bpm", "95"], {}),
    "bpm120":           (["--bpm", "120"], {}),
    "bpm170":           (["--bpm", "170"], {}),
    "bpm120_vol02":     (["--bpm", "120", "--volumen", "0.2"], {}),
    "tono":             (["--tono"], {}),
    "tono_vol02":       (["--tono", "--volumen", "0.2"], {}),
    "bpm120_fps30":     (["--bpm", "120", "--fps", "30"], {}),
    "bpm120_fps240":    (["--bpm", "120", "--fps", "240"], {}),
    "bpm120_delay100":  (["--bpm", "120"], {"audio_delay_ms": 100}),
    "bpm120_delay250":  (["--bpm", "120"], {"audio_delay_ms": 250}),
    "bpm120_fps240_delay400": (["--bpm", "120", "--fps", "240"], {"audio_delay_ms": 400}),
    "bpm120_fpsmax50":  (["--bpm", "120"], {"fps_max": 50}),
    "bpm120_fpsmax30":  (["--bpm", "120"], {"fps_max": 30}),
    "bpm120_fps240_fpsmax45": (["--bpm", "120", "--fps", "240"], {"fps_max": 45}),
    "bpm120_continuo":  (["--bpm", "120", "--continuo"], {}),
}

CFG_BASE = {
    "max_resolution": 0, "title_autohide_delay": 5.0, "title_on_change": 0,
    "presets_clasicos": 1, "presets_propios": 0, "beat_sensitivity": 1.0,
    "mesh_width": 32, "mesh_height": 24, "preset_duration": 0, "softcut_duration": 3.0,
    "aspectCorrection": 1, "hardcut": 0, "shuffle": 0, "fps_max": 0, "max_crashes": 5,
    "audio_delay_ms": 0, "debug_audio": 2,
}


def preparar(trabajo, dll):
    plug = os.path.join(trabajo, "Plugins", "aimp_projectK")
    os.makedirs(plug, exist_ok=True)
    shutil.copy2(dll, os.path.join(plug, "aimp_projectK.dll"))
    enlace = os.path.join(trabajo, "Plugins", "aimp_projectM")
    if not os.path.exists(enlace):
        subprocess.run(["cmd", "/c", "mklink", "/J", enlace, PM_INSTALADO], check=True,
                       stdout=subprocess.DEVNULL)
    return os.path.join(plug, "aimp_projectK.dll")


def correr(trabajo, dll, sim, nombre, rep, segundos):
    args, extra = CONDICIONES[nombre]
    d = os.path.join(trabajo, "corridas", f"{nombre}_r{rep}")
    if os.path.exists(d):
        shutil.rmtree(d)
    perfil = os.path.join(d, "perfil")
    datos = os.path.join(perfil, "aimp_projectK")
    salida = os.path.join(d, "salida")
    os.makedirs(datos)
    os.makedirs(salida)
    cfg = dict(CFG_BASE, **extra)
    with open(os.path.join(datos, "aimp_projectK.cfg"), "w") as f:
        for k, v in cfg.items():
            f.write(f"{k}={v}\n")
    cmd = [sim, dll, perfil + "\\", salida + "\\", "--segundos", str(segundos)] + args
    t0 = time.time()
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=segundos + 120)
    with open(os.path.join(d, "consola.txt"), "w", encoding="utf-8") as f:
        f.write(" ".join(cmd[3:]) + "\n" + p.stdout + p.stderr)
    print(f"{nombre} r{rep}: rc={p.returncode} {time.time() - t0:.1f}s", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trabajo", required=True)
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--segundos", type=float, default=25)
    ap.add_argument("--solo", nargs="*")
    a = ap.parse_args()
    trabajo = os.path.abspath(a.trabajo)
    dll = preparar(trabajo, os.path.join(RAIZ, "build", "aimp_projectK.dll"))
    sim = os.path.join(RAIZ, "build", "simulador.exe")
    nombres = a.solo or list(CONDICIONES)
    # Repeticiones intercaladas (r1 de todas, luego r2...) para repartir la deriva del sistema.
    for rep in range(1, a.reps + 1):
        for n in nombres:
            correr(trabajo, dll, sim, n, rep, a.segundos)


if __name__ == "__main__":
    sys.exit(main())
