# 1. Fault-tolerant architecture for an in-process visualization plugin: how projectK avoids crashing or hanging AIMP

*Translated from the Spanish original: [01_arquitectura_tolerante_a_fallas.md](../01_arquitectura_tolerante_a_fallas.md).*

**Abstract.** projectK is a visualization plugin for AIMP that is loaded as a DLL inside the player's process and draws MilkDrop presets with libprojectM 4.1.8 on OpenGL. A defective preset or a stuck video driver must never be able to close or freeze AIMP. This article describes the architecture that provides that guarantee: a dedicated render thread with a hidden WGL window and per-thread context/FBO, a 25 ms per-frame wait budget in `Draw`, SEH-protected execution, a freeze watchdog that abandons the thread and creates it anew, an automatic blacklist, and a symbol-resolving log. We then measure it by injecting faults with an instrumented host that mimics AIMP and records every call to `Draw` (21 runs: 12 with the host, from 13 to 45 s, and 9 with `simulador.exe`, of 30 s; plus an independent replication of 4 scenarios). In normal operation, `Draw` blocks the host for a median of 1.9–2.1 ms (p99 3.2–5.5 ms; max 8–26 ms); while the render starts up (0.3–0.6 s) every `Draw` exhausts its wait and takes about 29 ms (max 41 ms). Under an injected crash (`EXCEPTION_ACCESS_VIOLATION`), the image recovers in 203–248 ms and 6–7 frames are lost; the longest `Draw` takes 34–41 ms. Under an injected freeze (`Sleep(INFINITE)` on the render thread), the watchdog detects it at 10,015 ms and the image returns at 10.25–10.29 s. During that span AIMP is never blocked for more than 50.7–52.5 ms per call, although its `Draw` rate drops from 60 to 31.8 per second. The main weakness we found: if the render is frozen when AIMP calls `Finalize`, AIMP's thread blocks for 5.01 s in all three repetitions. We also measured that the blacklist, because it uses only the file name, discards up to 3 files at once per fault, because 1120 of the 1910 classic presets share their name with another one.

---

## 1.1 Problem

AIMP loads visualization plugins as DLLs into its own process and calls `IAIMPExtensionEmbeddedVisualization::Draw(HDC, datos)` about 60 times per second so the plugin paints on a GDI canvas. Whatever the plugin does in that call happens on AIMP's thread and with its memory. The original `aimp_projectM` plugin follows the direct design: it creates the OpenGL context, compiles the preset and draws inside `Draw`. In that design, any fault in projectM, in the presets (thousands of `.milk` files written by third parties since 2001, with equations and HLSL shaders translated to GLSL) or in the video driver becomes an AIMP fault: an invalid access closes the player and the music stops, and a driver that does not return freezes the interface.

projectK's number-one requirement is to **never crash or hang AIMP**. We make it operational as follows:

- **R1 (no crash).** No hardware exception originating in projectM, in a preset or in the driver terminates the process.
- **R2 (no hang).** No call from AIMP to the plugin (`Draw`, `Click`, `Initialize`, `Finalize`) blocks its thread for more than a bounded budget. This article measures what that budget is in practice.
- **R3 (recover).** After a fault, the visualization comes back on its own, without restarting AIMP, and the cause does not repeat.
- **R4 (diagnose).** A record is kept of which preset failed, where (module+offset and, if a PDB is available, function and line) and when.

## 1.2 Fault model

We use the taxonomy of Avižienis et al. [1]: the *fault* is the cause (a preset or a driver), the *error* is the incorrect state, and the *failure* is what the user sees. What we aim for is that no render fault becomes an AIMP failure. We consider four classes:

| Class | Typical example | How it manifests | projectK mechanism |
|---|---|---|---|
| F1. Crash in the render | Invalid access or integer division by zero inside projectM or the driver while drawing or loading a preset | Synchronous SEH exception on the render thread | `protegido()` (SEH) → `manejar_crash()` → blacklist + render restart |
| F2. Hang | Infinite loop in the driver, a shader the driver's compiler never finishes, a GPU wait that never returns | The render thread does not return from a call | Watchdog in `Draw` (10 s; 60 s during startup) → thread abandonment + new thread + blacklist |
| F3. Preset that does not load | Invalid syntax, shader that does not compile, internal C++ exception in projectM | projectM reports it via the `preset_switch_failed` callback | `al_fallar()` → blacklist; the playlist retries with another one (up to 10) |
| F4. Unsupported environment | No OpenGL 3.3, no presets | `iniciar()` fails, or `cargar_playlist()` finds 0 presets | `rendido_ = true`: message on the canvas with GDI; no retry loop |

How frequent are they in practice? We ran `build\probador.exe` over a deterministic sample of 382 classic presets (1 out of every 5 of the 1910 shipped with the projectM plugin) at 640×360 (§1.4.3). Result: 381 load and draw, **1 does not load** (projectM reports "Unknown exception" through the callback, i.e. F3) and **0 crash** while loading or drawing. This is consistent with a real user's persistent blacklist filling up slowly. It also shows that we cannot wait to observe F1 and F2 "in the wild" to validate the mechanisms: they have to be injected.

## 1.3 Architecture

### 1.3.1 Thread separation and wait budget

