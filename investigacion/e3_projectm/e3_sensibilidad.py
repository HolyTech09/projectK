"""E3b - Efecto de beat_sensitivity en los niveles que reciben los presets.

1) Simulador real (DLL compilada): perfil temporal con beat_sensitivity = 0, 0.5, 1, 2, 4 y debug_audio=2;
   3 repeticiones de 12 s cada una (bombo+hi-hat a 120 BPM, capturas en tiempo real a 60 Draw/s).
   Se leen bass/mid/treb/vol por cuadro de niveles.csv (se descartan los primeros 3 s).
2) Prediccion de la replica modelo_pcm.py con la misma senal, para comparar.

Uso (desde la raiz):  python investigacion/e3_projectm/e3_sensibilidad.py <carpeta_temporal> [--reps 3]
Escribe investigacion/e3_projectm/sensibilidad_resultados.csv y sensibilidad_modelo.json
"""
import csv, json, os, sys, time
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import simulador_comun as sc  # noqa: E402
from modelo_pcm import Modelo, senal_simulador  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
VALORES = [0.0, 0.5, 1.0, 2.0, 4.0]
SEG = 12


def metricas(v):
    v = np.asarray(v)
    return {"media": float(v.mean()), "std": float(v.std()), "p05": float(np.percentile(v, 5)),
            "p95": float(np.percentile(v, 95)), "en_4": float(np.mean(v >= 3.9999)), "en_0": float(np.mean(v <= 1e-4))}


def modelo(sens, fps=60):
    FS, CAP = 44100, 512
    n = int((SEG + 1) * FS)
    x = np.array([senal_simulador(i / FS) for i in range(n)])
    m = Modelo(512, mono=True, sens=sens)
    bass = []
    for f in range(SEG * fps):
        a = int(round(f * FS / fps))          # simulador: la captura empieza en "ahora"
        seg = x[a:a + CAP]
        m.agregar(seg, (seg.astype(np.float32) * np.float32(0.9)).astype(float))
        v = m.cuadro(1.0 / fps)
        if f >= 3 * fps:
            bass.append(v["bass"])
    return metricas(bass)


def main():
    tmp = sys.argv[1]
    reps = int(sys.argv[sys.argv.index("--reps") + 1]) if "--reps" in sys.argv else 3
    os.makedirs(tmp, exist_ok=True)
    dll = sc.preparar_plugin(tmp)
    filas = []
    for rep in range(1, reps + 1):
        for s in VALORES:          # orden intercalado: cada repeticion recorre todos los valores
            niv, salida = sc.correr(tmp, dll, f"sens_{s}_r{rep}", {"beat_sensitivity": s},
                                    ["--segundos", str(SEG), "--bpm", "120"])
            niv = [r for r in niv if r["t_ms"] >= 3000]
            dur = (niv[-1]["t_ms"] - niv[0]["t_ms"]) / 1000 if len(niv) > 1 else 0
            fila = {"beat_sensitivity": s, "rep": rep, "cuadros": len(niv),
                    "fps": round(len(niv) / dur, 1) if dur else 0,
                    "fresco_pct": round(100 * np.mean([r["fresco"] for r in niv]), 1)}
            for banda in ("bass", "mid", "treb", "vol"):
                mt = metricas([r[banda] for r in niv])
                for k, val in mt.items():
                    fila[f"{banda}_{k}"] = round(val, 4)
            filas.append(fila)
            print(s, rep, fila["fps"], fila["bass_std"], fila["bass_en_4"], salida.strip().splitlines()[-1:])
            time.sleep(1)
    with open(os.path.join(AQUI, "sensibilidad_resultados.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0].keys()))
        w.writeheader()
        w.writerows(filas)
    pred = {str(s): modelo(s) for s in VALORES}
    pred["original_sin_parche"] = modelo(None)
    with open(os.path.join(AQUI, "sensibilidad_modelo.json"), "w", encoding="utf-8") as f:
        json.dump(pred, f, indent=1)
    print(json.dumps(pred, indent=1))


if __name__ == "__main__":
    main()
