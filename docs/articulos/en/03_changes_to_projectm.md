# 3. Six changes to libprojectM 4.1.8: what was wrong in the original, what the patch does, and how much it shows

*Translated from the Spanish original: [03_cambios_a_projectm.md](../03_cambios_a_projectm.md).*

**Abstract.** projectK uses libprojectM 4.1.8 with its own patch (`patches/projectm_projectK.patch`) that
touches 6 files, adding 58 lines and removing 8. The patch changes six things: (i) the target
framebuffer is chosen by the host, through a `thread_local` variable; (ii) `beat_sensitivity`, which the original
stores but never reads, now scales the levels around 1 and clips them to [0, 4]; (iii) the
`bass/mid/treb` bands use both channels instead of only the left one; (iv) the audio ring drops from 576
to 512 samples; (v) a function is added to read the per-frame levels; and (vi) a
clock that tests can pin is added. I checked each change against the original code (`git show HEAD:`
in `deps/projectm`) and measured its effect with three tools: the real DLL in `build/simulador.exe`, the
preset tester `build/probador.exe`, and a numerical replica of projectM's audio chain,
validated against the DLL. Main findings:
(1) With AIMP captures that are not contiguous, the 576 ring puts a seam of 64 old samples
inside the FFT window. With a pure tone, this raises the spurious level in `mid` from −72.5 dB to
−15.8 dB relative to `bass` (replica, 60 Draw/s). With a sustained chord, the frame-to-frame variation of `treb` rises from
0.02 % to 7.2 % (at 60 Draw/s). The 512 ring removes that seam and advances the detection of an attack by 1.25 ms on average
(theory predicts 1.45 ms). The spectral resolution does not change: 43.07 Hz
between bins and a 133 Hz lobe at −3 dB.
(2) With the real DLL in the simulator (3 repetitions per value), `beat_sensitivity` now takes effect:
s = 0 keeps `bass` fixed at 1.000 (σ = 0) and s = 0.5 lowers σ from 1.087 to 0.615. Above 1, the
affine scaling with clipping to [0, 4] saturates. With s = 2, σ only rises 1.32× and 52.6 % of the frames
sit at 0 (66.7 % with s = 4): the response becomes an on/off gate. The clipping
also acts with s = 1 (4.9 % of the frames at 4), so the patch is not neutral at the default
value.
(3) Channel mixing makes content panned to the right go from moving nothing
(`bass` deviation = 0) to moving just as if it were centered. In exchange, when the kick and the
hi-hat are on different channels, the correlation of `bass` with the kick drops from 0.76 to 0.44.
(4) The injectable clock is not enough for determinism. When the tester is rerun in the same order,
85 of 96 custom presets and 0 of 44 classic ones give identical metrics. The differences match
the sources of randomness in the code completely (an association based on classifying the text, §3.6.1): the 79 presets with no source never differ,
those that depend on `std::random_device`, `system_clock` or `srand(time)` always differ, and those that
use `rand()` in their equations (projectm-eval's Mersenne Twister, with a fixed seed but global
state) are identical in the same order and differ 6 out of 6 in reverse order.
(5) The numerical replica reproduces the DLL's levels with r ≥ 0.990 in all three bands.

---

## 3.1 Context and method

projectM 4.1.8 is downloaded into `deps/projectm` (tag `v4.1.8`) and `obtener_dependencias.ps1`
applies the patch to it with `git apply`. To quote the original I use `git -C deps/projectm show HEAD:<ruta>`.
To check that the working tree is exactly the patch, I ran
`git -C deps/projectm apply --reverse --check patches/projectm_projectK.patch` (exits with 0), and
`git -C deps/projectm diff --numstat` gives +58/−8 in 6 files.

The compiled DLL (`build/aimp_projectK.dll`), the simulator and the tester were used as is; nothing was
recompiled. That is why there is no "unpatched" DLL to measure A/B on the binary. To isolate the
effect of each change I wrote `investigacion/e3_projectm/modelo_pcm.py`, a numpy replica of
`PCM::AddToBuffer`, `CopyNewWaveformData`, `UpdateSpectrum`, `MilkdropFFT` (480 samples with a
Hann window, zero-padded to 1024, and logarithmic equalizer) and `Loudness`, in which the ring
size, channel mixing and sensitivity are parameters. The replica was validated against the DLL
(§3.7).

