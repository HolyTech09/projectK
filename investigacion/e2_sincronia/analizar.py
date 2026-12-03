"""Analiza las corridas del simulador (artículo 02, sincronía audio-imagen).

Uso (desde la raíz):
    python investigacion/e2_sincronia/analizar.py --trabajo <carpeta_de_corridas>

Lee <trabajo>/corridas/<condicion>_r<k>/perfil/aimp_projectK/{niveles.csv,bitacora.txt} y escribe
investigacion/e2_sincronia/resultados_corridas.csv (una fila por corrida) y
investigacion/e2_sincronia/resumen.json (agregado por condición: media, mín y máx de las réplicas).

Convenciones:
- t_ms del CSV cuenta desde que arranca el hilo de render, que nace dentro del primer Draw; el
  simulador cuenta su reloj desde justo antes del primer Draw. La diferencia de origen se estima con
  la fase de los cuadros respecto a la rejilla de Draw ("fase_ms").
- El simulador pone el bombo en t = k*60/bpm (reloj del simulador) y la captura de un Draw en el
  instante t contiene el audio [t, t + 512/44100).
- Ventana de análisis: desde 5 s (para que la media larga de projectM, tau ~4 s, se asiente) hasta el
  final de la ronda 1.
"""
import argparse
import csv
import glob
import json
import os
import re

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
T_INI = 5.0


def leer_niveles(ruta):
    filas = []
    with open(ruta) as f:
        r = csv.reader(f)
        next(r)
        for x in r:
            filas.append([float(v) for v in x])
    a = np.array(filas)
    # Sesiones: t_ms reinicia en cada activación (ronda 1, ronda 2). Se usa la ronda 1.
    corte = np.where(np.diff(a[:, 0]) < 0)[0]
    if len(corte):
        a = a[: corte[0] + 1]
    return a  # columnas: t_ms, fresco, bass, mid, treb, vol


def leer_bitacora(ruta):
    audio, render = [], []
    with open(ruta, encoding="utf-8", errors="replace") as f:
        for ln in f:
            m = re.search(r"\[audio AIMP\] ([\d.]+) Draw/s .*?solapadas (\d+) \(media (\d+) muestras\), repetidas (\d+), "
                          r"sin solape (\d+), silencio (\d+) de (\d+) \| cobertura estimada a 44.1 kHz (\d+)%.*?"
                          r"espera en Draw ms p50=([\d.]+) p95=([\d.]+)", ln)
            if m:
                audio.append(dict(draw_s=float(m[1]), solapadas=int(m[2]), solape_medio=int(m[3]), repetidas=int(m[4]),
                                  sin_solape=int(m[5]), cobertura=int(m[8]), espera_p50=float(m[9]), espera_p95=float(m[10])))
            m = re.search(r"\[render\] ([\d.]+) fps \| render ms p50=([\d.]+) p95=([\d.]+) max=([\d.]+) \| cargas de preset (\d+)"
                          r".*?audio fresco (\d+)%", ln)
            if m:
                render.append(dict(fps=float(m[1]), render_p50=float(m[2]), render_p95=float(m[3]), render_max=float(m[4]),
                                   cargas=int(m[5]), fresco=int(m[6])))
    return audio, render


def tempo_autocorr(t, x, bpm_min=40, bpm_max=240, fs=1000.0):
    """Tempo por autocorrelación de la envolvente (remuestreada a fs con interpolación lineal)."""
    g = np.arange(t[0], t[-1], 1.0 / fs)
    e = np.interp(g, t, x)
    e = e - e.mean()
    n = len(e)
    f = np.fft.rfft(e, 2 * n)
    ac = np.fft.irfft(f * np.conj(f))[:n]
    ac /= ac[0]
    lo, hi = int(fs * 60 / bpm_max), int(fs * 60 / bpm_min)
    k = lo + int(np.argmax(ac[lo:hi]))
    # interpolación parabólica del pico
    if 0 < k < n - 1:
        y0, y1, y2 = ac[k - 1], ac[k], ac[k + 1]
        d = 0.5 * (y0 - y2) / (y0 - 2 * y1 + y2) if (y0 - 2 * y1 + y2) != 0 else 0
    else:
        d = 0
    periodo = (k + d) / fs
    return 60.0 / periodo, float(ac[k])


