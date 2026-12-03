"""Utilidades para correr build/simulador.exe con un perfil temporal y leer niveles.csv.

El simulador carga la DLL real (build/aimp_projectK.dll). Se copia la DLL a una carpeta temporal
junto con UN preset en presets/ para que la lista sea fija; los ajustes van en
<perfil>/aimp_projectK/aimp_projectK.cfg (carpeta de datos del plugin).
"""
import csv, os, shutil, subprocess

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PRESET = os.path.join(RAIZ, "presets_projectK", "Ambient", "projectK - Ambient - Deriva de Plasma.milk")


def preparar_plugin(tmp):
    d = os.path.join(tmp, "plugin")
    os.makedirs(os.path.join(d, "presets"), exist_ok=True)
    shutil.copyfile(os.path.join(RAIZ, "build", "aimp_projectK.dll"), os.path.join(d, "aimp_projectK.dll"))
    shutil.copyfile(PRESET, os.path.join(d, "presets", os.path.basename(PRESET)))
    return os.path.join(d, "aimp_projectK.dll")


def correr(tmp, dll, nombre, ajustes, args):
    perfil = os.path.join(tmp, nombre, "perfil")
    datos = os.path.join(perfil, "aimp_projectK")
    if os.path.isdir(os.path.join(tmp, nombre)):
        shutil.rmtree(os.path.join(tmp, nombre))
    os.makedirs(datos)
    salida = os.path.join(tmp, nombre, "salida")
    os.makedirs(salida)
    base = {"presets_clasicos": 1, "presets_propios": 0, "preset_duration": 0, "shuffle": 0,
            "debug_audio": 2, "hardcut": 0, "audio_delay_ms": 0, "fps_max": 0}
    base.update(ajustes)
    with open(os.path.join(datos, "aimp_projectK.cfg"), "w", encoding="utf-8") as f:
        for k, v in base.items():
            f.write(f"{k}={v}\n")
    p = subprocess.run([os.path.join(RAIZ, "build", "simulador.exe"), dll, perfil + "\\", salida] + args,
                       capture_output=True, text=True, errors="replace")
    return leer_niveles(os.path.join(datos, "niveles.csv")), p.stdout


def leer_niveles(ruta):
    """Primera sesion de niveles.csv (la ronda 1 del simulador): hasta que t_ms se reinicia."""
    filas = []
    if not os.path.exists(ruta):
        return filas
    with open(ruta, encoding="utf-8") as f:
        prev = -1.0
        for r in csv.DictReader(f):
            t = float(r["t_ms"])
            if t < prev:
                break
            prev = t
            filas.append({"t_ms": t, "fresco": int(r["fresco"]), "bass": float(r["bass"]),
                          "mid": float(r["mid"]), "treb": float(r["treb"]), "vol": float(r["vol"])})
    return filas