| Experiment | Script (from the root) | What it runs |
|---|---|---|
| E3a buffer | `python investigacion/e3_projectm/e3_bufer.py` | replica, 576 versus 512 |
| E3b sensitivity | `python investigacion/e3_projectm/e3_sensibilidad.py <tmp> --reps 3` | real DLL in the simulator and replica |
| E3c determinism | `python investigacion/e3_projectm/e3_determinismo.py <tmp> --paso 10 --prefijo 140 [--exe <copia del probador>]` | tester, 3 runs (A full; B and C, first 140) |
| E3d mono | `python investigacion/e3_projectm/e3_mono.py` | replica, 5 pans |
| E3e validation | `python investigacion/e3_projectm/e3_validar_modelo.py <tmp> --reps 3` | DLL versus replica |
| E3f freeze | `python investigacion/e3_projectm/e3_congelar.py <tmp> --reps 3` | real DLL, render hung on purpose |
| E3c causes | `python investigacion/e3_projectm/e3_determinismo_causas.py <tmp>` | classifies the `.milk` files by source of randomness |
| Figures | `python investigacion/e3_projectm/e3_figuras.py` | `docs/articulos/figuras/03_*.png` |

The small results (JSON/CSV) are kept next to each script.

## 3.2 Change 1: per-thread target framebuffer

**Original** (`ProjectM.cpp:169-170`):

```cpp
// ToDo: Allow external apps to provide a custom target framebuffer.
glBindFramebuffer(GL_DRAW_FRAMEBUFFER, 0);
```

projectM 4.1.8 always composites the final frame into framebuffer 0, that is, into the window of the
context. projectK draws on its own thread, with a hidden window, and has to read the frame with
`glReadPixels` to hand it to AIMP. That is why it needs the target to be its own FBO, of
controlled size.

**Patch.** `extern "C" thread_local unsigned int projectm_target_fbo = 0;` and
`glBindFramebuffer(GL_DRAW_FRAMEBUFFER, projectm_target_fbo)`. Why `thread_local` and not a
global variable: when the render freezes (hung driver), `motor.cpp` abandons that thread and creates
another one with a new GL context (README, "Si un preset congela la imagen" (If a preset freezes the image)). FBO names are
local to each context. With a global variable, the new thread would write its FBO and the old thread,
if it woke up, would use it in a context where that name does not exist or is a different object. With a
per-thread variable, each context sees only its own value. With the default value (0), the behavior
is identical to the original, so any other program that uses the library does not notice the change.
Implicit TLS (`thread_local`/`__declspec(thread)`) in a DLL loaded with `LoadLibrary`
works since Windows Vista, which is what AIMP does.

**Measurable effect.** This change is functional, not about quality: either the host can read the frame or it
cannot. The tester draws each preset into its own FBO (`probador.cpp:92-100`) and reads it with
`glReadPixels`. In run A of §3.6, 284 of 287 entries yielded an image read from the FBO; the remaining 3
(2 distinct presets, one of them drawn twice because of a repeated name) yielded black,
for a reason I did not investigate (§3.6.2).

Functional test (`e3_congelar.py`, 3 repetitions): the simulator runs with
`PROJECTK_PRUEBA_CONGELAR=120` and 4 custom presets. The render hangs at frame 120, and after
10 s the engine declares it frozen (the log records `CONGELADO: el render no respondió en` (FROZEN: the render did not respond in)
10,015–10,032 ms, depending on the run), abandons it
and starts another thread with a new context and FBO. In all 3 repetitions the new thread drew: 
round 2, entirely after the recovery, had 53.6–56.5 % / 70.3–74.4 % of pixels with image and
a change of 0.226–0.243 between captures. The simulator ended with `RESULTADO: OK`. This shows
that the per-thread target works in the scenario it was designed for. It does not show that a
global variable would have failed, because here the abandoned thread stays asleep forever
(`Sleep(INFINITE)`) and never touches GL again. The adversarial case (an old thread that wakes up) I
did not build.

## 3.3 Change 2: 512-sample ring

**Original** (`AudioConstants.hpp:8`): `AudioBufferSamples = 576`. The FFT is built with
`m_fft{WaveformSamples, SpectrumSamples, true}` (`PCM.hpp:105`), that is, 480 input samples
and 1024 points. `MilkdropFFT::TimeToFrequencyDomain` only uses indices `< 480` of the ring,
ordered from the oldest sample to the newest. Two consequences that are not obvious:

1. The `N − 480` **newest** samples never enter the analysis: 96 with N = 576 and 32 with N = 512.
2. AIMP delivers captures of 512 samples (`AIMP_VISUAL_WAVEFORM_MAX`) taken "from what is playing
   now", with gaps between one and the next (at 60 Draw/s, 735 samples pass between Draws). With N = 576,
   the ring holds 64 samples from the end of the previous capture followed by 512 from the new one, and the
   seam falls **inside** the FFT window, at position 64.

**Patch.** N = 512. One capture fills the whole ring, so the window is continuous audio.
`motor.cpp` sends a single capture per frame, the newest one that "should have played" already according to
`audio_delay_ms`.

### 3.3.1 Theory

Output of `e3_bufer.py` (section `teoria`, at 44.1 kHz):

