# 2. Audio-visual sync in projectK: latency chain, capture selection, fps limiter and Jensen's bias when measuring fps

*Translated from the Spanish original: [02_sincronia_audio_imagen.md](../02_sincronia_audio_imagen.md).*

**Abstract.** I measured the sync between the audio that AIMP hands to projectK and the reaction of
projectM's `bass/mid/treb` levels. I used the compiled DLL (`build/aimp_projectK.dll`) inside the
AIMP simulator (`build/simulador.exe`) under 15 conditions with 3 replicates each (45 runs of
30 s, `debug_audio=2`). The signals were synthetic: kick drum and hi-hat at 95, 120 and 170 BPM, and a
steady tone, at volume 1.0 and 0.2, with Draw at 30, 60 and 240 per second. Main findings:
(1) Inside the plugin, latency is small and stable. Between the kick entering a capture and
`bass` exceeding 2 (twice its long-term mean) the median is −1.4 to +0.2 ms at 60 Draw/s, with
p5 ≈ −8 ms and p95 ≈ +13 ms. The negative value comes from the capture covering the 11.6 ms that follow
the Draw. AIMP waits in `Draw` 1.2–2.2 ms median depending on the condition (p95 2.3–4.4 ms); with
`fps_max=45` at 240 Draw/s, where almost no Draw renders, the median drops to 0.3 ms.
(2) `audio_delay_ms` delays the reaction by the requested amount plus ~10 ms of quantization: with 100 ms,
111–113 ms were measured, and with 250 ms, 260 ms. At 240 Draw/s and 400 ms requested, the delay stays at
261–263 ms, because the ring of 64 captures only covers 63 Draws.
(3) Tempo from autocorrelation of the `bass` envelope is accurate to within 0.1 % when it gets
the metrical level right, but that accuracy is **not stable**. In the original series, the 3 replicates at 170 BPM
gave 85 BPM; in the review's reproduction (§2.3.1), 4 runs at 170 BPM gave 113.2, 56.6,
170.6 and 170.2 BPM, and 1 of 4 runs at 120 BPM gave 60.0. A "first peak" rule that fixes
170 BPM turns 95 BPM into 190 (6 of 6 runs). The metrical-level ambiguity belongs to the
signal (nearly equal autocorrelation at *T* and *2T*), not to the plugin.
(4) Relative levels do not change with volume (×0.2), with one exception: a nearly
empty band falls below projectM's floor of 0.001 and stays fixed at 1.0.
(5) With the simulator's Draw at 60/s and irregular intervals (CV 0.39), the mean of 1000/dt gives
87.7 fps [87.0; 88.5] when the true rate is 60.0: this is Jensen's inequality. The bias depends on the
Draw pattern: in 5 of 12 runs of the review, the simulator did get regular Draws
(CV 0.04–0.14) and the same mean gave 60.1–64.8 fps.
(6) The fixed-deadline limiter in `motor.cpp` gives 30.0 and 45.0 fps when 30 and 45 are requested. The
naive one, in the same model, gives 21 and 35. With 50 requested, the DLL achieves 45.6 fps [45.2; 45.9]
(46.3 in the reproduction), because the Draws arrive quantized to ~15.6 ms. A numerical model
fed with the measured timestamps predicts 45.9 fps.

---

## 2.1 Introduction and scope

A music visualizer is "good" if the flash coincides with the beat you *hear*, not with the one that
is decoded. In projectK (an AIMP plugin built on libprojectM 4.1.8), audio arrives in `Draw`
(`TAIMPVisualData.WaveForm`, 512 samples per channel). `Motor::dibujar` copies it into a ring of 64
captures with a QPC timestamp and wakes the render thread. The renderer picks **one** capture and sends it
whole to projectM (`src/motor.cpp:169-186`, `:501`). This article splits the chain into pieces:
it measures in the simulator the ones that depend on the plugin, derives from the code the ones that are deterministic, and
flags the ones that can only be measured with AIMP and a microphone. It also analyzes three design
decisions: capture selection (the freshest one, with fallback to the oldest), the fixed-deadline `fps_max`
limiter, and the fps estimate reported to the presets.

## 2.2 Latency chain model

Let *t₀* be the instant at which a beat is in the signal AIMP delivers in `WaveForm`. The beat reaches
the ear at *t₀ + L_a* and the retina at *t₀ + L_v*. The perceived asynchrony is *Δ = L_v − L_a*.

