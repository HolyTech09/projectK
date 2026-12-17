# Instructions for AI coding agents (Claude, Codex, etc.)

This file is for AI agents working in this repository. Humans should start with
[README.en.md](README.en.md) / [README.md](README.md).

## What this is

projectK is an AIMP visualization plugin (a Windows DLL, C++17, x64) that embeds a statically
linked, patched libprojectM 4.1.8 to play MilkDrop presets. The same DLL also registers an LRCLIB
lyrics provider for AIMP's own lyrics box, and the repo builds a sibling program,
`projectK Fondo.exe`, a live wallpaper that runs outside AIMP. **Rule number one: the plugin must
never crash or hang AIMP.** Every change is judged against that rule first. Visual quality and
features come second.

## Language

- Code identifiers, comments, log messages, file names and commit messages are in **Spanish**.
  Keep it that way; don't rename things to English.
- User-facing text (error dialogs, README.md) is Spanish. The English versions are
  [README.en.md](README.en.md), [docs/articulos/en/](docs/articulos/en/README.md) and
  [herramientas/PRESET_GUIDE.md](herramientas/PRESET_GUIDE.md).
- **If you change a document that has a translation, update both versions in the same commit.**

## Layout

| Path | What |
|---|---|
| `src/plugin.cpp` | AIMP COM interfaces (`IAIMPPlugin`, embedded visualization), entry point. Runs on AIMP's thread. |
| `src/motor.cpp/.h` | Engine: `Motor` (AIMP thread side, watchdog) and `Render` (own thread, hidden WGL window, projectM, FBO). Most robustness logic lives here. |
| `src/ajustes.cpp/.h` | `.cfg` settings, blacklist / suspects (`ListaNegra`), log (`bitacora`), UTF-8 helpers. |
| `src/medicion.cpp/.h` | Audio/render statistics (`debug_audio`). |
| `src/letras.cpp/.h` | Lyrics provider for AIMP's lyrics box (`IAIMPExtensionLyricsProvider`, registered in `Plugin::Initialize`). |
| `src/letras_red.cpp/.h` | LRCLIB search (WinHTTP), tiny JSON parser, LRC parsing, local cache. No AIMP dependency. |
| `src/fondo.cpp`, `src/fondo.manifest` | `projectK Fondo.exe`: live wallpaper (separate process). |
| `docs/fondo_projectK.gif` | README demo of the live wallpaper behind AIMP (720x405, ~6 MB; keep it small). |
| `test/prueba_letras.cpp` | Runs the LRCLIB search without AIMP and prints what AIMP would receive. |
| `test/simulador.cpp` | Loads the DLL and drives it like AIMP does, without AIMP. Main test harness. |
| `test/probador.cpp` | Renders single presets offscreen and outputs metrics. Used by `herramientas/validar.py`. |
| `patches/projectm_projectK.patch` | Our changes to projectM v4.1.8 (LGPL 2.1). |
| `presets_projectK/<Genre>/` | 1016 original presets, 8 per genre, 127 genres. **Generated** — see below. |
| `herramientas/` | Python preset generator (`milk.py`, `presets/gen_*.py`), validator, contact sheet. |
| `investigacion/eN_*/` | Experiment scripts and data behind each article in `docs/articulos/`. |
| `deps/`, `build/` | Not in git. Created by `obtener_dependencias.ps1` / `compilar.bat`. |

## Build, test, install

```powershell
.\obtener_dependencias.ps1      # once: projectM 4.1.8 + patch, GLEW 2.2.0 into deps\ (AIMP SDK: manual, deps\aimp_sdk)
cmd /c compilar.bat             # VS 2022 Build Tools x64, CMake, Ninja -> build\Release\aimp_projectK.dll
```

Test without AIMP:

```powershell
build\simulador.exe build\Release\aimp_projectK.dll <profile_dir> <out_dir> --segundos 20 --bpm 120
$env:PROJECTK_PRUEBA_CRASH = 50     # inject a crash at frame 50 (also PROJECTK_PRUEBA_CONGELAR, _CRASH_CARGA, _CONGELAR_CARGA, _CRASH_FUERA)
python investigacion\e1_robustez\prueba_culpa.py   # blame/blacklist regression test (expects all checks to pass)
python herramientas\validar.py presets_projectK\Salsa  # preset metrics + thumbnails
```

Lyrics without AIMP: `build\prueba_letras.exe "<artist>" "<title>" <seconds> ["<file>"] [cache]`
(build it with `cmake --build build --target prueba_letras`).
Whole library: `prueba_letras.exe --lote <in.tsv> <out.tsv> [cache]` (input: path, artist, title,
album, seconds, tab-separated UTF-8); the last output column says which search step and which
group of copies won (`diagnostico_letra()`).