| | N = 576 | N = 512 |
|---|---|---|
| Newest samples left out of the FFT | 96 | 32 |
| Age of the newest analyzed sample | 2.18 ms | 0.73 ms |
| Age of the window center | 336 samples = 7.62 ms | 272 samples = 6.17 ms |
| Samples from another capture inside the window (512-sample captures) | 64 | 0 |
| Octaves of the waveform aligner, ⌊log2(N − 480)⌋ | 6 | 5 |

The spectral resolution **does not depend on N**, because the window is always 480 samples:
43.07 Hz between bins (zero-padded to 1024), 133.2 Hz main-lobe width at −3 dB and 367.4 Hz
null to null (Hann; cf. Harris, 1978). MilkDrop's bands are `bass` = bins 0–84 (0–3.66 kHz),
`mid` = 85–169 (3.66–7.32 kHz) and `treb` = 170–255 (7.32–11.0 kHz). Anything above
11 kHz falls in none of them. The 2-tap smoothing of `UpdateSpectrum` attenuates −3.0 dB at 11 kHz.
Note: MilkDrop's "bass" is not the musical bass. It extends up to 3.66 kHz, so a hi-hat or a
voice also moves it.

### 3.3.2 Capture seam: spurious energy and frame-to-frame variation

Method: replica with 512-sample captures that end at the instant of each Draw (real time, as
AIMP does) or contiguous (control), at 30, 60 and 75 Draw/s, 10 s, discarding 2 s. "Leakage" is the mean sum of
the band's magnitudes divided by that of `bass`, in dB (20·log10). CV is the coefficient of variation of the band's sum
across frames. Signals: the simulator's tone (440 + 880 Hz) and a sustained chord with
content in all three bands (bass 0 dB, mid −12 dB, treb −20 dB).

| Signal | Draw/s | Captures | N | mid leakage (dB) | CV bass | CV mid | CV treb |
|---|---|---|---|---|---|---|---|
| tone | 60 | real time | 576 | −15.8 | 6.83 % | 38.4 % | 37.9 % |
| tone | 60 | real time | 512 | −72.5 | 0.24 % | 41.8 %* | 41.8 %* |
| tone | 60 | contiguous | 576 | −71.6 | 0.26 % | 35.3 %* | 35.0 %* |
| tone | 30 | real time | 576 | −13.5 | 8.91 % | 59.3 % | 64.1 % |
| tone | 75 | real time | 576 | −13.9 | 8.71 % | 55.4 % | 56.3 % |
| chord | 60 | real time | 576 | −0.96 | 1.66 % | 1.95 % | 7.18 % |
| chord | 60 | real time | 512 | −1.60 | 0.65 % | 0.01 % | 0.02 % |
| chord | 60 | contiguous | 576 | −1.60 | 0.65 % | 0.01 % | 0.02 % |
| chord | 75 | real time | 576 | −0.87 | 3.61 % | 4.23 % | 10.86 % |
| chord | 75 | real time | 512 | −1.60 | 0.65 % | 0.01 % | 0.02 % |

\* With the pure tone, `mid` and `treb` only contain side lobes at −72 dB or lower. Their CV is
large, but over negligible energy (leakage −72 dB), so it means nothing.

Reading: the artifact **only appears** when both conditions come together, non-contiguous captures
and N = 576. With contiguous captures, 576 and 512 give the same result to the second digit. The seam injects
broadband energy, about −16 dB below that of `bass`, into the bands that should not have it, and that
energy changes from one frame to the next depending on the phase offset of the wave at the seam. That is why `treb` rises from
0.02 % to 7–11 % CV with a chord that does not actually change. For a preset, that is a false
response: "hits" that are not in the music. Figure 3.1 shows the waveform that enters the FFT, with the
step at sample 64, and the spectral floor it raises.

![Capture seam](../figuras/03_union_capturas.png)

*Figure 3.1. Top: the 480 samples analyzed by the FFT after 30 frames, with N = 576 (step at
64) and N = 512. Bottom: equalized spectrum of each case. Script: `e3_figuras.py`.*

### 3.3.3 Detection latency

Method (`latencia_inicio` in `e3_bufer.py`): a white-noise step from −46 to −6 dBFS with random phase
relative to the Draws (400 trials, seed 1, 60 Draw/s). The latency is the time between the
onset of the noise and the first Draw in which the `bass` sum crosses the midpoint, in dB, between the
level before and the level after.

| N | mean | p5 | p50 | p95 | max |
|---|---|---|---|---|---|
| 576 | 12.40 ms | 5.33 | 12.26 | 20.01 | 21.2 |
| 512 | 11.15 ms | 3.91 | 11.03 | 18.44 | 19.4 |

