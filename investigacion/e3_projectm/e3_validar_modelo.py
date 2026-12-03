"""E3e - Validacion de la replica modelo_pcm.py contra la DLL real.

Corre el simulador con --continuo (la captura del Draw k contiene exactamente las muestras
k*512 .. k*512+511 de la senal) y debug_audio=2, y reproduce bass/mid/treb con el modelo usando los
mismos intervalos entre cuadros (t_ms). Como no se sabe que captura tomo el primer cuadro (el arranque
del render tarda), se busca el desfase inicial k0 que mejor alinea; despues se asume una captura por
cuadro fresco.

Uso: python investigacion/e3_projectm/e3_validar_modelo.py <carpeta_temporal> [--reps 3]
Escribe investigacion/e3_projectm/validacion_modelo.json
"""
import json, os, sys, time
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import simulador_comun as sc  # noqa: E402
from modelo_pcm import Modelo, senal_simulador  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
FS, CAP, SEG = 44100, 512, 8


def reproducir(niv, k0, x):
    m = Modelo(512, mono=True, sens=1.0)
    out, k, prev = [], k0, None
    for r in niv:
        dt = (r["t_ms"] - prev) / 1000 if prev is not None else 1 / 60
        prev = r["t_ms"]
        if r["fresco"]:
            seg = x[k * CAP:(k + 1) * CAP].astype(np.float32)
            m.agregar(seg.astype(float), (seg * np.float32(0.9)).astype(float))
            k += 1
        v = m.cuadro(dt)
        out.append([v["bass"], v["mid"], v["treb"]])
    return np.array(out)


def main():
    tmp = sys.argv[1]
    reps = int(sys.argv[sys.argv.index("--reps") + 1]) if "--reps" in sys.argv else 3
    dll = sc.preparar_plugin(tmp)
    x = np.array([senal_simulador(i / FS) for i in range((SEG * 60 + 400) * CAP)])
    res = []
    for rep in range(1, reps + 1):
        niv, _ = sc.correr(tmp, dll, f"valid_r{rep}", {"beat_sensitivity": 1.0},
                           ["--segundos", str(SEG), "--bpm", "120", "--continuo"])
        real = np.array([[r["bass"], r["mid"], r["treb"]] for r in niv])
        desde = 120  # se compara tras 2 s (los promedios largos ya arrancaron igual en ambos)
        mejor = None
        for k0 in range(0, 120):
            mod = reproducir(niv, k0, x)
            c = np.corrcoef(real[desde:, 0], mod[desde:, 0])[0, 1]
            if mejor is None or c > mejor[0]:
                mejor = (c, k0, mod)
        c, k0, mod = mejor
        fila = {"rep": rep, "cuadros": len(niv), "fresco_pct": round(100 * np.mean([r["fresco"] for r in niv]), 1),
                "k0": k0}
        for i, b in enumerate(("bass", "mid", "treb")):
            fila[f"corr_{b}"] = round(float(np.corrcoef(real[desde:, i], mod[desde:, i])[0, 1]), 4)
            fila[f"mae_{b}"] = round(float(np.mean(np.abs(real[desde:, i] - mod[desde:, i]))), 4)
            fila[f"media_real_{b}"] = round(float(real[desde:, i].mean()), 4)
        res.append(fila)
        print(fila)
        time.sleep(1)
    with open(os.path.join(AQUI, "validacion_modelo.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1)


if __name__ == "__main__":
    main()
