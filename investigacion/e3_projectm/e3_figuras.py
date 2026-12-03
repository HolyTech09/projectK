"""Figuras del articulo 03 (docs/articulos/figuras/03_*.png) a partir de los resultados guardados.

Uso: python investigacion/e3_projectm/e3_figuras.py
"""
import csv, json, os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from modelo_pcm import Modelo, senal_simulador  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(AQUI, "..", "..", "docs", "articulos", "figuras")
os.makedirs(FIG, exist_ok=True)
FS, CAP = 44100, 512
C1, C2 = "#2a6fdb", "#d9822b"


def fig_union():
    """Anillo de 576 vs 512 con capturas en tiempo real: onda que entra a la FFT y espectro."""
    t = np.arange(FS) / FS
    x = 0.4 * np.sin(2 * np.pi * 440 * t) + 0.2 * np.sin(2 * np.pi * 880 * t)
    fig, ax = plt.subplots(2, 1, figsize=(7.2, 5.2))
    for n, c in ((576, C2), (512, C1)):
        m = Modelo(n, mono=True)
        for f in range(30):
            fin = int(round((f + 1) * FS / 60))
            m.agregar(x[fin - CAP:fin], x[fin - CAP:fin])
            v = m.cuadro(1 / 60)
        wl, _ = m.onda_ordenada()
        ax[0].plot(np.arange(480), wl[:480] / 128, color=c, lw=1, label=f"anillo {n}")
        from modelo_pcm import espectro
        e = espectro(wl)
        ax[1].semilogy(np.arange(512) * FS / 1024 / 1000, np.maximum(e, 1e-6), color=c, lw=1, label=f"anillo {n}")
    ax[0].axvline(64, color=C2, ls=":", lw=1)
    ax[0].set_xlabel("muestra dentro de la ventana de la FFT (0 = mas vieja)")
    ax[0].set_ylabel("amplitud")
    ax[0].set_title("Tono 440+880 Hz, capturas de 512 a 60 Draw/s (tiempo real)")
    ax[0].legend(loc="upper right", fontsize=8)
    for xk in (3.661, 7.321, 11.025):
        ax[1].axvline(xk, color="gray", ls=":", lw=0.8)
    ax[1].set_xlabel("frecuencia (kHz); lineas: limites bass | mid | treb")
    ax[1].set_ylabel("magnitud ecualizada")
    ax[1].legend(loc="upper right", fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "03_union_capturas.png"), dpi=110)
    plt.close(fig)


def fig_sensibilidad():
    ruta = os.path.join(AQUI, "sensibilidad_resultados.csv")
    if not os.path.exists(ruta):
        return
    filas = list(csv.DictReader(open(ruta, encoding="utf-8")))
    pred = json.load(open(os.path.join(AQUI, "sensibilidad_modelo.json"), encoding="utf-8"))
    vals = sorted({float(r["beat_sensitivity"]) for r in filas})
    fig, ax = plt.subplots(1, 2, figsize=(8.4, 3.4))
    for s in vals:
        st = [float(r["bass_std"]) for r in filas if float(r["beat_sensitivity"]) == s]
        e4 = [100 * float(r["bass_en_4"]) for r in filas if float(r["beat_sensitivity"]) == s]
        ax[0].plot([s] * len(st), st, "o", color=C1, ms=4, alpha=0.8)
        ax[1].plot([s] * len(e4), e4, "o", color=C1, ms=4, alpha=0.8)
    ax[0].plot(vals, [pred[str(s)]["std"] for s in vals], "-", color=C2, lw=1.2, label="modelo")
    s1 = np.mean([float(r["bass_std"]) for r in filas if float(r["beat_sensitivity"]) == 1.0])
    ax[0].plot(vals, [s1 * s for s in vals], "--", color="gray", lw=1, label="lineal sin recorte (s x std(1))")
    ax[0].set_xlabel("beat_sensitivity")
    ax[0].set_ylabel("desviacion de bass")
    ax[0].legend(fontsize=7)
    for s in vals:
        e0 = [100 * float(r["bass_en_0"]) for r in filas if float(r["beat_sensitivity"]) == s]
        ax[1].plot([s] * len(e0), e0, "s", color="#555555", ms=4, alpha=0.8)
    ax[1].plot(vals, [100 * pred[str(s)]["en_4"] for s in vals], "-", color=C2, lw=1.2, label="modelo, en 4 (circulos)")
    ax[1].plot(vals, [100 * pred[str(s)]["en_0"] for s in vals], "--", color=C2, lw=1.2, label="modelo, en 0 (cuadros)")
    ax[1].set_xlabel("beat_sensitivity")
    ax[1].set_ylabel("% de cuadros con bass recortado")
    ax[1].legend(fontsize=7)
    fig.suptitle("Simulador con la DLL real (puntos: 3 repeticiones) frente a la replica", fontsize=9)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "03_beat_sensitivity.png"), dpi=110)
    plt.close(fig)


if __name__ == "__main__":
    fig_union()
    fig_sensibilidad()
    print("ok")
