# Guía para crear presets projectK

Los presets propios se generan con Python (`herramientas/milk.py`) y se guardan en
`presets_projectK/<Género>/projectK - <Género> - <Título>.milk`. Cada género tiene su script
`herramientas/presets/gen_<género>.py`, que al ejecutarse regenera todos sus presets.

## Flujo
1. Escribir/editar `herramientas/presets/gen_<género>.py` (importa `milk.py`, ver su docstring).
2. `python herramientas/presets/gen_<género>.py` → escribe los `.milk`.
3. `python herramientas/validar.py presets_projectK/<Género> --salida <carpeta_validación>` →
   dibuja cada preset con projectM real (sin AIMP) y aplica los criterios. Mirar `hoja.png`.
4. Repetir hasta que todos pasen y se vean bien y distintos entre sí.

## Lenguaje de ecuaciones (per_frame, per_pixel, olas, figuras)
Sintaxis de MilkDrop (ns-eel): `a = expr;` separadas por `;`. Sin `if {}`: usar
`if(cond, a, b)`, `above(a,b)`, `below(a,b)`, `equal(a,b)`, `band`, `bor`, `bnot`.
Funciones: `sin cos tan asin acos atan atan2 abs sqr sqrt pow exp log log10 min max sign int rand(n)
sigmoid`. `%` es módulo entero. Variables no declaradas valen 0 y persisten entre cuadros dentro de
la misma sección (útil para acumuladores).

- Audio (per_frame y todo lo demás): `bass mid treb` (≈1 = nivel normal de la canción, 1.5+ = golpe),
  `bass_att mid_att treb_att` (versión suavizada). Son RELATIVOS al promedio reciente: igual con
  volumen alto o bajo.
- Tiempo: `time` (s), `frame`, `fps`, `progress` (0..1 dentro del preset).
- Salidas per_frame: `zoom rot warp cx cy dx dy sx sy decay wave_r wave_g wave_b wave_a wave_x wave_y
  wave_mode wave_mystery ob_* ib_* mv_* echo_zoom echo_alpha gamma darken brighten invert solarize`.
- `q1..q32`: se calculan en per_frame y llegan a per_pixel, olas, figuras y shaders (solo lectura ahí).
- per_pixel (cada punto de la malla): entrada `x y rad ang` (+ las q); salida `zoom rot warp cx cy dx dy sx sy`.
- Olas (máx. 4): per_point usa `sample` (0..1), `value1 value2` (onda o espectro L/R), salida
  `x y r g b a`. per_frame de la ola puede usar `t1..t8` para pasar valores a per_point.
- Figuras (máx. 4): per_frame con `x y rad ang sides r g b a r2 g2 b2 a2 border_* textured tex_zoom
  tex_ang`, `instance` y `num_inst` (varias copias de la figura).

## Shaders (opcionales, HLSL de MilkDrop 2)
```
shader_body
{
    ret = tex2D(sampler_main, uv).xyz;
}
```
- warp: se aplica a la imagen previa (feedback). comp: lo que se ve en pantalla.
- Disponibles: `uv uv_orig rad ang time fps frame bass mid treb vol bass_att mid_att treb_att
  q1..q32 aspect texsize (xy = tamaño, zw = 1/tamaño) rand_frame rand_preset roam_cos roam_sin
  slow_roam_cos slow_roam_sin hue_shader`.
- Samplers: `sampler_main sampler_fw_main sampler_fc_main sampler_pw_main sampler_noise_lq
  sampler_noise_mq sampler_noise_hq sampler_noisevol_lq` y blur con `GetBlur1(uv) GetBlur2(uv)
  GetBlur3(uv)` (en comp y warp). Funciones: `lerp saturate frac dot length normalize pow sin cos
  abs min max clamp step smoothstep tex2D tex3D`.
- Mantenerlos sencillos: el traductor HLSL→GLSL de projectM es estricto. Declarar tipos
  (`float2 d = ...;`), literales flotantes (`1.0`), nada de `#define` ni funciones propias.
  Un error de shader no rompe AIMP pero el preset se ve mal: `validar.py` lo marca como falla.

## Sincronía con la música (lo más importante)
- El golpe: `golpe = above(bass, bass_att*1.25)` o mejor, una envolvente con caída:
  `q1 = max(q1*0.85, (bass - bass_att)*2)`; usar `q1` para zoom, brillo, tamaño de figuras, color.
- Distinguir capas: graves → escala/zoom/pulso; medios → rotación/forma; agudos → destellos,
  partículas, detalles finos.
- Evitar parpadeo de pantalla completa en blanco; preferir pulsos de color/tamaño.
- Que en partes tranquilas (sin batería) siga habiendo imagen y movimiento suave.

## Criterios automáticos (validar.py)
Carga sin errores; con ritmo: imagen ≥ 25 % de la pantalla, brillo 0.06–0.75, quemado ≤ 20 %,
movimiento ≥ 0.004, **reacción ≥ 0.35**; en calma: imagen ≥ 15 %; render ≤ 4 ms a 320×180.

Ese es el mínimo para no estar roto. Para que **se vea bien** (sobre todo como fondo de pantalla, donde
un preset casi negro parece apagado) apunta a: imagen ≥ 45 %, brillo ≥ 0.12, imagen en calma ≥ 35 %
y movimiento ≥ 0.010. Si un preset queda corto, lo que suele funcionar es agrandar las figuras y su
órbita, que el feedback (zoom/rot) se desvanezca menos para que las estelas llenen la pantalla, y algo
más de ganancia de color en el comp, sin llegar a manchas blancas planas.

## Reglas
- Trabajo original: se puede estudiar el formato de los presets de
  `C:\Program Files\AIMP\Plugins\aimp_projectM\presets`, pero no copiar su código.
- Solo ASCII en los `.milk` (títulos sin acentos ni ñ).
- Cada preset de un género debe verse claramente distinto de los demás.
