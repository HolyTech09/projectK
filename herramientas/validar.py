"""Valida presets con build/probador.exe y aplica los criterios de calidad de projectK.

Uso: python validar.py <carpeta_o_preset> [--salida dir] [--sin-hoja]
Escribe <salida>/resultados.jsonl, <salida>/hoja.png (miniaturas) y muestra un resumen.
Código de salida 0 si todos pasan, 1 si alguno falla.

Criterios (con la señal de 124 BPM "ritmo" y la de acordes suaves "calma"):
  - carga sin errores (ni de ecuaciones ni de shaders) y no truena;
  - ritmo: con_imagen >= 0.25, 0.06 <= brillo <= 0.75, quemado <= 0.20, movimiento >= 0.004;
  - ritmo: reaccion >= 0.35 (la imagen sigue a los golpes de graves);
  - calma: con_imagen >= 0.15 (en partes tranquilas sigue habiendo imagen);
  - render <= 4 ms por cuadro a 320x180.
"""
import json
import os
import subprocess
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROBADOR = os.path.join(RAIZ, "build", "probador.exe")
TEXTURAS = r"C:\Program Files\AIMP\Plugins\aimp_projectM\textures"

CRITERIOS = [
    ("ritmo", "con_imagen", ">=", 0.25),
    ("ritmo", "brillo", ">=", 0.06),
    ("ritmo", "brillo", "<=", 0.75),
    ("ritmo", "quemado", "<=", 0.20),
    ("ritmo", "movimiento", ">=", 0.004),
    ("ritmo", "reaccion", ">=", 0.35),
    ("calma", "con_imagen", ">=", 0.15),
    ("ritmo", "ms", "<=", 4.0),
]


def evaluar(d, errores):
    fallas = []
    if d["estado"] != "ok":
        fallas.append(f"{d['estado']}: {d.get('motivo', '')}")
    if errores:
        fallas.append("error de shader/ecuación: " + " | ".join(errores)[:300])
    if d["estado"] == "ok":
        for senal, k, op, lim in CRITERIOS:
            v = d[senal][k]
            if (op == ">=" and v < lim) or (op == "<=" and v > lim):
                fallas.append(f"{senal}.{k}={v:.3f} (debe ser {op} {lim})")
    return fallas


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return 2
    entrada = os.path.abspath(args[0])
    salida = os.path.abspath(args[args.index("--salida") + 1]) if "--salida" in args else \
        os.path.join(os.path.dirname(entrada), "validacion_" + os.path.basename(entrada.rstrip("\\/")))
    os.makedirs(salida, exist_ok=True)
    jsonl = os.path.join(salida, "resultados.jsonl")
    mini = os.path.join(salida, "miniaturas")
    if os.path.isdir(mini):
        for f in os.listdir(mini):
            os.remove(os.path.join(mini, f))

    proc = subprocess.run([PROBADOR, jsonl, TEXTURAS, entrada, "--miniaturas", mini],
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
    # Los mensajes de error que imprime projectM salen ANTES de la línea "[i/n] preset: estado".
    errores_de, pendientes = {}, []
    for linea in proc.stdout.splitlines():
        linea = linea.strip()
        if not linea:
            continue
        if linea.startswith("[") and "/" in linea.split("]")[0] and ".milk:" in linea:
            nombre = linea.split("] ", 1)[1].rsplit(".milk:", 1)[0] + ".milk"
            errores_de[nombre] = pendientes
            pendientes = []
        else:
            pendientes.append(linea)
    if proc.returncode != 0 and not os.path.exists(jsonl):
        print(proc.stdout)
        return 2

    resultados, malos = [], 0
    for linea in open(jsonl, encoding="utf-8"):
        d = json.loads(linea)
        d["fallas"] = evaluar(d, errores_de.get(d["preset"], []))
        d["pasa"] = not d["fallas"]
        malos += not d["pasa"]
        resultados.append(d)
    with open(jsonl, "w", encoding="utf-8") as f:
        for d in resultados:
            f.write(json.dumps(d, ensure_ascii=False) + "\n")

    for d in resultados:
        r = d["ritmo"]
        marca = "PASA " if d["pasa"] else "FALLA"
        print(f"{marca} {d['preset']}: reaccion {r['reaccion']:.2f} mov {r['movimiento']:.3f} "
              f"brillo {r['brillo']:.2f} imagen {r['con_imagen']:.2f} quemado {r['quemado']:.2f} "
              f"calma.imagen {d['calma']['con_imagen']:.2f} ms {r['ms']:.1f}")
        for falla in d["fallas"]:
            print(f"      - {falla}")
    print(f"\n{len(resultados) - malos}/{len(resultados)} pasan. Resultados: {jsonl}")

    if "--sin-hoja" not in args and os.path.isdir(mini) and os.listdir(mini):
        hoja = os.path.join(salida, "hoja.png")
        subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), "hoja_contactos.py"),
                        mini, hoja, jsonl], stdout=subprocess.DEVNULL)
        print(f"Hoja de miniaturas: {hoja}")
    return 1 if malos else 0


if __name__ == "__main__":
    sys.exit(main())
