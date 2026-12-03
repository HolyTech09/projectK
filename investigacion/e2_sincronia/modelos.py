"""Modelos numéricos y medidas de temporizadores del artículo 02.

Uso (desde la raíz, DESPUÉS de correr_simulador.py, para reutilizar sus tiempos de cuadro):
    python investigacion/e2_sincronia/modelos.py --trabajo <carpeta_de_corridas>

Escribe investigacion/e2_sincronia/modelos.json con:
1. jensen: sesgo de estimar fps como media(1/dt) frente a 1/media(dt): fórmula, ejemplo de dos
   puntos y aplicación a los intervalos medidos por el simulador (con y sin los arranques).
2. limitador_modelo: el limitador de fps_max de motor.cpp (plazo fijo + tolerancia de 2 ms) frente a
   reglas ingenuas, alimentados con los instantes de cuadro MEDIDOS a Draw 60/s y 240/s.
3. sleep_real: duración real de Sleep() de Win32 (ctypes) con y sin timeBeginPeriod(1), y un bucle
   de render simulado (espera activa de 2 ms) limitado por "Sleep(periodo - render)" frente a
   "dormir hasta el plazo absoluto".
"""
import argparse
import ctypes
import glob
import json
import math
import os
import time

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))


def tiempos(trabajo, cond):
    out = []
    for d in sorted(glob.glob(os.path.join(trabajo, "corridas", cond + "_r*"))):
        a = np.loadtxt(os.path.join(d, "perfil", "aimp_projectK", "niveles.csv"), delimiter=",", skiprows=1)
        c = np.where(np.diff(a[:, 0]) < 0)[0]
        if len(c):
            a = a[: c[0] + 1]
        out.append(a[:, 0])
    return out


def ema(x, alfa=0.05):
    m = x[0]
    for v in x[1:]:
        m = m * (1 - alfa) + v * alfa
    return m


def jensen(trabajo):
    r = {}
    # Dos puntos: intervalos alternos a, b con media 1000/60 ms. ¿Qué a,b dan media(1/dt) = 80?
    mu = 1000 / 60
    sol = []
    for a in np.linspace(0.5, mu, 20001):
        b = 2 * mu - a
        f = 0.5 * (1000 / a + 1000 / b)
        sol.append((abs(f - 80), a, b, f))
    s = min(sol)
    r["dos_puntos_para_80fps"] = {"a_ms": round(s[1], 2), "b_ms": round(s[2], 2), "media_1_sobre_dt": round(s[3], 2),
                                  "1_sobre_media_dt": 60.0, "cv": round(abs(s[2] - s[1]) / 2 / mu, 3)}
    r["delta_cv_para_80"] = round(math.sqrt(80 / 60 - 1), 3)
    # Intervalos medidos.
    med = {}
    for cond in ("bpm120", "bpm120_fps30", "bpm120_fps240", "bpm120_fpsmax50"):
        filas = []
        for t in tiempos(trabajo, cond):
            dt = np.diff(t)
            dt = dt[(dt > 0) & (dt < 1000)]          # igual que motor.cpp
            est = t[1:] >= 5000
            filas.append({
                "sesion_1_sobre_media_dt": 1000 / dt.mean(), "sesion_media_1_sobre_dt": float(np.mean(1000 / dt)),
                "estable_1_sobre_media_dt": 1000 / dt[est].mean(), "estable_media_1_sobre_dt": float(np.mean(1000 / dt[est])),
                "ema_dt_final": 1000 / ema(dt), "ema_1_sobre_dt_final": ema(1000 / dt),
                "max_ema_1_sobre_dt": float(max_ema(1000 / dt)), "max_ema_dt": float(1000 / min_ema(dt)),
                "intervalos_menores_2ms": int((dt < 2).sum()), "intervalos": int(len(dt)),
            })
        med[cond] = {k: [round(f[k], 2) for f in filas] for k in filas[0]}
    r["medido"] = med
    return r


def max_ema(x, alfa=0.05):
    m, mx = x[0], x[0]
    for v in x[1:]:
        m = m * (1 - alfa) + v * alfa
        mx = max(mx, m)
    return mx


def min_ema(x, alfa=0.05):
    m, mn = x[0], x[0]
    for v in x[1:]:
        m = m * (1 - alfa) + v * alfa
        mn = min(mn, m)
    return mn


# ---------------------------------------------------------------- limitador

