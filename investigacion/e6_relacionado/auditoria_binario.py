"""Auditoría de procedencia y de afirmaciones (artículo 06).

1. Procedencia del binario: hash del DLL compilado vs. el instalado, fechas de fuentes vs. binario,
   cadenas de la fuente actual presentes en el DLL, símbolos del parche en el PDB y si
   patches/projectm_projectK.patch coincide con el árbol deps/projectm.
2. Estado de los defectos D1..D10 de docs/PLAN_SINCRONIA.md, comprobado con expresiones regulares
   sobre el código actual (no sobre lo que dicen los documentos).
3. Inventario del corpus de presets.

Uso (desde la raíz del proyecto):  python investigacion/e6_relacionado/auditoria_binario.py
Escribe investigacion/e6_relacionado/auditoria.json. Solo lee archivos; no compila nada.
"""
import hashlib
import json
import os
import re
import subprocess
import datetime

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
INSTALADO = os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "AIMP", "Plugins", "aimp_projectK")
CLASICOS = os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "AIMP", "Plugins", "aimp_projectM", "presets")


def r(*p):
    return os.path.join(RAIZ, *p)


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def mtime(p):
    return datetime.datetime.fromtimestamp(os.path.getmtime(p)).isoformat(timespec="seconds")


def leer(p):
    with open(p, encoding="utf-8", errors="replace") as f:
        return f.read()


out = {}

# ---------------------------------------------------------------- 1. procedencia
dll = r("build", "aimp_projectK.dll")
pdb = r("build", "aimp_projectK.pdb")
proc = {"dll_build_sha256": sha(dll), "dll_build_mtime": mtime(dll), "dll_bytes": os.path.getsize(dll)}
inst = os.path.join(INSTALADO, "aimp_projectK.dll")
if os.path.exists(inst):
    proc["dll_instalado_sha256"] = sha(inst)
    proc["dll_instalado_igual_a_build"] = proc["dll_instalado_sha256"] == proc["dll_build_sha256"]

fuentes = [r("src", f) for f in os.listdir(r("src"))]
parcheados = []
dp = r("deps", "projectm")
if os.path.isdir(dp):
    st = subprocess.run(["git", "-C", dp, "status", "--short"], capture_output=True, text=True).stdout
    parcheados = [os.path.join(dp, l[3:].strip()) for l in st.splitlines() if l.startswith(" M")]
todas = fuentes + parcheados
mas_nueva = max(todas, key=os.path.getmtime)
proc["fuente_mas_nueva"] = os.path.relpath(mas_nueva, RAIZ).replace("\\", "/")
proc["fuente_mas_nueva_mtime"] = mtime(mas_nueva)
proc["fuentes_mas_nuevas_que_dll"] = [os.path.relpath(f, RAIZ).replace("\\", "/") for f in todas
                                      if os.path.getmtime(f) > os.path.getmtime(dll)]
bl = r("build_log.txt")
if os.path.exists(bl):
    proc["build_log_mtime"] = mtime(bl)
    proc["build_log_mas_viejo_que_dll"] = os.path.getmtime(bl) < os.path.getmtime(dll)
    # build_log menciona advertencias de líneas concretas: ¿siguen existiendo en la fuente?
    m = re.search(r"ajustes\.cpp\((\d+)\): warning C4996: '(\w+)'", leer(bl))
    if m:
        linea, fn = int(m.group(1)), m.group(2)
        lineas = leer(r("src", "ajustes.cpp")).splitlines()
        actual = lineas[linea - 1] if linea <= len(lineas) else ""
        proc["build_log_advertencia"] = f"ajustes.cpp({linea}) {fn}"
        proc["build_log_advertencia_vigente"] = bool(re.search(r"\b" + fn + r"\s*\(", actual))

binario = open(dll, "rb").read()
cadenas = ["[audio AIMP]", "[render]", "Hilo de render abandonado", "PROJECTK_PRUEBA_CONGELAR",
           "audio_delay_ms", "presets_propios", "presets_projectK", "CONGELADO"]
proc["cadenas_en_dll"] = {c: (c.encode("utf-8") in binario or c.encode("utf-16-le") in binario)
                           for c in cadenas}
if os.path.exists(pdb):
    simb = open(pdb, "rb").read()
    proc["simbolos_parche_en_pdb"] = {s: (s.encode() in simb) for s in
                                      ["projectm_projectk_get_levels", "projectm_projectk_reloj",
                                       "projectm_target_fbo", "GetLastLevels"]}