def picos_por_golpe(t, x, periodo, t_ini, t_fin, antes=0.25, despues=0.5):
    """Para cada golpe k*periodo: instante del máximo de x en [kP - antes*P, kP + despues*P]."""
    res = []
    k0, k1 = int(np.ceil(t_ini / periodo)), int(np.floor(t_fin / periodo))
    for k in range(k0, k1):
        tk = k * periodo
        m = (t >= tk - antes * periodo) & (t < tk + despues * periodo)
        if m.sum() < 2:
            continue
        i = np.argmax(x[m])
        res.append((tk, t[m][i] - tk, x[m][i]))
    return np.array(res)


def analizar(dir_corrida):
    nombre = os.path.basename(dir_corrida)
    cond, rep = nombre.rsplit("_r", 1)
    datos = os.path.join(dir_corrida, "perfil", "aimp_projectK")
    consola = open(os.path.join(dir_corrida, "consola.txt"), encoding="utf-8").read()
    args = consola.splitlines()[0].split()
    def arg(n, d):
        return float(args[args.index(n) + 1]) if n in args else d
    bpm, fps_draw = arg("--bpm", 120.0), arg("--fps", 60.0)
    tono = "--tono" in args
    cfg = dict(l.strip().split("=", 1) for l in open(os.path.join(datos, "aimp_projectK.cfg")) if "=" in l)
    a = leer_niveles(os.path.join(datos, "niveles.csv"))
    aud, ren = leer_bitacora(os.path.join(datos, "bitacora.txt"))
    t = a[:, 0] / 1000.0
    m = t >= T_INI
    tt, fresco, bass, mid, treb = t[m], a[m, 1], a[m, 2], a[m, 3], a[m, 4]
    dt = np.diff(tt) * 1000.0
    dt_todo = np.diff(t) * 1000.0
    r = dict(condicion=cond, rep=int(rep), bpm=None if tono else bpm, fps_draw=fps_draw,
             audio_delay_ms=int(cfg.get("audio_delay_ms", 0)), fps_max=int(cfg.get("fps_max", 0)),
             volumen=arg("--volumen", 1.0), continuo="--continuo" in args, tono=tono,
             duracion_s=float(tt[-1] - tt[0]), cuadros=int(len(tt)))
    r["render_por_s"] = (len(tt) - 1) / (tt[-1] - tt[0])
    r["dt_p5"], r["dt_p50"], r["dt_p95"] = np.percentile(dt, [5, 50, 95])
    r["dt_max"] = float(dt.max())
    r["fresco_pct"] = 100.0 * fresco.mean()
    # Estimadores de fps (Jensen): 1000/media(dt) frente a media(1000/dt), en la ventana y en toda la sesión.
    r["fps_1_sobre_media_dt"] = 1000.0 / dt.mean()
    r["fps_media_1_sobre_dt"] = float(np.mean(1000.0 / dt))
    r["fps_1_sobre_media_dt_sesion"] = 1000.0 / dt_todo.mean()
    r["fps_media_1_sobre_dt_sesion"] = float(np.mean(1000.0 / dt_todo))
    r["cv_dt"] = float(dt.std() / dt.mean())
    # Fase de los cuadros respecto a la rejilla de Draw (origen del CSV + latencia Draw->render).
    P = 1000.0 / fps_draw
    fase = np.mod(tt * 1000.0, P)
    ang = np.angle(np.mean(np.exp(2j * np.pi * fase / P)))
    r["fase_ms"] = float(np.mod(ang, 2 * np.pi) / (2 * np.pi) * P)
    for nb, x in (("bass", bass), ("mid", mid), ("treb", treb)):
        r[f"{nb}_media"] = float(x.mean())
        r[f"{nb}_cv"] = float(x.std() / x.mean())
    if not tono:
        per = 60.0 / bpm
        if r["continuo"]:
            per_reloj = per * (1000.0 / fps_draw) / (512 / 44.1)   # el audio avanza 512 muestras por Draw
        else:
            per_reloj = per
        bt, corr = tempo_autocorr(tt, bass)
        r["bpm_detectado"], r["autocorr_pico"] = bt, corr
        r["bpm_esperado_reloj"] = 60.0 / per_reloj
        r["error_bpm_pct"] = 100.0 * (bt - 60.0 / per_reloj) / (60.0 / per_reloj)
        if not r["continuo"]:
            pk = picos_por_golpe(tt, bass, per, T_INI, tt[-1])
            d = pk[:, 1] * 1000.0
            r["golpes"] = int(len(pk))
            r["retraso_pico_p5"], r["retraso_pico_p50"], r["retraso_pico_p95"] = np.percentile(d, [5, 50, 95])
            r["retraso_pico_media"] = float(d.mean())
            r["altura_pico_bass_media"] = float(pk[:, 2].mean())
            r["altura_pico_bass_cv"] = float(pk[:, 2].std() / pk[:, 2].mean())
            # Hi-hat en corcheas: pico de treb por corchea.
            ph = picos_por_golpe(tt, treb, per / 2, T_INI, tt[-1], antes=0.25, despues=0.5)
            r["altura_pico_treb_media"] = float(ph[:, 2].mean())
            r["altura_pico_treb_cv"] = float(ph[:, 2].std() / ph[:, 2].mean())
            r["retraso_pico_treb_p50"] = float(np.median(ph[:, 1]) * 1000.0)
            # Retraso por umbral: primer cuadro con bass >= 2 (el doble de la media larga) desde kP - P/4.
            ds = []
            for k in range(int(np.ceil(T_INI / per)), int(np.floor(tt[-1] / per))):
                tk = k * per
                mm = (tt >= tk - 0.25 * per) & (tt < tk + 0.5 * per) & (bass >= 2.0)
                if mm.any():
                    ds.append((tt[mm][0] - tk) * 1000.0)
            r["retraso_umbral_p5"], r["retraso_umbral_p50"], r["retraso_umbral_p95"] = np.percentile(ds, [5, 50, 95])
            # Perfil promedio por golpe (bass plegado sobre el periodo, rejilla de 1 ms).
            g = np.arange(tt[0], tt[-1], 0.001)
            e = np.interp(g, tt, bass)
            fase = np.floor(np.mod(g, per) * 1000).astype(int)
            nb = int(round(per * 1000))
            perfil = np.bincount(fase, weights=e, minlength=nb)[:nb] / np.maximum(np.bincount(fase, minlength=nb)[:nb], 1)
            r["_perfil"] = perfil.tolist()
    if aud:
        # Primer reporte (15 s) del medidor del lado de AIMP.
        for k, v in aud[0].items():
            r["aimp_" + k] = v
    if ren:
        for k, v in ren[0].items():
            r["bit_" + k] = v
    return r


