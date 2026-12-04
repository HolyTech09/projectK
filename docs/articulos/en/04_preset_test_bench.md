# 4. Automated preset test bench: metrics, characterization of 1910 classic presets, and validity of the reaction metric

*Translated from the Spanish original: [04_banco_de_pruebas_de_presets.md](../04_banco_de_pruebas_de_presets.md).*

**Abstract.** projectK includes a test bench that runs without AIMP (`test/probador.cpp` + `herramientas/validar.py`). It loads each `.milk` preset into libprojectM 4.1.8 with a simulated clock, feeds it two synthetic signals (a drum pattern at 124 BPM and some soft chords) and measures seven numbers per signal: brightness, fraction with image, fraction burned to white, colorfulness, motion, reaction to the bass, and milliseconds per frame. This article defines each metric formally, runs the bench over the 1910 classic presets that ship with the projectM plugin for AIMP, and compares them with the 96 in-house presets. It also measures how repeatable the bench is and tests the reaction metric with injected faults and with a visual review. Findings: (i) 1902 of the 1910 presets (99.6 %) load and render. The remaining 8 fail to load with an exception that the bench catches without crashing, and none of them produced shader error messages. (ii) Only **724/1910 (37.9 %)** meet all the criteria, versus 96/96 of the in-house ones. The most restrictive criterion is `reaccion ≥ 0.35` (reaction): 45.4 % of the presets that load fail it, and it is the **only** failure in 564 cases. Without that criterion, 1288 would pass. (iii) `reaccion` is almost independent of the other metrics (|Spearman ρ| ≤ 0.08). (iv) The metrics are **not deterministic** in general, because projectM seeds the noise textures, `rand()` and `rand_frame` from the clock. Between two runs, `reaccion` changes by up to 0.16 and the verdict changes in 3 of 58 presets. For presets without randomness the results are bit-for-bit identical. (v) When the resolution is raised to 640×360, 13 of the 96 in-house presets go from passing to failing, almost all because of `con_imagen` (fraction with image) in presets made of thin lines. (vi) A **deaf** preset that pulses at 124 BPM without reading the audio reaches `reaccion = 0.435` and passes in 3 of 24 phase/tempo combinations, so the metric admits false positives. The correlation with the "calma" (calm) signal tells them apart: none of those deaf presets exceeds 0.061, whereas the minimum among the in-house presets is 0.40. (vii) On one occasion, out of about 50 processes launched, the tester **died in the middle of a batch**, and `validar.py` reported «9/22 pasan» ("9/22 pass") without warning that 517 presets were missing.

---

## 4.1 Introduction

projectK's number-one goal is not to crash or hang AIMP. The second is for the image to follow the music. Neither can be checked by eye over hundreds of presets. That is why the project has a test bench that renders each preset (MilkDrop's `.milk` format [9]) with real projectM [8], offscreen, and scores it numerically. That bench was used to iterate on the 96 in-house presets (`herramientas/GUIA_PRESETS.md`, step 3; English version: [herramientas/PRESET_GUIDE.md](../../../herramientas/PRESET_GUIDE.md)). This article answers four questions:

1. What exactly does each metric measure? (formal definition, §4.2)
2. How are those metrics distributed over a large population unrelated to the project, the 1910 classic presets? What does each criterion filter out? (§4.4)
3. Are the measurements repeatable? (§4.5)
4. Does the `reaccion` metric really measure synchrony, that is, that the image responds to the audio? (§4.6)

## 4.2 The test bench

### 4.2.1 Architecture

`probador.exe` (built in `build/`, unchanged for this study) creates a hidden window with an OpenGL 3.3 Core context and renders into a 320×180 RGBA8 *framebuffer*. The target framebuffer is selected by the `projectm_target_fbo` patch. For each preset it does the following:

- creates a **new instance** of projectM, so that no preset inherits textures or q variables from the previous one, with a 48×32 mesh, 60 fps, the preset locked, and no automatic transitions;
- loads the preset inside `__try/__except` (SEH [10]) and records the "preset switch failed" callback;
- runs the **ritmo** (rhythm) signal for *S* = 6 s and, **on the same instance**, the **calma** (calm) signal for another 6 s (from *t* = 6 to 12 s). Every `render_frame` is protected with SEH;
- sets projectM's clock with the `projectm_projectk_reloj` patch, so that `time` advances exactly 1/60 s per frame, independently of real speed;
- reads the bass levels that projectM computed in that frame with the `projectm_projectk_get_levels` patch (`bass`, relative to the recent average, with the sensitivity applied and clamped to [0, 4]).

`validar.py` runs the tester over a folder, takes projectM's error messages from its standard output (they appear *before* the `[i/n] preset: estado` line), applies the criteria, and writes `resultados.jsonl` and a thumbnail sheet.

### 4.2.2 Test signals

Both are generated at 44.1 kHz, with 735 samples per frame, in stereo with R = 0.95·L.