Everything that touches OpenGL or projectM lives in a `Render` class that runs entirely on its own thread (`src/motor.cpp`, `Render::correr`). The AIMP side (`Motor::dibujar`) only does four things:

1. Stores the audio capture (512 samples per channel) with its QPC timestamp in a 64-slot ring buffer.
2. Publishes a *request* (width, height, mouse action) and wakes the render with a condition variable.
3. **Waits at most 25 ms** for the render to serve that request (`cv_cuadro.wait_for(..., 25ms)`).
4. Copies the last published frame, new or not, to AIMP's `HDC` with `StretchDIBits` and paints the text overlays.

The render takes the request, picks a capture, draws with `projectm_opengl_render_frame` into its own FBO, reads the pixels with `glReadPixels` and publishes them by swapping buffers (`px.swap`) under the mutex. The only shared state is the `Compartido` structure, which both threads point to with a `shared_ptr`. Thus, an abandoned thread keeps its own copy alive and never writes into the new thread's copy.

We chose to wait 25 ms instead of always returning the previous frame so as not to add a frame of audio-visual latency in the normal case: if the render takes less than that, AIMP receives the frame corresponding to the capture it has just delivered. The consequence, which we measure in §1.5.1, is that in normal operation **`Draw` takes roughly as long as the render does**, up to a nominal cap of 25 ms plus the copy (in practice, about 29 ms with peaks of up to 41 ms on our host, §1.5.1). Isolation does not make `Draw` free; what it does is put a ceiling on it.

### 1.3.2 Hidden WGL window, message pumping and per-thread context/FBO

On Windows, an OpenGL context needs a window `HDC` with a pixel format, and the `HDC` of AIMP's canvas is not suitable for that. So the render creates a 16×16 `WS_POPUP` window that is never shown (class `projectK_GL`, `CS_OWNDC`) and a 3.3 core context with `wglCreateContextAttribsARB`. The whole image is drawn into a `GL_RGBA8` renderbuffer of the requested size.

There are two non-obvious details:

- **The window belongs to the render thread, so that thread has to service its messages.** If it does not, another program that sends a synchronous message to all top-level windows (for example a `SendMessage(HWND_BROADCAST, …)` after a settings change) would be left waiting. That is why the render loop drains the queue with `PeekMessage/DispatchMessage` on every iteration, and the wait for work is capped at 50 ms even when there are no requests.
- **The target FBO is a `thread_local` variable inside projectM** (`projectm_target_fbo`, added by `patches/projectm_projectK.patch`). projectM 4.1.8 draws to framebuffer 0. The patch redirects it to an FBO chosen by the plugin, and since the variable is per-thread, an abandoned thread that someday wakes up cannot redirect the new thread's drawing. We apply the same criterion to the address of the last exception (`g_dir_crash`).

### 1.3.3 Protected execution (SEH)

Every entry into projectM that can fail (`projectm_create`, `play_next/previous`, `render_frame`, `playlist_destroy`, `projectm_destroy`) goes through `protegido(f, ctx, &codigo)` ("protected"), a function with `__try/__except` and no objects with destructors in its frame, as MSVC requires [2][3]. The filter saves the exception code and address and returns `EXCEPTION_EXECUTE_HANDLER` for everything, **except `EXCEPTION_STACK_OVERFLOW`**: after a stack overflow the guard page has already been consumed, and continuing on that thread without restoring it would turn the next overflow into a silent termination. projectK prefers not to pretend it can recover from that (see §1.7).

When it catches an exception, `manejar_crash()` ("handle crash") follows five steps:

1. Records the active preset in the blacklist.
2. Writes the code, the module+offset and, if symbols are available, the function and line to the log (§1.3.6).
3. **Destroys all projectM and OpenGL state** (`destruir(true)`): playlist, instance, FBO, context, `HDC` and window. If the context can no longer be made current, the projectM instance is abandoned without freeing it, because freeing it without a context would make the driver fail.
4. On the next request, `producir()` recreates everything from scratch.
5. Counts "consecutive" crashes (less than 20 s apart). On reaching `max_crashes` (5 by default) it stops trying and paints a message with GDI.

Restarting everything instead of "continuing" is the idea behind *microreboot* [4] and *crash-only* software [5]: after an invalid access, the internal state of projectM and of the GL context cannot be trusted, and recreating it is cheap (§1.5.2).

### 1.3.4 Freeze watchdog and thread abandonment

SEH does not help against a hang: the thread never returns. For that case, the render writes into a `std::atomic<ULONGLONG> ocupado_desde` ("busy since") the time (`GetTickCount64`) at which each frame starts, and sets it to 0 when it finishes. Every `Draw` compares that value with the clock. If more than `LIMITE_CONGELADO_MS = 10000` ms have passed, the watchdog follows these steps:

1. Records the active preset in the blacklist ("congeló el render", i.e. "froze the render").
2. Calls `detener_hilo(0)` ("stop thread"): sets `salir` ("exit"), wakes the thread and waits 0 ms.
3. Since the thread does not finish, it **pins the DLL in memory** with `GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_PIN, …)` and calls `detach` on the `std::thread`.
4. Creates a new `Compartido` and a new thread and shows a notice.

The startup grace period is implemented with `ocupado_desde = ahora + 50 000` while `listo_` ("ready") is false, which gives 60 s instead of 10. That way, enumerating thousands of presets on a slow disk and compiling the first one is not mistaken for a hang. Freeze restarts are counted separately and have the same `max_crashes` cap.