| # | Component | Value | Source |
|---|---|---|---|
| a1 | AIMP output buffer (from capture to sound card) | **not measured** | requires real AIMP + physical loopback |
| a2 | Bluetooth headphones (SBC) | generally > 100 ms; on the order of 100–250 ms depending on the model | published measurements [RTINGS] (not measured here) |
| v1 | Wait until the next Draw (sampling) | U[0, P), P = 1/Draw | §2.5; P measured in the simulator |
| v2 | Analysis window: 512 samples = 11.61 ms at 44.1 kHz; the FFT reads the 480 oldest (10.9 ms) with a Hann window | deterministic | patch `AudioConstants.hpp`, `PCM.cpp`; review §A.1 |
| v3 | `audio_delay_ms`: newest capture with timestamp ≤ now − D | D + ~10 ms (measured) | §2.6 |
| v4 | Render thread queue (AIMP's wait in `Draw`) | p50 1.2–2.2 ms, p95 2.3–4.4 ms (excluding `fps_max=45` at 240/s) | log `[audio AIMP]` |
| v5 | Render + `glReadPixels` (640×360) | p50 1.2–1.8 ms | log `[render]` |
| v6 | `StretchDIBits` → desktop composition → monitor | **not measured** | requires a camera or photodiode |

The design is **synchronous**: the `Draw` that carries the capture waits (up to 25 ms) for the renderer to
handle it and paints that same frame (`motor.cpp:702-717`). That is why v4+v5 do not add a whole frame of
delay, as would happen with a pipeline or with asynchronous readback through a PBO (review, §A.7). The
term that dominates the budget is set by the user: with Bluetooth headphones, *L_a* ≫ *L_v*, the
image runs ahead of the sound and the only possible correction is to delay the audio projectM sees
(`audio_delay_ms`).

**Comparison with perception.** Recommendation ITU-R BT.1359-1 sets detection thresholds of
+45 ms (sound ahead of the image) and −125 ms (sound behind), and acceptability thresholds of +90/−185 ms
[ITU98]. The asymmetry (lagging sound is tolerated more) matches the psychophysics literature
[DS80; VK10] and the idea of an "integration window" of ~200 ms [vW07]. With SBC headphones, the
sound lags: a delay of 150–250 ms exceeds the detection threshold (−125 ms) and often
the acceptability threshold (−185 ms). The measured internal latency (v1–v5, about ±15 ms) is far below
both thresholds.

## 2.3 Method

**Platform.** Windows 11 Pro (build 26200), Ryzen 7 3700X, GeForce GTX 1650. I used the DLL and
the simulator without recompiling. The script copies the DLL to a working folder and creates a *junction*
to the installed projectM plugin to pick up presets and textures.

**Runs** (from the repository root):

```
python investigacion/e2_sincronia/correr_simulador.py --trabajo %TEMP%\exp_e2_sincronia --reps 3 --segundos 30
python investigacion/e2_sincronia/analizar.py  --trabajo %TEMP%\exp_e2_sincronia
python investigacion/e2_sincronia/octava.py    --trabajo %TEMP%\exp_e2_sincronia
python investigacion/e2_sincronia/modelos.py   --trabajo %TEMP%\exp_e2_sincronia
python investigacion/e2_sincronia/figuras.py   --trabajo %TEMP%\exp_e2_sincronia
```

Each run uses a fresh profile with `debug_audio=2`, `shuffle=0`, `preset_duration=0`, classic
presets only and the corresponding condition (`audio_delay_ms`, `fps_max`). The 15 conditions
are in `CONDICIONES` (conditions) in `correr_simulador.py`. Repetitions are interleaved (r1 of all,
then r2, then r3) and there were never two runs at once. The simulator does a center click at
second 1 (shows the title), two "next preset" clicks (at 1/3 and 2/3 of the round) and a
second round of 2 s, which is discarded (`test/simulador.cpp:205-229`).

**Signal** (`test/simulador.cpp:133-143`). The kick is a sine sweeping from 130 to 50 Hz, with instant
attack and decay τ = 120 ms at *t = k·60/BPM*. The hi-hat is noise with decay τ = 30 ms on every
eighth note, plus a 220 Hz "pad". The tone is 440 + 880 Hz. In "real-time" mode (the normal one), the
capture of a Draw at instant *t* contains the audio [*t*, *t* + 11.6 ms) of the simulator's
clock. There are gaps between Draws, just as in AIMP.

**Metrics** (`analizar.py`). The window goes from 5 s (so that projectM's long-term mean, τ ≈ 4 s,
settles) to the end of round 1 (≈ 25 s and 49 kicks at 120 BPM).
- *Tempo*: autocorrelation of the `bass` envelope resampled to 1 kHz, maximum between 40 and 240 BPM
  with parabolic interpolation.
- *Threshold delay*: first frame with `bass ≥ 2` from *kT − T/4* onward.
- *Profile delay*: `bass` folded over the beat period (1 ms grid), circular
  correlation against the mean profile of the reference condition (120 BPM, D = 0, 60 Draw/s). This
  measure exists because, with D = 250 ms at 120 BPM, the delayed kick lands exactly where the
  off-beat hi-hat was, and the threshold method gets confused (§2.6).
- *Freshness*: % of rendered frames with a new capture.

The CSV clock starts when the render thread starts, inside the first `Draw`, and the simulator's clock
just before that `Draw`. The difference was not measured directly. By construction it is the creation
of a thread (sub-millisecond) and it does not affect the profile delay, which is relative to the reference.

### 2.3.1 Independent reproduction (review)

To check the main figures, the reviewer repeated runs with the same DLL and the same
scripts. `analizar.py` and `octava.py` now accept `--salida` (output) so as not to overwrite the original
results:

```
python investigacion/e2_sincronia/correr_simulador.py --trabajo %TEMP%\exp_e2_revision --reps 1 --segundos 30 --solo bpm120 bpm120_fps240_delay400 bpm120_fpsmax50 bpm170
python investigacion/e2_sincronia/analizar.py --trabajo %TEMP%\exp_e2_revision --salida %TEMP%\exp_e2_revision
python investigacion/e2_sincronia/correr_simulador.py --trabajo %TEMP%\exp_e2_revision_tempo --reps 3 --segundos 30 --solo bpm95 bpm120 bpm170
python investigacion/e2_sincronia/analizar.py --trabajo %TEMP%\exp_e2_revision_tempo --salida %TEMP%\exp_e2_revision_tempo
python investigacion/e2_sincronia/octava.py   --trabajo %TEMP%\exp_e2_revision_tempo --salida %TEMP%\exp_e2_revision_tempo
python investigacion/e2_sincronia/revision/exceso_y_sesgo.py --trabajo %TEMP%\exp_e2_sincronia
```

The results are in `investigacion/e2_sincronia/revision/` (`rev_a_resultados.csv`,
`rev_b_resultados.csv`, `rev_b_octava.csv`, `exceso_y_sesgo.json`). During these runs there were
`simulador.exe`/`probador.exe` processes from other experiments on the same machine. In the first
batch (`rev_a`) the reference for the profile delay is a single `bpm120` run.

**Table 0.** The review's reproduction versus the original series.

| Measure | Original (3 replicates) | Review |
|---|---|---|
| `audio_delay_ms` cap (240 Draw/s, D = 400) | 261–263 ms | 259 ms (1 run) |
| `fps_max=50` at 60 Draw/s | 45.21–45.93 fps | 46.34 fps (1 run) |
| Tempo, 120 BPM | 119.92–120.01 | 120.04 / 120.00 / 120.00 / **60.02** |
| Tempo, 170 BPM | 85.04–85.08 | **56.63** / **113.22** / 170.62 / 170.17 |
| Tempo, 95 BPM | 95.00–95.04 | 95.03 / 94.93 / 94.90 |
| Threshold delay p50, 60 Draw/s, D = 0 (per run) | −5.1 to +2.9 ms (per-condition means −1.4 to +0.2) | −1.1 to +1.7 ms (11 runs) |
| mean(1000/dt) at 60 Draw/s, no limiter | 82.4–89.6 (all 27 runs with CV 0.37–0.40) | 85.8–91.8 with CV 0.34–0.39 (6 runs); 60.1–64.8 with CV 0.04–0.14 (5 runs) |

The ring cap, the limiter and the threshold delay reproduce. Tempo and Jensen's bias
do not: they depend on whether the simulator gets regular Draws (16.7 ms intervals) or
Draws quantized to 15.6 ms, and that changed from one run to the next without the reviewer changing anything. With
regular Draw, the autocorrelations rose to 0.93–0.97 and all three tempos came out correct.

## 2.4 Tempo from autocorrelation of the bass envelope

**Table 1.** Tempo detected in the original series (mean [min; max] of 3 replicates, 60 Draw/s unless stated otherwise). The 120 and 170 BPM rows **did not reproduce** stably (Table 0).

| Condition | True BPM | Detected BPM | Error | Autocorrelation peak |
|---|---|---|---|---|
| 95 BPM | 95 | 95.01 [95.00; 95.04] | +0.02 % | 0.90 |
| 120 BPM | 120 | 119.98 [119.92; 120.01] | −0.02 % | 0.91 |
| 120 BPM, volume 0.2 | 120 | 120.00 [119.98; 120.02] | 0.00 % | 0.93 |
| 120 BPM, 30 Draw/s | 120 | 120.00 [119.97; 120.01] | 0.00 % | 0.91 |
| 120 BPM, 240 Draw/s | 120 | 120.02 [120.01; 120.02] | +0.01 % | 0.95 |
| 170 BPM | 170 | **85.06** [85.04; 85.08] | −50 % (octave) | 0.88 |
| 120 BPM, 240 Draw/s, `fps_max=45` | 120 | **60.00** [59.99; 60.01] | −50 % (octave) | 0.88 |
| 120 BPM, `--continuo` | 83.59 (clock) | 83.60 [83.58; 83.64] | +0.01 % | 0.94 |

When the octave is correct, the error stays below 0.1 % with 25 s of signal, even at
30 Draw/s (37 % coverage, §2.5). The problem is the octave. `octava.csv` shows that the
autocorrelation at *T* and at *2T* is nearly equal in every run: 0.84 versus 0.87 at 170 BPM and
0.91 versus 0.87 at 120 BPM (means of 3 replicates). With a strictly periodic signal, the global maximum depends on
details of the sampling. The alternative rule "first local maximum ≥ 0.9·max" fixes 170 → 169.97
and the `fps_max=45` case → 120.0, but turns 95 → 190 in all 3 replicates. At 95 BPM, the off-beat hi-hat
also raises `bass` (Fig. 1), and the peak at *T/2* exceeds the threshold. This is the well-known
metrical-level ambiguity: beat trackers resolve it with a tempo prior
[Sch98; Ell07] or with meter models [BKW16], not with autocorrelation alone. A practical
note: with the typical log-Gaussian prior (centered at 120 BPM, σ = 1.4 octaves), 85 and 170 BPM receive
almost the same weight (0.939 versus 0.938; `revision/exceso_y_sesgo.json`). The parameters
τ₀ = 0.5 s and σ = 1.4 octaves are the ones [Ell07] reports as best. That prior does not decide this
case either. The reproduction (Table 0) additionally shows errors of 1/3 and 2/3 of the tempo (56.6 and 113.2 at
170 BPM), not only octave errors.

The `--continuo` mode concatenates captures as if they were contiguous: the audio advances 512 samples per
Draw rather than 735. The apparent tempo in clock time is 120·512/735 = 83.59 BPM, and that is what gets
detected. This quantifies why the old simulator, which only had this mode, could not
reproduce AIMP's real behavior (plan, "Limitación del simulador" (simulator limitation)).

![Fig. 1](../figuras/02_traza_niveles.png)

*Fig. 1. `bass` and `treb` per frame, 120 BPM, 60 Draw/s, replicate 1. Dashed lines: kick. Dotted: off-beat
hi-hat. `bass` rises just as much with the hi-hat as with the kick, and both reach the clip at 4.0.*

What Fig. 1 shows is a result in itself. projectM's `bass` band (the first sixth
of the spectrum, ≈ 0–3.7 kHz) **is not specific to the kick**: a noise hi-hat saturates it just as much. The
mean peak height is 3.94 for the kick and 3.98 in `treb` for the hi-hat. Both are at the ceiling of
4.0 imposed by the patch, so peak height cannot be used to tell hits apart.