Release zip: `powershell -File herramientas\empaquetar.ps1 [-Version x.y.z]` ->
`build\projectK-<version>.zip` (same layout `instalar.ps1` expects: `build\Release\*.dll/.exe`,
cfgs, READMEs, `presets_projectK`). Publishing a GitHub release is public: ask first.

Installing (`instalar.ps1` / `Instalar.bat`) **closes and reopens the user's AIMP** and writes to
`C:\Program Files\AIMP\Plugins`. Ask the user before running it. After installing, check
`%APPDATA%\AIMP\aimp_projectK\bitacora.txt` for "Presets cargados" and no errors.

## Invariants — don't break these

1. **AIMP's thread never blocks for long.** `Motor::dibujar` only waits milliseconds for a frame.
   No unbounded waits, joins or locks on AIMP's thread. Locks shared with the render thread are
   `std::timed_mutex` with a short try-lock (`CANDADO` macro): if the render thread died holding
   one, skip the operation instead of hanging.
2. **Every call into projectM, OpenGL or WGL goes through SEH protection** (`protegido()` /
   `proteger()`; the whole render loop is inside `proteger_red`). A crash in a preset or driver
   must turn into "skip preset / restart renderer", never into a process crash. Do not add C++
   objects with non-trivial destructors inside `__try` frames.
3. **Freeze watchdog:** if the render thread doesn't finish a frame in `LIMITE_CONGELADO_MS`
   (10 s, measured with `ms_reloj()`, which excludes suspend time), the thread is abandoned (never
   killed or joined) and a new one is started. Abandoned threads must not touch shared state
   afterwards (`c_->salir`).
4. **Blame the right preset.** Failures while loading blame the preset being loaded (hook
   `projectm_projectk_antes_de_cargar`, added by our patch); while drawing, the active one; during
   a soft cut, both; otherwise nobody. Crashes first mark a preset as suspect; it is banned after
   `FALLAS_PARA_VETAR` (2) failures within 30 days. Freezes while loading ban immediately.
   Blacklist keys are relative paths (`clasicos\...`, `propios\...`), lowercased with `\`.
5. **Test-fault hooks** (`PROJECTK_PRUEBA_*` env vars) must never blame or ban real presets,
   unless `PROJECTK_PRUEBA_CULPAR=1` is set on purpose (end-to-end blacklist tests).

After touching `src/motor.cpp`, `src/ajustes.cpp` or the patch, rebuild and run the simulator with
the fault-injection variables and `prueba_culpa.py` before claiming it works.

## Lyrics (`src/letras*.cpp`)

- The user asked for lyrics "in a draggable AIMP window like the equalizer": that is AIMP's own
  lyrics box. We don't draw any window; we only answer `IAIMPExtensionLyricsProvider::Get`.
- AIMP calls `Get` on one of its worker threads, so blocking on the network there is allowed
  (WinHTTP timeouts 5/5/8 s). If `Get` ever runs on AIMP's main thread (`g_hilo_aimp`), only the
  cache is read and the search goes to a detached thread. Never do network I/O on AIMP's thread.
- Everything is under `proteger()`; a failure returns `E_FAIL` ("no lyrics"). Threads we create
  pin the DLL (`GetModuleHandleEx` + `FreeLibraryAndExitThread`).
- AIMP only asks Internet providers when **Options → Additional info → Lyrics → Search on the
  Internet** is ticked (`[ServiceLyrics] FindInInternet=1` in `AIMP.ini`, UTF-16).
- Picking a result: search by artist+title first. Synced copies are grouped into "families" of
  near-identical timings across the whole result list; the family whose median duration is
  closest to the track wins (another recording of the same song, e.g. salsa vs. ballad, shares
  the text but not the timings, and its copies are sometimes uploaded with the wrong length).
  Within ±1 s of the best family, the copy (inside ±3 s of the track) with the most twins wins. Then `/api/get`, then looser searches filtered by duration.
  Bad tags fall back to the file name. Titles/artists are cleaned first (`limpiar_titulo`,
  `limpiar_artista`: junk brackets, "ft.", emojis, "A; A; A", "Unknown artist"). "Instrumental" /
  "Karaoke" in the name returns INSTRUMENTAL without searching. No artist -> only a title-only search
  accepted with consensus (same title, length within 2 s, >= 3 copies with the same timings);
  the same consensus rescues a wrong tag artist in step 3. Any 429/5xx -> SIN_RED (no "nohay"
  cached). Loose searches (step 3) only accept results whose artist and
  title resemble ours, in either order (`artista_parecido`, `titulo_parecido`). Cache: `%APPDATA%\AIMP\aimp_projectK\letras\<hash>.txt`
  (first line `#projectK <type> <date>`; "nohay" expires after 7 days).

