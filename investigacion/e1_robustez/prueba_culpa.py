"""Prueba de la atribución de culpas y de la lista negra (correcciones posteriores al artículo 06, L5).

  python investigacion/e1_robustez/prueba_culpa.py --trabajo <carpeta_temporal>

Arma un plugin de prueba con presets CONTROLADOS (5 de Salsa como "clásicos", 2 de Cumbia como "propios",
uno extra que la prueba bloquea en disco para que projectM no lo pueda leer) y corre build\\simulador.exe con
fallas inyectadas. Con debug_audio=1 el plugin anota "Preset activo: ..." en cada cambio, así se sabe qué se
estaba dibujando antes de cada falla. Escenarios:

  carga_1, carga_2   PROJECTK_PRUEBA_CRASH_CARGA=3 + CULPAR (la falla cuenta como real), mismo perfil dos veces.
                     Debe culpar al preset que SE CARGABA (no al activo), con clave relativa ("clasicos\\..."):
                     la 1.a vez queda como sospechoso; la 2.a, vetado. carga_3: el vetado se omite al cargar.
  bloqueado          Un .milk ilegible + PROJECTK_PRUEBA_CRASH=480 + CULPAR. projectM falla al cargarlo y reintenta
                     con el siguiente: el ilegible nunca debe quedar como "activo", y la falla al dibujar se culpa
                     al preset que de verdad se dibujaba.
  formato_viejo      lista_negra.txt con BOM y una línea de solo nombre (como la escribía la versión anterior o
                     el Bloc de notas): ese preset se omite.
  congelar_carga     PROJECTK_PRUEBA_CONGELAR_CARGA=3 + CULPAR: el vigía culpa al que se cargaba y lo veta a la 1.a.
  prueba_sin_culpa   PROJECTK_PRUEBA_CRASH=300 (sin CULPAR): se atrapa y no se anota nada.
  fuera              PROJECTK_PRUEBA_CRASH_FUERA=300 + CULPAR: falla fuera de toda protección propia; la atrapa la
                     red de Render::correr(), no culpa a nadie y el render vuelve a arrancar.
  normal             sin fallas.

Resultado: <trabajo>\\culpa\\resumen.json y una línea PASA/FALLA por verificación.
"""
import argparse
import ctypes
import glob
import json
import os
import re
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from correr import AIMP_PM, RAIZ, union  # noqa: E402

CFG_EXTRA = "\npreset_duration=2\nshuffle=0\ndebug_audio=1\npresets_clasicos=1\npresets_propios=1\n"
BLOQUEADO = "Salsa - ab bloqueado.milk"


def preparar_controlado(trabajo):
    pl = os.path.join(trabajo, "PluginsCulpa", "aimp_projectK")
    shutil.rmtree(pl, ignore_errors=True)
    os.makedirs(os.path.join(pl, "presets", "sub"))
    os.makedirs(os.path.join(pl, "presets_projectK", "Cumbia"))
    for f in ("aimp_projectK.dll", "aimp_projectK.pdb"):
        shutil.copy2(os.path.join(RAIZ, "build", f), pl)
    union(os.path.join(pl, "textures"), os.path.join(AIMP_PM, "textures"))
    salsa = sorted(glob.glob(os.path.join(RAIZ, "presets_projectK", "Salsa", "*.milk")))[:5]
    for f in salsa:
        shutil.copy2(f, os.path.join(pl, "presets", "sub"))
    shutil.copy2(salsa[0], os.path.join(pl, "presets", "sub", BLOQUEADO))
    for f in sorted(glob.glob(os.path.join(RAIZ, "presets_projectK", "Cumbia", "*.milk")))[:2]:
        shutil.copy2(f, os.path.join(pl, "presets_projectK", "Cumbia"))
    return pl


def perfil(trabajo, nombre, nuevo=True, lista=None):
    p = os.path.join(trabajo, "culpa", nombre)
    d = os.path.join(p, "perfil", "aimp_projectK")
    if nuevo:
        shutil.rmtree(p, ignore_errors=True)
        os.makedirs(d)
        with open(os.path.join(RAIZ, "aimp_projectK.cfg"), encoding="utf-8") as f:
            cfg = f.read()
        with open(os.path.join(d, "aimp_projectK.cfg"), "w", encoding="utf-8") as f:
            f.write(cfg + CFG_EXTRA)
        if lista is not None:
            with open(os.path.join(d, "lista_negra.txt"), "wb") as f:
                f.write(lista)
    return p, d


def bloquear(ruta):
    """Abre el archivo sin compartir (nadie más lo puede leer mientras siga abierto)."""
    k = ctypes.windll.kernel32
    k.CreateFileW.restype = ctypes.c_void_p
    h = k.CreateFileW(ruta, 0x80000000, 0, None, 3, 0, None)   # GENERIC_READ, sin compartir, OPEN_EXISTING
    assert h not in (None, ctypes.c_void_p(-1).value), "no se pudo bloquear"
    return h


