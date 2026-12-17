# Guide to creating projectK presets

*Translated from the Spanish original: [GUIA_PRESETS.md](GUIA_PRESETS.md).*

Our own presets are generated with Python (`herramientas/milk.py`) and saved to
`presets_projectK/<Género>/projectK - <Género> - <Título>.milk` (`<Género>` = genre, `<Título>` = title). Each genre has its own script
`herramientas/presets/gen_<género>.py`, which regenerates all of that genre's presets when run.

## Workflow
1. Write/edit `herramientas/presets/gen_<género>.py` (it imports `milk.py`; see its docstring).
2. `python herramientas/presets/gen_<género>.py` → writes the `.milk` files.
3. `python herramientas/validar.py presets_projectK/<Género> --salida <carpeta_validación>` →
   renders each preset with real projectM (without AIMP) and applies the criteria. Look at `hoja.png` (contact sheet).
4. Repeat until all of them pass and look good and distinct from one another.

## Equation language (per_frame, per_pixel, waves, shapes)
MilkDrop syntax (ns-eel): `a = expr;` separated by `;`. No `if {}`: use
`if(cond, a, b)`, `above(a,b)`, `below(a,b)`, `equal(a,b)`, `band`, `bor`, `bnot`.
Functions: `sin cos tan asin acos atan atan2 abs sqr sqrt pow exp log log10 min max sign int rand(n)
sigmoid`. `%` is integer modulo. Undeclared variables are 0 and persist across frames within the
same section (useful for accumulators).

- Audio (per_frame and everything else): `bass mid treb` (≈1 = the song's normal level, 1.5+ = hit),
  `bass_att mid_att treb_att` (smoothed version). They are RELATIVE to the recent average: the same at
  high or low volume.
- Time: `time` (s), `frame`, `fps`, `progress` (0..1 within the preset).
- per_frame outputs: `zoom rot warp cx cy dx dy sx sy decay wave_r wave_g wave_b wave_a wave_x wave_y
  wave_mode wave_mystery ob_* ib_* mv_* echo_zoom echo_alpha gamma darken brighten invert solarize`.
- `q1..q32`: computed in per_frame and passed to per_pixel, waves, shapes and shaders (read-only there).
- per_pixel (each mesh point): input `x y rad ang` (+ the q's); output `zoom rot warp cx cy dx dy sx sy`.
- Waves (max. 4): per_point uses `sample` (0..1), `value1 value2` (waveform or spectrum L/R), output
  `x y r g b a`. The wave's per_frame can use `t1..t8` to pass values to per_point.
- Shapes (max. 4): per_frame with `x y rad ang sides r g b a r2 g2 b2 a2 border_* textured tex_zoom
  tex_ang`, `instance` and `num_inst` (multiple copies of the shape).

## Shaders (optional, MilkDrop 2 HLSL)
```
shader_body
{
    ret = tex2D(sampler_main, uv).xyz;
}
```
- warp: applied to the previous image (feedback). comp: what is shown on screen.
- Available: `uv uv_orig rad ang time fps frame bass mid treb vol bass_att mid_att treb_att
  q1..q32 aspect texsize (xy = size, zw = 1/size) rand_frame rand_preset roam_cos roam_sin
  slow_roam_cos slow_roam_sin hue_shader`.
- Samplers: `sampler_main sampler_fw_main sampler_fc_main sampler_pw_main sampler_noise_lq
  sampler_noise_mq sampler_noise_hq sampler_noisevol_lq` and blur with `GetBlur1(uv) GetBlur2(uv)
  GetBlur3(uv)` (in comp and warp). Functions: `lerp saturate frac dot length normalize pow sin cos
  abs min max clamp step smoothstep tex2D tex3D`.
- Keep them simple: projectM's HLSL→GLSL translator is strict. Declare types
  (`float2 d = ...;`), use float literals (`1.0`), no `#define` and no custom functions.
  A shader error does not break AIMP, but the preset looks wrong: `validar.py` flags it as a failure.

## Sync with the music (the most important part)
- The hit: `golpe = above(bass, bass_att*1.25)` (`golpe` = hit) or better, an envelope with decay:
  `q1 = max(q1*0.85, (bass - bass_att)*2)`; use `q1` for zoom, brightness, shape size, color.
- Separate the layers: bass → scale/zoom/pulse; mids → rotation/shape; treble → flashes,
  particles, fine details.
- Avoid full-screen white flashing; prefer color/size pulses.
- In quiet parts (no drums) there should still be an image and gentle motion.

## Automatic criteria (validar.py)
Loads without errors; with rhythm: image ≥ 25 % of the screen, brightness 0.06–0.75, burn-in ≤ 20 %,
motion ≥ 0.004, **reaction ≥ 0.35**; in calm: image ≥ 15 %; render ≤ 4 ms at 320×180.

That is the minimum for "not broken". For it to **look good** (above all as a wallpaper, where an
almost black preset looks switched off) aim for: image ≥ 45 %, brightness ≥ 0.12, image in calm ≥ 35 %
and motion ≥ 0.010. When a preset falls short, what usually works is bigger shapes and orbits,
feedback (zoom/rot) that fades less so the trails fill the screen, and a bit more color gain in the
comp, without turning into flat white blobs.

## Rules
- Original work: you may study the format of the presets in
  `C:\Program Files\AIMP\Plugins\aimp_projectM\presets`, but do not copy their code.
- ASCII only in the `.milk` files (titles without accents or ñ).
- Each preset in a genre must look clearly different from the others.
