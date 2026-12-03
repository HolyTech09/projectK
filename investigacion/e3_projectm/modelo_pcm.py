"""Replica en Python (numpy) de la cadena de audio de libprojectM 4.1.8.

Reproduce, operacion por operacion, el codigo de deps/projectm/src/libprojectM/Audio/:
  PCM::AddToBuffer          -> Modelo.agregar()    (anillo circular de N muestras, escala x128)
  PCM::CopyNewWaveformData  -> Modelo.cuadro()     (copia el anillo de la mas vieja a la mas nueva)
  PCM::UpdateSpectrum       -> espectro()          (suavizado de 2 tomas + MilkdropFFT)
  MilkdropFFT               -> espectro()          (480 muestras * Hann, relleno a 1024, |X| * ecualizador)
  Loudness::SumBand/UpdateBandAverage -> Banda
  parche projectK: mono = 0.5*(|L|+|R|) y beat_sensitivity (escalar alrededor de 1, recorte 0..4)

Parametros: n_anillo (576 original, 512 parche), mono (False original, True parche), sens (1.0).
No es el binario: es un modelo. e3_validar_modelo.py lo contrasta con niveles.csv del simulador.
"""
import math
import numpy as np

WAVEFORM_SAMPLES = 480
SPECTRUM_SAMPLES = 512
NUM_FREQ = SPECTRUM_SAMPLES * 2  # 1024: MilkdropFFT(samplesIn=480, samplesOut=512) -> m_numFrequencies = 1024

_i = np.arange(WAVEFORM_SAMPLES)
ENVOLVENTE = 0.5 + 0.5 * np.sin(_i * (2 * math.pi / WAVEFORM_SAMPLES) - math.pi * 0.5)  # InitEnvelopeTable(1.0)
_k = np.arange(NUM_FREQ // 2)
ECUALIZADOR = -0.02 * np.log((NUM_FREQ // 2 - _k) / (NUM_FREQ // 2))                    # InitEqualizeTable(true)


def espectro(onda):
    """PCM::UpdateSpectrum + MilkdropFFT::TimeToFrequencyDomain. `onda` = anillo ordenado (len N)."""
    n = len(onda)
    suav = np.empty(n)
    suav[0] = onda[0]                       # i=0: 0.5*(w[0]+w[0])
    suav[1:] = 0.5 * (onda[1:] + onda[:-1])
    x = np.zeros(NUM_FREQ)
    x[:WAVEFORM_SAMPLES] = suav[:WAVEFORM_SAMPLES] * ENVOLVENTE   # solo idx < m_samplesIn (480)
    return ECUALIZADOR * np.abs(np.fft.fft(x))[: NUM_FREQ // 2]


def ritmo_por_fps(r, dt):
    """Loudness::AdjustRateToFps."""
    return (r ** 30.0) ** dt


class Banda:
    def __init__(self, indice):
        self.ini = SPECTRUM_SAMPLES * indice // 6
        self.fin = SPECTRUM_SAMPLES * (indice + 1) // 6
        self.cur = self.avg = self.long = 0.0
        self.rel = self.att = 1.0

    def actualizar(self, esp, dt, frame):
        self.cur = float(np.sum(esp[self.ini:self.fin]))
        r = ritmo_por_fps(0.2 if self.cur > self.avg else 0.5, dt)
        self.avg = self.avg * r + self.cur * (1 - r)
        r = ritmo_por_fps(0.9 if frame < 50 else 0.992, dt)
        self.long = self.long * r + self.cur * (1 - r)
        self.rel = 1.0 if abs(self.long) < 0.001 else self.cur / self.long
        self.att = 1.0 if abs(self.long) < 0.001 else self.avg / self.long


class Modelo:
    def __init__(self, n_anillo=512, mono=True, sens=1.0):
        self.n = n_anillo
        self.mono = mono
        self.sens = sens
        self.L = np.zeros(n_anillo)
        self.R = np.zeros(n_anillo)
        self.inicio = 0
        self.bandas = [Banda(0), Banda(1), Banda(2)]
        self.frame = 0

    def agregar(self, l, r):
        """PCM::Add(float) con escala 128 (signalAmplitude=1)."""
        m = len(l)
        idx = (self.inicio + np.arange(m)) % self.n
        # si m > n, las escrituras posteriores pisan a las anteriores, como en el bucle de C++
        self.L[idx] = 128.0 * np.asarray(l)
        self.R[idx] = 128.0 * np.asarray(r)
        self.inicio = (self.inicio + m) % self.n

    def onda_ordenada(self):
        idx = (self.inicio + np.arange(self.n)) % self.n
        return self.L[idx], self.R[idx]

    def cuadro(self, dt):
        """UpdateFrameAudioData + GetFrameAudioData (+ parche). Devuelve dict de niveles."""
        wl, wr = self.onda_ordenada()
        el, er = espectro(wl), espectro(wr)
        esp = 0.5 * (el + er) if self.mono else el
        for b in self.bandas:
            b.actualizar(esp, dt, self.frame)
        self.frame += 1
        v = {"bass": self.bandas[0].rel, "mid": self.bandas[1].rel, "treb": self.bandas[2].rel,
             "bass_att": self.bandas[0].att, "mid_att": self.bandas[1].att, "treb_att": self.bandas[2].att,
             "cur": [b.cur for b in self.bandas]}
        if self.sens is not None:   # parche projectK (con sens=1 solo recorta a [0,4])
            for k in ("bass", "mid", "treb", "bass_att", "mid_att", "treb_att"):
                v[k] = min(max(1.0 + (v[k] - 1.0) * self.sens, 0.0), 4.0)
        v["vol"] = (v["bass"] + v["mid"] + v["treb"]) * 0.333
        return v


# ---- Senales identicas a test/simulador.cpp ----
MASK64 = (1 << 64) - 1


def ruido(n):
    x = (n * 6364136223846793005 + 1442695040888963407) & MASK64
    x ^= x >> 33
    x = (x * 0xFF51AFD7ED558CCD) & MASK64
    x ^= x >> 33
    return (x & 0xFFFFFF) / 8388607.5 - 1.0


def senal_simulador(t, bpm=120.0, tono=False):
    """test/simulador.cpp: senal(t). t escalar (float)."""
    PI = 3.14159265358979
    if tono:
        return 0.4 * math.sin(2 * PI * 440 * t) + 0.2 * math.sin(2 * PI * 880 * t)
    beat = 60.0 / bpm
    tb = math.fmod(t, beat)
    te = math.fmod(t, beat / 2)
    bombo = 0.9 * math.sin(2 * PI * (50 + 80 * math.exp(-tb / 0.02)) * tb) * math.exp(-tb / 0.12)
    hihat = 0.15 * ruido(int(t * 44100)) * math.exp(-te / 0.03)
    colchon = 0.05 * math.sin(2 * PI * 220 * t)
    return bombo + hihat + colchon