- **ritmo** (`probador.cpp:38`): 124 BPM (one beat = 483.9 ms). Kick drum on every beat: a sine that sweeps down from 138 to 48 Hz with a 110 ms decay and amplitude 0.8. Noise snare on beats 2 and 4 (70 ms decay, amplitude 0.35). Noise hi-hat on eighth notes. Sine bass whose root changes every bar (55; 43.65; 49; 41.2 Hz). Chord with harmonics 4, 5 and 6 of the root.
- **calma** (`probador.cpp:52`): triad on 220 Hz (×1; ×1.25; ×1.5; ×0.5) with 5 Hz vibrato (±0.3 %) and an amplitude envelope of 0.25 ± 0.2 with a 6 s period. It has no drums.

### 4.2.3 Formal definition of the metrics

Let *N* = *W*·*H* = 57,600 pixels. Let 𝒯 be the set of measured frames, discarding the first second of warm-up: *f* = 60…359, |𝒯| = 300 with *S* = 6. Let (*R*, *G*, *B*)ᵢ,ₜ ∈ [0, 255] be the values read with `glReadPixels`, and ℓᵢ,ₜ = (0.2126 *R* + 0.7152 *G* + 0.0722 *B*)/255 (BT.709 coefficients [12] applied to **gamma-encoded** values, not to linear luminance).