**Why the thread is not killed.** `TerminateThread` does not release the critical sections owned by the thread, does not release the heap lock if the thread was allocating memory, does not run the `DLL_THREAD_DETACH` notifications, and can leave kernel32's state in the process inconsistent; Microsoft's own documentation reserves it for extreme cases [6]. A thread stuck inside an OpenGL ICD is, almost by definition, in one of those situations: inside the driver, holding internal driver locks and probably with half-allocated memory. Killing it risks a *deadlock* of the entire process the next time any AIMP thread allocates memory or enters the driver, a worse failure than a frozen visualization. What projectK does is **ask the thread to exit, stop waiting for it, and isolate it**:

- It does not share frame state with the new thread: its `Compartido` is a different one, and its FBO and crash address are `thread_local`. It does share two mutex-protected objects: the `ListaNegra` (blacklist; the `shared_ptr` travels in its copy of `Config`) and the global log (see residual risks in §1.6).
- The pinned DLL prevents a `FreeLibrary` from AIMP from unmapping code the thread is still executing, which would close the process as soon as the thread woke up.
- If the driver ever returns, the thread finishes its frame, finds `salir == true` and destroys itself cleanly with its own context.

The price is a bounded leak per abandonment: a GL context, a projectM instance, the window and the thread's stack. At the system level, Windows applies the same philosophy with TDR (*Timeout Detection and Recovery*): if the GPU does not respond within a deadline (2 s by default), the system resets the driver instead of hanging the desktop [7].

### 1.3.5 Automatic blacklist

`ListaNegra` is a text file (`%APPDATA%\AIMP\aimp_projectK\lista_negra.txt`, one `nombre<TAB>motivo` line, i.e. name and reason) that is read during configuration and consulted when building the playlist: the recorded presets are removed before the first frame. Entries are added in four cases: crash (F1), freeze (F2), failure to load (F3) and user discard with Ctrl+click. The key is **the file name in lowercase, without the path** (`nombre_preset()` in `src/ajustes.cpp`). This lets the list survive presets being moved to another folder. Its side effect is quantified in §1.5.4.

### 1.3.6 Symbol-resolving log

The log (`bitacora.txt`, which is reset when it exceeds 1 MB) receives one line per event. For crashes, `describir_direccion()` ("describe address") resolves the exception address with `GetModuleHandleEx(FROM_ADDRESS)` → `module+0xOFFSET` and, if dbghelp finds the PDB, with `SymFromAddr` + `SymGetLineFromAddr64` → function and `file:line`. Calls to dbghelp are serialized with a mutex because that library is not thread-safe [8]. In our runs, the line produced by the injected crash was:

```
CRASH atrapado (0xC0000005) al dibujar (prueba) en aimp_projectK.dll+0x6270
<lambda_…>::<lambda_invoker_cdecl> (motor.cpp:526). Preset: …\Aderrasi - Contortion.milk
```

(That is: "CRASH caught (0xC0000005) while drawing (test) in aimp_projectK.dll+0x6270".) In other words, resolution with the PDB works down to the exact line of the injection. For crashes inside the driver only `nvoglv64.dll+0x…` or equivalent is obtained, because vendors do not publish symbols.

## 1.4 Method

### 1.4.1 Instrumented host

`build\simulador.exe` (`test/simulador.cpp`) mimics AIMP, but it only reports whether the final image "moves"; it does not record how long each `Draw` takes. Since we could neither modify nor recompile the code, we wrote a second host in Python with `ctypes`, `investigacion/e1_robustez/anfitrion.py`, which does the following:

- Implements the minimal vtables of `IAIMPCore` and `IAIMPString`.
- Loads **the same binary** `aimp_projectK.dll` and calls `AIMPPluginGetHeader → Initialize → RegisterExtension`.
- Calls `Draw` serially at 60 Hz, from its main thread, with synthetic audio (kick drum and hi-hat at 120 BPM, like the simulator) on a 640×360 DIB.
- For each call it records the duration with `perf_counter_ns` and the CRC32 of the canvas after the call.

The CRC distinguishes whether AIMP received a new image or the previous one. We call a **stall** an interval of more than 150 ms between CRC changes; two stalls less than 300 ms apart are merged into one, because the text notice the plugin paints produces an isolated change in the middle. **Lost frames** are the `Draw` calls within the stall. **Recovery** is the end of the main stall.

### 1.4.2 Scenarios and injection

Faults are injected with the test hooks the DLL already includes (`Render::producir`):

- `PROJECTK_PRUEBA_CRASH=N` writes to the null address, inside `protegido`, on render frame N.
- `PROJECTK_PRUEBA_CONGELAR=N` calls `Sleep(INFINITE)` on frame N.

Each run is a new process with a clean profile (empty blacklist), the factory configuration (`aimp_projectK.cfg`, `debug_audio=0`) and the 1910 classic presets plus the 96 custom ones. In total, 2006 presets in random order.