def lim_plazo(t, fps, tol=2.0):
    """Regla de motor.cpp: próximo turno fijo; se re-sincroniza si va atrasado un periodo o más."""
    P, prox, out = 1000 / fps, 0.0, []
    for now in t:
        if prox and now < prox - tol:
            continue
        prox = prox + P if (prox and now - prox < P) else now + P
        out.append(now)
    return np.array(out)


def lim_ingenuo(t, fps, tol=0.0):
    P, ult, out = 1000 / fps, None, []
    for now in t:
        if ult is None or now - ult >= P - tol:
            out.append(now)
            ult = now
    return np.array(out)


def lim_tick(t, fps, tick=15.625):
    """Versión anterior: GetTickCount64 (saltos de ~15,6 ms) contra periodo entero 1000/fps."""
    P, ult, out = 1000 // fps, None, []
    for now in t:
        k = math.floor(now / tick) * tick
        if ult is None or k - ult >= P:
            out.append(now)
            ult = k
    return np.array(out)


def tasa(x):
    x = x[x >= 5000]
    return (len(x) - 1) / (x[-1] - x[0]) * 1000


def limitador(trabajo):
    r = {}
    for cond, objetivos in (("bpm120", (30, 45, 50, 55, 59)), ("bpm120_fps240", (30, 45, 60, 100, 144))):
        ts = tiempos(trabajo, cond)
        res = {}
        for f in objetivos:
            res[str(f)] = {
                "plazo_fijo": [round(tasa(lim_plazo(t, f)), 2) for t in ts],
                "ingenuo": [round(tasa(lim_ingenuo(t, f)), 2) for t in ts],
                "ingenuo_tol2": [round(tasa(lim_ingenuo(t, f, 2.0)), 2) for t in ts],
                "gettickcount": [round(tasa(lim_tick(t, f)), 2) for t in ts],
            }
        r["entrada_" + cond] = {"draw_medido_por_s": [round(tasa(t), 2) for t in ts], "objetivos": res}
    return r


# ---------------------------------------------------------------- Sleep real

def medir_sleep():
    k32 = ctypes.WinDLL("kernel32")
    winmm = ctypes.WinDLL("winmm")
    qpc, fq = ctypes.c_int64(), ctypes.c_int64()
    k32.QueryPerformanceFrequency(ctypes.byref(fq))

    def ahora():
        k32.QueryPerformanceCounter(ctypes.byref(qpc))
        return qpc.value * 1000.0 / fq.value

    def durac(ms, n=120):
        v = []
        for _ in range(n):
            a = ahora(); k32.Sleep(ms); v.append(ahora() - a)
        v = np.array(v)
        return {"media": round(v.mean(), 3), "p5": round(np.percentile(v, 5), 3), "p95": round(np.percentile(v, 95), 3)}

    def bucle(fps, modo, seg=3.0, render=2.0):
        P = 1000 / fps
        t0 = ahora(); prox = t0 + P; n = 0
        while ahora() - t0 < seg * 1000:
            a = ahora()
            while ahora() - a < render:      # "render" de 2 ms (espera activa)
                pass
            n += 1
            if modo == "ingenuo":
                k32.Sleep(max(0, int(P - render)))
            else:                             # plazo absoluto
                resta = prox - ahora()
                if resta > 0:
                    k32.Sleep(int(resta))
                    while ahora() < prox:     # remate fino (< 1 ms)
                        pass
                prox = prox + P if ahora() - prox < P else ahora() + P
        return n / ((ahora() - t0) / 1000)

    out = {}
    for periodo in (False, True):
        if periodo:
            winmm.timeBeginPeriod(1)
        clave = "timeBeginPeriod1" if periodo else "por_defecto"
        out[clave] = {"Sleep1": durac(1), "Sleep16": durac(16)}
        for fps in (30, 50, 60, 144):
            out[clave][f"bucle_{fps}"] = {m: [round(bucle(fps, m), 2) for _ in range(3)] for m in ("ingenuo", "plazo")}
        if periodo:
            winmm.timeEndPeriod(1)
    return out


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--trabajo", required=True)
    a = ap.parse_args()
    r = {"jensen": jensen(a.trabajo), "limitador_modelo": limitador(a.trabajo), "sleep_real": medir_sleep()}
    with open(os.path.join(AQUI, "modelos.json"), "w") as f:
        json.dump(r, f, indent=1)
    print(json.dumps(r, indent=1)[:6000])


if __name__ == "__main__":
    main()