The mean difference is 1.25 ms (the theory of §3.3.1 gives 64 samples = 1.45 ms). In 7.5 % of the
trials the 512 ring detects the attack one frame earlier. Most of the latency comes from
quantization to frames (the mean of a 16.7 ms period is 8.3 ms) and from the age of the window
center, not from N. The change in N is a small improvement compared with perception thresholds for asynchrony
on the order of tens of milliseconds (§3.8).

**Cost.** The waveform aligner (`WaveformAligner`) goes from 6 to 5 octaves and its search margin from
96 to 32 samples. I did not measure whether the drawn waveform becomes visibly less stable; this is left pending
(§3.9).

## 3.4 Change 3: a `beat_sensitivity` that actually works

**Original.** `ProjectM::SetBeatSensitivity` stores the value clipped to [0, 2]
(`ProjectM.cpp:296`) and `GetBeatSensitivity` returns it. `git grep m_beatSensitivity HEAD -- src`
finds only the declaration, the setter and the getter: **no computation reads it** (outside the library,
`git grep BeatSensitivity` only finds the C wrapper and the SDL test interface, which call the
setter/getter). With unpatched libprojectM 4.1.8, therefore, a `beat_sensitivity` setting has no
effect on the levels; I did not verify which version of the library the installed
`aimp_projectM` plugin is compiled with.

**Patch** (in `RenderFrame`, right after `GetFrameAudioData`): for `bass, mid, treb` and their
`_att`, y = clamp(1 + (x − 1)·s, 0, 4). Then `vol` and `vol_att` are recomputed and
`m_lastLevels` is stored. The setter's range is widened to [0, 4]. The scaling is around 1 because
`Loudness` produces relative values, `m_current / m_longAverage`, which, according to the comment in
`Loudness.hpp`, "revolve around 1.0". Thus s = 0 keeps everything at 1, with no response, and s = 2 would double the
deviation if there were no clipping.

**Side effects I found while reading the code:**
- The clipping to [0, 4] also acts with s = 1. In the original nothing limits the peaks: in the replica,
  with kick + hi-hat, `bass` reaches 6.05 without the patch and 4.0 with the patch, and its deviation goes from
  1.28 to 1.09 (`mono_resultados.json`, row "solo izquierda" (left only), original versus patch).
- The block runs **before** the beat-cut check
  (`audioData.vol - m_previousFrameVolume > m_hardCutSensitivity`). So `beat_sensitivity`
  in effect also changes the sensitivity of hard cuts. In projectK hard cuts are
  off by default (`hardcut=0`), but anyone who turns them on should know this.

### 3.4.1 Measurement with the real DLL

Method (`e3_sensibilidad.py`): `build/simulador.exe` loads the real DLL with a temporary profile
(`beat_sensitivity` = 0, 0.5, 1, 2, 4, `debug_audio=2`, `preset_duration=0`, a single fixed preset).
It uses kick + hi-hat at 120 BPM and real-time captures at 60 Draw/s for 12 s. I did 3
repetitions with the values interleaved and discarded the first 3 s of each `niveles.csv`. In
the 15 runs the measured rate was 60.0 to 60.2 frames/s, 100 % of frames with fresh audio,
and 539 to 540 frames analyzed.

| s | mean bass | σ bass (min–max of 3) | p95 bass | % frames bass = 4 | % frames bass = 0 | σ vol |
|---|---|---|---|---|---|---|
| 0 | 1.000 | 0.000 | 1.00 | 0 | 0 | 0.000 |
| 0.5 | 0.985 | 0.615 (0.610–0.623) | 2.47 | 0 | 0 | 0.748 |
| 1 | 0.980 | 1.087 (1.081–1.090) | 3.94 | 4.9 (4.3–5.4) | 0 | 1.224 |
| 2 | 0.936 | 1.438 (1.429–1.451) | 4.00 | 12.2 (12.0–12.4) | 52.6 (51.7–53.4) | 1.484 |
| 4 | 0.918 | 1.549 (1.520–1.585) | 4.00 | 16.1 (15.6–17.0) | 66.7 (64.4–68.2) | 1.561 |

The columns are means of the 3 repetitions (in parentheses, minimum–maximum), computed from
`sensibilidad_resultados.csv`. With s = 0, `vol` sits at 0.999 and not 1.000, because the patch
recomputes it as (bass + mid + treb)·0.333.

Replica with the same signal (`sensibilidad_modelo.json`): σ bass = 0.652, 1.095, 1.415 and 1.556 for
s = 0.5, 1, 2 and 4. % at 4 = 0, 5.9, 12.2 and 16.5. % at 0 = 0, 0, 58.1 and 68.7. Without the patch, the replica
gives σ = 1.304 and p95 = 4.34, that is, 5.9 % of the frames exceed 4.

![beat_sensitivity](../figuras/03_beat_sensitivity.png)

