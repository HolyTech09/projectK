"""E3a - Efecto del tamano del anillo (AudioBufferSamples 576 -> 512) en latencia, continuidad y
resolucion espectral, usando la replica numerica modelo_pcm.py (no el binario).

Uso (desde la raiz):  python investigacion/e3_projectm/e3_bufer.py
Escribe investigacion/e3_projectm/bufer_resultados.json
"""
import json, math, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from modelo_pcm import Modelo, espectro, ENVOLVENTE, WAVEFORM_SAMPLES, NUM_FREQ, senal_simulador  # noqa: E402

FS = 44100
CAP = 512          # muestras por captura de AIMP (AIMP_VISUAL_WAVEFORM_MAX)
AQUI = os.path.dirname(os.path.abspath(__file__))


def teoria():
    out = {}
    for n in (576, 512):
        out[n] = {
            "muestras_mas_nuevas_fuera_de_la_FFT": n - WAVEFORM_SAMPLES,
            "edad_centro_ventana_muestras": n - WAVEFORM_SAMPLES / 2,
            "edad_centro_ventana_ms": round((n - WAVEFORM_SAMPLES / 2) / FS * 1000, 3),
            "edad_muestra_mas_nueva_analizada_ms": round((n - WAVEFORM_SAMPLES) / FS * 1000, 3),
            "octavas_alineador": int(math.floor(math.log2(n - WAVEFORM_SAMPLES))),
            "muestras_viejas_en_ventana_con_capturas_de_512": max(0, n - CAP),
        }
    # Resolucion: igual en ambos (480 muestras con Hann, relleno a 1024)
    w = np.zeros(1 << 16)
    w[:WAVEFORM_SAMPLES] = ENVOLVENTE
    H = np.abs(np.fft.rfft(w))
    H /= H[0]
    f = np.fft.rfftfreq(len(w), 1 / FS)
    ancho3 = 2 * f[np.argmax(H < 10 ** (-3 / 20))]
    nulo = f[np.argmax(np.diff(H) > 0)]     # primer minimo
    out["resolucion"] = {
        "separacion_bins_Hz": round(FS / NUM_FREQ, 2),
        "ancho_lobulo_-3dB_Hz": round(float(ancho3), 1),
        "ancho_lobulo_nulo_a_nulo_Hz": round(float(2 * nulo), 1),
        "bandas_Hz": {"bass": [0, round(85 * FS / NUM_FREQ)], "mid": [round(85 * FS / NUM_FREQ), round(170 * FS / NUM_FREQ)],
                      "treb": [round(170 * FS / NUM_FREQ), round(256 * FS / NUM_FREQ)]},
        "suavizado_2_tomas_ganancia_11kHz_dB": round(20 * math.log10(math.cos(math.pi * 11025 / FS)), 2),
    }
    return out


def capturas(x, fps, contiguo, segundos):
    """Lista de (l, r) de 512 muestras. Tiempo real: la captura termina en el instante del Draw."""
    n_cuadros = int(segundos * fps)
    res = []
    for f in range(n_cuadros):
        if contiguo:
            a = f * CAP
        else:
            a = int(round((f + 1) * FS / fps)) - CAP
        seg = x[a:a + CAP]
        res.append(seg)
    return res


def correr(x, n_anillo, fps, contiguo, segundos, calentamiento=2.0):
    m = Modelo(n_anillo=n_anillo, mono=True, sens=1.0)
    cur, rel = [], []
    for f, seg in enumerate(capturas(x, fps, contiguo, segundos)):
        m.agregar(seg, seg * 0.9)
        v = m.cuadro(1.0 / fps)
        if f >= calentamiento * fps:
            cur.append(v["cur"])
            rel.append([v["bass"], v["mid"], v["treb"]])
    return np.array(cur), np.array(rel)


def multitono(t):
    """Acorde sostenido con contenido en las tres bandas (bass 0 dB, mid -12 dB, treb -20 dB)."""
    s = sum(0.15 * np.sin(2 * np.pi * f * t) for f in (220, 440, 880, 1760))
    s += sum(0.15 * 10 ** (-12 / 20) * np.sin(2 * np.pi * f * t) for f in (4400, 6000))
    s += sum(0.15 * 10 ** (-20 / 20) * np.sin(2 * np.pi * f * t) for f in (8000, 10000))
    return s