## 2.5 Non-contiguous captures: coverage, sampling and freshness

The log (`[audio AIMP]`, first 15 s) classifies each capture by its correlation with the
previous one.

**Table 2.** Continuity, coverage and regularity of the per-beat peaks (mean of 3 replicates).
"Estimated coverage" is the one printed by `medicion.cpp:77`: 512 samples divided by the
**median** interval between Draws. With irregular intervals it is not the fraction of time
covered: the mean coverage would be Draw/s × 11.61 ms = 35 %, 70 % and 279 % (with overlaps) at 30, 60 and
240 Draw/s. At 240 Draw/s the median interval is ~2.4 ms and the estimate is unstable (460 % in the
original series, 681 % in one run of the review).

| Draw/s | Estimated coverage (p50) | Non-overlapping / overlapping | CV of `bass` peak height | CV of `treb` peak height (hi-hat) | Threshold delay p50 [p5; p95] |
|---|---|---|---|---|---|
| 30 | 37 % | 310 / 140 | 0.075 | 0.149 | +5.1 ms [−2.2; +12.1] |
| 60 | 73 % | 727 / 173 | 0.044 | 0.022 | −1.0 ms [−8.4; +12.3] |
| 240 | 460 % | 258 / 3341 | 0.012 | 0.002 | −4.2 ms [−8.4; +4.4] |