*Figure 3.2. Deviation of `bass` and fraction of clipped frames versus `beat_sensitivity`.
Points: real DLL (3 repetitions). Lines: replica. Script: `e3_figuras.py`.*

Reading:
1. The setting **now works**. s = 0 keeps `bass`, `mid` and `treb` constant at 1.000 and `vol` at
   0.999 (σ = 0 exactly), and s = 0.5 reduces σ to 0.57 times that of s = 1 (DLL: 0.615/1.087). It is more than
   0.5 because σ(1) is already reduced by the clipping at 4. Within the replica, σ(0.5) versus the σ
   without the patch is 0.652/1.304 = 0.50, exactly what is expected for a linear scaling (with s = 0.5 no
   clipping is possible: y ∈ [0.5, 4] as long as x < 7).
2. Above 1 the scaling **saturates**. With this signal, `bass` between hits is well
   below 1 (p5 = 0.18 in the replica), so 1 + (x − 1)·2 is already negative and gets clipped to 0. With
   s = 2, half of the frames sit at 0 and one in eight at 4: `bass` becomes almost an
   on/off gate. σ only grows 1.32× (s = 2) and 1.42× (s = 4), not 2× or 4×. For
   the user, s > 2 barely adds "reactivity". What it does is make the response more binary.
   This is a property of the chosen design (affine scaling around 1 with clipping), not a bug. An
   alternative without gating would be to scale in the logarithmic domain, x^s, which never reaches 0. I did not
   test it.
3. With s = 1 the patch is not neutral: 4.9 % of the frames end up clipped at 4, whereas without the
   patch they would have exceeded 4.

## 3.5 Change 4: bands using both channels

**Original** (`PCM.cpp:64-66`): `m_bass.Update(m_spectrumL, …)`, and the same for `m_middles` and
`m_treble`. The right spectrum (`m_spectrumR`) is computed and handed to the presets, but the
levels that drive almost everything (`bass`, `mid`, `treb`, `vol`) only see the left channel.

**Patch:** `spectrumMono[i] = 0.5·(m_spectrumL[i] + m_spectrumR[i])`. It is the average of the
**magnitudes**, not the spectrum of (L + R)/2. That is why antiphase content (R = −L) does not
cancel, as it would if the signals were summed in time. Since `Loudness` uses ratios, the 0.5
scale does not matter, except at the fixed threshold `|m_longAverage| < 0.001`, below which the relative value
is forced to 1.

**Measurement** (`e3_mono.py`, replica with N = 512, the simulator's kick + hi-hat at 120 BPM, 12 s,
discarding 3 s; "original" without scaling or clipping):

| Pan | Bands | σ bass | σ treb | max bass | r(bass, kick) |
|---|---|---|---|---|---|
| center (R = 0.9 L) | L only | 1.279 | 1.726 | 6.05 | 0.446 |
| center (R = 0.9 L) | L + R | 1.088 | 1.269 | 4.00 | 0.435 |
| right only | L only | **0.000** | **0.000** | 1.00 | 0.000 |
| right only | L + R | 1.088 | 1.269 | 4.00 | 0.435 |
| antiphase | L + R | 1.088 | 1.269 | 4.00 | 0.435 |
| kick left / hi-hat right | L only | 0.646 | 0.000 | 3.40 | **0.764** |
| kick left / hi-hat right | L + R | 0.987 | 1.269 | 4.00 | 0.437 |

Reading: the original is blind to everything that is only on the right channel. The levels stay
stuck at 1.0, because `m_longAverage` < 0.001. With the patch, panning stops mattering: center,
left only, right only and antiphase give identical values. The difference between the
"center" rows is due to the clipping at 4, not to the mixing. The case of the kick and the hi-hat on opposite channels
shows the cost: since MilkDrop's "bass" reaches up to 3.66 kHz, the hi-hat on the right channel enters
`bass` and the correlation with the kick envelope drops from 0.76 to 0.44. The mixing does not improve
kick tracking. What it guarantees is that nothing in the stereo field is left out.

## 3.6 Changes 5 and 6: level readout and injectable clock

**Levels.** `projectm_projectk_get_levels(handle, float[4])` returns `bass, mid, treb, vol` of the
last frame, with the sensitivity already applied. Previously there was no way to read them from the C API
(the levels live in `FrameAudioData`, internal to `RenderFrame`). They are used by `debug_audio` (log
and `niveles.csv`) and by the tester's "reaction" metric. All of E3b depends on this function.

**Clock.** Original (`TimeKeeper.cpp:19-21`): the frame time always comes from
`std::chrono::high_resolution_clock::now()`. Thus the `time`, the effective `fps` and the transitions
a preset sees depend on how fast the machine draws, and two runs of the tester are not
comparable. Patch: `thread_local double projectm_projectk_reloj = -1.0`. If it is ≥ 0, it replaces
the real clock. The tester sets it to `t_inicio + f/60` on every frame (`probador.cpp:184`).

