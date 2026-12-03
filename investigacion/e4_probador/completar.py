"""Artículo 04 - completa la corrida de los presets clásicos cuando probador.exe muere a mitad de lote.

Hallazgo que motiva este script: probador.exe protege carga y render con SEH, pero hay presets que
terminan el PROCESO entero (no una excepción atrapable en el hilo del render). validar.py no lo nota:
lee el .jsonl parcial y reporta "N/N pasan" sobre los que alcanzaron a correr.

Estrategia: para cada subcarpeta, toma los .milk que faltan en resultados.jsonl, los pasa al probador
en orden alfabético y en bloques; si el proceso muere, el siguiente preset sin resultado es el
sospechoso: se reintenta SOLO en un proceso nuevo (para separar "preset que tumba" de "estado
acumulado") y se registra su código de salida. Luego se sigue con el resto.

Uso (desde la raíz):
    python investigacion/e4_probador/completar.py <carpeta_exp>
Escribe <carpeta_exp>/clasicos/<sub>/completar.jsonl y <carpeta_exp>/caidas_proceso.json
"""
import json
import os
import subprocess
import sys
import time

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PROBADOR = os.path.join(RAIZ, "build", "probador.exe")
AIMP = os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "AIMP", "Plugins", "aimp_projectM")
PRESETS = os.path.join(AIMP, "presets")
TEXTURAS = os.path.join(AIMP, "textures")
BLOQUE = 80


def correr(lista, jsonl):
    p = subprocess.run([PROBADOR, jsonl, TEXTURAS] + lista, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    hechos = []
    if os.path.exists(jsonl):
        hechos = [json.loads(l) for l in open(jsonl, encoding="utf-8") if l.strip()]
    return p.returncode, hechos


def main():
    exp = os.path.abspath(sys.argv[1])
    caidas = []
    for sub in sorted(os.listdir(os.path.join(exp, "clasicos"))):
        d = os.path.join(exp, "clasicos", sub)
        hechos = {json.loads(l)["preset"] for l in open(os.path.join(d, "resultados.jsonl"), encoding="utf-8")}
        todos = []
        for r, _, fs in os.walk(os.path.join(PRESETS, sub)):
            todos += [os.path.join(r, f) for f in fs if f.lower().endswith(".milk")]
        faltan = sorted((p for p in todos if os.path.basename(p) not in hechos), key=lambda p: p.lower())
        salida = os.path.join(d, "completar.jsonl")
        out = open(salida, "w", encoding="utf-8")
        tmp = os.path.join(d, "_tmp.jsonl")
        i = 0
        t0 = time.time()
        while i < len(faltan):
            lote = faltan[i:i + BLOQUE]
            rc, res = correr(lote, tmp)
            for x in res:
                out.write(json.dumps(x, ensure_ascii=False) + "\n")
            i += len(res)
            if len(res) < len(lote):            # el proceso murió en lote[len(res)]
                sospechoso = lote[len(res)]
                rc_solo, res_solo = correr([sospechoso], tmp)
                caidas.append({"subcarpeta": sub, "preset": os.path.basename(sospechoso),
                               "codigo_lote": rc, "codigo_solo": rc_solo, "solo_termina": len(res_solo) == 1,
                               "prev": os.path.basename(lote[len(res) - 1]) if res else None})
                if res_solo:
                    res_solo[0]["nota"] = "tumbo el lote pero solo corre"
                    out.write(json.dumps(res_solo[0], ensure_ascii=False) + "\n")
                else:
                    out.write(json.dumps({"preset": os.path.basename(sospechoso), "estado": "crash_proceso",
                                          "motivo": f"codigo {rc_solo:#x}" if rc_solo >= 0 else f"codigo {rc_solo & 0xFFFFFFFF:#x}",
                                          "ritmo": {}, "calma": {}}, ensure_ascii=False) + "\n")
                i += 1
            out.flush()
        out.close()
        if os.path.exists(tmp):
            os.remove(tmp)
        print(f"{sub}: faltaban {len(faltan)}, {time.time() - t0:.0f}s", flush=True)
    with open(os.path.join(exp, "caidas_proceso.json"), "w", encoding="utf-8") as f:
        json.dump(caidas, f, ensure_ascii=False, indent=1)
    print(json.dumps(caidas, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
