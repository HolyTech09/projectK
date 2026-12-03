"""E3d - Bandas con ambos canales (mono) frente a solo el izquierdo, con la replica modelo_pcm.py.

Senal: bombo + hi-hat del simulador (120 BPM), capturas de 512 en tiempo real a 60 Draw/s, anillo 512.
Paneos: centro (L=s, R=0.9 s, como el simulador), solo derecha (L=0, R=s), solo izquierda (L=s, R=0),
antifase (L=s, R=-s), bombo a la izquierda y hi-hat a la derecha.
Metricas (tras 3 s de calentamiento): desviacion de bass y treb relativos, y correlacion de bass con la
envolvente del bombo exp(-tb/0.12) evaluada al final de cada captura.

Uso: python investigacion/e3_projectm/e3_mono.py   -> mono_resultados.json
"""
import json, math, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from modelo_pcm import Modelo, ruido  # noqa: E402

FS, CAP, FPS, SEG = 44100, 512, 60, 12.0
AQUI = os.path.dirname(os.path.abspath(__file__))


def partes(t):
    PI = 3.14159265358979
    beat = 0.5
    tb = np.fmod(t, beat)
    te = np.fmod(t, beat / 2)
    bombo = 0.9 * np.sin(2 * PI * (50 + 80 * np.exp(-tb / 0.02)) * tb) * np.exp(-tb / 0.12)
    rn = np.array([ruido(int(x * 44100)) for x in t])
    hihat = 0.15 * rn * np.exp(-te / 0.03)
    colchon = 0.05 * np.sin(2 * PI * 220 * t)
    return bombo, hihat, colchon


def main():
    t = np.arange(int((SEG + 0.1) * FS)) / FS
    bombo, hihat, colchon = partes(t)
    s = bombo + hihat + colchon
    z = np.zeros_like(s)
    paneos = {
        "centro (R=0.9 L)": (s, 0.9 * s),
        "solo derecha": (z, s),
        "solo izquierda": (s, z),
        "antifase (R=-L)": (s, -s),
        "bombo izq / hihat der": (bombo + colchon, hihat + colchon),
    }
    out = []
    for nombre, (L, R) in paneos.items():
        for mono in (False, True):
            m = Modelo(n_anillo=512, mono=mono, sens=1.0 if mono else None)  # original: sin escala ni recorte
            bass, treb, env = [], [], []
            for f in range(int(SEG * FPS)):
                fin = int(round((f + 1) * FS / FPS))
                a = fin - CAP
                m.agregar(L[a:fin], R[a:fin])
                v = m.cuadro(1.0 / FPS)
                if f >= 3 * FPS:
                    bass.append(v["bass"]); treb.append(v["treb"])
                    env.append(math.exp(-math.fmod(fin / FS, 0.5) / 0.12))
            bass, treb, env = map(np.array, (bass, treb, env))
            c = float(np.corrcoef(bass, env)[0, 1]) if bass.std() > 1e-9 else 0.0
            out.append({"paneo": nombre, "bandas": "L+R (parche)" if mono else "solo L (original)",
                        "std_bass": round(float(bass.std()), 3), "std_treb": round(float(treb.std()), 3),
                        "max_bass": round(float(bass.max()), 2), "corr_bass_bombo": round(c, 3)})
    with open(os.path.join(AQUI, "mono_resultados.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    for r in out:
        print(r)


if __name__ == "__main__":
    main()