def normalizar(t):
    t = t.replace("\r\n", "\n")
    return [l.rstrip() for l in t.splitlines() if not l.startswith("index ")]


if os.path.isdir(dp):
    diff = subprocess.run(["git", "-C", dp, "diff"], capture_output=True, text=True, encoding="utf-8").stdout
    parche = leer(r("patches", "projectm_projectK.patch"))
    proc["parche_igual_a_arbol_deps"] = normalizar(diff) == normalizar(parche)
    proc["parche_lineas_mas"] = sum(1 for l in normalizar(parche) if l.startswith("+") and not l.startswith("+++"))
    proc["parche_lineas_menos"] = sum(1 for l in normalizar(parche) if l.startswith("-") and not l.startswith("---"))
    proc["projectm_tag"] = subprocess.run(["git", "-C", dp, "describe", "--tags"], capture_output=True, text=True).stdout.strip()
out["procedencia"] = proc

# ---------------------------------------------------------------- 2. defectos del plan
motor = leer(r("src", "motor.cpp"))
plugin = leer(r("src", "plugin.cpp"))
ajustes = leer(r("src", "ajustes.cpp"))
parche = leer(r("patches", "projectm_projectK.patch"))
checks = {
    "D1_D2_una_captura_y_anillo_512": bool(re.search(r"AudioBufferSamples = 512", parche))
    and "Elegir UNA captura" in motor,
    "D3_limitador_fps_con_QPC_no_GetTickCount": "qpc_desde_ms(1000.0 / fps)" in motor
    and not re.search(r"GetTickCount64\(\)[^;\n]*1000\s*/\s*fps", motor),
    "D4_beat_sensitivity_usado": "m_beatSensitivity;" in parche or "* m_beatSensitivity" in parche,
    "D5_fps_reales_a_projectM": bool(re.search(r"projectm_set_fps\(pm_, f\)", motor)),
    "D6_eventos_del_reproductor": not re.search(r"SystemNotification\(int, IUnknown\*\) override \{\}", plugin),
    "D7_bandas_estereo": "spectrumMono" in parche,
    "D8_dll_fijado_antes_de_detach": "GET_MODULE_HANDLE_EX_FLAG_PIN" in motor,
    "D9_preset_duration_modifier_leido": "preset_duration_modifier" in ajustes,
    "D10_anterior_real_no_aleatorio": "play_previous" not in motor,
    "fase3_detector_de_ritmo_propio": os.path.exists(r("src", "ritmo.cpp")),
    "hook_mensajes_AIMP": "IAIMPServiceMessageDispatcher" in plugin,
}
out["defectos_resueltos"] = checks
out["mecanismos_robustez"] = {
    "SEH___try_en_motor": motor.count("__try"),
    "llamadas_protegido": len(re.findall(r"\bprotegido\(", motor)) - 1,
    "limite_congelado_ms": int(re.search(r"LIMITE_CONGELADO_MS = (\d+)", motor).group(1)),
    "espera_max_draw_ms": int(re.search(r"cv_cuadro\.wait_for\(lk, std::chrono::milliseconds\((\d+)\)", motor).group(1)),
    "capturas_guardadas": int(re.search(r"CAPTURAS_GUARDADAS = (\d+)", leer(r("src", "motor.h"))).group(1)),
    "stack_overflow_no_se_atrapa": "EXCEPTION_STACK_OVERFLOW) return EXCEPTION_CONTINUE_SEARCH" in motor,
}

# ---------------------------------------------------------------- 3. corpus
def contar(d):
    n = 0
    for _, _, fs in os.walk(d):
        n += sum(1 for f in fs if f.lower().endswith(".milk"))
    return n


corpus = {"propios": contar(r("presets_projectK"))}
if os.path.isdir(CLASICOS):
    corpus["clasicos"] = contar(CLASICOS)
    nombres = {}
    for _, _, fs in os.walk(CLASICOS):
        for f in fs:
            if f.lower().endswith(".milk"):
                nombres[f.lower()] = nombres.get(f.lower(), 0) + 1
    corpus["clasicos_nombres_unicos"] = len(nombres)
corpus["generos_propios"] = sorted(d for d in os.listdir(r("presets_projectK")) if os.path.isdir(r("presets_projectK", d)))
out["corpus"] = corpus

with open(os.path.join(AQUI, "auditoria.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=2)
print(json.dumps(out, ensure_ascii=False, indent=2))
