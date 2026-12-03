"""Figuras del artículo 02 (sincronía). Uso (desde la raíz):
    python investigacion/e2_sincronia/figuras.py --trabajo <carpeta_de_corridas>
Escribe PNG en docs/articulos/figuras/02_*.png a partir de las corridas, resumen.json y modelos.json.
"""
import argparse
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.abspath(os.path.join(AQUI, "..", ".."))
FIG = os.path.join(RAIZ, "docs", "articulos", "figuras")
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})


def niveles(trabajo, corrida):
    a = np.loadtxt(os.path.join(trabajo, "corridas", corrida, "perfil", "aimp_projectK", "niveles.csv"),
                   delimiter=",", skiprows=1)
    c = np.where(np.diff(a[:, 0]) < 0)[0]
    return a[: c[0] + 1] if len(c) else a


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trabajo", required=True)
    tr = ap.parse_args().trabajo
    os.makedirs(FIG, exist_ok=True)
    res = json.load(open(os.path.join(AQUI, "resumen.json")))
    mod = json.load(open(os.path.join(AQUI, "modelos.json")))

    # 1. Traza bass/treb frente a los golpes (120 BPM, 60 Draw/s, réplica 1).
    a = niveles(tr, "bpm120_r1")
    t = a[:, 0] / 1000
    m = (t >= 6) & (t < 8)
    fig, ax = plt.subplots(figsize=(6.4, 2.6))
    ax.plot(t[m], a[m, 2], ".-", lw=1, ms=3, label="bass", color="#1f5fa8")
    ax.plot(t[m], a[m, 4], ".-", lw=0.8, ms=2, label="treb", color="#d0731c", alpha=0.8)
    for k in np.arange(6, 8, 0.5):
        ax.axvline(k, color="k", lw=0.8, ls="--")
    for k in np.arange(6.25, 8, 0.5):
        ax.axvline(k, color="0.6", lw=0.6, ls=":")
    ax.set_xlabel("tiempo del simulador (s)")
    ax.set_ylabel("nivel relativo")
    ax.set_title("120 BPM, Draw 60/s: bombo (--) y corchea sin bombo (:)")
    ax.legend(frameon=False, ncol=2, loc="upper right")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "02_traza_niveles.png"), dpi=110)
    plt.close(fig)

    # 2. Intervalos entre cuadros a Draw 60/s (las 3 réplicas).
    fig, ax = plt.subplots(figsize=(6.4, 2.6))
    dts = []
    for r in (1, 2, 3):
        a = niveles(tr, f"bpm120_r{r}")
        t = a[:, 0]
        dts.append(np.diff(t)[t[1:] >= 5000])
    dt = np.concatenate(dts)
    ax.hist(dt, bins=np.arange(0, 40, 0.5), color="#1f5fa8")
    ax.axvline(1000 / 60, color="k", ls="--", lw=0.8)
    ax.set_xlabel("intervalo entre cuadros (ms)")
    ax.set_ylabel("cuadros")
    ax.set_title(f"Draw 60/s simulado: 1000/media(dt) = {1000 / dt.mean():.1f}, media(1000/dt) = {np.mean(1000 / dt):.1f}")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "02_intervalos_jensen.png"), dpi=110)
    plt.close(fig)

    # 3. Retraso del pico de bass frente a audio_delay_ms.
    fig, ax = plt.subplots(figsize=(4.2, 3.2))
    puntos = [("bpm120", 0, 60), ("bpm120_delay100", 100, 60), ("bpm120_delay250", 250, 60),
              ("bpm120_fps240_delay400", 400, 240)]
    for c, d, f in puntos:
        v = res[c]["retraso_perfil_ms"]
        ax.errorbar(d, v["media"], yerr=[[v["media"] - v["min"]], [v["max"] - v["media"]]], fmt="o",
                    color="#1f5fa8" if f == 60 else "#d0731c", capsize=3)
    x = np.array([0, 420])
    ax.plot(x, x, "k:", lw=0.8, label="retraso pedido")
    ax.axhline(63 / 240 * 1000, color="#d0731c", lw=0.6, ls="--", label="tope 63 capturas a 240/s")
    ax.set_xlabel("audio_delay_ms")
    ax.set_ylabel("retraso medido por perfil (ms)")
    ax.legend(frameon=False, fontsize=7)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "02_retraso_vs_delay.png"), dpi=110)
    plt.close(fig)

    # 4. Limitador: fps logrados frente a objetivo (entrada: instantes medidos a Draw 60/s).
    lm = mod["limitador_modelo"]["entrada_bpm120"]["objetivos"]
    obj = [int(k) for k in lm]
    fig, ax = plt.subplots(figsize=(4.6, 3.2))
    for clave, nombre, col in (("plazo_fijo", "plazo fijo (motor.cpp)", "#1f5fa8"), ("ingenuo", "ingenuo (dt >= P)", "#d0731c"),
                               ("gettickcount", "GetTickCount64 + P entero", "#777777")):
        ax.plot(obj, [np.mean(lm[str(o)][clave]) for o in obj], "o-", label=nombre, color=col)
    ax.plot([25, 62], [25, 62], "k:", lw=0.8)
    ax.set_xlabel("fps_max")
    ax.set_ylabel("cuadros/s logrados")
    ax.set_title("Entrada: Draw a 60/s medido", fontsize=8)
    ax.legend(frameon=False, fontsize=7)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "02_limitador.png"), dpi=110)
    plt.close(fig)
    for n in ("02_traza_niveles", "02_intervalos_jensen", "02_retraso_vs_delay", "02_limitador"):
        print(n, os.path.getsize(os.path.join(FIG, n + ".png")) // 1024, "KB")


if __name__ == "__main__":
    main()