| Scenario | Variables | Duration | Reps |
|---|---|---|---|
| normal | — | 40 s | 3 |
| crash | `PROJECTK_PRUEBA_CRASH=900` | 40 s | 3 |
| congelar (freeze) | `PROJECTK_PRUEBA_CONGELAR=900` | 45 s | 3 |
| congelar_fin (freeze then finalize) | `PROJECTK_PRUEBA_CONGELAR=600`; `Finalize` 3 s after the image stops | until `Finalize` | 3 |
| sim_normal / sim_crash / sim_congelar | `simulador.exe … --segundos 30`, with `CRASH`/`CONGELAR=300` | 30 s + 2 s | 3 each |

Commands, from the repository root:

```
python investigacion/e1_robustez/correr.py --trabajo <carpeta_temporal> --reps 3
python investigacion/e1_robustez/analizar.py --trabajo <carpeta_temporal>
```

`correr.py` builds a test `Plugins\aimp_projectK` with a copy of the DLL and PDB from `build\` and junctions (`mklink /J`) to the presets and textures of the installed projectM plugin. Per-run results are in `investigacion/e1_robustez/resumen_corridas.csv` and `resumen.json`, with the log events stripped of personal paths.

### 1.4.3 Render cost (input for the naive design)

To estimate how long `Draw` would block in a design that drew on AIMP's thread, we ran `probador.exe` over the sample of 382 presets (`--segundos 1.5 --ancho 640 --alto 360`; simulated clock; two audio conditions, "ritmo" (rhythm) and "calma" (calm), of 1.5 s each; it discards the first second of each condition, where loading and compilation fall, and reports the mean of `render_frame + glReadPixels` over the remaining 0.5 s; per preset we take the larger of the two means) and summarized it with `python investigacion/e1_robustez/modelo_de_fallas.py --jsonl …` → `modelo_de_fallas.json`.

**Machine:** Windows 11 Pro 26200, Python 3.14.7. The runs were done serially, with no other heavy processes from this experiment running in parallel.

### 1.4.4 Independent replication

A reviewer repeated, in a separate batch and on the same machine, one run each of `normal`, `crash`, `congelar` and `congelar_fin` (`correr.py --reps 1 --solo anfitrion --escenarios normal,crash,congelar,congelar_fin`) and summarized it with `python investigacion/e1_robustez/replicacion.py --trabajo <carpeta>` → `replicacion_revision.json`, without touching the original data. Results: `Finalize` with frozen render 5009.3 ms; freeze detected at 10,015 ms, 10,257.6 ms without a new image, 326 lost frames, 31.8 `Draw`/s during the stall and maximum `Draw` 40.2 ms; crash with 235.6 ms without a new image, 7 lost frames and maximum `Draw` 33.7 ms; normal with `Draw` p50 2.43 ms, p99 4.43 ms and maximum 20.4 ms. All fall within the ranges of §1.5 except the normal median (2.43 versus 1.9–2.1 ms), which depends on which presets come up at random.

## 1.5 Results

### 1.5.1 Normal operation

| Metric (3 runs of 40 s) | r1 | r2 | r3 |
|---|---|---|---|
| First frame with an image (ms since the first `Draw`) | 345 | 644 | 504 |
| `Draw` during startup: p50 / max (ms) | 29.5 / 30.2 | 28.7 / 41.0 | 28.8 / 35.0 |
| Steady-state `Draw`: p50 (ms) | 1.88 | 2.02 | 2.13 |
| Steady-state `Draw`: p99 (ms) | 3.18 | 3.94 | 5.52 |
| Steady-state `Draw`: max (ms) | 8.1 | 9.7 | 26.1 |
| Fraction of `Draw` > 16.7 ms | 0 | 0 | 0.08 % |
| New frames per second | 60.3 | 60.5 | 59.3 |
| `Finalize` (ms) | 20.8 | 27.8 | 21.6 |

While the render starts up (between 345 and 644 ms with 2006 presets), every `Draw` exhausts its wait budget and AIMP receives a black rectangle. The measured value is about 29 ms rather than 25: `wait_for` relies on system timers with millisecond granularity and the host did not call `timeBeginPeriod`. After that, `Draw` costs about 2 ms.

Figure 1 (below, freeze panel) shows a case that confirms the coupling described in §1.3.1. Before the fault, the active preset in `congelar_r1` was heavy. `Draw` rose to 12–20 ms (35 % of `Draw` calls above 16.7 ms between 0 and 15 s), but it never exceeded the ceiling of about 30 ms.

![Duration of each Draw and new frames in three runs](../figuras/01_lineas_de_tiempo_draw.png)

*Figure 1. Duration of each call to `Draw` (blue) and calls that delivered a new frame (green). Top: `normal_r1`. Middle: `crash_r2` (crash on frame 900, t ≈ 15.2 s). Bottom: `congelar_r1` (freeze at t ≈ 16.7 s; the watchdog acts after 10 s).*

### 1.5.2 Injected crash (F1)

| Metric | r1 | r2 | r3 |
|---|---|---|---|
| Stall start (s) | 15.19 | 15.18 | 15.17 |
| Duration without a new image (ms) | 202.5 | 219.0 | 247.6 |
| Lost frames (`Draw` with a repeated image) | 6 | 6 | 7 |
| `Draw` during the stall: p50 / max (ms) | 29.1 / 37.0 | 29.0 / 34.2 | 28.9 / 30.2 |
| Maximum `Draw` around the fault (ms) | 41.0 | 34.2 | 34.1 |
| Files removed from the playlist by 1 blacklist entry | 1 | 2 | 3 |
| The host process stayed alive | yes | yes | yes |

The 203 to 248 ms recovery is the cost of a full *microreboot*: destroying the context, creating a new window and context, re-enumerating and filtering 2006 presets and compiling another one. During that span AIMP keeps receiving the last frame, with the notice "Un preset falló…" ("A preset failed…") on top.

**Note on the metric.** In `crash_r1`, the first randomly chosen preset produced an exactly black canvas, so the "first frame with an image" is reported at 15.2 s. That is not a startup delay: the image really was black. The stall metrics are not affected.

### 1.5.3 Injected freeze (F2)

| Metric | r1 | r2 | r3 |
|---|---|---|---|
| Watchdog detection (log) | 10,015 ms | 10,015 ms | 10,015 ms |
| Duration without a new image (ms) | 10,286.5 | 10,288.7 | 10,252.1 |
| Recovery after detection (≈ stall − 10,015 ms) | ≈ 272 ms | ≈ 274 ms | ≈ 237 ms |
| Lost frames | 327 | 327 | 326 |
| `Draw` per second during the stall (target: 60) | 31.8 | 31.8 | 31.8 |
| `Draw` during the stall: p50 / p99 (ms) | 29.0 / 36.5 | 29.1 / 30.9 | 29.3 / 34.3 |
| Maximum `Draw` (the call in which the watchdog acts) (ms) | 52.5 | 51.3 | 50.7 |
| `Finalize` at the end of the run (ms) | 21.3 | 22.4 | 20.2 |

The three `simulador.exe` runs with `CONGELAR=300` recorded detections at 10,031, 10,016 and 10,016 ms and a new thread within the same second.

Three findings:

- **R2 holds:** during 10.3 s of frozen render, no AIMP call exceeded 52.5 ms. The longest is the watchdog's (in all three repetitions the maximum falls about 10.03 s after the start of the stall), which on AIMP's thread abandons the thread, creates another one and performs three file writes: two log lines ("CONGELADO…" — "FROZEN…" — and "Hilo de render abandonado…" — "Render thread abandoned…") and one blacklist line.
- **AIMP's call rate is halved.** Every `Draw` exhausts its wait (≈ 29 ms) and a host that calls serially only achieves 31.8 calls per second of the 60 it requests. This can be improved without touching the guarantee: if the previous request is still unserved, `Draw` can skip waiting.
- **Detection is almost deterministic.** On the host it was 10,015 ms in all three repetitions. Both timestamps come from `GetTickCount64`, which advances in steps of about 15.6 ms, so the difference can only take values close to multiples of that step: 10,015 is the first one greater than the threshold (`> 10000`), and the 10,031 ms of one simulator run is the next one. The reading is consistent with that granularity; we did not measure the clock step directly.

![Cumulative distribution of Draw duration](../figuras/01_cdf_draw.png)

*Figure 2. Cumulative distribution of `Draw` duration after startup, pooling the three repetitions of each scenario. The dotted line marks the 25 ms budget. In "congelar", the step near 29 ms is the 10 s of exhausted waits.*

### 1.5.4 `Finalize` with the render frozen, and blacklist side effect

In `congelar_fin`, AIMP "switches visualization" while the render is frozen. **`Finalize` blocked the calling thread for 5013.3, 5013.0 and 5007.4 ms.** That is exactly the `detener_hilo(5000)` in `Motor::finalizar`, followed by the abandonment of the thread ("no respondió en 5000 ms", i.e. "did not respond within 5000 ms"). Meanwhile, the `Draw` calls during those 3 s of stall had a median of 29 ms and a maximum of 34–41 ms. This is the only measured point at which the plugin blocks AIMP for seconds. The `Motor` destructor has the same structure with 2000 ms; we did not measure it.

As for the blacklist: of the 1910 classic `.milk` files, **493 names are duplicated and they cover 1120 files** (up to 4 copies of the same name in different folders). Since the key is the name, a single entry removed 1, 2 or 3 files from the playlist in the `crash` runs (table in §1.5.2), and between 1 and 3 in the `simulador.exe` runs. If the copies are identical, this is the desired behavior. If they are not, healthy presets are discarded.

### 1.5.5 Simulator

All 9 `simulador.exe` runs ended with the process alive, the visualization active in its second round and the log complete. Seven reported `RESULTADO: OK` and two `revisar` ("check"): `sim_normal_r2` (no injected fault) and `sim_crash_r3`. In both, the simulator's final capture had only 0.6 % and 3.1 % of pixels with an image, i.e. a dark preset at that instant. The simulator's criterion ("black or frozen image") confuses dark presets with faults, so we do not use it as a recovery metric.

### 1.5.6 Comparison with the naive design

| Scenario | Naive: render on AIMP's thread, no SEH | Naive + SEH on the same thread | projectK (measured) |
|---|---|---|---|
| Normal: blocking per `Draw` | The cost of the render. With the 382-preset sample at 640×360, the per-preset mean has p50 1.57 ms, p90 3.56, p99 9.79 and max 34.6 ms; 0.26 % of presets exceed a 25 ms mean. Preset loads and compilations, which we did not measure, come on top of that | Same | p50 1.9–2.1 ms; max 26 ms in steady state and 41 ms during startup (nominal ceiling 25 ms + copy) |
| F1 crash | AIMP closes and the music stops | A single `Draw` absorbs the full recreation (≥ 200 ms, §1.5.2) | No `Draw` > 41 ms; image back in 0.20–0.25 s |
| F2 hang | AIMP hung indefinitely; Windows marks it "Not responding" after 5 s without processing messages [9] | Same: SEH does not intervene | No `Draw` > 52.5 ms; image back in 10.3 s |
| F2 + `Finalize` | Never returns | Never returns | 5.01 s |
| F3 does not load | projectM handles it; it would repeat on every pass of the playlist | Same | It is recorded and does not come up again |

The naive column is analytical: we did not run the original plugin because the injecting presets do not apply to it. The "Normal" row uses data measured by `probador.exe`. With typical presets, the naive design is not slower than projectK, which in steady state waits for the render for almost the same time. The difference lies in the tails and in the faults: the naive design has no ceiling.

## 1.6 Discussion

**What the architecture really guarantees.** R1 holds for every synchronous SEH exception on the render thread except stack overflow. R2 holds with an empirical ceiling of about 50 ms per call to `Draw`, although `Finalize` reaches 5 s with the render frozen. R3 holds in 0.2–0.25 s for crashes and in about 10.3 s for hangs; the latter value is set by the 10 s threshold, which balances false positives (heavy presets on slow machines, long shader compilations) against time spent with a frozen image. R4 holds with line-level resolution when a PDB is available.

**The deliberate coupling.** The 25 ms wait turns the duration of `Draw` into a function of the render: isolation bounds the blocking but does not eliminate it. It is a synchronization decision. If `Draw` always returned the previous frame, AIMP would never wait longer than the GDI copy takes (≈ 2 ms in our runs), but each image would correspond to the audio of an earlier period, about 16.7 ms later. Audio-visual asynchrony detection thresholds are asymmetric (sound leading is detected sooner than sound lagging) and on the order of tens of milliseconds [10][11]; Recommendation BT.1359-1 places them at about +45 ms (sound leading) and −125 ms (sound lagging) [11]. One extra frame stays within tolerable limits, but it adds to other sources of delay (AIMP's buffer, `audio_delay_ms`, the analysis window itself), and the *onset* detection and beat-tracking algorithms the effects depend on [12][13][14] already arrive late. The intermediate alternative suggested by the data in §1.5.3 is to wait only when the render served the previous request on time. That would preserve latency in the normal case, and the rate of 31.8 calls per second during a hang would go back to 60.

**Abandoning the thread versus killing it or isolating it in another process.** Abandonment is the only safe option *within* the process, and its cost is a leak bounded by `max_crashes` = 5 per activation. Since the counter is reset on every `Finalize`, a user who reactivates the visualization over and over on top of a defective driver can accumulate zombie threads without limit. The robust alternative is to move the render to another process, the way multi-process browsers isolate web code in operating-system processes [15]; Nooks [16] pursues the same goal for drivers, though with lightweight protection domains inside the kernel rather than processes. A process can be terminated safely. In exchange, it requires shared memory for frames and audio, one more hop of latency, and a helper executable distributed alongside the DLL. For a visualization plugin, the in-process design with abandonment covers the observed failure modes with much less code.

**Residual risks visible in the code.** None could be measured with the available hooks:

- **Shared locks.** The render thread never takes the `Compartido` mutex while calling the driver, which is why a hang in the driver does not block `Draw`. But it does share the log mutex and the blacklist mutex with AIMP's thread. If the hang happened during a file write (for example, a network drive that went down), the watchdog, which also writes, would block AIMP.
- **GLEW global pointers.** GLEW is linked in its non-MX version, with global function pointers that the new thread reinitializes with `glewInit` while the zombie might be using them. In practice they point to the same functions of the same ICD.
- **The zombie thread's window.** An abandoned thread stops pumping messages for its hidden window. A `SendMessage` to all windows from another program could wait on it, unless it uses `SendMessageTimeout` with `SMTO_ABORTIFHUNG`, as well-written senders do.
- **Faults reported later.** If the driver corrupts memory, the error can show up later on another thread, outside any `__try`.

## 1.7 Limitations and threats to validity

- **Synthetic faults.** The crash injection is a clean invalid access inside `protegido`, at a point in the plugin's code and not inside the driver. The hang injection is a `Sleep(INFINITE)` that holds no locks. A real driver hang may hold internal locks and also block the new thread when it creates its context. In that case the second hang would be detected after 60 s (grace period), not 10 s. We did not measure this.
- **One-shot injection.** The test hooks' counters are static, so each fault happens only once per process. That is why **we could not dynamically test the `max_crashes` cap** or the 20 s window for consecutive crashes. We only describe them from the code.
- **What we did not measure:** stack overflow (deliberately let through, and it would close AIMP); the `Motor` destructor (2 s); exceptions inside `projectm_destroy`; a real device loss due to TDR; behavior inside real AIMP, because everything was measured on hosts that mimic it. AIMP may call `Draw` from its main thread and with a different timer resolution, which would move the measured 29 ms toward 25 ms.
- **Python host.** The duration includes the `ctypes` hop (microseconds) and the host does not set the timer resolution. Compared with `simulador.exe`, which does call `timeBeginPeriod(1)`, it is expected that exhausted waits look longer (≈ 29 ms versus 25 ms).
- **Environmental contamination.** Other processes were working in parallel on the same machine, and the `presets_projectK` folder was linked live. During the `simulador.exe` runs the playlist had 2003 presets instead of 2006, probably because another process was modifying that folder. This does not affect the robustness metrics, but it changes which presets come up at random.
- **Test-bench sample.** It is 382 presets (1 in 5) and 3 simulated seconds each, of which only 1 s (0.5 s per condition) enters the cost measurement. A rare fault (< 0.3 %) may not show up. In addition, the cost is a per-preset mean, not the worst frame, and it excludes loading and compilation.
- **Few repetitions.** Three per scenario: the ranges indicate variability, not confidence intervals.

## 1.8 Conclusion

An in-process visualization plugin can offer a strong "no crash, no hang" guarantee by combining four pieces:

- Moving all of OpenGL to a dedicated thread with its own window, its own context and a per-thread FBO.
- Giving each host call a wait budget.
- Catching render exceptions with SEH and recreating everything after each one.
- Monitoring the render's progress from the host's calls, abandoning the stuck thread instead of killing it.

In our measurements, none of the 15 injected faults (9 with the instrumented host and 6 with `simulador.exe`) closed the process, and in the 9 with the host, the only one that measures the duration of each call, no `Draw` exceeded 52.5 ms. The two improvements the data point to are concrete:

- Shortening the `Finalize` wait when the watchdog already knows the render is busy (currently 5.01 s).
- Not waiting in `Draw` when the previous request is still unserved (currently the rate drops to 31.8/s).

A third one is to use something more specific than the file name as the blacklist key, for example a hash of the content.

## 1.9 Addendum: full SEH coverage and blame attribution

The measurements in sections 1.5–1.8 correspond to the previous version. Article 6 found two gaps (§6.3.7, L4 and L5):

- more than 20 calls to projectM and OpenGL were outside `protegido()`;
- the blacklist blamed the wrong preset in every injected fault, and since it compared file names, a single error banned up to 3 files.

Fixing them went through two independent code reviews. The first reported 13 defects and the second, 5 more; all were fixed except one, which was mitigated (see below). These are the changes.

**Protection layers.**

- *Outer safety net on the render thread.* `Render::correr` wraps each step (`producir`) in `protegido_red` ("protected net"). This filter catches any exception, including stack overflow, which is recovered with `_resetstkoflw`. A fault outside the fine-grained protections, for example while configuring projectM, loading the list or passing the audio, no longer reaches the host: it is logged, no preset is blamed and the render restarts.
- *Protected, idempotent recovery.* `destruir()` protects each GL/WGL step and sets the resource to zero **before** releasing it, so a second pass never repeats the call that failed. If the recovery itself fails, or if the stack cannot be restored, `abandonar_recursos()` ("abandon resources") stops touching OpenGL and projectM and shows a message; AIMP stays alive. A fault that happens during recovery is not counted twice.
- *Locks with a timeout.* The log and the blacklist use `std::timed_mutex` with 250 ms. If the render thread dies holding the lock, AIMP's thread skips that write instead of waiting forever.
- *Watchdog clock.* The watchdog measures with `QueryUnbiasedInterruptTime`, which does not advance while the PC is suspended. That way, putting the machine to sleep does not count as a freeze.

**Who gets blamed.**

1. **Notice before loading.** projectM's playlist "switched" notice arrives *after* the preset is loaded, so a crash while loading blamed the previous preset. The patch adds `projectm_projectk_antes_de_cargar` ("before loading") and the render publishes which preset is being loaded. In addition, the playlist no longer announces "switched" with the index of a load that failed. Previously, when loading A failed and the retry loaded B, the last notice was A, the broken preset.
2. **Blame is assigned only when the fault happened while loading or drawing a preset.** The watchdog reads a published phase (`DIBUJANDO`, "drawing") and blames no one if the stall happened at startup, on resize, in the list logic or while passing the audio.
3. **Soft cut.** During a transition both presets are drawn. A fault in that span makes both of them suspects and bans neither on the first occurrence.
4. **Two faults to ban.** A crash is recorded as a suspect in `sospechosos.txt` ("suspects"), with a date and a 30-day expiry, and is banned only if the same file fails again. The exception is a freeze **while loading**: the blame is clear and each freeze costs 10 s of still image plus an abandoned thread, so it is banned on the first occurrence.
5. **Relative key.** The list stores `clasicos\…` or `propios\…` instead of the file name. It no longer takes out copies with the same name (1910 files, 1283 distinct names), and the entry remains valid if AIMP changes folder or drive. Old lines that only have a name still work, also when the file has a BOM.
6. **Injected faults.** Test faults are not recorded, except with `PROJECTK_PRUEBA_CULPAR=1` ("blame"), which exists to test the full blacklist.

**Verification.** `investigacion/e1_robustez/prueba_culpa.py` builds a plugin with controlled presets: 5 "classic", 2 "custom" and a `.milk` that the test locks on disk so projectM cannot read it. It then runs `build/simulador.exe` in 10 scenarios. In four of them new injected faults were added, with `PROJECTK_PRUEBA_CRASH_CARGA`, `_CONGELAR_CARGA` and `_CRASH_FUERA`. Result: **23/23 checks pass** (`prueba_culpa_resultado.json`):

| Scenario | What is checked |
|---|---|
| Crash while loading ×2 (same profile) | Blames the preset being loaded, not the active one; relative key with date; banned on the 2nd fault and then skipped when loading |
| Unreadable `.milk` + crash while drawing | Loading the unreadable one was attempted, another stayed active, and the fault is blamed on the preset being drawn |
| Old list (name only, with BOM) | It is honored |
| Freeze while loading | The watchdog blames the one being loaded and bans it on the first occurrence |
| Freeze outside drawing | The watchdog restarts without blaming anyone |
| Crash outside every fine-grained protection | The outer net catches it, blames no one, and the render starts again |
| Test faults without `CULPAR`; normal run | Nothing is recorded; there are no faults |

**What remains uncovered.**

- A second stack overflow while the first one is being unwound terminates the process.
- With `/EHsc`, an SEH exception does not guarantee that C++ destructors run. The locks with a timeout only prevent that from hanging AIMP.
- Paths with non-ASCII characters fall back to the absolute key, because projectM handles them in the ANSI code page.
- A freeze while drawing still needs two episodes to be banned.

## References

[1] A. Avižienis, J.-C. Laprie, B. Randell, C. Landwehr. "Basic concepts and taxonomy of dependable and secure computing". *IEEE Transactions on Dependable and Secure Computing* 1(1):11–33, 2004.

[2] M. Pietrek. "A Crash Course on the Depths of Win32 Structured Exception Handling". *Microsoft Systems Journal* 12(1):41 ff., January 1997.

[3] Microsoft. "Structured Exception Handling (C/C++)" and "try-except statement". Microsoft C++ documentation (learn.microsoft.com).

[4] G. Candea, S. Kawamoto, Y. Fujiki, G. Friedman, A. Fox. "Microreboot — A Technique for Cheap Recovery". *Proc. 6th USENIX OSDI*, pp. 31–44, 2004.

[5] G. Candea, A. Fox. "Crash-Only Software". *Proc. 9th Workshop on Hot Topics in Operating Systems (HotOS IX)*, USENIX, 2003.

[6] Microsoft. "TerminateThread function (processthreadsapi.h)". Win32 API documentation (learn.microsoft.com).

[7] Microsoft. "Timeout Detection and Recovery (TDR)". WDDM display driver documentation (learn.microsoft.com).

[8] Microsoft. "About DbgHelp" and DbgHelp reference pages (e.g. `SymCleanup`), which state that all DbgHelp functions are single-threaded and that concurrent calls must be synchronized. learn.microsoft.com.

[9] Microsoft. "IsHungAppWindow function (winuser.h)". Win32 API documentation (learn.microsoft.com).

[10] N. F. Dixon, L. Spitz. "The detection of auditory visual desynchrony". *Perception* 9(6):719–721, 1980.

[11] ITU-R. Recommendation BT.1359-1 (11/1998), "Relative timing of sound and vision for broadcasting". Detectability thresholds of about +45 ms / −125 ms.

[12] E. D. Scheirer. "Tempo and beat analysis of acoustic musical signals". *Journal of the Acoustical Society of America* 103(1):588–601, 1998.

[13] D. P. W. Ellis. "Beat Tracking by Dynamic Programming". *Journal of New Music Research* 36(1):51–60, 2007.

[14] S. Böck, F. Korzeniowski, J. Schlüter, F. Krebs, G. Widmer. "madmom: a new Python Audio and Music Signal Processing Library". *Proc. 24th ACM International Conference on Multimedia*, pp. 1174–1178, 2016.

[15] C. Reis, S. D. Gribble. "Isolating Web Programs in Modern Browser Architectures". *Proc. 4th ACM European Conference on Computer Systems (EuroSys)*, 2009.

[16] M. M. Swift, B. N. Bershad, H. M. Levy. "Improving the Reliability of Commodity Operating Systems". *Proc. 19th ACM Symposium on Operating Systems Principles (SOSP)*, 2003.

[17] projectM Visualizer. libprojectM 4.1.8, https://github.com/projectM-visualizer/projectm (LGPL 2.1).

[18] R. Geiss. MilkDrop (visualization plugin for Winamp), 2001. https://www.geisswerks.com/milkdrop/

## Appendix A. Files

- Article: `docs/articulos/01_arquitectura_tolerante_a_fallas.md`
- Scripts: `investigacion/e1_robustez/anfitrion.py` (instrumented host), `correr.py` (scenarios), `analizar.py` (metrics and figures), `modelo_de_fallas.py` (test-bench summary and duplicated names)
- Data: `investigacion/e1_robustez/resumen_corridas.csv`, `resumen.json`, `modelo_de_fallas.json`, `replicacion_revision.json` (replication, §1.4.4, generated with `replicacion.py`)
- Figures: `docs/articulos/figuras/01_lineas_de_tiempo_draw.png`, `01_cdf_draw.png`
- Code analyzed: `src/motor.cpp` (`protegido`, `Render::*`, `Motor::dibujar`, `detener_hilo`, `finalizar`), `src/ajustes.cpp` (`ListaNegra`, `bitacora`), `patches/projectm_projectK.patch` (per-thread `projectm_target_fbo`)