## Live wallpaper (`src/fondo.cpp`)

- Separate process on purpose: a crash there can't touch AIMP. Single instance (mutex
  `Local\projectK_Fondo`); `--salir` closes the running one (used by the installer).
- Placement: send `0x052C` to `Progman`. On Windows 11 24H2+ the `WorkerW` is a child of `Progman`
  and the window must be a **layered** child of `Progman`, ordered just below `SHELLDLL_DefView`
  (needs the Windows 8+ `supportedOS` in `fondo.manifest`, or `CreateWindowEx` fails with error 0).
  Older Windows: child of the top-level `WorkerW` behind the icons.
- Don't present OpenGL straight into that layered window (unreliable; the first version showed
  black). projectM renders into an FBO in a hidden window of the render thread (canvas
  `max_resolution` high); the frame is composed per monitor (center-cropped) and presented:
  - Default: **DirectComposition** target on the desktop window + D3D11 flip swap chain. GL blits
    into a D3D11 texture shared with `WGL_NV_DX_interop` (Y flipped: D3D row 0 is the top), then
    `CopyResource` to the back buffer and `Present`. No CPU copy.
  - Fallback (`gdi=1` in the .cfg, or any failure while setting up/presenting): read back through
    two alternating PBOs (no GPU stall) and `SetDIBitsToDevice`.
  - Tray icon: `cargar_icono_usuario` tries `icono=` from the .cfg (absolute, or relative to the exe
    folder), then `%APPDATA%\projectK\icono.ico` / `icono.png` (PNG goes through
    `CreateIconFromResourceEx`); otherwise `crear_icono` draws the built-in circle. The repo ships no
    character art: users bring their own icon.
  - The output is rebuilt only when the window size changes (rebuilding on every resume flickered).
- The desktop window's thread is input-attached to explorer: the main thread only pumps messages;
  GL runs on its own thread; audio (WASAPI loopback of the default output) on another.
- Pause: `SHQueryUserNotificationState` (D3D fullscreen / busy / presentation) or the foreground
  window covering its whole monitor, except shell overlays (explorer.exe's media flyout
  `XamlExplorerHostIslandWindow` covers the screen on every song change, Start, search). The
  reason is logged ("Pausa por: ..."). It also pauses when every monitor has a visible, non-cloaked,
  maximized (`IsZoomed`) window that isn't from the shell (`escritorio_tapado`).
- Silence (peak < 0.002 for more than 5 s, `Audio::ms_sin_sonido`) drops to 10 fps.
- `PROJECTK_FONDO_CAPTURA=<path>` saves frames 150/300/450/600 as `<path>_N.bmp` (check output
  without looking at the screen; GDI mode only). `PROJECTK_FONDO_TIEMPOS=1` logs per-frame
  timings every 300 frames. Log: `%APPDATA%\projectK\fondo_bitacora.txt` (also "Efecto: ..." on
  each preset change).
- Only tested with one monitor so far.

## AIMP versions

Developed on AIMP v5.40.2727 (08.09.2026); also verified on v5.40.2731 (12.11.2026). The tested-versions table lives in
README.md and README.en.md; update both when you verify a new AIMP version. To verify: install,
let AIMP start the visualization, then check `bitacora.txt` for the `Versión de AIMP:` line,
"Presets cargados" and no `CRASH`/`CONGELADO` lines. Only use the AIMP SDK visualization interface
and core services that exist in the SDK version under `deps/aimp_sdk`; query optional services
with `QueryInterface` and handle their absence.

## projectM patch

Edit inside `deps/projectm` (a git clone of v4.1.8), then regenerate the patch **from bash** so it
keeps LF line endings:

```bash
cd deps/projectm && git diff > ../../patches/projectm_projectK.patch
```

PowerShell redirection writes CRLF/UTF-16 and breaks `git apply`. Verify it applies to a clean
v4.1.8 clone.

## Presets

- Don't hand-edit `.milk` files in `presets_projectK/`. Change `herramientas/presets/gen_<genre>.py`
  (built on `herramientas/milk.py`), regenerate, then validate with `herramientas/validar.py`.
  Rules and metrics are in [herramientas/GUIA_PRESETS.md](herramientas/GUIA_PRESETS.md).
- The owner wants **abstract, psychedelic** presets: no recognizable objects, scenes, landscapes
  or "AI-looking" figurative imagery.
- Classic MilkDrop presets are third-party and are not committed.

## Git

- Remote: `github.com/HolyTech09/projectK`, branch `main`. Commit or push only when the user asks.
- `.gitattributes` keeps `*.patch` and `*.milk` byte-exact (`-text`). Don't commit `deps/`,
  `build/` or `validacion*/` folders.
- License: MIT for our code and presets; the projectM patch stays LGPL 2.1.