With fewer Draws, more beats fall into gaps. A 30 ms hi-hat that starts in a gap is seen already
decayed, and its `treb` peak varies from beat to beat: CV 14.9 % at 30 Draw/s versus 2.2 % at 60. The
kick (τ = 120 ms) suffers less. The CVs are underestimated because of the clip at 4.0.

The threshold delay follows the v1+v2 model: the beat is detected in the first Draw whose window
contains enough kick. That happens up to ~9 ms *before* the beat (the window looks ahead
11.6 ms and the FFT uses its first 10.9 ms) and up to one Draw interval after. A coarse uniform
model predicts a median of −9 + P/2: −1.2 ms with P = 15.6 ms and +7.7 ms with P = 33.3 ms.
−1.0 and +5.1 ms were measured. The −9 ms term is an eyeballed estimate of the window's lead, not
an independent measurement, so this agreement is only qualitative. The negative sign is a **simulator convention**: in real AIMP, the capture
is probably audio that has already been decoded and has not yet come out of the speaker (a1). This could not be
verified without AIMP.

**Capture selection.** With D = 0, freshness was 100 % in every condition: every rendered
frame received a new capture. With D > 0 it dropped: 77.5 % [76.6; 78.5] with D = 100 ms and 83.7 %
[83.0; 84.2] with D = 250 ms (60 Draw/s). The cause is that the simulator's Draws arrive at irregular
intervals (§2.7). When the "now" Draw arrives faster than the Draws from D ms ago, two
consecutive renders find the same capture as "the newest with timestamp ≤ now − D", and the second one
renders without new audio. At 240 Draw/s with D = 400 ms, freshness was 100 %, but because the
fallback to the oldest kicks in (next section).