| Metric | Definition (averaged over *t* ∈ 𝒯 unless stated otherwise) | Interpretation |
|---|---|---|
| `brillo` | *L*ₜ = (1/*N*) Σᵢ ℓᵢ,ₜ | mean luminance of the frame |
| `con_imagen` | (1/*N*) · #{*i* : ℓᵢ,ₜ > 0.06} | fraction of the screen that is not black |
| `quemado` | (1/*N*) · #{*i* : *R*, *G*, *B* > 245} | fraction saturated to white |
| `colorido` | (1/*N*) Σᵢ (max(*R*,*G*,*B*) − min(*R*,*G*,*B*))/255 | approximate unnormalized chroma; **not** the perceptual metric of Hasler and Süsstrunk [13] |
| `movimiento` | *m*ₜ = (1/*N*) Σᵢ (\|Δ*R*\| + \|Δ*G*\| + \|Δ*B*\|)/765, with Δ between consecutive frames | mean change per pixel per frame |
| `reaccion` | max(ρ(*m*ₜ, *b*ₜ), ρ(*L*ₜ, *b*ₜ)), with ρ = Pearson correlation at lag 0 over the 299 pairs *t* = 61…359 | how much the image changes or brightens when the bass rises |
| `ms` | average time taken by `render_frame` + `glReadPixels` (QueryPerformanceCounter) | cost per frame, including GPU synchronization |

(`brillo` = brightness, `con_imagen` = with image, `quemado` = burned, `colorido` = colorfulness, `movimiento` = motion, `reaccion` = reaction.)

Here *b*ₜ is projectM's relative `bass` after processing the audio of frame *t*. Three consequences follow directly from the code. (a) `reaccion` takes the **best** of two correlations, which biases it upward when there is no real relationship. (b) It only considers lag 0, so a response that arrives one or two frames late (for example, if the preset uses `bass_att`, which is smoothed) is penalized. (c) `calma` inherits the *feedback* and the bass normalization left behind by `ritmo`, because it runs on the same instance.

### 4.2.4 Acceptance criteria (`validar.py:23`)

| # | Criterion | Purpose |
|---|---|---|
| C0 | status `ok` and no shader or equation error messages | the preset does not look broken and does not fall back to a default shader |
| C1 | ritmo.`con_imagen` ≥ 0.25 | rules out nearly black screens |
| C2–C3 | 0.06 ≤ ritmo.`brillo` ≤ 0.75 | neither dark nor washed out |
| C4 | ritmo.`quemado` ≤ 0.20 | no full-screen white flashes (uncomfortable and potentially photosensitive, see ITU-R BT.1702 [14]) |
| C5 | ritmo.`movimiento` ≥ 0.004 | the image is not frozen |
| C6 | ritmo.`reaccion` ≥ 0.35 | the image follows the bass hits |
| C7 | calma.`con_imagen` ≥ 0.15 | there is still an image in quiet passages |
| C8 | ritmo.`ms` ≤ 4 at 320×180 | headroom relative to the 16.7 ms of a frame at 60 fps at real resolutions |

The thresholds are **heuristic**: the author set them while iterating on the in-house presets; they do not come from a perceptual study. This article does not justify them *a priori*. What it does is measure what they select (§4.4) and how stable they are (§4.5).

## 4.3 Method

Hardware: Windows 11, AMD Ryzen 7 3700X, NVIDIA GeForce GTX 1650. The already-built binaries (`build/probador.exe`, `herramientas/validar.py`) were used without modification. All the scripts are in [`investigacion/e4_probador/`](../../../investigacion/e4_probador/) and are run from the repository root. The tester processes were always launched **serially**, never two at a time. Even so, the machine was shared with other processes unrelated to this study (§4.5.3).

| Experiment | Command | Output (in `investigacion/e4_probador/`) |
|---|---|---|
| E1 Classic population + in-house ×2 + repeatability + resolution + duration | `python investigacion/e4_probador/correr_experimentos.py <tmp>` | `bitacora_corrida.txt`, `muestra_repe.txt` |
| E1b Complete the interrupted batch | `python investigacion/e4_probador/completar.py <tmp>` | `caidas_proceso.json` |
| Analysis | `python investigacion/e4_probador/analizar.py <tmp> <val_final_abs/resultados.jsonl>` | `clasicos.csv`, `propios.csv`, `resumen.json` |
| Derived figures (only failure, C6 sensitivity, copies by md5, etc.) | `python investigacion/e4_probador/cifras_derivadas.py` | `cifras_derivadas.json` |
| E2 Fault injection | `python investigacion/e4_probador/inyeccion_fallas.py <tmp>` | `inyeccion_fallas.csv` |
| E3 Tempo-deaf preset | `python investigacion/e4_probador/pulso_sordo_fase.py <tmp>` | `pulso_sordo_fase.csv` |
| E4 Quantile selection + phase sweep | `python investigacion/e4_probador/seleccionar.py` (from its folder); `python investigacion/e4_probador/barrido_fase.py investigacion/e4_probador/seleccion_reaccion.txt <tmp>/barrido`; `python investigacion/e4_probador/analizar_barrido.py <tmp>/barrido` | `seleccion_reaccion.csv`, `barrido.csv`, `barrido_resumen.csv` |
| Figures | `python investigacion/e4_probador/figuras.py <tmp>/barrido` | `docs/articulos/figuras/fig04_*.png` |

*Reproducibility notes.* `correr_experimentos.py` writes `bitacora.txt` and `muestra_repe.txt` to `<tmp>`; the files in `investigacion/e4_probador/` are copies of them. `completar.py` writes `caidas_proceso.json` to `<tmp>` (copied likewise). The two repetitions of the `milkdrop_104` batch mentioned in §4.4.1 were launched by hand (`build/probador.exe <salida.jsonl> <texturas> <presets>/milkdrop_104 --miniaturas <dir>`, stopped by a time limit) and **have no script**; their outputs (`<tmp>/caida/`) are not versioned. Independent review: `analizar.py` was rerun over the same outputs and produced byte-for-byte identical `resumen.json`, `clasicos.csv` and `propios.csv`; `pulso_sordo_fase.py` was rerun and gave an identical CSV; and `validar.py presets_projectK` was rerun in another session (§4.5.2).

The classic population is in `%ProgramFiles%\AIMP\Plugins\aimp_projectM\presets`: 1910 files spread across 5 subfolders (`milkdrop` 638, `milkdrop_104` 539, `milkdrop_200` 401, `projectM` 294, `yin` 38). There are copies across subfolders: by content (md5) there are only **1660** distinct files, and by name only **1289**. The tables are given per file. Counting a single copy of each content changes the proportions by ≤ 1.5 points (`resumen.json → clasicos_contenido_unico`). For example, the pass rate goes from 37.9 % to 36.7 %.

## 4.4 Results: characterization of the population

### 4.4.1 Loading and robustness

| Result | Classics (1910) | In-house (96) |
|---|---|---|
| `ok` | 1902 | 96 |
| `no_carga` (exception caught, «Unknown exception») | 8 (6 distinct contents) | 0 |
| `crash_carga` / `crash_render` (SEH) | 0 / 0 | 0 / 0 |
| Shader or equation error messages | 0 in 1586 files with captured output (see note) | 0 |
| Process death in the middle of a batch | once (see text) | 0 |

The 8 that do not load are *Invade My Mind* and *Starover (Semicolon Mix)* (two copies each), *blackhole bass*, *Zylot - String*, and two of *Studio Music and Redi Jedi*. In the fault injection (§4.6.1), syntax errors in equations produce exactly this symptom (`no_carga: Unknown exception`), so most likely these presets have equations that projectM's parser rejects. This was not confirmed preset by preset.

**Process death.** In the `milkdrop_104` batch, the tester terminated after preset 22 («Aderrasi - Potion of Spirits»). `validar.py` exited with code 1, printed «9/22 pasan» ("9/22 pass") and gave **no warning** that 517 presets were missing. The tester's exit code was not recorded, because `validar.py` does not store it. The crash did not reproduce in two more runs of the same batch in the same order (they reached 108 and 215 presets before being stopped by the time limit), nor when completing the remaining 517 in 7 processes (`completar.py`, empty `caidas_proceso.json`). In total about 50 tester processes were launched and there was **1 death, not reproducible**. The fact that SEH did not catch it indicates that the termination came from outside the protected thread (for example, from the driver or the environment) or from something SEH does not intercept. With the available data it is not possible to tell which. *Note:* the 1586 checked files are the 1393 that went through `validar.py` plus presets 23–215 of `milkdrop_104`, whose standard output was kept in the second manual repetition and contains no line outside the `[i/n] preset: estado` format. `completar.py` does not save standard output, so the 324 presets of `milkdrop_104` after no. 215 were not checked for shader messages.

### 4.4.2 Distribution of the metrics

**Table 4.1.** Percentiles p5 / p50 / p95 with the ritmo signal (and two calma metrics). Classics with status `ok` (*n* = 1902) versus in-house (*n* = 96). Source: `resumen.json → dist`.

| Metric | Classics p5 | p50 | p95 | In-house p5 | p50 | p95 |
|---|---|---|---|---|---|---|
| brillo | 0.018 | 0.240 | 0.756 | 0.084 | 0.181 | 0.323 |
| con_imagen | 0.054 | 0.851 | 1.000 | 0.360 | 0.637 | 0.931 |
| quemado | 0.000 | 0.000 | 0.217 | 0.000 | 0.000 | 0.031 |
| colorido | 0.010 | 0.130 | 0.513 | 0.064 | 0.184 | 0.422 |
| movimiento | 0.0027 | 0.0253 | 0.0852 | 0.0121 | 0.0436 | 0.0835 |
| reaccion | −0.001 | 0.406 | 0.858 | 0.440 | 0.673 | 0.847 |
| ms | 0.74 | 1.20 | 3.19 | 0.62 | 1.13 | 1.80 |
| calma.con_imagen | 0.004 | 0.881 | 1.000 | 0.293 | 0.619 | 0.919 |
| calma.reaccion | −0.065 | 0.332 | 0.728 | 0.451 | 0.668 | 0.892 |

![Metric distributions](../figuras/fig04_1_distribuciones.png)

*Figure 4.1.* Histograms (fraction of presets per bar) of the classics (blue) and the in-house presets (orange). The dotted lines are the acceptance thresholds. The `movimiento` axis is logarithmic and the first bar groups values < 10⁻⁴: these are 11 presets, all with motion exactly 0. Separately, 12 presets give a completely black image (`con_imagen` = 0).

Among the classics, `reaccion` is **bimodal**: there is a peak around 0 (365 presets, 19.2 %, have |r| < 0.1; 113 have r ≤ 0) and a broad plateau between 0.3 and 0.9. The in-house presets occupy a narrow band: moderate brightness, never a full screen (`con_imagen` p95 = 0.93 versus 1.00) and high reaction. This is explained by the fact that they were designed and iterated precisely against these criteria (§4.7).

### 4.4.3 What each criterion filters out

**Table 4.2.** Presets that fail each criterion, out of the 1902 that load (`resumen.json → falla_criterio`; the "only failure" column, the count without C6, and the threshold sensitivity come from `cifras_derivadas.json`).

| Criterion | Fail | % | Only failure of the preset |
|---|---|---|---|
| C1 con_imagen ≥ 0.25 | 282 | 14.8 | 3 |
| C2 brillo ≥ 0.06 | 250 | 13.1 | 8 |
| C3 brillo ≤ 0.75 | 96 | 5.0 | 10 |
| C4 quemado ≤ 0.20 | 106 | 5.6 | 21 |
| C5 movimiento ≥ 0.004 | 148 | 7.8 | 13 |
| **C6 reaccion ≥ 0.35** | **864** | **45.4** | **564** |
| C7 calma.con_imagen ≥ 0.15 | 330 | 17.4 | 67 |
| C8 ms ≤ 4 | 47 | 2.5 | 14 |
| **Pass all (C0–C8)** | **724 / 1910** | **37.9** | — |

Number of criteria each preset fails (0 to 6): 724, 700, 198, 135, 107, 34, 4. C1, C2 and C7 are strongly correlated (Spearman brillo~con_imagen = 0.84) and almost always fail together in dark presets. C6, by contrast, is **orthogonal** to the rest: |ρ| ≤ 0.08 against brightness, image, burn, colorfulness, motion and ms. It is the only criterion that provides information the other metrics do not have. Without C6, 1288 presets (67.7 %) would pass. The rate varies by subfolder: `projectM` 45.6 %, `milkdrop` 41.2 %, `milkdrop_104` 37.3 %, `yin` 31.6 %, `milkdrop_200` 28.4 %.

**Sensitivity to the C6 threshold** (classics that load and have `reaccion` ≥ *u*): *u* = 0.20 → 1303; 0.25 → 1204; 0.30 → 1123; **0.35 → 1038**; 0.40 → 959; 0.45 → 886; 0.50 → 765. The curve has no knee: there is no "natural" threshold separating reactive presets from non-reactive ones. The in-house presets have a minimum of 0.389, and 84/96 would exceed even *u* = 0.5.

### 4.4.4 Render time

The median is 1.20 ms per frame and the p95 is 3.19 ms. 47 presets exceed 4 ms, only 1 exceeds 8 ms («shifter - a thousand monkeys_phat_edit (subliminal mix)», 8.61 ms) and none reaches 16.7 ms at 320×180. The slowest belong to two families: *shifter* (robotopia, tumbling cubes, digi: 7.0–7.9 ms) and *Rovastar - Dark Ritual (Star Of Destiny …)* (5.8–7.9 ms). `ms` does not correlate with any other metric (|ρ| ≤ 0.16). Bench speed: 638 presets in 963 s, that is, 1.51 s per preset for 12 s of simulated audio, about **8 times faster than real time**. The five `validar.py` calls over the classics added up to 2154 s (≈ 36 min, `bitacora_corrida.txt`) for 1393 presets; the time of `completar.py` (517 presets) was not recorded, and extrapolating at 1.5 s per preset it would be ≈ 13 more minutes (an estimate, not a measurement).

## 4.5 Repeatability and determinism

### 4.5.1 Sources of randomness in projectM

The simulated clock is not enough to make the bench deterministic. The projectM 4.1.8 source code included in `deps/` (with the projectK patch already applied; line numbers refer to that copy) has at least four seeds that cannot be controlled through the API: `srand(time(nullptr))` when the instance is created (`ProjectM.cpp:239`), on which `rand()` and therefore `rand_preset` and `rand_frame` depend (`MilkdropPreset/MilkdropShader.cpp:24` and `:168`); the `sampler_noise_*` noise textures [15], seeded with `system_clock::now()` (`Renderer/MilkdropNoise.cpp:111`); the `hueRandomOffsets` hue offsets, seeded with `std::random_device` (`MilkdropPreset/PresetState.cpp:25`); and the choice of `rand*` textures (`TextureManager.cpp:239`).

### 4.5.2 Results

**Table 4.3.** Absolute difference between runs of `ritmo.reaccion` and verdict changes (`resumen.json → repe_*`; copies row: `cifras_derivadas.json → copias`, 243 groups with all copies loaded out of 245).

| Comparison | *n* | Identical | Mean \|Δ\| | Max \|Δ\| | Verdict changes |
|---|---|---|---|---|---|
| In-house, run 1 vs 2 (same session) | 96 | 88 | 0.0013 | 0.069 | 0 |
| In-house vs `val_final_abs` (previous session) | 96 | 85 | 0.0012 | 0.070 | 0 |
| 60 random classics (seed 4; 58 distinct names), run 1 vs 2 | 58 | 7 | 0.0073 | 0.046 | 1 (Geiss - Octopus) |
| The same 58 vs the main run | 58 | 4 | 0.0187 | 0.162 | 3 |
| Identical copies (same md5) in different subfolders | 243 groups | 15 | median range 0.006; p90 ≈ 0.034 | 0.214 | 10 groups (4.1 %) |
| Independent review: in-house in another session (`validar.py presets_projectK`) vs run 1 | 96 | 86 | — | 0.068 | 0 (96/96 pass) |

Among the in-house presets, 11 of 96 give different values between runs, and 10 of those 11 use `sampler_noise_*` or `rand_frame`/`rand_preset`. All 10 in-house presets that use any of those sources change. Presets without randomness give **bit-for-bit identical** results, which confirms that the simulated clock does eliminate the dependence on real time. The classics use randomness much more often: only 7 of 58 give identical results. Run-to-run variation is small compared with the spread of the population (between the two runs of the 58-preset sample, Spearman ≥ 0.99 on all the visual metrics except `quemado`, which gives 0.96; against the main run, ≥ 0.93), but it changes the verdict of presets that sit close to the threshold: 1/58 (1.7 %), 3/58 (5.2 %) or 10/243 groups (4.1 %) depending on the comparison.

### 4.5.3 `ms` cannot be compared across sessions

Within a single session, the ordering by `ms` holds reasonably well (Spearman 0.92 for the in-house presets, 0.94 for the 58-preset sample). Across sessions, the in-house mean went from 1.551 ms (`val_final_abs`) to 1.115 ms, 28 % lower (Spearman 0.87); in the reviewer's repetition it was 1.245 ms. In the two repetitions of the `milkdrop_104` batch, with the same presets in the same order and stopped by the same time limit (≈ 300 s; the limit was not logged, and the 301 s difference between the timestamps of the two outputs is consistent with it), the bench got through 108 and 215 presets, which shows variable external load on the GPU or CPU. In addition, `ms` includes `glReadPixels`, which is synchronous and forces a wait on the GPU. `ms` is useful for finding anomalously slow presets within a run, not as an absolute figure.

### 4.5.4 Sensitivity to resolution and duration

- **640×360 instead of 320×180** (in-house): 13/96 go from passing to failing and none the other way. The causes are `con_imagen` (11), `brillo` (9), `calma.con_imagen` (5) and `reaccion` (2). `con_imagen` drops by 0.125 on average (maximum 0.443, in «Vortice de Chispas»: from 0.533 to 0.090). The affected presets are made of **lines and waves with a fixed pixel thickness**: when the pixel count quadruples, the fraction of the screen they cover goes down. `reaccion` keeps its ordering (Spearman 0.90). Mean `ms` rises from 1.12 to 1.46 ms with 4 times as many pixels, a sign that at this scale the fixed per-frame cost (equations, mesh, synchronization) dominates, not the fill.
- **12 s instead of 6 s**: 0 verdict changes. `ritmo.reaccion` changes by 0.030 on average (maximum 0.248, Spearman 0.94). `calma.reaccion` is much less stable (Spearman 0.65), because with 12 s the calm window covers a different fraction of the envelope's 6 s cycle.

## 4.6 Validity of the `reaccion` metric

### 4.6.1 Fault injection

Following the idea of testing with invalid inputs [11], we started from an in-house preset that passes («Ambient - Deriva de Plasma») and created 13 variants with known defects (`inyeccion_fallas.csv`).

**Table 4.4.** Does the bench detect the defect?

| Variant | Status | reaction | Detected? / why |
|---|---|---|---|
| control | ok | 0.736 | passes (correct) |
| comp shader missing `;` | ok | 0.721 | **yes**, through the «Syntax error» message on standard output; the metrics barely change because projectM uses a default shader |
| comp shader with a nonexistent variable | ok | 0.744 | **yes**, through «Undeclared identifier» |
| warp shader assigning a `float3` to a `float` | ok | 0.732 | **no**: the translator accepts it and the preset passes, even though `con_imagen` drops from 0.93 to 0.59 (silent visual change) |
| equation with broken syntax | no_carga | — | yes |
| equation with a nonexistent function | no_carga | — | yes |
| division by zero in an equation | ok | 0.734 | passes with no measurable change (it breaks nothing) |
| empty file / binary garbage | no_carga | — | yes, without the process crashing |
| comp = black | ok | 0 | yes (C1, C2, C5, C6, C7) |
| comp = white | ok | 0 | yes (C3, C4, C5, C6) |
| static image | ok | 0 | yes (C5, C6) |
| deaf flicker at 3.2 Hz | ok | −0.015 | yes (C6) |
| deaf pulse at 124 BPM, peaking on the beat | ok | 0.336 | yes, but **by 0.014** |

Detecting shader errors depends entirely on projectM writing them to standard output. The visual metrics alone do not see them, because projectM replaces them with a shader that works.

### 4.6.2 False positive: a deaf preset that pulses at the tempo

The ritmo signal is strictly periodic, so any animation that depends only on `time` and has the same period can correlate with the bass without listening to anything. To test this, we built a preset that ignores the audio, `ret = color·(0,6 + 0,4·cos(ω·time − φ))`, and swept 8 phases φ and 3 tempos (`pulso_sordo_fase.csv`).

| Pulse tempo | `reaccion` min … max (8 phases) | Phases with ≥ 0.35 | `calma.reaccion` max |
|---|---|---|---|
| 120 BPM | −0.125 … 0.371 | 1 | 0.014 |
| **124 BPM** | −0.337 … **0.435** (maximum with the peak 60 ms after the beat) | 1 | 0.046 |
| 128 BPM | −0.160 … 0.369 | 1 | 0.061 |

Thus, 3 of 24 deaf presets **pass C6**. With only a 5 s window (≈ 10 beats), a pulse at 120 or 128 BPM barely drifts out of phase with the signal and can also pass. The calma signal does tell them apart: none of these deaf presets exceeds |0.061|, whereas the **minimum** among the 96 in-house presets is 0.40 and the median among the classics is 0.33. An additional criterion such as `calma.reaccion ≥ 0,15` would have rejected all 24 deaf presets, none of the in-house ones, and 71 of the 724 classics that currently pass. This is proposed as an improvement; it was not validated perceptually. It has its own risk: a slow brightness drift can correlate by chance with the 6 s envelope.

### 4.6.3 Does `reaccion` correspond to what one sees?

We chose 12 classic presets at equally spaced quantiles of `ritmo.reaccion` (*q* = 0.04 … 0.96; `seleccion_reaccion.csv`). The tester does not export time series and was not modified here, so a trick was used: the thumbnail it saves is frame ⌊60·*S*⌋·2/3, so running the tester with 30 different durations *S* "photographs" frames 200, 204, …, 316. That is 1.95 s, about 4 beats, from *t* = 3.33 to 5.27 s (`barrido_fase.py`). **Caveat:** each photograph comes from a different process, so for presets that use randomness (§4.5.1) the points come from similar but not identical trajectories.

![Phase sweep](../figuras/fig04_2_barrido_reaccion.png)

*Figure 4.2.* Mean thumbnail luminance as a function of time for the 12 presets, sorted by `reaccion`. The dotted lines mark the kick drum hits (every 483.9 ms).

![Thumbnails](../figuras/fig04_3_miniaturas_reaccion.png)

*Figure 4.3.* Each pair shows the same preset 62 ms after beat 8 (frame 236) and 262 ms after it, at mid-beat (frame 248).

Qualitative reading: in the four presets with the lowest `reaccion` (−0.02 to 0.17), luminance follows slow trends (Mandelbrot 9c2 dips slightly from 0.22 to 0.20 and then rises steadily to 0.34; Notions of Tonality falls from ≈ 0.80 to ≈ 0.44) or fluctuations unrelated to the beats. «Geiss - Constant Velocity - glow» (*r* = 0.60) shows clear flashes right after beats 7 and 9 (*t* ≈ 3.39 and 4.35 s; luminance jumps from ≈ 0.066 to ≈ 0.21 in the first sampled frame after the beat) and a smaller one after beat 10. Each flash decays to half in about 400 ms and returns to baseline in ≈ 0.9 s; beat 8 produces no visible flash, so the response is every other beat (`barrido.csv`). «Geiss - Bipolar 2» (*r* = 0.52) shows peaks after the beats, but on an almost black image (brightness 0.018), and it fails C2 although it passes C6. By contrast, «Aderrasi - Kevlar Tunnel» (*r* = 0.87, the highest) shows no luminance pulses tied to the beats. Since the tester does not report which of the two branches gave the maximum, its reaction most likely lies in `movimiento` (the *m*ₜ branch), which a still thumbnail cannot show, but this was not verified. Quantitatively, the fraction of (detrended) luminance variance explained by the phase within the beat (η², 4 bins) correlates weakly with `reaccion` (Spearman 0.245, *n* = 12, `barrido_resumen.csv`). With 12 presets and 30 points per preset, this analysis has little power. It shows that thumbnail luminance is a partial indicator of reaction, not that the metric is invalid.

### 4.6.4 False positives and negatives: summary

- **False positives (passes without really reacting):** (1) pulses that depend on `time` and coincide with the tempo (§4.6.2); (2) taking the maximum of two correlations biases upward; (3) with about 10 beats per window, the series *m*ₜ and *b*ₜ are strongly autocorrelated and the effective number of independent samples is much lower than 299 [16]. That is why there are values of 0.2–0.3 that look non-reactive, and run-to-run variation reaches 0.16.
- **False negatives (fails although it reacts):** (1) delayed responses (`bass_att`, *feedback*, echoes), because only lag 0 is measured; (2) reaction to mids or highs (rotations with `mid`, flashes with `treb`), which does not correlate with `bass`; (3) reaction in a small detail of the screen, which gets diluted in the average over *N* pixels; (4) reaction through *change of shape* with constant luminance and pixel difference. The classics' peak at *r* ≈ 0 includes presets of this kind alongside presets that genuinely do not react. The metric does not separate them.

## 4.7 Discussion

**C6 is the criterion that gives the bench its meaning.** The other six visual metrics mostly describe exposure and activity, and they are strongly correlated with each other. `reaccion` is the only one that looks at the relationship between image and audio, and almost half of the classics do not meet it. That 45 % of a widely used collection "fails" synchrony does not mean those presets are bad: MilkDrop never required reacting to the bass, and many classic presets are deliberately ambient or respond to other bands. What it does indicate is that, for projectK's goal (following the beat), an automatic filter changes the experience a lot: in a random rotation of classics, more than half of the presets that come up will barely follow the kick drum.

**Goodhart's law.** All 96 in-house presets pass, with minimum margins of 0.039 on C6, 0.071 on C1 and 0.041 on C7. This is not independent evidence that they synchronize better *perceptually*: they were iterated against this very metric. When a measure becomes a target it ceases to be a good measure [17], and §4.6.2 shows one concrete way to "pass without listening". The calma control (§4.6.2) and measurement with real music from the simulator (other articles in this series) are the safeguards.

**Relation to the synchrony literature.** Beat detection in audio has half a century of technique behind it (filter banks and resonators [1], dynamic programming [2], recurrent networks [3,4], onset detection functions [5]). The bench does not evaluate *that*, because the beats are placed exactly in the signal. It evaluates the last link: whether the animation makes use of `bass`. For television, ITU-R BT.1359 [6] gives detectability thresholds of about +45/−125 ms (audio leading / audio lagging) and acceptability thresholds of about +90/−185 ms, and the perception of asynchrony with music is documented in [7]. At 60 fps a frame lasts 16.7 ms, so C6's lag-0 correlation is stricter than human tolerance. A cross-correlation with lags of 0 to 3 frames (≈ 0–50 ms) would be closer to the perceptual criterion and would reduce false negatives due to smoothing.

**Robustness.** The design with one instance per preset and SEH around loading and rendering achieved its goal: no `crash_carga` or `crash_render` in 1910 presets, and empty or garbage files are rejected cleanly. The isolated process death (§4.4.1) and `validar.py`'s silence about partial results are the weak point. The obvious fix, not applied here so as not to touch the code, is for `validar.py` to compare the number of lines in `resultados.jsonl` with the number of input presets and to record the tester's exit code. `completar.py` shows the resume strategy.

## 4.8 Limitations and threats to validity

1. **Synthetic signals.** A single 124 BPM pattern with a clean kick and a single synthetic ballad. There is no real music, no tempo variation, no dynamic range compression, and no silences. With real music, the relative normalization of `bass` behaves differently.
2. **Short windows.** 5 usable seconds per signal, about 10 beats. `calma.reaccion` depends on the phase of a 6 s envelope (§4.5.4).
3. **One resolution and one mesh.** 320×180 with a 48×32 mesh, whereas the plugin uses 32×24 by default (`src/ajustes.h:12`) and much larger windows. At 640×360, 13.5 % of the in-house verdicts change (§4.5.4).
4. **Non-determinism** of projectM (§4.5.1): without a patch that fixes the seeds, every number has a repetition error that reaches 0.16 for `reaccion`.
5. **`ms` contaminated** by external load and by the synchronous pixel readback. It is only valid in relative terms within a session. In addition, the machine was shared with other processes during the runs.
6. **Shader error detection** based on projectM's standard output. A variant with a type error passed without warning (§4.6.1), and 324 presets had no captured output (§4.4.1).
7. **Limited visual validation**: 12 presets, thumbnails from different processes, luminance only. There was no evaluation with people, so the perceptual validity of the thresholds remains **unmeasured**.
8. **Non-perceptual color metrics**: `colorido` is not Hasler and Süsstrunk's colorfulness [13], and `brillo` uses gamma-encoded values. Flicker was not measured with photosensitivity criteria (ITU-R BT.1702 [14]). `quemado` is only an indirect indicator.
9. **Unknown cause of the process death**: the exit code was not recorded and it was not reproduced.

## 4.9 Conclusions

The test bench is fast (≈ 8 times faster than real time), robust against defective presets (0 catchable crashes in 1910) and repeatable for presets without randomness. Its central criterion, `reaccion ≥ 0.35`, is independent of the other metrics and splits the classic collection almost in half. It has three measured weaknesses: a tempo-deaf preset can pass (3/24), the result depends on the resolution (13/96 verdicts), and projectM's randomness shifts verdicts near the threshold (1.7–5.2 %). Proposed improvements, in order of cost: (a) have `validar.py` verify that all results arrived and store the exit code; (b) add `calma.reaccion ≥ 0,15` as a control against deaf presets; (c) measure the cross-correlation with lags of 0 to 3 frames; (d) validate at 640×360 or higher; (e) add a patch to projectM that fixes the seeds, for full determinism.

## References

[1] E. D. Scheirer, "Tempo and beat analysis of acoustic musical signals", *J. Acoust. Soc. Am.*, 103(1), 588–601, 1998.
[2] D. P. W. Ellis, "Beat tracking by dynamic programming", *J. New Music Research*, 36(1), 51–60, 2007.
[3] S. Böck, M. Schedl, "Enhanced beat tracking with context-aware neural networks", *Proc. DAFx*, 2011.
[4] S. Böck, F. Krebs, G. Widmer, "Joint beat and downbeat tracking with recurrent neural networks", *Proc. ISMIR*, 255–261, 2016.
[5] J. P. Bello, L. Daudet, S. Abdallah, C. Duxbury, M. Davies, M. Sandler, "A tutorial on onset detection in music signals", *IEEE Trans. Speech and Audio Processing*, 13(5), 1035–1047, 2005.
[6] ITU-R BT.1359-1, "Relative timing of sound and vision for broadcasting", 1998.
[7] A. Vatakis, C. Spence, "Audiovisual synchrony perception for music, speech, and object actions", *Brain Research*, 1111, 134–142, 2006.
[8] projectM — libprojectM 4.x, https://github.com/projectM-visualizer/projectm (version 4.1.8 with `patches/projectm_projectK.patch`).
[9] R. Geiss, *MilkDrop* (visualization plugin for Winamp), Nullsoft, 2001; `.milk` preset format and MilkDrop 2 shaders.
[10] Microsoft, "Structured Exception Handling (C/C++)", MSVC documentation (`__try`/`__except`).
[11] B. P. Miller, L. Fredriksen, B. So, "An empirical study of the reliability of UNIX utilities", *Commun. ACM*, 33(12), 32–44, 1990 (testing with invalid inputs, basis of §4.6.1).
[12] ITU-R BT.709, "Parameter values for the HDTV standards for production and international programme exchange".
[13] D. Hasler, S. Süsstrunk, "Measuring colourfulness in natural images", *Proc. IS&T/SPIE Electronic Imaging 2003: Human Vision and Electronic Imaging VIII*, 2003.
[14] ITU-R BT.1702, "Guidance for the reduction of photosensitive epileptic seizures caused by television", 2005.
[15] D. S. Ebert, F. K. Musgrave, D. Peachey, K. Perlin, S. Worley, *Texturing and Modeling: A Procedural Approach*, 3rd ed., Morgan Kaufmann, 2003 (noise textures such as `sampler_noise_*`).
[16] C. S. Bretherton, M. Widmann, V. P. Dymnikov, J. M. Wallace, I. Bladé, "The effective number of spatial degrees of freedom of a time-varying field", *J. Climate*, 12, 1990–2009, 1999.
[17] M. Strathern, "'Improving ratings': audit in the British University system", *European Review*, 5(3), 305–321, 1997 (well-known formulation of Goodhart's law).