### 3.6.1 Do two runs of the tester give identical metrics?

Method (`e3_determinismo.py … --paso 10 --prefijo 140`): a set with the 96 custom presets and 1 out of
every 10 classic ones in alphabetical order (191). That is 287 entries and 281 distinct names, because there are
repeated names in subfolders; the comparison is by name. Run **A** draws all 287
entries. **B** draws the first 140 (the 96 custom and 44 classic) in the same order. **C**
draws those same 140 in reverse order. Since each run is a new process, B reproduces
exactly the history of A for those presets; C reverses it. The tester's 12 metrics are compared
(brightness, con_imagen, burn-in, colorfulness, motion and reaction, in "ritmo" (rhythm) and "calma" (calm) phases),
except `ms`, which is wall-clock time. The tester prints 3 or 4 decimals, so "identical" means
equal at that resolution. A first B and C were interrupted at 48 and 42 presets by
an external process that closed the `probador.exe` processes (exit −1). They were repeated with a copy of the
executable under another name. The partial data match the final data: 41 of 48 identical in B.

| Group | n | A vs B (same order): identical | A vs C (reverse order): identical | Max. diff. A vs B (median if different) | Max. diff. A vs C (median if different) |
|---|---|---|---|---|---|
| custom | 96 | 85 (88.5 %) | 79 (82.3 %) | 0.141 (0.012) | 0.135 (0.015) |
| classic | 44 | 0 (0 %) | 0 (0 %) | 0.394 (0.031) | 0.370 (0.033) |

Source: `determinismo_resumen.json`; absolute differences in the units of each tester metric.

So the injectable clock **is necessary but not sufficient**. To find the causes
(`e3_determinismo_causas.py`), I classified each preset by the text of its `.milk` and cross-referenced it with the
sources of randomness in the projectM 4.1.8 code:

| Preset trait (source of randomness in projectM) | n | differ A vs B | differ A vs C |
|---|---|---|---|
| no identified source | 79 | **0** | **0** |
| no shaders, MilkDrop 1 path (`VideoEcho.cpp:53-55`: `hueRandomOffsets`, seeded with `std::random_device` in `PresetState.cpp:25-32`) | 40 | 40 | 40 |
| same + `rand()` in equations | 5 | 5 | 5 |
| `sampler_noise_*` (`MilkdropNoise.cpp:111`: seed `system_clock::now()`) | 7 | 7 | 7 |
| `rand_frame`/`rand_preset` in shaders (`MilkdropShader.cpp:24`: C `rand()`; `ProjectM.cpp:215`: `srand(time(nullptr))`)* | 3 | 3 | 3 |
| `rand()` in equations (projectm-eval: Mersenne Twister with fixed seed `0x4141f00d` and `static` state, global to the process) | 6 | **0** | **6** |

\* 2 of these 3 also use `sampler_noise_*`. The rows add up to 140 presets, with none repeated.

The separation is complete. No preset without a source of randomness differs, and all those with a
seed that depends on the clock or the hardware always differ. Note: the classification is based on the text
of the `.milk` and the relationship is an association, not a causal proof; I did not pin each seed separately
to confirm that removing it makes the preset identical (that would require recompiling). The case of `rand()` in the equations
is the most instructive. MilkDrop's generator, which projectm-eval preserves (`TreeFunctions.c`,
"This is Milkdrop's original rand() implementation"), is a Mersenne Twister (Matsumoto and
Nishimura, 1998) with a fixed seed. That is why it is **reproducible within a given order**: 0 of 6
differ in B. But its state is global to the process and advances with each previous preset, so
changing the order changes the numbers: 6 of 6 differ in C.

For the tester to be truly deterministic, in addition to the clock it would be necessary to: pin
`hueRandomOffsets` and the `MilkdropNoise` seed, call `srand` with a constant after
`projectm_create`, and reset the state of the projectm-eval generator (or run one process per
preset). None of that is in the current patch. In the meantime, any comparison between tester
runs, for example between versions of a preset, should treat differences of up to ~0.03
(median) or ~0.4 (maximum) in the classic presets as measurement noise. In the custom ones without sources of
randomness, the comparison is exact.

### 3.6.2 Framebuffer and readout

In run A, all 287 presets loaded and were drawn without failures (`estado = ok`) into the
tester's FBO. 284 entries yielded an image (brightness > 0) and 3 yielded a completely black frame: two
are the same `Vovan - Bass With Flover.milk` (repeated name, the same copy was drawn twice) and
the other is `shifter - ralter oilslick b.milk`. I did not investigate whether those 2 presets are black by design (for example, because they depend on a texture or on an
audio condition) or for another reason. This is not a test of `thread_local`, but of the configurable target
working with all kinds of presets.