**Continuity detector.** With a steady tone, `medicion.cpp` classified 897 of 900 captures as
"overlapping" and none as "non-overlapping". In a periodic signal there is always an offset with
correlation > 0.995, so the detector is useless with tones. It is a limitation of the measurement, not of the
audio.

## 2.6 `audio_delay_ms`: effective delay and ring cap

![Fig. 2](../figuras/02_retraso_vs_delay.png)

*Fig. 2. Profile delay (mean; all 3 replicates fall inside the marker) versus `audio_delay_ms`. Blue: 60 Draw/s. Orange: 240 Draw/s.*

**Table 3.** Effective delay (circular correlation of the profile against D = 0).

| Draw/s | Requested D | Measured delay | Profile correlation | Freshness |
|---|---|---|---|---|
| 60 | 0 | 0.0 [−2; +1] ms (reference) | 0.999 | 100 % |
| 60 | 100 | 112.3 [111; 113] ms | 0.997 | 77.5 % |
| 60 | 250 | 260.0 [260; 260] ms | 0.997 | 83.7 % |
| 240 | 0 | 0.7 [0; 1] ms | 0.980 | 100 % |
| 240 | 400 | **262.0** [261; 263] ms | 0.987 | 100 % |

The rule picks the newest capture with timestamp ≤ now − D. Its age falls in [D, D + I), where *I* is
the interval between Draws at that point in the past. The expected excess is E[I²]/(2E[I]), 9.6 ms with
the intervals measured in `bpm120` (mean 16.67 ms, CV 0.39; `revision/exceso_y_sesgo.json`), and the
measured excess was 10–12 ms. For the user, the setting is
"D plus half a Draw".

The cap is structural: `CAPTURAS_GUARDADAS = 64` (captures kept) and the loop walks back up to 63 captures
(`motor.cpp:174`). If none is old enough, it keeps the oldest one. At 240 Draw/s, 63
intervals are 63/240 = 262.5 ms, and that is exactly what was measured with D = 400. The comment in
`motor.h` ("~1 s a 60 Draw/s; cubre audio_delay_ms hasta 400 ms" — ~1 s at 60 Draw/s; covers audio_delay_ms up to 400 ms) only holds if Draw runs at ≤ 157/s,
because with D = 400 ms you need 63 intervals of at least 6.35 ms. The fallback to the oldest avoids
leaving projectM without audio, but **silently clips the delay**: with Bluetooth and AIMP asking for
many frames, the user would not get what they configured.

## 2.7 Jensen's bias when estimating fps

**Setup.** If *X* are the intervals between frames, with mean μ, the true rate is N/ΣX = 1/μ.
Since f(x) = 1/x is convex for x > 0, Jensen's inequality [Jen06] gives E[1/X] ≥ 1/E[X], with
equality only if X is constant. Expanding 1/X around μ:

E[1/X] ≈ (1/μ)·(1 + σ²/μ²) = (1/μ)·(1 + CV²).

For the mean of 1/dt to give 80 fps at 60 Draw/s, CV ≈ √(80/60 − 1) = 0.577 suffices. An exact
two-point example: intervals alternating between 8.33 and 25.0 ms have a mean of 16.67 ms (60 fps), but
½(120 + 40) = **80 fps** (`modelos.json`, `dos_puntos_para_80fps`).