def desfase_circular(perfil, ref):
    """Retraso (ms) que mejor alinea perfil con ref, por correlación circular (0..len)."""
    a = np.asarray(perfil) - np.mean(perfil)
    b = np.asarray(ref) - np.mean(ref)
    c = np.fft.irfft(np.fft.rfft(a) * np.conj(np.fft.rfft(b)), len(a))
    k = int(np.argmax(c))
    if k > len(a) * 0.9:          # retrasos pequeños negativos dan la vuelta al círculo
        k -= len(a)
    return k, float(c.max() / np.sqrt((a * a).sum() * (b * b).sum()))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trabajo", required=True)
    ap.add_argument("--salida", default=AQUI,
                    help="carpeta para resultados_corridas.csv y resumen.json (por omisión, la del script)")
    a = ap.parse_args()
    filas = [analizar(d) for d in sorted(glob.glob(os.path.join(a.trabajo, "corridas", "*_r*")))]
    # Retraso por perfil: correlación circular del perfil por golpe (120 BPM) contra el perfil medio de
    # bpm120 (audio_delay_ms=0, Draw 60/s). Evita confundir el bombo retrasado con el hi-hat a contratiempo.
    ref = np.mean([f["_perfil"] for f in filas if f["condicion"] == "bpm120"], axis=0)
    for f in filas:
        p = f.pop("_perfil", None)
        if p is not None and len(p) == len(ref):
            f["retraso_perfil_ms"], f["corr_perfil"] = desfase_circular(p, ref)
    claves = []
    for f in filas:
        for k in f:
            if k not in claves:
                claves.append(k)
    with open(os.path.join(a.salida, "resultados_corridas.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=claves)
        w.writeheader()
        for fl in filas:
            w.writerow({k: (round(v, 4) if isinstance(v, float) else v) for k, v in fl.items()})
    resumen = {}
    for c in sorted({f["condicion"] for f in filas}):
        g = [f for f in filas if f["condicion"] == c]
        resumen[c] = {"n": len(g)}
        for k in claves:
            vals = [f[k] for f in g if isinstance(f.get(k), (int, float)) and not isinstance(f.get(k), bool)]
            if len(vals) == len(g) and k not in ("rep",):
                resumen[c][k] = {"media": round(float(np.mean(vals)), 3), "min": round(float(np.min(vals)), 3),
                                 "max": round(float(np.max(vals)), 3)}
    with open(os.path.join(a.salida, "resumen.json"), "w") as f:
        json.dump(resumen, f, indent=1, ensure_ascii=False)
    print(f"{len(filas)} corridas analizadas")


if __name__ == "__main__":
    main()
