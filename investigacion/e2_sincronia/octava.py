"""Diagnóstico del error de octava del tempo por autocorrelación (artículo 02).
Uso: python investigacion/e2_sincronia/octava.py --trabajo <carpeta_de_corridas>
Para cada corrida con bombo: autocorrelación de la envolvente de bass en el periodo real T y en 2T,
alternancia de la altura de picos golpe a golpe y tempo con dos variantes del estimador:
(a) envolvente cruda; (b) envolvente con media móvil de 30 ms (quita el patrón de muestreo de Draw).
Escribe investigacion/e2_sincronia/octava.csv.
"""
import argparse, csv, glob, os
import numpy as np
from analizar import leer_niveles, tempo_autocorr, picos_por_golpe

AQUI = os.path.dirname(os.path.abspath(__file__))


def ac_en(t, x, lag, fs=1000.0):
    g = np.arange(t[0], t[-1], 1 / fs)
    e = np.interp(g, t, x); e = e - e.mean()
    n = len(e); f = np.fft.rfft(e, 2 * n); ac = np.fft.irfft(f * np.conj(f))[:n]; ac /= ac[0]
    return float(ac[int(round(lag * fs))])


def primer_pico(t, x, fs=1000.0, bpm_min=40, bpm_max=240, frac=0.9):
    """Regla 'primer pico': el máximo local de menor retardo cuya altura es >= frac * máximo del rango."""
    g = np.arange(t[0], t[-1], 1 / fs)
    e = np.interp(g, t, x); e = e - e.mean()
    n = len(e); f = np.fft.rfft(e, 2 * n); ac = np.fft.irfft(f * np.conj(f))[:n]; ac /= ac[0]
    lo, hi = int(fs * 60 / bpm_max), int(fs * 60 / bpm_min)
    seg = ac[lo:hi]; tope = frac * seg.max()
    for i in range(1, len(seg) - 1):
        if seg[i] >= tope and seg[i] >= seg[i - 1] and seg[i] >= seg[i + 1]:
            return 60.0 / ((lo + i) / fs)
    return float("nan")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--trabajo", required=True)
    ap.add_argument("--salida", default=AQUI, help="carpeta para octava.csv (por omisión, la del script)")
    args = ap.parse_args(); tr = args.trabajo
    filas = []
    for d in sorted(glob.glob(os.path.join(tr, "corridas", "bpm*_r*"))):
        cons = open(os.path.join(d, "consola.txt"), encoding="utf-8").read().splitlines()[0].split()
        if "--continuo" in cons:
            continue
        bpm = float(cons[cons.index("--bpm") + 1])
        a = leer_niveles(os.path.join(d, "perfil", "aimp_projectK", "niveles.csv"))
        t = a[:, 0] / 1000; m = t >= 5; t, b = t[m], a[m, 2]
        T = 60 / bpm
        pk = picos_por_golpe(t, b, T, 5, t[-1])
        h = pk[:, 2]
        alterna = float(np.mean(h[0::2]) - np.mean(h[1::2]))
        g = np.arange(t[0], t[-1], 0.001); e = np.interp(g, t, b)
        es = np.convolve(e, np.ones(30) / 30, mode="same")
        bpm_suave, _ = tempo_autocorr(g, es)
        filas.append(dict(corrida=os.path.basename(d), bpm=bpm, ac_T=round(ac_en(t, b, T), 3), ac_2T=round(ac_en(t, b, 2 * T), 3),
                          alternancia_picos=round(alterna, 3), bpm_crudo=round(float(tempo_autocorr(t, b)[0]), 2),
                          bpm_suavizado_30ms=round(float(bpm_suave), 2), bpm_primer_pico=round(primer_pico(t, b), 2)))
    with open(os.path.join(args.salida, "octava.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0])); w.writeheader(); w.writerows(filas)
    for x in filas:
        print(x)


if __name__ == "__main__":
    main()