**Measurement.** In the simulator, Draws at 60/s are not regular. The intervals between frames
had p5 = 2.6, p50 = 15.7 and p95 = 30.7 ms (CV 0.388; Fig. 3), because `Sleep()` did not go below
~15.6 ms in those runs, even though the simulator calls `timeBeginPeriod(1)`. `modelos.py` measured
`Sleep(1)` = 15.65 ms on average (p5 15.2; p95 16.4) in a windowless Python process, and 15.64 ms
even after `timeBeginPeriod(1)`. The documentation [MS-tBP] says that, since Windows 11, the
requested resolution is not guaranteed to a windowed process that becomes hidden, minimized or inaudible;
the DLL creates a hidden popup window in the simulator's process. That this is the cause is a
hypothesis: the documentation does not talk about windowless processes, and in the reproduction (§2.3.1) the
same simulator got regular Draws (p50 16.7 ms, CV 0.04) in 5 of 12 runs, with no visible
changes. The irregular pattern is mostly 15.6 ms, with the occasional 31.2 ms interval followed by a
short catch-up one.

![Fig. 3](../figuras/02_intervalos_jensen.png)

*Fig. 3. Histogram of intervals between frames at "60 Draw/s" (3 replicates, t ≥ 5 s).*

**Table 4.** fps estimators over the measured intervals (mean [min; max] of 3 replicates).

| Draw/s | 1000/mean(dt) | mean(1000/dt) | final EMA(1000/dt) | final 1000/EMA(dt) | `[render]` in log |
|---|---|---|---|---|---|
| 30 | 30.00 | 30.58 [30.57; 30.60] | 30.37–30.74 | 29.74–30.19 | 29.9 [29.6; 30.2] |
| 60 | 60.00 | **87.70** [86.97; 88.54] | 86.1–95.0 | 58.8–59.7 | 59.8 [58.8; 61.1] |
| 240 | 240.06 | **384.9** [363.4; 399.8] | 330–379 | 225–248 | 244.7 [232.3; 252.1] |

The second-order approximation (CV = 0.388 → 69 fps) falls short of the 87.7 measured. The
bias is dominated by the few intervals of ~2.6 ms, which contribute ~385 fps each, and the Taylor
series does not capture that tail well. At 30 Draw/s there are no short intervals (p5 = 30.5 ms) and the bias is
only 2 %. `motor.cpp:466-469` averages the interval (EMA with α = 0.05) and reports 1000/EMA(dt), which is
the correct estimator of the rate. What reaches the presets (`projectm_set_fps`, clamped to
10–240 and updated ≤ 1 time/s) matches the true rate to within ±2 % at 30 and 60 Draw/s, and ±5 % at 240.

The comment in `motor.cpp:467` indicates that an earlier version averaged 1/dt. A figure of
"~80 fps at 60 Draw/s" with that version would be consistent with any interval pattern with
CV ≳ 0.5, but the repository does not keep that data or traces from real AIMP: it is a possible
explanation, not a verified one.

## 2.8 fps limiter: fixed deadline versus naive rule

`fps_max` does not sleep: on each `Draw` it decides whether to render a new frame or reuse the previous one. The
rule in `motor.cpp:509-513` keeps a fixed "next turn" that advances by +P on each rendered frame.
It tolerates 2 ms of earliness and resynchronizes if it falls a full period behind. The naive rule
("render if now − last ≥ P") loses whatever overshoots P on each frame, and with discrete Draws
that amounts to rounding the period up to the next multiple of the Draw interval.

**Table 5.** Frames/s achieved. "DLL" is the real measurement in the simulator. The other columns are the
`modelos.py` model fed with the frame timestamps measured without a limiter (3 replicates).

| Input | `fps_max` | DLL (measured) | Fixed-deadline model | Naive | Naive ±2 ms | GetTickCount64 + integer P |
|---|---|---|---|---|---|---|
| Draw 60/s | 30 | 29.99 [29.97; 30.00] | 30.01 | 21.0 | 24.6 | 20.3 |
| Draw 60/s | 50 | **45.64** [45.21; 45.93] | 45.85 [45.43; 46.28] | 31.0 | 31.0 | 30.8 |
| Draw 240/s | 45 | 45.01 [45.00; 45.02] | 45.00 | 34.6 | 37.0 | 31.9 |
| Draw 240/s | 60 | — | 59.95 | 45.6 | 57.4 | 31.9 |

![Fig. 4](../figuras/02_limitador.png)

*Fig. 4. Limiter model with the Draw timestamps measured at 60/s.*

The model reproduces the DLL within the replicate range at the three measured points, and that validates it
for the other rows. The fixed deadline gets it right when the input is dense (240/s) or when the target
divides the input (30 of 60). With 50 of "60" it achieves 45.6 rather than 50, because it can only render on a
`Draw` and the simulator's Draws are quantized to ~64 Hz with 31 ms gaps. Even so, it beats by
~15 fps the naive rule, which drops to 31 (half the Draws). The GetTickCount64 row reproduces
defect D3 from the plan: a 15.6 ms clock against the integer period 1000/60 = 16 leaves any
target of 45–59 at ~31 fps.

