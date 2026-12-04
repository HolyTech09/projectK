# 6. Related work, engineering lessons and future work for projectK

*Translated from the Spanish original: [06_trabajo_relacionado_y_lecciones.md](../06_trabajo_relacionado_y_lecciones.md).*

**Abstract.** This article places projectK, a visualization plugin for AIMP built on libprojectM 4.1.8, within three traditions: the MilkDrop ecosystem (MilkDrop, projectM, AVS, Butterchurn, MilkDrop3), research on music visualization and beat detection, and fault-isolation engineering. It also draws lessons from the development of the project. Every claim about the project was checked against the code or with an experiment of our own. Two experiments were run:

- **E6.1, provenance and claims audit.** The compiled DLL (SHA-256 `628a2549…cf90`) is identical to the installed one. It contains all 8 strings from the current source that were searched for, and its PDB contains the 4 symbols from the patch. The patch `patches/projectm_projectK.patch` (+58/−8 lines) matches the `deps/projectm` tree at `v4.1.8` exactly. On the other hand, `build_log.txt` is about 22.5 h older than the DLL and cites a warning about `_wfopen` at `ajustes.cpp:129` that no longer exists in the source. Of the 10 audio and control defects listed by the sync plan (D1–D10), the current code resolves 6 and leaves D6, D9 and D10 open. The custom beat detector (phase 3) does not exist.
- **E6.2, host fault isolation.** The AIMP simulator was run 3 times in each of 3 conditions (9 runs): normal, injected crash and injected freeze. All 9 runs finished without the host going down. 3 of 3 crashes were caught and 3 of 3 freezes were detected (at 10,031–10,047 ms; 10 s threshold), with the thread abandoned and rendering restarted. An independent reviewer repetition (1 run per condition) reproduced the result (freeze detected at 10,015 ms, p95 wait of 31.7 ms). The wait inside Draw was p50 = 1.9–2.6 ms in all conditions. Its p95 was 2.7–3.6 ms without a freeze and 31.6–31.7 ms with one. In other words, it is bounded, but above the 25 ms cap that the code suggests.
- **Audio coverage (from the E6.2 logs).** The plugin reports 71–74 %, but that figure assumes each Draw brings 512 new samples. Discounting the captures that overlap the previous one (which the plugin itself counts), the estimated coverage drops to 63.7–65.2 % without a freeze and to 45.9–46.8 % with one.
- **SEH scope (code reading).** Only 9 sites in `motor.cpp` (8 projectM calls and the test fault) are inside `protegido()` ("protected"); more than 20 projectM calls (configuration, loading the preset playlist, `projectm_pcm_add_float`, `projectm_set_window_size`) are not, and the render thread has no other handler. E6.2 does not exercise those paths.

The experiment also revealed two biases. First, the simulator catches up on late Draws and hides the drop in rate in the aggregate figures; the footprint of that catch-up shows up in the overlapping captures (50–56 % of Draws with a freeze versus 18–26 % without). Second, the blacklist blames an innocent preset in 100 % of the injected faults (6 of 6), and because it works by name it ends up removing up to 3 files at once. Finally, a future-work program is proposed with real annotated music, a perceptual synchrony metric and a user study.

---

## 6.1 Introduction and scope

projectK has two goals, in this order: **never crash or hang AIMP**, and **sync well with the music**. The previous articles in this series measure each aspect separately. This article does three things:

1. It reviews related work: where the MilkDrop technique comes from, what the alternatives offer and what the literature says about beat detection and the perception of audiovisual asynchrony.
2. It draws engineering lessons from the process itself. The sources are the documents `docs/PLAN_SINCRONIA.md` and `docs/PLAN_SINCRONIA_REVISION.md`, the code comments and two verification experiments.
3. It proposes concrete, measurable future work.

No source code file was recompiled or modified.

## 6.2 Method

**Primary sources.** The following were read:

- the code: `src/plugin.cpp`, `src/motor.cpp`/`.h`, `src/ajustes.*` and `src/medicion.*`;
- the test programs `test/simulador.cpp` and `test/probador.cpp`;
- the tools: `herramientas/validar.py`, `milk.py` and `GUIA_PRESETS.md`;
- the patch `patches/projectm_projectK.patch` and the two plan documents.

**References.** The ones cited were confirmed with a web search when there was doubt about the year, venue or authors. Those that could not be confirmed were omitted.

**E6.1, audit.** The script `investigacion/e6_relacionado/auditoria_binario.py` only reads files and writes `auditoria.json`. It checks:

- the SHA-256 of the DLL in `build\` against that of the installed DLL;
- the modification dates of `src/*` and of the patched files in `deps/projectm` against that of the DLL;
- the presence of strings from the current source in the binary (UTF-8 or UTF-16);
- the presence of patch symbols in the `.pdb`;
- line-by-line equality between `patches/projectm_projectK.patch` and `git diff` of `deps/projectm` (ignoring `index` lines and line endings);
- the status of D1–D10, using regular expressions over the current code. For example, D6 is considered open if `SystemNotification(int, IUnknown*) override {}` is still empty.

```
python investigacion/e6_relacionado/auditoria_binario.py
```

**E6.2, isolation.** The script `investigacion/e6_relacionado/aislamiento_fallas.py` runs `build\simulador.exe` against the installed DLL. That one was used rather than the one in `build\` because from its folder it finds the presets; E6.1 shows that its hash is identical. Each run uses a fresh profile in a temporary folder and an `aimp_projectK.cfg` with `debug_audio=1`. That way the plugin itself writes to its log, every 15 s, the wait inside Draw (p50/p95), the interval between Draws and the audio coverage.

- **Conditions:** normal; `PROJECTK_PRUEBA_CRASH=120` (invalid access at render frame 120); `PROJECTK_PRUEBA_CONGELAR=120` (`Sleep(INFINITE)` at frame 120).
- **Parameters:** Draw at 60/s, 20 s in round 1 and 2 s in round 2, 640×360, 3 repetitions per condition, interleaved (normal, crash, freeze, normal, …).
- **Corpus:** 2006 presets, of which 1910 are classic and 96 are our own.

`resumir_bitacoras.py` extracts the secondary CSV from the logs (including overlapping captures). `cobertura_con_solape.py` recomputes coverage discounting the overlap. `figura_aislamiento.py` draws Figure 6.1.

```
python investigacion/e6_relacionado/aislamiento_fallas.py <dir_temporal> 3 20
python investigacion/e6_relacionado/resumir_bitacoras.py <dir_temporal>
python investigacion/e6_relacionado/cobertura_con_solape.py
python investigacion/e6_relacionado/figura_aislamiento.py
```

**Reviewer repetition.** To check that E6.2 is reproducible, each condition was run once more (3 runs), writing to separate files:

```
python investigacion/e6_relacionado/aislamiento_fallas.py <dir_temporal_2> 1 20 aislamiento_revision.csv
python investigacion/e6_relacionado/resumir_bitacoras.py <dir_temporal_2> aislamiento_bitacoras_revision.csv
```

During that repetition, unrelated processes were also running (three `probador.exe` and AIMP open).

Results: `investigacion/e6_relacionado/aislamiento.csv` and `aislamiento_bitacoras.csv`.

**Load conditions.** During E6.2, the experiments of other articles in the series were running in parallel on the same machine. There was at least one other `simulador.exe` (article 02), two `probador.exe` (articles 03, 04 and 05) and an instrumented host (article 01); they were observed with `Win32_Process`. For that reason E6.2 does **not** measure sync timings, but whether the host survives and whether its wait stays bounded. The absolute times in section 6.5 are bounds measured under load, not nominal values.

## 6.3 Related work

### 6.3.1 MilkDrop and its lineage

MilkDrop is a visualization plugin for Winamp written by Ryan Geiss, the successor to his "Geiss" plugin from the late nineties [1, 2]. Its technique has five pieces, and projectK inherits all of them through projectM:

1. **Image feedback.** Each frame starts from the previous one, deformed (*warp*) by a motion field and attenuated (`decay`).
2. **Per-frame and per-vertex equations on a mesh.** The variables `zoom`, `rot`, `warp`, `cx`, `cy`, `dx`, `dy`, … are evaluated `per_frame` and `per_pixel` on a low-resolution mesh (32×24 by default in `aimp_projectK.cfg`) and interpolated.
3. **Waves and shapes** drawn on top.
4. **HLSL shaders** for *warp* and composition, added in MilkDrop 2.
5. **Relative audio variables.** `bass`, `mid` and `treb` hover around 1 at the song's recent average level, so a preset reacts the same at high or low volume (`herramientas/GUIA_PRESETS.md`).

The source code was released twice under a BSD license: version 1.04 in May 2005 and 2.25c in May 2013 [1, 2]. The AVS code was also released in May 2005, under a BSD-style license [3].

### 6.3.2 projectM and its ecosystem

projectM is a cross-platform reimplementation of MilkDrop under LGPL 2.1, on top of OpenGL [4]. The 4.x branch offers a C API (`projectm_*`) and a preset playlist library (`projectm_playlist_*`), and translates the HLSL shaders to GLSL. projectK links version 4.1.8 as a static library (`CMakeLists.txt`) and applies a 6-file patch to it (Table 6.2). The patch adds five things:

- rendering into an FBO chosen by the host, through a `thread_local` variable;
- `beat_sensitivity` that finally takes effect (in 4.1.8 it was only stored; defect D4);
- bands computed from both channels (D7);
- a 512-sample ring instead of 576 (D1);
- a fixed clock for the test harness and reading of the last frame's levels.

The ecosystem includes projectM hosts for several players. In foobar2000, the `foo_vis_projectM` component integrates projectM [5], and `foo_vis_milk2` ports MilkDrop 2 and migrates its rendering from DirectX 9 to DirectX 11 [6]. In AIMP there is the `aimp_projectM` plugin, from which projectK takes the presets and textures folder (`Motor::configurar`) and whose configuration format it keeps.

### 6.3.3 Other visualizers

**AVS** (*Advanced Visualization Studio*, by Nullsoft) composes effects in a chain with an expression language, instead of using MilkDrop's mesh-with-feedback model. It was released in 2005 [3].

**Butterchurn** has reimplemented MilkDrop in WebGL 2, under the MIT license, since 2018 [7]. It shows that the MilkDrop model fits in a browser.

**MilkDrop3** (2023) is a hobbyist version derived from BeatDrop, on Direct3D 9. Its features include capturing any audio source in the system and automatically switching presets by hit detection ("hardcut") [1, 8].

This article did not evaluate any of these visualizers. Table 6.1 summarizes only what could be confirmed.

**Table 6.1.** Related visualizers (data from [1–8]; not measured here).

| Project | License | Graphics | Relationship to projectK |
|---|---|---|---|
| MilkDrop 2 (Geiss) | BSD (2.25c, 2013) | Direct3D 9 | `.milk` format and variable semantics |
| AVS (Nullsoft) | BSD-style (2005) | software (CPU) | Contemporary, a different composition model |
| projectM 4.1.8 | LGPL 2.1 | OpenGL 3.3 core | Library used, with a patch |
| Butterchurn | MIT | WebGL 2 | Web reimplementation |
| MilkDrop3 | 3-clause BSD according to [1]; the repository does not declare a license on GitHub | DirectX (derived from BeatDrop) | Preset switching on hits |
| foo_vis_projectM / foo_vis_milk2 | LGPL 2.1 / not stated | OpenGL / D3D11 | Hosts in another player |

None of the sources consulted documents fault isolation like the one described in 6.3.7. This does not prove that it does not exist: it only says that none was found.

### 6.3.4 Music visualization in the literature

The survey by Lima, dos Santos and Meiguins [9] classifies music visualization proposals along five axes: input features, the musical aspect visualized, the information visualization technique, interaction, and user evaluation. From that scheme, MilkDrop and its descendants are **real-time ambient** visualizers: they turn low-level features (per-band energy, waveform) into motion and color, and do not represent musical structure. Foote [10], by contrast, visualizes the structure of a whole piece with self-similarity matrices. That technique is not causal and does not work in real time.

What matters for projectK is that the survey treats user evaluation as a classification axis of its own: this project does not have one (section 6.8).

### 6.3.5 Onset detection and beat tracking

Scheirer [11] proposed the classic architecture for tempo and beat: a filter bank, per-band envelopes and comb resonators. Bello et al. [12] review onset detection functions, such as spectral flux. Böck and Widmer [13] add a maximum filter (SuperFlux) that suppresses vibrato. Ellis [14] formulates beat tracking as dynamic programming over the onset envelope, with a global tempo. Dixon [15] describes BeatRoot, which maintains multiple hypotheses. Böck, Krebs and Widmer [16] track beats and downbeats with recurrent networks and a Bayesian meter model. madmom [17] and librosa [18] implement many of these methods.

Evaluation uses the metrics compiled by Davies, Degara and Plumbley [19]: F-measure with tolerance, CMLt/AMLt and information gain. Their reference implementation is `mir_eval` [20]. Datasets with public beat annotations include:

- Ballroom, from the comparative study by Gouyon et al. [21];
- SMC, of difficult excerpts [22];
- the Harmonix Set: 912 Western pop tracks with beats, downbeats and segments [23];
- GTZAN [24], with beat annotations by Marchand and Peeters [25].

**projectK versus this literature.** projectM does not track the beat. It exposes relative per-band levels, and presets invent their "hit" with rules such as `above(bass, bass_att*1.25)` (`GUIA_PRESETS.md`). The sync plan (phase 3) proposed a custom detector: spectral flux, autocorrelation, PLL and downbeat. The adversarial review cut it down to a minimal version because of two limits, measured or deduced from the code:

- The 512-point FFT at 44.1 kHz has bins of about 86 Hz, so the kick drum falls into one or two bins.
- **Temporal coverage is incomplete.** AIMP delivers 512 samples per Draw (11.6 ms); at 60 Draws/s the period is 735 samples, so the theoretical maximum is 512/735 ≈ 70 %. The plugin reports 71–74 % because it uses the median interval (15.8–16.3 ms). Discounting the overlap between consecutive captures, the estimated coverage in the simulator is 64–65 % without a freeze (Table 6.4).

The methods in [11–16] assume continuous audio; with gaps of that size, detection of short onsets degrades. The current code does not have that detector: `src/ritmo.cpp` does not exist (Table 6.3).

### 6.3.6 Perception of audiovisual asynchrony

Dixon and Spitz [26] showed that asynchrony is detected sooner when the audio leads than when it lags. Recommendation ITU-R BT.1359-1 [27] sets, for television, a detectability threshold of about +45 ms (sound leading) to −125 ms (sound lagging), and an acceptability threshold of about +90 to −185 ms. Vroomen and Keetels [28] review how this window depends on the type of stimulus and on adaptation.

For a visualizer, the practical consequence is an **asymmetry**. The image comes from the capture that AIMP is playing; if the audio output adds latency (Bluetooth, large buffers), the image **leads** the sound. That is the side of the window that is detected sooner. That is why projectK offers `audio_delay_ms` (0–400 ms), which delays the capture that projectM sees: the render picks the newest capture with `qpc <= ahora − retraso` (`motor.cpp`, `Render::correr`). The README suggests 150–250 ms for Bluetooth. **That value was not measured**: there is no end-to-end latency measurement (6.8).

The thresholds in [27] were defined for television material, not for abstract images generated from music. Using them here is an extrapolation.

### 6.3.7 Robustness and fault isolation

projectK uses Windows structured exception handling (SEH) [29]. `protegido()` wraps 9 sites in `motor.cpp` in `__try/__except`: `projectm_create`, `projectm_opengl_render_frame`, three `projectm_playlist_play_next`, `projectm_playlist_play_previous`, `projectm_playlist_destroy`, `projectm_destroy` and the test fault. It does **not** wrap every call: the initial configuration (`projectm_set_*`), `projectm_playlist_add_path` (which walks the presets folder), `projectm_pcm_add_float`, `projectm_set_window_size`, `projectm_projectk_get_levels` and others, more than 20 in total, run unprotected, and `Render::correr` has no last-resort handler. A hardware exception in those paths would terminate the AIMP process. The filter deliberately lets `EXCEPTION_STACK_OVERFLOW` through, since it cannot be safely recovered from.

The design resembles, on a smaller scale, other ideas from the literature:

- **Nooks** [30] isolates drivers inside the kernel and restarts them.
- **Crash-only software** [31] treats restarting as the normal recovery path.
- Erlang's **"let it crash"** [32] separates work from supervision.
- **Multi-process browsers** [33] isolate each site in its own process.

In projectK, the isolated "process" is just a **thread**. All of OpenGL and projectM live in a dedicated thread. The AIMP thread waits at most 25 ms per frame (`cv_cuadro.wait_for(…25ms…)`). The watchdog is not a separate thread: `Motor::dibujar` itself checks on every Draw whether the render has been busy for more than 10 s (`LIMITE_CONGELADO_MS`; 60 s while starting up and loading the first preset). If so, it declares it frozen, **abandons** it after pinning the DLL in memory (`GET_MODULE_HANDLE_EX_FLAG_PIN`) and starts another.

This isolation does not protect against everything: faults in the unwrapped calls mentioned above, heap corruption, stack overflow, or a video driver that brings down the process or the GPU. The alternative in [33], a separate process, would cover those cases (6.7).

### 6.3.8 Procedural generation

The 96 custom presets (12 genres × 8) are not written by hand. They are generated by Python scripts (`herramientas/presets/gen_*.py`, between 326 and 470 non-empty lines each) on top of a `.milk` emitter (`herramientas/milk.py`). They follow the tradition of procedural texture and motion synthesis [34, 35]: periodic functions, noise and field composition, guided by per-genre parameters.

## 6.4 Results of E6.1: provenance and actual status

**Table 6.2.** Binary provenance (`auditoria.json`).

| Check | Result |
|---|---|
| SHA-256 of `build\aimp_projectK.dll` | `628a2549ef53…59cf90` (1,604,096 bytes) |
| DLL installed in `Plugins\aimp_projectK` | identical (same SHA-256) |
| Sources (`src/*` and patched projectM files) newer than the DLL | none (the newest, `src/ajustes.cpp`, is 14 s older) |
| Strings from the current source in the DLL (8 searched) | 8/8 (e.g. `[audio AIMP]`, `Hilo de render abandonado` ("render thread abandoned"), `presets_projectK` in UTF-16) |
| Patch symbols in the PDB (4) | 4/4 (`projectm_projectk_get_levels`, `projectm_projectk_reloj`, `projectm_target_fbo`, `GetLastLevels`) |
| `patches/projectm_projectK.patch` versus `git diff` of `deps/projectm` | identical; +58/−8 lines; base `v4.1.8` |
| `build_log.txt` | about 22.5 h older than the DLL; cites `ajustes.cpp(129) _wfopen`, which **no longer exists** at that line of the source |

**Table 6.3.** Defects from the sync plan (`docs/PLAN_SINCRONIA.md`, §0), checked against the current code.

| Defect | Summary | Status in the code |
|---|---|---|
| D1/D2 | Stuck-together captures and 576-sample ring | **Resolved**: one capture per frame (`Render::correr`) and `AudioBufferSamples = 512` (patch) |
| D3 | fps limiter using `GetTickCount64` | **Resolved**: fixed slot with QPC; `fps_max=0` by default |
| D4 | `beat_sensitivity` has no effect | **Resolved** in `ProjectM::RenderFrame` (patch), range 0–4 |
| D5 | Presets see a fixed fps=60 | **Resolved**: `medir_fps` reports the measured value, at most once per second |
| D6 | Player events are ignored | **Open**: `SystemNotification` is empty; no `IAIMPServiceMessageDispatcher` |
| D7 | Bands from the left channel only | **Resolved**: `spectrumMono` (patch) |
| D8 | `detach()` without pinning the DLL | **Resolved**: `GET_MODULE_HANDLE_EX_FLAG_PIN` in `detener_hilo` |
| D9 | `preset_duration_modifier` ignored | **Open**: `Ajustes::leer` does not read it |
| D10 | "Previous" is random in shuffle mode | **Open**: still uses `projectm_playlist_play_previous` |
| Phase 3 | Custom beat detector | **Not implemented** (`src/ritmo.cpp` does not exist) |

## 6.5 Results of E6.2: fault isolation

**Table 6.4.** Nine simulator runs (`aislamiento.csv`, `aislamiento_bitacoras.csv`). Range over 3 repetitions per condition.

| Measure | Normal | Crash at frame 120 | Freeze at frame 120 |
|---|---|---|---|
| Host finished without going down | 3/3 | 3/3 | 3/3 |
| Crashes caught / freezes detected | 0 / 0 | 3/3 / 0 | 0 / 3/3 (at 10,031–10,047 ms) |
| Render threads abandoned | 0 | 0 | 1 per run |
| Wait inside Draw, p50 (ms) | 2.1–2.2 | 1.9–2.4 | 2.4–2.6 |
| Wait inside Draw, p95 (ms) | 3.0–3.4 | 2.7–3.6 | **31.6–31.7** |
| Interval between Draws, p50 / p95 (ms) | 15.8 / 30.3–30.5 | 15.8 / 30.3–30.5 | 16.2–16.3 / 31.8–31.9 |
| Audio coverage reported by the plugin | 73–74 % | 73–74 % | 71 % |
| Draws whose capture overlaps the previous one | 17.8–23.4 % | 22.6–25.6 % | 49.8–55.6 % |
| Coverage discounting overlap (`cobertura_con_solape.csv`) | 64.0–65.2 % | 63.7–64.8 % | 45.9–46.8 % |
| Render, ms p50 / max (first 15 s) | 1.7 / 3.2–4.4 | 1.5–1.8 / 4.2–9.3 | no report (the new thread did not reach 15 s) |
| Draws/s according to the plugin | 60.0 | 60.0 | 60.0–60.1 |
| Total wall-clock duration (s) | 22.2 | 22.2 | 22.2 |
| Simulator verdict | OK 3/3 | OK 2/3 (1 "revisar" ("review"), exit code 1 because of that verdict, not because of a crash) | OK 3/3 |
| New lines in the blacklist | 0 | 1 per run | 1 per run |
| Files skipped because of that line | — | 1, 2 and 3 | 2, 1 and 3 |

![Figure 6.1](../figuras/06_espera_draw.png)

**Figure 6.1.** Wait of the host thread inside Draw, p50 and p95 of each repetition. The dashed line marks the 25 ms wait set by the code and the dotted line the Draw period at 60/s.

**Reading the data.**

1. **The host survived in every case.** The crash is caught at `motor.cpp:526` (code 0xC0000005): the log gives the function and the line thanks to the PDB. Note that the injected fault happens *inside* a call to `protegido()`, so the test confirms the handler and the restart, not that every path is covered (6.3.7). The render restarts on the next request. The freeze is detected at 10 s, the thread is abandoned and a new one is created.
2. **The wait stays bounded, but the real cap is around 32 ms, not 25.** With the render frozen, each Draw waits the 25 ms of `wait_for`, and in addition an overhead of about 6–7 ms shows up in the p95. Its origin was not isolated. The measured wait runs from entry into `Motor::dibujar` (before taking `mtx_`) until after `StretchDIBits` and `pintar_textos`, so it includes more than the `wait_for`. The candidates are timer granularity, image stretching, text drawing and machine load. The simulator calls `timeBeginPeriod(1)`, but the intervals between Draws (p50 of 15.8 ms and p95 of 30.3 ms in the normal condition) stay close to 1 and 2 times the default Windows tick (15.6 ms); that is consistent with the 1 ms resolution not being in effect, but it was not verified. If each Draw takes about 31 ms during the freeze, the Draw rate cannot exceed about 32/s.
3. **The aggregate figures hide that drop.** The simulator schedules Draws at absolute times (`siguiente = (f+1)/fps`) and, when it is behind, chains them without sleeping to catch up with the schedule. That is why the plugin reports 60 Draws/s, the total duration is the same in all three conditions (22.2 s) and the p50 wait does not change: the slow Draws are fewer than half of the 900 in the 15 s window. E6.2 does not record the duration of each Draw, but the catch-up burst leaves a footprint in the log: the chained Draws arrive less than 11.6 ms after the previous one and their capture overlaps the previous one. With a freeze, 49.8–55.6 % of Draws had an overlapping capture (mean overlap of 314–338 samples), versus 17.8–25.6 % (157–186 samples) without one, and the p5 of the interval dropped to 1.0–1.6 ms. Real AIMP does not catch up on frames, so it would see the drop. This is discussed in lesson L3.
4. **The "revisar" ("review") verdict (crash, repetition 1) is a simulator false positive.** The heuristic in `simulador.cpp` flags SOSPECHOSO ("suspicious") if the final capture has less than 5 % non-black pixels. After the restart, the next preset was black at that instant (0.0 %), but the image was changing (difference 0.337) and the log records no additional fault.
5. **The blacklist picks the wrong culprit in every injected fault.** In the 6 runs with a fault, the preset that was active was recorded, innocent by construction:
   - crash: `Geiss - Color Pox (Acid Impression Mix)`, `Rovastar - Future Speakers` and `Rovastar & Idiot24-7 - Balk Acid`;
   - freeze: `Aderrasi - Candy Avian`, one of our own presets (`projectK - Ambient - Respiracion Polar`) and `Rovastar - Halcyon Dreams 3`.

   Since the list compares lowercase file names (`nombre_preset`), a single line removed up to **3 files**: the classic corpus has 1910 files but only 1283 distinct names (`auditoria.json`).

## 6.6 Engineering lessons

**L1. A build that "passed" does not prove the binary is the right one.** The repository's `build_log.txt` ends with `LISTO: build\Release\aimp_projectK.dll` ("DONE"), but it is from an earlier build: about 22.5 h older than the DLL, and it cites a warning from a line of code that has since changed (Table 6.2). In a project where a dependency's patch lives outside the tree (`patches/`), there are three ways for what is tested not to be what was written:

- one patch was applied and another was compiled;
- an old DLL was installed;
- an old log was trusted.

The cheap verification used here has four steps: compare the hash of the compiled binary with the installed one, check that no source is newer than the binary, search for strings from the current source in the binary, and compare the patch with `git diff` of the dependency. It is the same concern as Thompson's [36] and that of reproducible builds [37], on a small scale.

**L2. Plan documents contain errors; they must be checked against the code.** The plan itself corrected line citations from earlier reports that "did not match the code". The adversarial review found five more technical errors:

- the FFT reads the 480 **oldest** samples in the ring, not the newest;
- D2 was framed incorrectly;
- the function `projectm_pcm_get_…` does not exist;
- the double PBO **adds** a frame of latency instead of removing it;
- the crossfade's "property 11" was ambiguous.

At least one of them, the PBO one, would have made synchronization worse, which is the goal of the project. The practice that worked was a second, independent analysis that only accepts claims backed by a file and line.

**L3. Every test bench has a bias; name it.** This project has three instruments, and each measures something different from real AIMP:

- *The simulator with continuous audio hid D1.* The plan says so explicitly: it generated contiguous captures and "does not show D1". Today the default mode takes the "real-time" capture, with gaps like AIMP, and `--continuo` is optional.
- *The simulator catches up on late Draws* (6.5, point 3). Average rates and total duration are useless for detecting stalls. The per-Draw distribution is needed. The same bias inflates the plugin's "estimated coverage", which does not discount the overlap between captures.
- *The test harness feeds 735 contiguous samples per frame with a fixed 60 fps clock* (`probador.cpp`). That does not reproduce the 71–74 % coverage or the irregular Draw rate. Its "reaction" metric is the better of two correlations between the image and **projectM's** `bass`. It measures whether the image follows projectM's detector, not whether it follows the real beats. It is circular with respect to musical truth.
- *A single test tempo (124 BPM) as the acceptance criterion* (`validar.py`: reaction ≥ 0.35) invites optimizing for the criterion [Goodhart]. All 96 custom presets pass it (96/96 in the final validation), but there is no evidence of how they behave at other tempos or with real music.
- *Concurrent measurements.* E6.2 ran with at least four unrelated experiments in parallel. The interval between Draws had a p95 of about 30 ms even in the normal condition, twice the nominal period.

**L4. Isolate host faults in layers, and know which layer covers what.** projectK has five layers:

1. SEH around the main projectM calls (9 sites, not all of them: 6.3.7);
2. a dedicated thread with a bounded wait;
3. a watchdog that detects freezes;
4. abandoning the thread with the DLL pinned;
5. a retry cap (`max_crashes=5`) before giving up and showing a message.

E6.2 confirms layers 1–4 with faults injected at a protected site. What they do not cover: the more than 20 projectM calls outside `protegido()`, stack overflow (deliberately excluded from the filter), memory corruption that does not trigger immediately, and a driver that brings down the process. Abandoning a thread also leaks its GL context and its memory: it is a conscious decision to "prefer leaks to hangs".

**L5. Assigning blame is harder than catching the fault.** The blacklist blames the active preset, and in E6.2 it was wrong 6 out of 6 times, because the faults were injected. With real driver faults, such as a GPU hiccup or a TDR reset, the same would happen. Because it works by name, each mistake is multiplied by the number of copies of the preset. Cheap mitigations:

- record the cause with a counter and require two faults before banning;
- ban by path rather than by name;
- do not write to the blacklist when the fault is injected.

For now, the list is a text file the user can edit (README).

> **Update.** After this article, L4 and L5 were fixed. An outer SEH net now covers the whole render thread, recovery is protected and idempotent, and blame falls on the preset that was being loaded or drawn (with a notice before loading, a published phase and soft cut). The blacklist uses relative keys and requires two faults, except for a freeze while loading, and does not record injected faults. Details and verification (23/23) are in addendum §1.9 of article 1. One more lesson from that work: the two independent reviews found 18 defects in the fixes themselves, including two that could close AIMP. **A robustness fix gets reviewed too.**

**L6. A setting that does nothing is an interface defect.** `beat_sensitivity` appeared in the configuration and projectM stored it without ever using it (D4). The patch makes it take effect with `x = 1 + (x−1)·s` and a cap of 4, but with a side effect that the review detected: it also changes `vol` and, with it, the hard-cut trigger.

**L7. Passing the metrics is not the same as being accepted.** The first version of the custom presets, figurative, with scenes and objects, was rejected by the user because it "looked too AI", and it was redone in an abstract style. No automatic metric (brightness, motion, reaction) encodes that judgment. It is a direct argument in favor of the user study (6.7).

**L8. What the plan promises and what the code does drift apart over time.** Three of the defects D1–D10 are still open (D6, D9, D10) and phase 3 does not exist (Table 6.3). The only reliable way to know the status was to check it in the code. That is why E6.1 does it with a repeatable script.

## 6.7 Future work

**F1. Test with real annotated music.** Feed the simulator (or an instrumented host) with audio from datasets with public annotations: Ballroom [21], SMC [22], GTZAN with the annotations from [25], and the Harmonix Set [23], whose annotations are distributed. Record `bass` per frame (`debug_audio=2` already writes `niveles.csv`) and measure:

- (a) the F-measure of the "hits" fired by a preset of the `above(bass, bass_att·1,25)` kind against the annotated beats, with `mir_eval` [20] and its ±70 ms tolerance;
- (b) the mean offset and its spread, by cross-correlation between the `bass` envelope and an impulse train at the beats;
- (c) the effect of incomplete coverage, comparing "real-time" captures with `--continuo`.

That way the reaction metric would stop being circular (L3).

**F2. A perceptual synchrony metric.** Measure end-to-end latency in hardware: a photodiode on the screen and a microphone or a tap on the audio output, with a click track and a preset that flashes with `bass`. Then express the offset within the asymmetric window of [27, 28], not in absolute milliseconds: "within the undetectable zone" versus "detectable, but acceptable". The default value of `audio_delay_ms` should come from that measurement, not from a generic recommendation for Bluetooth.

**F3. A user study.** It would have three parts:

- (a) blind pairwise comparison of the original `aimp_projectM` plugin against projectK with the same tracks;
- (b) the same track with controlled offsets (for example, from −200 to +200 ms in steps of 40 ms), to estimate the point of subjective simultaneity with this kind of abstract content;
- (c) an aesthetic rating of the custom presets against the classic ones and against the rejected figurative version (L7).

User evaluation is one of the axes along which [9] classifies work in the field.

**F4. Explicit tempo detection for presets.** This is the minimal version the review recommended: bass onset with a time-domain low-pass filter, tempo by autocorrelation, a PLL and the beat phase. It would be exposed to presets as new variables, for example `beat_phase` and `bpm`, through a patch. There are two prerequisites first:

- measure coverage in real AIMP, discounting overlap. If it resembles the simulator's 64–65 %, it is worth evaluating WASAPI *loopback* capture;
- apply the same `audio_delay_ms` to the detector and to projectM.

Presets that use the new variables would no longer be compatible with MilkDrop; they would have to be marked.

**F5. Process-level isolation.** The render would run in a child process that shares the image through shared memory, as in [33]. It would cover stack overflow, memory corruption and drivers that bring down the process (L4). The cost would be one more copy per frame and managing the process.

**F6. Automatic provenance and real faults.** Regenerate `build_log.txt` on every build and store the hash of the patch and of the binary next to the DLL (L1). D6, D9 and D10 also need to be closed (the blame assignment from L5 has already been fixed: §1.9).

## 6.8 Limitations and threats to validity

- **Real AIMP was not used.** E6.2 uses the simulator. Its core returns `E_NOINTERFACE` to almost everything and its Draw rate catches up on delays (6.5). Neither the real coverage, nor AIMP's Draw rate, nor the audio output latency were measured.
- **There was concurrent load.** Other experiments in the series were running in parallel (6.2). The times in Table 6.4 are bounds under load and should not be compared with those of other articles without taking this into account.
- **The faults are synthetic.** The injected faults occur in our own code (`motor.cpp:524-526`), not inside the video driver or projectM. A real fault inside the driver can leave the GL context in a state that the test does not reproduce.
- **Neither latency nor perception was measured.** There are no latency measurements and no perceptual data. The claims in 6.3.6 come from the literature, with the extrapolation already noted.
- **Pattern-based auditing is fragile.** E6.1 decides the status of D1–D10 with regular expressions. A refactoring could produce false positives or negatives; the D1/D2 rule, for example, partly looks for a comment ("Elegir UNA captura", "Pick ONE capture"). The rules are in the script, so they can be reviewed. The reviewer did confirm D6 (`plugin.cpp:130`), D9 (`ajustes.cpp` does not read `preset_duration_modifier`) and D10 (`motor.cpp:386`) by hand.
- **The overlap count is a heuristic.** `medicion.cpp` declares a capture overlapping if its correlation with a segment of the previous one exceeds 0.995. With the simulator's synthetic, periodic signal there can be spurious matches; that is why the corrected coverage is an estimate, and the robust part is the difference between conditions.
- **Partial repetition.** The reviewer repeated E6.2 only once per condition. Survival, caught crash, detected freeze (10,015 ms) and the p95 wait with a freeze (31.7 ms) were reproduced; the p95 wait in the normal condition came out at 5.7 ms, outside the 3.0–3.4 ms range of Table 6.4, which confirms that absolute times depend on load. The blacklist again blamed innocent presets (`Unchained - Beat Demo 1-0`, 3 files skipped; `Rovastar & Geiss - Octotrip`, 2 files).
- **The literature review is limited.** It is based on sources confirmed by search and on prior knowledge. Table 6.1 does not compare the robustness of the other visualizers because it was not measured.

## 6.9 Conclusions

projectK inherits a mature visual model from MilkDrop and projectM, and its contribution lies elsewhere: in **isolating host faults**, which E6.2 confirms (9/9 runs without a crash, plus 3/3 in the repetition; crashes caught, freezes detected within 10 s and a per-Draw wait bounded at about 32 ms), with one caveat: SEH covers 9 sites and not every projectM call; and in concrete fixes to audio delivery (6 of 10 defects resolved). The main lessons are methodological. Verify the binary, not the log. Check plans against the code. Name the bias of each test bench: the simulator that catches up on Draws, the circular test harness, the single-tempo criterion. And do not confuse "passes the metrics" with "the person using it likes it". The most valuable next step is to measure against real annotated music and against human perception (F1–F3), before building a beat detector (F4).

## References

[1] "MilkDrop". Wikipedia (accessed December 2026). https://en.wikipedia.org/wiki/MilkDrop
[2] R. Geiss. *Geisswerks: MilkDrop*. https://geisswerks.com/milkdrop ; 2.25c code: https://sourceforge.net/projects/milkdrop2/files
[3] "Advanced Visualization Studio". Wikipedia; community repository `vis_avs` (BSD-3): https://github.com/grandchild/vis_avs
[4] projectM Team. *projectM: cross-platform Milkdrop-compatible music visualizer*, v4.1.8, LGPL 2.1. https://github.com/projectM-visualizer/projectm
[5] *foo_vis_projectM*, foobar2000 component (LGPL 2.1). https://www.foobar2000.org/components/view/foo_vis_projectM ; code: https://github.com/djdron/foo_vis_projectM
[6] *foo_vis_milk2: MilkDrop 2 Visualisation*, foobar2000 component. https://www.foobar2000.org/components/view/foo_vis_milk2
[7] J. Berg. *Butterchurn: a WebGL implementation of the Milkdrop Visualizer*, MIT. https://github.com/jberg/butterchurn
[8] MilkDrop2077. *MilkDrop3*. https://github.com/milkdrop2077/MilkDrop3
[9] H. B. Lima, C. G. R. dos Santos, B. S. Meiguins. "A Survey of Music Visualization Techniques". *ACM Computing Surveys* 54(7), art. 143, 2022 (online since 2021). doi:10.1145/3461835
[10] J. Foote. "Visualizing music and audio using self-similarity". *Proc. ACM Multimedia*, 1999.
[11] E. D. Scheirer. "Tempo and beat analysis of acoustic musical signals". *J. Acoust. Soc. Am.* 103(1):588–601, 1998.
[12] J. P. Bello, L. Daudet, S. Abdallah, C. Duxbury, M. Davies, M. B. Sandler. "A tutorial on onset detection in music signals". *IEEE Trans. Speech and Audio Processing* 13(5):1035–1047, 2005.
[13] S. Böck, G. Widmer. "Maximum filter vibrato suppression for onset detection". *Proc. DAFx*, 2013.
[14] D. P. W. Ellis. "Beat tracking by dynamic programming". *J. New Music Research* 36(1):51–60, 2007.
[15] S. Dixon. "Evaluation of the audio beat tracking system BeatRoot". *J. New Music Research* 36(1):39–50, 2007.
[16] S. Böck, F. Krebs, G. Widmer. "Joint beat and downbeat tracking with recurrent neural networks". *Proc. ISMIR*, 2016.
[17] S. Böck, F. Korzeniowski, J. Schlüter, F. Krebs, G. Widmer. "madmom: a new Python audio and music signal processing library". *Proc. ACM Multimedia*, 2016.
[18] B. McFee et al. "librosa: Audio and music signal analysis in Python". *Proc. SciPy*, 2015.
[19] M. E. P. Davies, N. Degara, M. D. Plumbley. "Evaluation methods for musical audio beat tracking algorithms". Technical report C4DM-TR-09-06, Queen Mary University of London, 2009.
[20] C. Raffel et al. "mir_eval: a transparent implementation of common MIR metrics". *Proc. ISMIR*, 2014.
[21] F. Gouyon, A. Klapuri, S. Dixon, M. Alonso, G. Tzanetakis, C. Uhle, P. Cano. "An experimental comparison of audio tempo induction algorithms". *IEEE Trans. Audio, Speech, and Language Processing* 14(5):1832–1844, 2006.
[22] A. Holzapfel, M. E. P. Davies, J. R. Zapata, J. L. Oliveira, F. Gouyon. "Selective sampling for beat tracking evaluation". *IEEE Trans. Audio, Speech, and Language Processing* 20(9):2539–2548, 2012.
[23] O. Nieto, M. McCallum, M. E. P. Davies, A. Robertson, A. Stark, E. Egozy. "The Harmonix Set: Beats, downbeats, and functional segment annotations of Western popular music". *Proc. ISMIR*, 565–572, 2019.
[24] G. Tzanetakis, P. Cook. "Musical genre classification of audio signals". *IEEE Trans. Speech and Audio Processing* 10(5):293–302, 2002.
[25] U. Marchand, G. Peeters. "Swing ratio estimation". *Proc. DAFx*, 2015.
[26] N. F. Dixon, L. Spitz. "The detection of auditory visual desynchrony". *Perception* 9(6):719–721, 1980.
[27] ITU-R. *Recommendation BT.1359-1: Relative timing of sound and vision for broadcasting*, 1998.
[28] J. Vroomen, M. Keetels. "Perception of intersensory synchrony: a tutorial review". *Attention, Perception, & Psychophysics* 72(4):871–884, 2010.
[29] M. Pietrek. "A crash course on the depths of Win32 structured exception handling". *Microsoft Systems Journal*, January 1997.
[30] M. M. Swift, B. N. Bershad, H. M. Levy. "Improving the reliability of commodity operating systems". *Proc. SOSP*, 2003.
[31] G. Candea, A. Fox. "Crash-only software". *Proc. HotOS IX*, 2003.
[32] J. Armstrong. *Making reliable distributed systems in the presence of software errors*. PhD thesis, KTH, 2003.
[33] C. Reis, S. D. Gribble. "Isolating web programs in modern browser architectures". *Proc. EuroSys*, 2009.
[34] K. Perlin. "An image synthesizer". *Proc. SIGGRAPH*, 1985.
[35] D. S. Ebert, F. K. Musgrave, D. Peachey, K. Perlin, S. Worley. *Texturing and Modeling: A Procedural Approach*, 3rd ed. Morgan Kaufmann, 2003.
[36] K. Thompson. "Reflections on trusting trust". *Communications of the ACM* 27(8):761–763, 1984.
[37] C. Lamb, S. Zacchiroli. "Reproducible builds: Increasing the integrity of software supply chains". *IEEE Software* 39(2):62–70, 2022.

[Goodhart] Used in the colloquial sense of "Goodhart's law": when a measure becomes a target, it ceases to be a good measure. No specific primary source is cited.

---

*Files for this article:* `investigacion/e6_relacionado/` (`auditoria_binario.py`, `auditoria.json`, `aislamiento_fallas.py`, `aislamiento.csv`, `resumir_bitacoras.py`, `aislamiento_bitacoras.csv`, `cobertura_con_solape.py`, `cobertura_con_solape.csv`, `figura_aislamiento.py`; reviewer repetition: `aislamiento_revision.csv`, `aislamiento_bitacoras_revision.csv`) and `docs/articulos/figuras/06_espera_draw.png`.