def correr(pl, p, env_extra, segundos):
    sim = os.path.join(RAIZ, "build", "simulador.exe")
    env = {k: v for k, v in os.environ.items() if not k.startswith("PROJECTK_PRUEBA")}
    env.update(env_extra)
    cmd = [sim, os.path.join(pl, "aimp_projectK.dll"), os.path.join(p, "perfil"), p, "--segundos", str(segundos)]
    return subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=240).returncode


def leer(d, nombre):
    try:
        with open(os.path.join(d, nombre), encoding="utf-8", errors="replace") as f:
            return [l.rstrip("\n") for l in f if l.strip()]
    except FileNotFoundError:
        return []


def sin_hora(l):
    return l[21:] if re.match(r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d  ", l) else l


def clave_de(ruta):
    """Como Config::clave: relativa a la carpeta de presets, en minúsculas y con '\\'."""
    k = ruta.lower().replace("/", "\\")
    for marca, tag in (("\\presets_projectk\\", "propios\\"), ("\\presets\\", "clasicos\\")):
        i = k.find(marca)
        if i >= 0:
            return tag + k[i + len(marca):]
    return k


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trabajo", required=True)
    a = ap.parse_args()
    trabajo = os.path.abspath(a.trabajo)
    pl = preparar_controlado(trabajo)
    res, checks = {}, []

    def check(nombre, ok):
        checks.append((nombre, bool(ok)))
        print(("PASA " if ok else "FALLA") + " " + nombre, flush=True)

    def escenario(nombre, env, seg=20, perfil_de=None, lista=None):
        p, d = perfil(trabajo, perfil_de or nombre, nuevo=perfil_de is None, lista=lista)
        rc = correr(pl, p, env, seg)
        bit = [sin_hora(l) for l in leer(d, "bitacora.txt")]
        inicios = [i for i, l in enumerate(bit) if l.startswith("Inicio.")]
        if perfil_de and inicios:
            bit = bit[inicios[-1]:]   # el perfil es compartido: solo la bitácora de ESTA corrida
        sos, ln = leer(d, "sospechosos.txt"), leer(d, "lista_negra.txt")
        res[nombre] = {"rc": rc, "bitacora": [l for l in bit if not l.startswith(("Captura", "Render", "Audio"))][-40:],
                       "sospechosos": sos, "lista_negra": ln}
        return rc, bit, sos, ln

    def activo_antes(bit, i):
        act = [l.split("Preset activo: ", 1)[1] for l in bit[:i] if l.startswith("Preset activo: ")]
        return act[-1] if act else ""

    def falla(bit, marca):
        for i, l in enumerate(bit):
            if l.startswith(marca):
                return i, l
        return -1, ""

    culpar = {"PROJECTK_PRUEBA_CULPAR": "1"}

    # --- crash al cargar: culpa al que se cargaba, con clave relativa; veto a la 2.a
    rc, bit, sos, ln = escenario("carga_1", dict(culpar, PROJECTK_PRUEBA_CRASH_CARGA="3"))
    i, l = falla(bit, "CRASH atrapado")
    cargado = re.search(r"Preset: (.*) \(cargándose\)$", l)
    cargado = cargado.group(1) if cargado else ""
    check("carga_1: termina bien y hubo un crash", rc == 0 and i >= 0)
    check("carga_1: el culpable es el que se cargaba, no el activo", cargado and cargado != activo_antes(bit, i))
    check("carga_1: sospecha con clave relativa del que se cargaba",
          len(sos) == 1 and sos[0].split("\t")[0] == clave_de(cargado) and re.match(r"(clasicos|propios)\\", sos[0]))
    check("carga_1: la sospecha lleva fecha", len(sos) == 1 and re.match(r"\d{4}-\d\d-\d\d$", sos[0].split("\t")[1]))
    check("carga_1: todavía no se veta", not ln)
    rc, bit, sos, ln = escenario("carga_2", dict(culpar, PROJECTK_PRUEBA_CRASH_CARGA="3"), perfil_de="carga_1")
    check("carga_2: a la 2.a falla del mismo archivo se veta", len(ln) == 1 and ln[0].split("\t")[0] == clave_de(cargado))
    rc, bit, sos, ln = escenario("carga_3", {}, seg=6, perfil_de="carga_1")
    cargados = [l for l in bit if l.startswith("Presets cargados")]
    check("carga_3: el vetado se omite al cargar", cargados and "omitidos por lista negra: 1)" in cargados[-1])
    check("carga_3: y nunca se activa", not any(l.startswith("Preset activo: ") and clave_de(l[15:]) == clave_de(cargado) for l in bit))

    # --- preset ilegible: el reintento no deja al roto como "activo"; la falla al dibujar culpa al bueno
    h = bloquear(os.path.join(pl, "presets", "sub", BLOQUEADO))
    try:
        rc, bit, sos, ln = escenario("bloqueado", dict(culpar, PROJECTK_PRUEBA_CRASH="480"), seg=20)
    finally:
        ctypes.windll.kernel32.CloseHandle(ctypes.c_void_p(h))
    activos = [l[15:] for l in bit if l.startswith("Preset activo: ")]
    i, l = falla(bit, "CRASH atrapado")
    dibujado = activo_antes(bit, i)
    check("bloqueado: hubo al menos 5 cambios de preset", len(activos) >= 5)
    # Que de verdad se intentó: "Cargando: ...bloqueado" y el siguiente "Preset activo" es OTRO.
    intento = [k for k, x in enumerate(bit) if x.startswith("Cargando: ") and BLOQUEADO.lower() in x.lower()]
    sig = next((x for x in bit[intento[0] + 1:] if x.startswith("Preset activo: ")), "") if intento else ""
    check("bloqueado: se intentó cargar el ilegible y quedó otro activo",
          intento and sig and BLOQUEADO.lower() not in sig.lower())
    check("bloqueado: el ilegible nunca queda como activo", not any(BLOQUEADO.lower() in x.lower() for x in activos))
    claves = [x.split("\t")[0] for x in sos]
    check("bloqueado: la falla al dibujar culpa al preset que se dibujaba",
          i >= 0 and clave_de(dibujado) in claves and not ln)
    check("bloqueado: al ilegible no se le culpa del crash", not any(BLOQUEADO.lower() in c for c in claves))
    # Si cayó en un soft cut se sospecha de los dos (saliente y entrante); si no, de uno solo.
    check("bloqueado: 1 sospechoso, o 2 si fue durante un soft cut",
          len(sos) == 1 or (len(sos) == 2 and any("soft cut" in x for x in bit)))

    # --- lista negra vieja (solo nombre, con BOM): sigue funcionando
    nombre = os.path.basename(sorted(glob.glob(os.path.join(pl, "presets_projectK", "Cumbia", "*.milk")))[0])
    rc, bit, sos, ln = escenario("formato_viejo", {}, seg=6, lista=b"\xef\xbb\xbf" + nombre.lower().encode() + b"\tmanual\r\n")
    cargados = [l for l in bit if l.startswith("Presets cargados")]
    check("formato_viejo: la línea con BOM y solo nombre se respeta", cargados and "omitidos por lista negra: 1)" in cargados[-1])

    # --- congelamiento al cargar: se culpa al que se cargaba y se veta a la primera
    rc, bit, sos, ln = escenario("congelar_carga", dict(culpar, PROJECTK_PRUEBA_CONGELAR_CARGA="3"), seg=25)
    i, l = falla(bit, "CONGELADO")
    m = re.search(r"Preset: (.*) \(cargándose\)$", l)
    check("congelar_carga: el vigía actúa y culpa al que se cargaba", rc == 0 and m and m.group(1) != activo_antes(bit, i))
    check("congelar_carga: se veta a la primera", m and len(ln) == 1 and ln[0].split("\t")[0] == clave_de(m.group(1)))

    # --- congelamiento fuera del dibujo y de la carga (PROJECTK_PRUEBA_CONGELAR se duerme antes de
    #     projectm_opengl_render_frame): el vigía reinicia pero no culpa a nadie
    rc, bit, sos, ln = escenario("congelar_fuera", dict(culpar, PROJECTK_PRUEBA_CONGELAR="300"), seg=25)
    i, l = falla(bit, "CONGELADO")
    check("congelar_fuera: el vigía actúa sin culpar a ningún preset", rc == 0 and "(ninguno" in l and not sos and not ln)

    # --- fallas de prueba sin CULPAR: no se anota nada
    rc, bit, sos, ln = escenario("prueba_sin_culpa", {"PROJECTK_PRUEBA_CRASH": "300"})
    check("prueba_sin_culpa: atrapada y sin anotar",
          rc == 0 and any(l.startswith("CRASH atrapado") for l in bit) and not sos and not ln)

    # --- falla fuera de toda protección propia
    rc, bit, sos, ln = escenario("fuera", dict(culpar, PROJECTK_PRUEBA_CRASH_FUERA="300"))
    i, l = falla(bit, "CRASH atrapado")
    check("fuera: la red del hilo de render la atrapa", rc == 0 and "en el hilo de render" in l)
    check("fuera: no culpa a ningún preset", not sos and not ln)
    check("fuera: el render vuelve a arrancar", i >= 0 and any(x.startswith("Presets cargados") for x in bit[i:]))

    rc, bit, sos, ln = escenario("normal", {})
    check("normal: sin fallas", rc == 0 and not any("CRASH" in l or "CONGELADO" in l for l in bit))

    os.makedirs(os.path.join(trabajo, "culpa"), exist_ok=True)
    with open(os.path.join(trabajo, "culpa", "resumen.json"), "w", encoding="utf-8") as f:
        json.dump({"verificaciones": checks, "escenarios": res}, f, ensure_ascii=False, indent=1)
    malos = sum(1 for _, ok in checks if not ok)
    print(f"\n{len(checks) - malos}/{len(checks)} verificaciones pasan")
    return 1 if malos else 0


if __name__ == "__main__":
    sys.exit(main())