**With real `Sleep()`** (`modelos.py`, loop with a 2 ms busy-wait "render", 3 × 3 s). Sleeping
`Sleep(P − render)` achieved 21.3 / 32.0 / 33–34 fps for targets of 30 / 50 / 60. Sleeping until an
absolute deadline achieved 29.9 / 49.8 / 59.9. `timeBeginPeriod(1)` changed nothing in this environment. With
a target of 144, both stayed at 64 fps, the ceiling of 1/15.6 ms. No `Sleep`-based scheme
exceeds the timer resolution. That is why projectK does not sleep in the renderer: it runs at the pace
of AIMP and only drops frames.

## 2.9 Relative normalization: volume invariance

projectM computes each band as the sum of FFT magnitudes (linear in gain) and
divides it by its long-term mean (`Loudness.cpp:44-50`). It uses the rate 0.992 per frame at 30 fps adjusted to the
real dt, which gives τ = −1/(30·ln 0.992) = 4.15 s. A gain factor *g* cancels out, except when
the long-term mean drops below 0.001: then the band is fixed at 1.0.

**Table 6.** Volume 1.0 versus 0.2 (mean of 3 replicates, 60 Draw/s).

| Signal | Metric | Volume 1.0 | Volume 0.2 |
|---|---|---|---|
| 120 BPM | `bass` mean / CV | 0.927 / 1.140 | 0.943 / 1.131 |
| 120 BPM | `bass` peak height | 3.942 | 3.948 |
| 120 BPM | tempo | 119.98 | 120.00 |
| 120 BPM | profile delay | 0.0 ms | 1.3 ms |
| Tone 440+880 Hz | `bass` mean / CV | 1.005 / 0.007 | 1.005 / 0.007 |
| Tone | `mid` mean / CV | 1.005 / 0.357 | 0.992 / 0.358 |
| Tone | `treb` mean / CV | 1.005 / 0.249 | **1.000 / 0.000** |

Invariance holds within the noise between replicates, with one exception. With the tone at volume 0.2,
`treb` (≈ 7.3–11 kHz, where there is only spectral leakage) was pinned at 1.000: it hit the floor of
0.001. With the steady tone, `bass` is nearly constant (CV 0.7 %). `mid` and `treb`, on the other hand, fluctuate
25–36 %, because they contain only leakage from the Hann window, and that leakage depends on the phase of the sine
within each capture, which changes from one Draw to the next. Normalizing turns a negligible absolute
level into a noisy relative signal. It is a design cost inherited from MilkDrop, not a defect
of the patch.

## 2.10 Discussion

1. **The budget is dominated by what lies outside the plugin.** The measured internal pieces (Draw
   sampling, window and render queue) add up to a spread of about ±15 ms around the beat. With
   Bluetooth, the 100–250 ms of a2 exceed the ITU-R BT.1359 detection threshold on their own.
   `audio_delay_ms` corrects accurately (D + ~10 ms), but it has to be calibrated by ear because a1 and
   v6 are unknown.
2. **The ring cap should scale with the Draw rate.** At 240 Draw/s, D is silently clipped
   to 262 ms. There are two ways out: size the ring by time (for example, 0.5 s based on the
   measured rate) or write a line to the log when the fallback to the oldest kicks in.
3. **Freshness < 100 % with D > 0** comes from the Draws of D ms ago and those of now having different
   rhythms. Interpolation (sending the capture closest to now − D, not the newest one before it)
   would raise it at the cost of a few ms of lead. I did not test it.
4. **`bass` is not a kick detector.** Any "musical" sync that relies on `bass` (cuts
   on the beat, tempo) will confuse kick with hi-hat. In Table 1, this shows up as the octave error
   at 95 BPM with the first-peak rule. A dedicated detector (spectral flux or low-pass
   energy [Bel05; BW13]) is a requirement for "phase 3" of the plan.
5. **Measuring fps with averaged 1/dt is a recurring mistake.** With the simulator's irregular Draw
   it inflates the figure by ~46 % (60 → 87.7); with regular Draw the bias almost disappears (60.1), so
   the magnitude depends on the environment. The correct estimator is N/Σdt or 1/EMA(dt), which is the one the code already uses.

## 2.11 Limitations and threats to validity

- **Synthetic signal and simulator clock.** The simulator's kick and hi-hat are idealized and their
  timestamp is exact. The convention that "the capture covers [t, t + 11.6 ms)" belongs to the
  simulator. I do not know what instant the real AIMP capture represents relative to what is playing (a1).
- **Non-representative Draw rate.** The simulator's Draws are quantized by `Sleep` to
  ~15.6 ms because the process has no visible window. AIMP is a visible application and its pattern
  may be different: more regular, or driven by its own timer. The Jensen figures (87.7) and
  the limiter figures with 50 (45.6) depend on that pattern. The inequality and the fixed-deadline rule do not.
  Moreover, the pattern changed between runs of the same simulator (§2.3.1): the original series of 45
  runs, all with Draw quantized to ~15.6 ms, does not cover every state of the simulator itself.
