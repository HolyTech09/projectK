# projectK

[Español](README.md) | **English**

projectK is three things that get installed together:

1. **An AIMP visualization** based on projectM (the MilkDrop presets) that **never crashes or hangs AIMP**.
2. **[Synced lyrics](#synced-lyrics-in-aimps-lyrics-box)** in AIMP's lyrics box.
3. **[A live wallpaper](#live-wallpaper-projectk-fondo)**: the same effects behind your desktop icons,
   moving with whatever plays on the PC.

![The live wallpaper behind AIMP, with the lyrics box following the song](docs/fondo_projectK.gif)

## What's different from the original projectM plugin

- **If a preset crashes**, the error is caught, the preset is skipped, and the music and visuals
  keep going. No more reinstalling the plugin.
- **If a preset freezes the image** (the video driver gets stuck), that renderer is abandoned
  after 10 seconds and a new one is started, so AIMP never hangs.
- **Automatic blacklist**: presets that crash, freeze or fail to load are recorded and don't come
  back.
- **Log**: tells you which preset failed, when, and in which part of the code.
- All drawing happens on its own thread; AIMP only waits a few milliseconds per frame.
- **Better sync with the music**: each frame gets only the new audio (no old captures mixed in),
  the frequency bands use both channels, `beat_sensitivity` actually works, presets get the real
  fps, and audio delay can be compensated (`audio_delay_ms`).

## Tested AIMP versions

| AIMP version | Result |
|---|---|
| v5.40.2727 (08.09.2026) | Developed and tested on this version: works |
| v5.40.2731 (12.11.2026) | Tested: works |

The plugin only uses the stable AIMP SDK visualization interface
(`IAIMPExtensionEmbeddedVisualization`), so it should keep working on newer versions. On startup
it writes the AIMP version it was loaded by to `bitacora.txt` (`Versión de AIMP: ...`). After
updating AIMP, check that the log says "Presets cargados" with no errors.

## Controls (mouse over the visualization)

| Action | Result |
|---|---|
| Click | Next preset |
| Shift + click | Previous preset |
| Ctrl + click | Discard the current preset forever |
| Middle click | Show the preset name |

## Synced lyrics (in AIMP's lyrics box)

projectK feeds lyrics to **AIMP's own lyrics box** (the "LYRICS BOX" window). It's the AIMP
window you can drag, dock and hide just like the equalizer. Lyrics come free from
[LRCLIB](https://lrclib.net) and scroll in time with the song.

To turn them on, once:

1. In AIMP: **Options → Additional info → Lyrics**, tick **Search on the Internet**.
2. Open your skin's lyrics box and play a song with vocals.

How it searches:

- First by artist and title. If the MP3 tags are wrong or empty, it takes them from the file name
  ("05 - Marc Anthony - Vivir Mi Vida.mp3"). It first strips the clutter: "(Official Video)",
  "[LETRA]", "HD", "ft. Someone", emojis, and repeated artists ("José Madero; José Madero").
- If the name says "Instrumental" or "Karaoke", it doesn't search: it says the song has no vocals.
- If it doesn't know the artist (say, "Track 3" by "Unknown artist" and the file name only has the
  title), it only shows lyrics if 3 or more LRCLIB copies agree on title, length and timings.
  Searching by title alone brings up different songs with the same name. In the looser searches,
  the result's artist and title must look like your file's.
- The song's **length** picks between results, so it finds the lyrics even when tags don't match
  exactly.
- LRCLIB often has the same song uploaded several times by different people, with slightly
  different timings. projectK picks the version that most copies agree on. If the same song has two
  recordings (say, a salsa version and a ballad), it keeps the timings of the one as long as your file.
- During the intro and instrumental parts it shows "♪ ♪ ♪", so the box always highlights something.
- Found lyrics are cached in `%APPDATA%\AIMP\aimp_projectK\letras\`. The second time they show up
  instantly and offline. Songs with no lyrics are searched again after 7 days.
- With no lyrics or no internet, AIMP's box says so and AIMP tries its other sources.

The search runs on an AIMP worker thread with short time limits. If something fails, you just get
no lyrics: AIMP doesn't hang or close.

## Live wallpaper (projectK Fondo)

`projectK Fondo.exe` draws projectK's effects as your wallpaper, **behind the desktop icons** and
on **every monitor**. It uses the same presets from `presets_projectK` and skips the ones on the
plugin's blacklist.

- It's a **separate program** from AIMP. If something fails in the wallpaper, AIMP never notices.
- It reacts to **all sound on the PC**: AIMP, YouTube, Spotify or games.
- **It pauses by itself** while a game or video is fullscreen, and comes back when you leave. It
  doesn't pause for the Windows media controls that pop up when the song changes, or for Alt+Tab.
- It also **pauses when nobody can see it**: if maximized windows cover all your monitors, it stops
  drawing (almost 0% CPU) and comes back as soon as the desktop shows again.
- **With no sound** for more than 5 seconds it drops to 10 frames per second; it goes back to 30
  when the music returns.
- It starts with Windows. A round colorful icon shows up next to the clock. Right-click it for:
  next effect, pause, start with Windows (on/off) and quit. Quitting brings back your normal
  wallpaper. Double-click skips to the next effect.
- It's installed by the same `Instalar.bat`. If you turn off "start with Windows", the installer
  won't turn it back on.
- Settings in `projectK Fondo.cfg`, next to the `.exe`: frames per second (30), internal resolution
  (720), seconds per effect, beat sensitivity.
- Log: `%APPDATA%\projectK\fondo_bitacora.txt`.
- So far it has only been tested with one monitor.
- Each frame is drawn once and copied to every monitor, cropped to its shape so it isn't stretched.
  The frame goes straight from the graphics card to the desktop. On one 1080p monitor it uses about
  15% of one CPU core.
- If the wallpaper looks black or doesn't show, set `gdi=1` in `projectK Fondo.cfg`: it uses the
  old mode (painting with GDI), which works everywhere but uses a bit more CPU.
- **Your own icon** next to the clock: save an `icono.ico` or `icono.png` in `%APPDATA%\projectK\`
  (it survives reinstalls), or set `icono=C:\path\to\your\icon.png` in `projectK Fondo.cfg`.
  With neither, it uses the built-in color circle.

## Files

- Plugin: `C:\Program Files\AIMP\Plugins\aimp_projectK\`
- Presets: uses `Plugins\aimp_projectK\presets`; if that folder doesn't exist, it uses the original
  plugin's `Plugins\aimp_projectM\presets` (no need to copy them).
- Data: `%APPDATA%\AIMP\aimp_projectK\`
  - `lista_negra.txt` (blacklist): discarded presets, as a relative path (`clasicos\...` or
    `propios\...`; a line with only a file name bans every copy with that name). Delete a line to
    bring that preset back.
    - If a preset freezes **while loading**, it is banned on the first failure.
    - If it crashes, or freezes while drawing, it first becomes a suspect in `sospechosos.txt` and
      is banned only if the same file fails again within 30 days. The driver may be the real
      culprit.
    - If the failure happens during the transition between two presets, both are suspected.
  - `bitacora.txt`: failure log.
  - `aimp_projectK.cfg`: if you copy the `.cfg` here, your settings take priority over the defaults
    and survive reinstalls.
  - `letras\`: lyrics already found (one file per song). Delete it to search them all again.
- Live wallpaper: `Plugins\aimp_projectK\projectK Fondo.exe` and its `projectK Fondo.cfg`.
  - Data: `%APPDATA%\projectK\` (`fondo_bitacora.txt`; `fondo_sin_arranque` if you turned off
    "start with Windows").

## Settings (`aimp_projectK.cfg`)

The same as the original plugin (`preset_duration`, `max_resolution`, `beat_sensitivity`, etc.),
plus:

- `shuffle`: 1 = random order, 0 = alphabetical.
- `presets_clasicos` / `presets_propios`: 1/0 to use or skip the classic MilkDrop presets and the
  ones made for projectK (`presets_projectK` folder, grouped by music genre).
- `title_on_change`: 1 = show the preset name on every change; 0 (default) = only on middle click.
- `fps_max`: maximum frames per second (0 = whatever AIMP asks for).
- `beat_sensitivity` (0 to 4, default 1): how strongly presets react to beats. Higher = sharper
  jumps; 0 = no reaction.
- `audio_delay_ms` (0 to 400): delays the audio the visualization sees. Raise it if the image runs
  ahead of what you hear (typical with Bluetooth headphones: 150 to 250).
- `debug_audio`: 0 = normal; 1 = every 15 s writes audio and render stats to the log; 2 = also
  saves `niveles.csv` (bass/mid/treble level per frame).
- `max_crashes`: consecutive failures allowed before stopping and showing a message.

## Original presets

`presets_projectK/` includes 1016 original presets: 8 for each of 127 genres. They range from
Latin and Mexican music (Salsa, Cumbia, Bachata, Banda, Norteño, Corridos Tumbados, Son Jarocho,
Tango...) to electronic (House, Techno, Trance, Drum and Bass, Dubstep, Synthwave...), rock and
metal, urban (Trap, Reggaetón, Funk, Afrobeats, Reggae...), jazz, world music (K-Pop, Bollywood,
Fado, Celtic...) and classical (Baroque, Opera, Minimalism...).
They are abstract and psychedelic; each genre has its own palette, motion and response to the
rhythm. They are generated with code (`herramientas/presets/gen_<genre>.py` on top of
`herramientas/milk.py`) and validated with `herramientas/validar.py`. See
[`herramientas/PRESET_GUIDE.md`](herramientas/PRESET_GUIDE.md).

One preset from each genre:

![One preset per genre](docs/generos_projectK.png)

## Documentation

Six technical articles, with their experiments, are in
[`docs/articulos/en`](docs/articulos/en/README.md) (Spanish originals in
[`docs/articulos`](docs/articulos/README.md)). They cover the fault-tolerant architecture,
audio-visual sync, the changes to projectM, the preset test bench, the genre presets, and related
work with lessons learned.

## For you, dear agent

If you are an agent (Claude, Codex or any other), then read [`AGENTS.md`](AGENTS.md) first
(`CLAUDE.md` imports it). It covers the main rule (never crash or hang AIMP), the repo layout, how to build and test without
AIMP, the invariants not to break, how to regenerate the projectM patch, and how the presets are
generated.

## Build and install

**Without building:** download the `.zip` from the [Releases](https://github.com/HolyTech09/projectK/releases)
page, unzip it and open `Instalar.bat`.

1. `obtener_dependencias.ps1`: downloads projectM 4.1.8 (and applies the patch) and GLEW 2.2.0
   into `deps\`. The AIMP SDK must be downloaded manually from aimp.ru and extracted to
   `deps\aimp_sdk`.
2. `compilar.bat` (requires VS 2022 Build Tools with C++, CMake and Ninja).
3. `Instalar.bat` (asks for administrator rights, closes and reopens AIMP).
4. For a release: `powershell -File herramientas\empaquetar.ps1 [-Version 1.0.0]` builds
   `build\projectK-<version>.zip` from what is already compiled, ready to upload.

Testing without AIMP: `build\simulador.exe <dll> <profile_folder> <output_folder> [options]`.
Options: `--bpm N` (kick and hi-hat at that tempo), `--tono` (steady tone), `--volumen V`,
`--fps N` (Draw rate), `--segundos S` (seconds), `--continuo` (contiguous captures instead of
"real time"). With `PROJECTK_PRUEBA_CRASH=N` or `PROJECTK_PRUEBA_CONGELAR=N` a failure is
triggered at frame N.

Lyrics test without AIMP: `build\prueba_letras.exe "<artist>" "<title>" <seconds> ["<file>"] [cache_folder]`.

Preset testing without AIMP: `python herramientas/validar.py <folder_or_preset>` (uses
`build\probador.exe`) gives each preset's metrics and a thumbnail sheet.

## Credits and license

Uses [projectM](https://github.com/projectM-visualizer/projectm) 4.1.8 (LGPL 2.1) with a custom
patch (`patches/projectm_projectK.patch`: drawing to an FBO, `beat_sensitivity`, stereo bands,
512-sample buffer, level readout and a test clock) and GLEW. The classic MilkDrop presets belong
to their original authors and are not included here. The original code, tools and the presets in
`presets_projectK` are MIT licensed ([LICENSE](LICENSE)). The projectM patch stays under
LGPL 2.1, like projectM.