## 3.7 Validity of the numerical replica

Method (`e3_validar_modelo.py`): the simulator runs with `--continuo`. In that mode, the capture of
Draw k contains exactly samples k·512 … k·512 + 511 of the signal, so the audio of each
frame is known. With `debug_audio=2` and 8 s of kick + hi-hat, the replica reproduces `bass/mid/treb`
with the same inter-frame intervals (`t_ms`), and the initial offset k0 is searched for (which capture the
first frame took, which depends on the render's startup). The comparison starts at frame 120.

| Repetition | frames | k0 | r bass | r mid | r treb | MAE bass | MAE mid | MAE treb |
|---|---|---|---|---|---|---|---|---|
| 1 | 463 | 17 | 0.9904 | 0.9926 | 0.9905 | 0.131 | 0.086 | 0.102 |
| 2 | 463 | 17 | 0.9903 | 0.9927 | 0.9903 | 0.133 | 0.085 | 0.105 |
| 3 | 472 | 8 | 0.9975 | 0.9980 | 0.9973 | 0.040 | 0.033 | 0.041 |

The shape of the signal matches (r ≥ 0.990 in all three bands and all three repetitions). The remaining
absolute error (0.04–0.13) is mostly due to level: the actual mean of `bass` was 0.84 in
repetitions 1 and 2 and 0.99 in repetition 3. This suggests that the long average of `Loudness` (τ ≈ 4 s) is still
carrying the startup, which the replica does not reproduce: frames before the first frame with audio, the `dt`
of the first frame, and `frame < 50`. That is why the conclusions of §3.3 and §3.5 rest on **differences
within the replica** (576 versus 512, L versus L + R) and not on its absolute values.

## 3.8 Discussion

**On synchronization.** The patch addresses two of the sources of error between music and image that
lie inside the library: spectral noise from seams and ignored channels. It barely touches
latency. The 1.25 ms saved by the 512 ring is small compared with frame quantization
(up to 16.7 ms at 60 Draw/s) and with the ITU detectability window for audiovisual asynchrony,
from +45 ms (sound early) to −125 ms (sound late) (ITU-R BT.1359-1, 1998). The
psychophysical thresholds are also asymmetric and on the order of tens of milliseconds (Dixon and
Spitz, 1980; Vroomen and Keetels, 2010). The latency that is actually perceived, that of heavily buffered outputs
such as Bluetooth, is handled by `audio_delay_ms` in the plugin and not by the patch.

**On beat detection.** `Loudness` is a per-band relative-energy detector: the
ratio between the frame's spectral sum and a long average (τ ≈ 4 s at 30 fps, due to the factor
0.992). It belongs to the same family as the first band-based methods (Scheirer, 1998), with no onset
function (spectral flux) and no tempo tracking (Ellis, 2007; Bello et al., 2005). Modern online
detectors, such as the spectral flux with causal peak picking of Böck, Krebs and Schedl (2012),
achieve better detections with latencies of a few tens of ms. The patch does not change the detector's
family: it only removes noise from it and gives it gain control. A custom beat detector is outside
the scope of this article (see `docs/PLAN_SINCRONIA.md`).

**On robustness.** None of the six changes adds per-frame memory allocations. The
mono `SpectrumBuffer` lives on the stack, 2 KiB. Nor do they add paths that can throw exceptions.
The default values (`projectm_target_fbo = 0`, `projectm_projectk_reloj = −1`, s = 1)
reproduce the original behavior, except for the clipping of §3.4 and the intentional changes to N and
to the mono mixing.

**License and distribution.** projectM is distributed under the GNU LGPL 2.1 (`deps/projectm/COPYING`).
projectK links projectM **statically** inside `aimp_projectK.dll`. LGPL 2.1 (§6)
allows combining the library with code under another license if the recipient can modify the library
and relink. For that, the recipient is given the library's code and whatever is needed to rebuild
the executable. The repository meets that spirit as follows:
1. The patch is published as text (`patches/projectm_projectK.patch`) and, as `LICENSE` states, under
   LGPL 2.1, projectM's license. projectK's own code is MIT.
2. `obtener_dependencias.ps1` downloads exactly the `v4.1.8` tag and applies the patch. With
   `compilar.bat` and `CMakeLists.txt`, anyone can rebuild the DLL with a projectM
   they have modified themselves.
3. `deps/` and `build/` are in `.gitignore`, so the repository does not redistribute projectM
   code, only the diff.

There is a nuance. If binaries (the DLL) are published outside the repository, the LGPL requires them to be accompanied by the
complete source code of the modified library, or by a written offer to provide it. Pointing to
the original tag plus the patch is common practice, but the safest option is to also include the
already-patched projectM tree (or an archive of it) alongside each published binary. This is not
legal advice.

## 3.9 Limitations and threats to validity