- **Unstable tempo.** The tempo figures in Table 1 (for example, 85 BPM in 3 of 3 replicates at
  170 BPM) did not reproduce; the detected tempo depends on the Draw pattern.
- **Not measured:** a1 (AIMP output buffer), a2 (real Bluetooth), v6 (composition and monitor), AIMP's
  real Draw pattern and human perception of sync. Measuring them requires AIMP, a
  microphone or a photodiode, and subjects.
- **Clip at 4.0.** Peak heights are saturated, so the CVs in Table 2 underestimate
  the real variability.
- **A single machine and a single starting preset** (alphabetical order, with two changes per click). The
  render times (1–2 ms) are from a GTX 1650 at 640×360. With heavy presets or at 4K, rendering
  may exceed the Draw interval, and then the queue (v4) and freshness change.
- **Concurrency.** My runs were sequential, but other processes unrelated to this experiment were
  working on the same machine (during the reproduction, `simulador.exe` and
  `probador.exe` from other experiments were observed). I did not control system load beyond not launching processes
  of my own in parallel.
- **Profile delay:** requires that the per-beat profile not be symmetric under a shift of
  T/2. Correlations of 0.98–0.999 and the agreement between replicates suggest this holds at
  120 BPM. I did not verify it at other tempos.

## 2.12 Files

- Scripts: `investigacion/e2_sincronia/correr_simulador.py`, `analizar.py`, `octava.py`, `modelos.py`,
  `figuras.py`.
- Data: `investigacion/e2_sincronia/resultados_corridas.csv` (45 rows), `resumen.json` (per
  condition), `octava.csv`, `modelos.json`.
- Review: `investigacion/e2_sincronia/revision/` (`exceso_y_sesgo.py`, `exceso_y_sesgo.json`,
  `rev_a_resultados.csv`, `rev_b_resultados.csv`, `rev_b_octava.csv`).
- Figures: `docs/articulos/figuras/02_traza_niveles.png`, `02_intervalos_jensen.png`,
  `02_retraso_vs_delay.png`, `02_limitador.png`.

## References

- [BKW16] Böck, S., Krebs, F., Widmer, G. (2016). *Joint beat and downbeat tracking with recurrent
  neural networks*. Proc. ISMIR 2016.
- [BW13] Böck, S., Widmer, G. (2013). *Maximum filter vibrato suppression for onset detection*. Proc.
  DAFx-13 (SuperFlux).
- [Bel05] Bello, J. P., Daudet, L., Abdallah, S., Duxbury, C., Davies, M., Sandler, M. (2005). *A
  tutorial on onset detection in music signals*. IEEE Trans. Speech and Audio Processing, 13(5),
  1035–1047.
- [DS80] Dixon, N. F., Spitz, L. (1980). *The detection of auditory visual desynchrony*. Perception,
  9(6), 719–721.
- [Ell07] Ellis, D. P. W. (2007). *Beat tracking by dynamic programming*. Journal of New Music
  Research, 36(1), 51–60.
- [ITU98] ITU-R BT.1359-1 (1998). *Relative timing of sound and vision for broadcasting*.
- [Jen06] Jensen, J. L. W. V. (1906). *Sur les fonctions convexes et les inégalités entre les valeurs
  moyennes*. Acta Mathematica, 30, 175–193.
- [MS-tBP] Microsoft. *timeBeginPeriod function (timeapi.h)*, Win32 API docs.
  https://learn.microsoft.com/windows/win32/api/timeapi/nf-timeapi-timebeginperiod
- [RTINGS] RTINGS.com. *Test Bench 1.6 – Latency* (methodology and results for headphone
  latency).
  https://www.rtings.com/headphones/learn/research/latency
- [Sch98] Scheirer, E. D. (1998). *Tempo and beat analysis of acoustic musical signals*. Journal of
  the Acoustical Society of America, 103(1), 588–601.
- [VK10] Vroomen, J., Keetels, M. (2010). *Perception of intersensory synchrony: A tutorial review*.
  Attention, Perception, & Psychophysics, 72(4), 871–884.
- [vW07] van Wassenhove, V., Grant, K. W., Poeppel, D. (2007). *Temporal window of integration in
  auditory-visual speech perception*. Neuropsychologia, 45(3), 598–607.
- projectM: https://github.com/projectM-visualizer/projectm (libprojectM 4.1.8, LGPL 2.1).
  MilkDrop: Ryan Geiss, https://www.geisswerks.com/milkdrop/ (origin of the relative
  `bass/mid/treb` variables that projectM inherits).
- Internal documents: `docs/PLAN_SINCRONIA.md` (plan) and `docs/PLAN_SINCRONIA_REVISION.md` (review).