def estabilidad_tono():
    seg = 10.0
    t = np.arange(int((seg + 1) * FS)) / FS
    filas = []
    for nombre, x in (("tono_simulador", np.array([senal_simulador(tt, tono=True) for tt in t])),
                      ("multitono", multitono(t))):
        filas += estabilidad(nombre, x, seg)
    return filas


def estabilidad(nombre, x, seg):
    filas = []
    for fps in (30, 60, 75):
        for contiguo in (False, True):
            if contiguo and fps != 60:
                continue
            for n in (576, 512):
                cur, rel = correr(x, n, fps, contiguo, seg)
                media = cur.mean(axis=0)
                filas.append({
                    "senal": nombre, "fps": fps, "capturas": "contiguas" if contiguo else "tiempo_real", "anillo": n,
                    "fuga_mid_dB": round(20 * math.log10(media[1] / media[0]), 2),
                    "fuga_treb_dB": round(20 * math.log10(media[2] / media[0]), 2),
                    "cv_bass_pct": round(100 * cur[:, 0].std() / media[0], 2),
                    "cv_mid_pct": round(100 * cur[:, 1].std() / media[1], 2),
                    "cv_treb_pct": round(100 * cur[:, 2].std() / media[2], 2),
                    "std_rel_bass": round(float(rel[:, 0].std()), 4),
                    "std_rel_mid": round(float(rel[:, 1].std()), 4),
                    "std_rel_treb": round(float(rel[:, 2].std()), 4),
                    "max_rel_treb": round(float(rel[:, 2].max()), 3),
                })
    return filas


def latencia_inicio(n_ensayos=400, fps=60, semilla=1):
    """Escalon de ruido blanco (-40 dB -> -6 dB). Retraso desde el inicio hasta el primer Draw en que
    la suma de 'bass' pasa el punto medio (en dB) entre los niveles de antes y despues."""
    rng = np.random.default_rng(semilla)
    res = {576: [], 512: []}
    T = 1.0 / fps
    for _ in range(n_ensayos):
        t_on = 1.0 + rng.uniform(0, T)                       # fase aleatoria respecto a los Draw
        n_tot = int(1.4 * FS)
        ruido = rng.standard_normal(n_tot)
        amp = np.where(np.arange(n_tot) / FS >= t_on, 0.5, 0.005)
        x = ruido * amp
        for n in (576, 512):
            m = Modelo(n_anillo=n, mono=True, sens=1.0)
            pre, det = [], None
            for f in range(int(1.35 * fps)):
                t_draw = (f + 1) / fps
                a = int(round(t_draw * FS)) - CAP
                seg = x[a:a + CAP]
                m.agregar(seg, seg)
                b = m.cuadro(T)["cur"][0]
                if t_draw < t_on:
                    pre.append(b)
                elif det is None:
                    # nivel final estimado ~100x (40 dB) en amplitud; umbral = punto medio en dB
                    umbral = math.sqrt(np.median(pre[-20:]) * np.median(pre[-20:]) * 100)
                    if b >= umbral:
                        det = t_draw - t_on
                        break
            res[n].append(det * 1000)
    out = {}
    for n, v in res.items():
        v = np.array(v)
        out[n] = {"media_ms": round(float(v.mean()), 2), "p5_ms": round(float(np.percentile(v, 5)), 2),
                  "p50_ms": round(float(np.percentile(v, 50)), 2), "p95_ms": round(float(np.percentile(v, 95)), 2),
                  "max_ms": round(float(v.max()), 2)}
    d = np.array(res[576]) - np.array(res[512])
    out["diferencia_576_menos_512"] = {"media_ms": round(float(d.mean()), 3),
                                       "fraccion_ensayos_512_detecta_un_cuadro_antes": round(float(np.mean(d > 1)), 3)}
    out["ensayos"] = n_ensayos
    return out


if __name__ == "__main__":
    r = {"teoria": teoria(), "tono_estable": estabilidad_tono(), "latencia_escalon": latencia_inicio()}
    with open(os.path.join(AQUI, "bufer_resultados.json"), "w", encoding="utf-8") as f:
        json.dump(r, f, indent=1, ensure_ascii=False)
    print(json.dumps(r, indent=1, ensure_ascii=False))