- **No A/B on the binary.** I did not recompile projectM without the patch (that was a rule of the task). The effects
  of N = 576 and of "L only" were measured in the replica. The replica was validated against the patched DLL
  (§3.7), not against the original. The correctness of the model of the original variant rests on
  the difference being a parameter (N, mixing) within the same code.
- **Synthetic signals.** Tone, chord, noise and the simulator's kick + hi-hat. I did not measure real music
  or real AIMP captures. The gap pattern (512 out of every 735 samples at 60 Draw/s) is the one
  documented in `docs/PLAN_SINCRONIA_REVISION.md` §18 and the one the simulator imitates. That of real AIMP may
  vary.
- **Concurrent load.** While the simulator and the tester were running there were other heavy processes
  unrelated to this experiment on the same machine (other testers and simulators, and AIMP open). They
  do not affect the tester's metrics (simulated clock), but they do affect the simulator's real frame rate
  and therefore the `dt` used by `Loudness`. That is why I report the measured fps and three repetitions.
- **Independent reproduction.** A reviewer reran `e3_bufer.py` and `e3_mono.py` (the replica
  is deterministic: the JSON files came out with identical content) and repeated with the real DLL
  s = 0, 1 and 2 (one run each, with other simulator and tester processes active): σ
  bass = 0.000, 1.085 and 1.469; % at 4 = 0, 5.0 and 13.0; % at 0 with s = 2 = 53.0. The values for s = 0 and
  s = 1 fall within the range of the table in §3.4.1; those for s = 2 are slightly above it
  (σ max. 1.451; % at 4 max. 12.4), which indicates that the range of 3 repetitions underestimates the
  variability under load.
- **Threshold-based detection.** The latency of §3.3.3 depends on the criterion (midpoint in dB). Another
  criterion shifts both curves, but the difference between N = 576 and N = 512 is mostly due to
  the geometry of the window.
- **Tester set.** The 287 entries have 281 distinct names. Because the script copies the
  presets into a flat folder, 6 classic presets with the same name were overwritten and only one
  version of each was drawn. B and C cover 140 of the 287 (the 96 custom and the first 44 classic), and
  those 44 classic presets are mostly presets without shaders (MilkDrop 1). The "0 % identical" figure
  for classic presets should not be extrapolated to presets with shaders.
- **Not measured:** an abandoned thread that wakes up and uses GL again (the case that justifies
  `thread_local`); the visual stability of the waveform with the 5-octave aligner; the CPU cost of
  the mono mixing (512 additions per frame, which should be negligible but I did not time it); an
  adversarial two-thread case for `thread_local`; or the actual sample rate AIMP delivers
  (everything assumes 44.1 kHz; at 48 kHz the band limits rise by 8.8 %).

## 3.10 References

- projectM Team. *projectM — the open-source MilkDrop-compatible music visualizer*, v4.1.8.
  https://github.com/projectM-visualizer/projectm (LGPL 2.1).
- Geiss, R. *MilkDrop* (Nullsoft). Code released by Nullsoft under a BSD license; projectM's `MilkdropFFT.cpp`
  keeps that copyright notice (2005-2013 Nullsoft, Inc.).
- Scheirer, E. D. (1998). Tempo and beat analysis of acoustic musical signals. *Journal of the
  Acoustical Society of America*, 103(1), 588–601.
- Bello, J. P., Daudet, L., Abdallah, S., Duxbury, C., Davies, M., & Sandler, M. B. (2005). A tutorial
  on onset detection in music signals. *IEEE Transactions on Speech and Audio Processing*, 13(5),
  1035–1047.
- Ellis, D. P. W. (2007). Beat tracking by dynamic programming. *Journal of New Music Research*,
  36(1), 51–60.
- Böck, S., Krebs, F., & Schedl, M. (2012). Evaluating the online capabilities of onset detection
  methods. *Proc. 13th ISMIR*, 49–54.
- Harris, F. J. (1978). On the use of windows for harmonic analysis with the discrete Fourier
  transform. *Proceedings of the IEEE*, 66(1), 51–83.
- ITU-R (1998). *Recommendation BT.1359-1: Relative timing of sound and vision for broadcasting*.
- Dixon, N. F., & Spitz, L. (1980). The detection of auditory visual desynchrony. *Perception*, 9(6),
  719–721.
- Vroomen, J., & Keetels, M. (2010). Perception of intersensory synchrony: A tutorial review.
  *Attention, Perception, & Psychophysics*, 72(4), 871–884.
- Matsumoto, M., & Nishimura, T. (1998). Mersenne Twister: a 623-dimensionally equidistributed
  uniform pseudo-random number generator. *ACM Transactions on Modeling and Computer Simulation*,
  8(1), 3–30.
- Free Software Foundation (1999). *GNU Lesser General Public License, version 2.1*.
