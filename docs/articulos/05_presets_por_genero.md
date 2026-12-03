# 5. Presets por género sin iconografía: 96 visuales abstractos para 12 géneros musicales y lo que las métricas automáticas pueden y no pueden decir de ellos

**Resumen.** projectK incluye 96 presets originales de MilkDrop, ocho por cada uno de 12 géneros: Salsa, Cumbia, Reggaetón, Regional Mexicano, Rock, Metal, Electrónica, Hip-Hop, Pop, Jazz, Clásica y Ambient. Se generan con código (`herramientas/milk.py` y un `gen_<género>.py` por género) en un ciclo de agentes: diseño, crítica independiente y revisión. El bucle de retroalimentación es `validar.py`, que dibuja cada preset con projectM real y un reloj simulado. Hubo dos versiones. La primera (v1) era figurativa, con escenas y objetos, y el usuario la rechazó porque "se veía demasiado IA". La segunda (v2) es abstracta y psicodélica: el género se expresa solo con la paleta, el carácter del movimiento y la respuesta al ritmo.

Validamos de nuevo las dos versiones con el mismo probador. **Ambas pasan 96/96 los criterios automáticos** (v2 en tres de sus cuatro corridas; en la otra, un preset excedió el límite de tiempo de render, 4,19 ms contra 4 ms, con la máquina cargada). Una corrida adicional de la revisión independiente reprodujo el 96/96, la reacción mínima (0,389) y las medias globales. Por lo tanto, los criterios no detectan lo que motivó el rechazo. Lo que sí cambia de forma medible:

- **Movimiento.** v2 tiene 2,7× más movimiento entre cuadros con ritmo (media 0,0447 contra 0,0164; δ de Cliff = 0,74; p < 0,001 por permutación) y 2,9× más en calma (0,0367 contra 0,0127). Sube en los 12 géneros.
- **Reacción al bombo.** No cambia de forma significativa (r = 0,658 contra 0,642; p = 0,40).
- **Color.** El género se volvió más recuperable a partir del color. Un clasificador de centroide con validación "deja uno fuera", entrenado solo con el histograma de tono de una miniatura, acierta el género en el 55,2 % de los presets de v2 contra el 38,5 % de v1 (azar ≈ 8,7 %). La razón entre la distancia de tono entre géneros y dentro de un género sube de 1,30 a 1,51.
- **Forma.** La estructura espacial (luminancia 32×18) no lleva información de género en ninguna de las dos versiones (razón 1,01).
- **Ritmo.** Las constantes de caída de las envolventes de graves van de una vida media de 32 ms (Metal) a 110 ms (Ambient). Este orden coincide con el carácter rítmico que declaran los scripts.

La evaluación estética final sigue siendo humana. Ninguna de estas cifras sustituye la opinión de quien mira.

---

## 5.1 Introducción

MilkDrop (Geiss, 2001–2007) y su reimplementación libre projectM definen un preset como un pequeño programa: ecuaciones por cuadro y por vértice de una malla de deformación, hasta cuatro ondas y cuatro figuras, y desde MilkDrop 2 dos *shaders* HLSL (*warp*, que deforma la imagen anterior, y *comp*, que compone lo que se ve). La retroalimentación de la imagen previa produce las estelas, túneles y caleidoscopios característicos del género visual.

El objetivo de los presets propios de projectK es doble: que se sincronicen bien con la música (graves, medios y agudos controlan cosas distintas) y que *evoquen* un género musical sin depender de él. AIMP no sabe qué género suena; los presets se agrupan por carpetas y el usuario elige. La pregunta de diseño es entonces: **¿puede un visual "sonar" a cumbia o a metal sin dibujar un acordeón o una guitarra?**

Este artículo documenta cómo se generaron los 96 presets, cómo se mapea cada género a parámetros, cómo fue la iteración v1→v2, y mide con el probador del proyecto qué cambió entre versiones y cuánta diversidad hay dentro de cada género.

## 5.2 Sistema y flujo de generación

### 5.2.1 Herramientas

- `herramientas/milk.py`: biblioteca que serializa un objeto `Preset` (valores base, `init`, `frame`, `pixel`, `olas`, `figuras`, `warp`, `comp`) al formato `.milk` 201, partiendo el código en `per_frame_N=`, `warp_N=`, etc.
- `herramientas/presets/gen_<género>.py` (12 scripts, 15–22 KB cada uno): cada uno define una función común de sincronía (`ritmo()`, `envolventes()` o `sincronia()`) y ocho presets, y al ejecutarse regenera la carpeta `presets_projectK/<Género>/`.
- `herramientas/validar.py`: llama a `build/probador.exe`, que carga cada preset en libprojectM 4.1.8 (con el parche del proyecto), lo dibuja fuera de pantalla a 320×180 y 60 fps con un reloj simulado y dos señales sintéticas, y aplica los criterios de `GUIA_PRESETS.md`.
- `herramientas/hoja_contactos.py`: arma una hoja de miniaturas (la hoja completa de v2 está en [`docs/presets_projectK.png`](../presets_projectK.png), 1600×4200 px).

### 5.2.2 El probador y sus métricas

Las métricas salen de `test/probador.cpp` y se describen aquí porque todo lo demás depende de ellas. Cada preset se dibuja 6 s con la señal **ritmo** y luego 6 s con la señal **calma**. Se descarta el primer segundo de cada tramo.

- **ritmo**: 124 BPM, bombo en cada tiempo, tarola en 2 y 4, hi-hat en corcheas, bajo y acordes.
- **calma**: acordes a 220 Hz cuya envolvente oscila con un periodo de 6 s, sin percusión.

Por cuadro se calcula:

| Métrica | Definición (código) |
|---|---|
| `brillo` | luminancia media Rec. 709 / 255 |
| `con_imagen` | fracción de píxeles con luminancia > 0,06 |
| `quemado` | fracción de píxeles con R, G y B > 245 |
| `colorido` | media de (max − min)/255 por píxel |
| `movimiento` | media de \|ΔRGB\|/765 entre cuadros consecutivos |
| `reaccion` | max(corr(movimiento, graves), corr(brillo, graves)), Pearson, con los graves de `projectm_projectk_get_levels` |
| `ms` | tiempo de render + lectura por cuadro (reloj real) |

Criterios para pasar: `con_imagen` ≥ 0,25; brillo entre 0,06 y 0,75; `quemado` ≤ 0,20; `movimiento` ≥ 0,004; `reaccion` ≥ 0,35; en calma, `con_imagen` ≥ 0,15; `ms` ≤ 4. Además, el preset no puede tener errores de ecuaciones ni de shaders.

La miniatura es el cuadro situado a 2/3 del tramo con ritmo.

### 5.2.3 Flujo de agentes

Los presets se escribieron con un flujo de tres papeles. Cada uno es un agente con contexto propio:

1. **Diseño.** Escribe o modifica `gen_<género>.py` con la guía como contrato y ejecuta el script.
2. **Crítica independiente.** Otro agente, que no escribió el código, mira la hoja de miniaturas y los números de `validar.py` y señala presets repetidos, apagados, que no reaccionan o que rompen el estilo.
3. **Revisión.** El diseñador corrige y vuelve a validar hasta que todo pasa y la crítica no tiene objeciones de peso.

Es una variante con varios agentes del patrón de refinamiento iterativo con retroalimentación (Madaan et al., 2023). La retroalimentación no es solo la opinión de un modelo: también incluye la medición objetiva del probador y la imagen real que produce projectM.

Restricciones que comparten todos los scripts (de la guía y de los docstrings):

- Trabajo original: se pueden estudiar los 1910 presets clásicos, pero no copiar su código.
- `.milk` en ASCII.
- Shaders sencillos, por lo estricto del traductor HLSL→GLSL de projectM.
- Acumuladores de fase envueltos para sesiones largas.
- En Metal, un límite de fotosensibilidad: con doble bombo hay de 12 a 15 golpes por segundo, así que los golpes encienden elementos locales y nunca destellan en blanco a pantalla completa. Esto sigue el espíritu del criterio de tres destellos de WCAG 2.x (W3C, 2018, criterio 2.3.1).

### 5.2.4 La iteración: de figurativo a abstracto

La **v1** expresaba el género con objetos y escenas. Las miniaturas lo muestran sin ambigüedad (Figura 5.1): un teclado de piano en Salsa, un acordeón en Cumbia, una bola de espejos en Reggaetón, cactus y un atardecer en Regional Mexicano, una batería en Rock, una grabadora y un tocadiscos en Hip-Hop, una copa de martini y una nota musical en Jazz, medusas en Ambient. El usuario la rechazó porque "se veía demasiado IA".

La **v2** reescribió los 12 scripts con otra instrucción, explícita en cada docstring: estilo abstracto o psicodélico, "nada figurativo" (el de Rock añade "sin escenarios, objetos ni paisajes"). El género se expresa solo con (a) la paleta, (b) el carácter del movimiento y (c) cómo responde al ritmo. Las técnicas pasan a ser las del MilkDrop clásico: retroalimentación con estelas, simetrías, túneles, moiré, plasma de ruido, espirógrafos, recursión por zoom y giro, y contornos de campos escalares. Varias son técnicas clásicas de textura procedural (ruido y plasma: Perlin, 1985; Ebert et al., 2003) aplicadas dentro del bucle de retroalimentación de MilkDrop; el planteamiento general —un generador por código más un evaluador automático— es el de la generación procedural de contenido (Shaker et al., 2016).

![Mosaico v1](figuras/fig05_0_mosaico_v1.png)
![Mosaico v2](figuras/fig05_0_mosaico_v2.png)

*Figura 5.1. Miniaturas del probador (cuadro a 2/3 de la señal con ritmo), una fila por género en el orden Salsa, Cumbia, Reggaetón, Regional Mexicano, Rock, Metal, Electrónica, Hip-Hop, Pop, Jazz, Clásica y Ambient. Arriba, v1 figurativa; abajo, v2 abstracta. Generadas por `analizar.py`.*

Un indicio de este cambio aparece en la estructura de los archivos (`estructura.csv`). En v1, 37 de 96 presets usan shader *warp*; en v2 son 78 de 96. Las figuras geométricas (*shapes*) por preset bajan de 0,77 a 0,16 de media. Lo figurativo se dibujaba con figuras y ondas compuestas en el *comp*. Lo abstracto vive en la retroalimentación del *warp*.

## 5.3 Cómo se mapea un género a parámetros

### 5.3.1 Bandas y papeles

Los 12 scripts siguen la misma asignación de capas, adaptada a la instrumentación de cada género:

| Banda | Papel común | Ejemplos de adaptación (docstrings) |
|---|---|---|
| graves (`q1`) | escala, zoom, pulso de brillo | Cumbia: un "resorte" amortiguado que recibe un empujón en cada golpe. Reggaetón: sub 808 sostenido (caída 0,95) para lo que "retumba". Regional: "rebote de dos tiempos" de la tuba (k mod 2 alterna arriba/abajo) |
| medios (`q2`) | giro, torsión, forma | Rock y Metal: las guitarras retuercen. Salsa: congas y piano tuercen las curvas. Jazz: vientos y piano desvían |
| agudos (`q3`) | destellos, detalle fino | Cumbia: la guacharaca como rayado fino. Metal: platillos como esquirlas. Jazz: el ride como brillo fino |
| contadores | patrón métrico | Salsa: clave 3+2 (el sentido cambia en los golpes 1-2-3 y 4-5 de cada ciclo de cinco). Reggaetón: posición en el compás dembow (k mod 4). Jazz: reloj con swing largo-corto |

Todas las bandas son relativas al promedio reciente (`bass` ≈ 1 es el nivel normal), así que los presets no dependen del volumen.

### 5.3.2 Tempo y caída de las envolventes

Cada script usa envolventes de ataque instantáneo y caída geométrica, `e ← max(e·k, x)`. La vida media en segundos es t½ = ln 0,5 / (ln k · fps). La Tabla 5.1 se extrajo **del código**, con los valores por defecto de la función común de cada script. Los presets casi nunca los cambian, con tres excepciones (columnas `llamadas_que_cambian_caida` y `k_graves_efectivo_*` de `caidas.csv`): un preset de Metal (`c_bombo=0.62`, t½ ≈ 24 ms), dos de Ambient (graves 0,89, t½ ≈ 98 ms) y **los ocho de Clásica**, que pasan argumentos posicionales: graves 0,86–0,88 (77–90 ms), medios 0,92–0,93 y agudos 0,85 (71 ms) en todos, de modo que el valor por defecto de agudos de Clásica (0,86) no lo usa ningún preset.

*Comando:* `python investigacion/e5_generos/extraer_caidas.py` → `investigacion/e5_generos/caidas.csv`.

*Tabla 5.1. Constantes de caída por cuadro (valores por defecto de la función común) y vida media a 60 fps. Para Clásica, ver arriba los valores que usan realmente sus presets.*

| Género | k graves | t½ graves (ms) | k medios | t½ medios (ms) | k agudos | t½ agudos (ms) | normaliza por fps | tempo declarado |
|---|---|---|---|---|---|---|---|---|
| Metal | 0,70 | 32 | 0,75 | 40 | 0,62 | 24 | sí | doble bombo, 12–15 golpes/s |
| Pop | 0,76 | 42 | 0,85 | 71 | 0,70 | 32 | no | 100–130 BPM |
| Electrónica | 0,80 | 52 | 0,86 | 77 | 0,70 | 32 | no | 120–175 BPM |
| Rock | 0,80 | 52 | 0,84 | 66 | 0,70 | 32 | sí | — |
| Salsa | 0,80 | 52 | 0,85 | 71 | 0,74 | 38 | sí | "tempo alto" |
| Regional Mexicano | 0,82 | 58 | 0,86 | 77 | 0,78 | 46 | no | — |
| Cumbia | 0,86 | 77 | 0,88 | 90 | 0,80 | 52 | sí | "tempo medio" |
| Reggaetón | 0,86 | 77 | 0,90 | 110 | 0,80 | 52 | no | — |
| Jazz | 0,86 | 77 | 0,91 | 122 | 0,82 | 58 | no | — |
| Hip-Hop | 0,88 | 90 | 0,84 | 66 | 0,70 | 32 | no | 70–100 BPM |
| Clásica | 0,88 | 90 | 0,92 | 139 | 0,86 | 77 | no | — |
| Ambient | 0,90 | 110 | 0,94 | 187 | 0,88 | 90 | no | — |

El orden es coherente con la intención declarada. Los géneros de golpe rápido y seco (Metal, Pop, Electrónica, Rock, Salsa) caen en 32–52 ms. Los de pulso más lento o legato (Hip-Hop, Clásica, Ambient) caen en 90–110 ms. En Hip-Hop los agudos tienen una caída muy corta (32 ms, los hi-hats del trap) y los graves una larga (90 ms, la cola del 808).

Las constantes las eligieron los agentes de diseño "a oído" y con la crítica de las miniaturas. **No** salen de una optimización contra música real del género.

Hay dos observaciones técnicas. Primera: solo 4 de los 12 scripts (Salsa, Cumbia, Rock, Metal) normalizan la caída por fps (`pow(k, 60/fps)`). En los otros ocho, la vida media en segundos se alarga si AIMP dibuja a menos de 60 fps (a 30 fps se duplica). Segunda: aunque la caída sea parecida, la entrada no es la misma en todos los géneros. Unos usan `bass − 1` (Ambient, Clásica, Jazz, Pop, Reggaetón, Regional), otros `bass − 0,95` (Rock, Metal), `bass − 0,92·bass_att` (Electrónica, Hip-Hop) o `bass − max(1,1; 0,9·bass_att)` (Salsa, Cumbia), y la ganancia de graves va de 1 (sin ganancia, Ambient y Clásica) a 2,2.

### 5.3.3 Paleta

La paleta declarada en cada docstring es la siguiente:

- **Salsa**: rojos, naranjas, dorados y magenta.
- **Cumbia**: neón de sonidero (verde, rosa, amarillo, azul eléctrico).
- **Reggaetón**: morado, magenta y cian sobre negro.
- **Regional Mexicano**: verde, blanco, rojo, dorado, terracota y rosa mexicano.
- **Rock**: ámbar, rojo y blanco cálido.
- **Metal**: negro, rojo sangre, naranja fuego, gris acero y blanco frío solo en los golpes.
- **Electrónica**: cian, magenta, lima y ultravioleta.
- **Hip-Hop**: dorado, púrpura, naranja y verde.
- **Pop**: rosa, turquesa, lila y amarillo pastel.
- **Jazz**: azul profundo, ámbar, cobre, crema y verde botella.
- **Clásica**: marfil, oro viejo, cobalto, burdeos y salvia.
- **Ambient**: azules, turquesa, lavanda, rosa suave y verde aurora.

La paleta *medida* en las miniaturas está en la Figura 5.3 y la Tabla 5.4.

## 5.4 Método experimental

Todos los comandos se ejecutan desde la raíz del repositorio. `<respaldo_v1>` es la copia de seguridad de la carpeta `presets_projectK` de v1, que no está en el repositorio. Las salidas grandes (miniaturas BMP) van a `%TEMP%`.

| Exp. | Comando | Salida |
|---|---|---|
| E5.1 | `python investigacion/e5_generos/correr_validacion.py <respaldo_v1> v1 %TEMP%/exp_e5_generos/v1` y lo mismo con `presets_projectK` y las etiquetas `v2_r1`, `v2_r2` y `v2_r3` | `resultados_*.jsonl`, `tiempos.csv` |
| E5.2 | `python investigacion/e5_generos/extraer_caidas.py` | `caidas.csv` |
| E5.3 | `python investigacion/e5_generos/comparar_previa.py <validación previa de v2>` | `determinismo_vs_previa.json` |
| E5.4–E5.7 | `python investigacion/e5_generos/analizar.py %TEMP%/exp_e5_generos/v1/miniaturas %TEMP%/exp_e5_generos/v2_r1/miniaturas <respaldo_v1>` | `tabla_generos_v1.csv`, `tabla_generos_v2.csv`, `v1_vs_v2.json`, `diversidad.json`, `determinismo.json`, `color_genero.csv`, `estructura.csv`, figuras `fig05_*` |
| Revisión (a) | `build\probador.exe %TEMP%\exp_e5_revision\v2_rev.jsonl "<texturas de projectM>" presets_projectK` y luego `python investigacion/e5_generos/reproducir_revision.py %TEMP%/exp_e5_revision/v2_rev.jsonl` | `reproduccion_revision.json` |
| Revisión (b) | `python investigacion/e5_generos/origen_no_determinismo.py` | `origen_no_determinismo.json` |

La revisión independiente volvió a ejecutar `analizar.py` sobre las mismas miniaturas y obtuvo salidas idénticas byte a byte en todas las tablas y JSON (las permutaciones usan semilla fija), y volvió a ejecutar `extraer_caidas.py` con los mismos valores.

Cada validación completa (96 presets × 12 s simulados) tardó 147–168 s de reloj real.

Estadística:

- **v1 contra v2.** Diferencia de medias con prueba de permutación de dos colas (10 000 permutaciones, semilla fija) y tamaño de efecto δ de Cliff (Cliff, 1993). Las muestras son independientes (96 contra 96), porque los presets de v1 y v2 no se corresponden uno a uno.
- **Color.** Por miniatura se calcula un histograma de tono HSV de 24 cubetas, ponderado por saturación × valor y limitado a los píxeles con valor > 0,06. La distancia entre dos histogramas es la de variación total (0 = iguales, 1 = disjuntos).
- **Forma.** La miniatura se reduce a 32×18 en luminancia y la distancia es 1 − r de Pearson.
- **Código.** Distancia de Jaccard entre los conjuntos de 5-gramas de *tokens* del código de ecuaciones y shaders, con los números normalizados a un solo token.
- **Separabilidad del género.** Clasificador de centroide más cercano (L1) con validación "deja uno fuera". El valor p se obtiene con 1000 permutaciones de las etiquetas.

## 5.5 Resultados

### 5.5.1 Repetibilidad del probador (E5.1, E5.3)

Las tres corridas de v2 dieron resultados **idénticos** en 85 de los 96 presets (todas las métricas salvo `ms`, en ritmo y en calma; campo `presets_identicos_entre_corridas` de `determinismo.json`). En los 11 restantes, la diferencia máxima entre corridas fue de 0,032 en `reaccion`, 0,0047 en `movimiento` y 0,112 en `con_imagen` (este último en "Regional Mexicano – Marea Terracota"). El reloj y las señales del probador son deterministas (el "ruido" de tarola y hi-hat es una función del índice de muestra). El origen probable son las **texturas de ruido** de projectM: los 9 presets de v2 que muestrean `sampler_noise_*` están entre los 11 que varían, mientras que ninguno de los 6 que usan `rand()` en las ecuaciones varía (`origen_no_determinismo.json`). Dos presets que varían ("Electrónica – Espirógrafo Doble" y "Hip-Hop – Onda Expansiva") no usan ninguna de las dos cosas; su causa no se identificó. Que projectM regenere esas texturas con valores aleatorios en cada instancia es una hipótesis compatible con los datos, no verificada en su código.

Una cuarta corrida de la revisión (Revisión a) reprodujo el resultado: 96/96 pasan, los mismos 85 presets idénticos a r1, reacción mínima 0,389 en el mismo preset y medias globales iguales a r1 en la tercera cifra (reacción 0,658, movimiento 0,0446). La diferencia máxima de `brillo` con r1 fue 0,028, algo mayor que el rango entre r1–r3 (0,020).

Contra la validación con la que se cerraron los presets, las diferencias máximas fueron de 0,023 (`reaccion`) y 0,049 (`con_imagen`).

El tiempo de render medio por corrida fue de 1,46, 1,61 y 1,52 ms por cuadro. En la corrida 2 un preset ("Clásica – Arabesco de Marfil") midió 4,19 ms y no pasó el criterio de 4 ms. Esa corrida coincidió parcialmente con la ejecución de `analizar.py`; en las corridas 1 y 3, el mismo preset quedó por debajo del límite y el máximo global fue de 2,72 y 2,82 ms. El `ms` es la única métrica sensible a la carga de la máquina: debe leerse como orden de magnitud y no como límite exacto.

El `reaccion` mínimo de v2 fue de 0,389 en las tres corridas ("Hip-Hop – Golpe Seco"), un margen de 0,039 sobre el umbral.

### 5.5.2 Métricas por género en v2 (E5.1, corrida r1)

*Tabla 5.2. v2, señal con ritmo: media [mínimo–máximo] de los 8 presets de cada género. Fuente: `tabla_generos_v2.csv`.*

| Género | pasan | reacción | movimiento | brillo | colorido | con imagen | calma: con imagen (mín.) | calma: movimiento | ms (máx.) |
|---|---|---|---|---|---|---|---|---|---|
| Salsa | 8/8 | 0,62 [0,43–0,73] | 0,035 [0,017–0,052] | 0,14 | 0,31 | 0,63 | 0,58 (0,19) | 0,026 | 1,49 (1,97) |
| Cumbia | 8/8 | 0,50 [0,40–0,65] | 0,047 [0,019–0,083] | 0,16 | 0,17 | 0,61 | 0,55 (0,32) | 0,039 | 1,41 (1,95) |
| Reggaetón | 8/8 | 0,74 [0,68–0,86] | 0,062 [0,042–0,087] | 0,26 | 0,31 | 0,77 | 0,63 (0,45) | 0,045 | 1,53 (2,72) |
| Regional Mex. | 8/8 | 0,69 [0,44–0,84] | 0,060 [0,031–0,108] | 0,27 | 0,24 | 0,74 | 0,65 (0,43) | 0,047 | 1,84 (2,59) |
| Rock | 8/8 | 0,66 [0,43–0,81] | 0,048 [0,020–0,093] | 0,20 | 0,32 | 0,60 | 0,56 (0,29) | 0,034 | 1,46 (2,02) |
| Metal | 8/8 | 0,66 [0,51–0,86] | 0,046 [0,022–0,073] | 0,13 | 0,28 | 0,58 | 0,48 (0,26) | 0,032 | 1,25 (1,88) |
| Electrónica | 8/8 | 0,56 [0,48–0,70] | 0,050 [0,034–0,084] | 0,15 | 0,16 | 0,52 | 0,57 (0,41) | 0,072 | 1,29 (1,89) |
| Hip-Hop | 8/8 | 0,59 [0,39–0,68] | 0,053 [0,020–0,131] | 0,21 | 0,20 | 0,67 | 0,71 (0,43) | 0,070 | 1,42 (2,07) |
| Pop | 8/8 | 0,70 [0,51–0,86] | 0,041 [0,010–0,074] | 0,14 | 0,08 | 0,52 | 0,40 (0,27) | 0,023 | 1,44 (2,44) |
| Jazz | 8/8 | 0,72 [0,58–0,86] | 0,016 [0,011–0,032] | 0,18 | 0,13 | 0,73 | 0,70 (0,19) | 0,008 | 1,26 (1,45) |
| Clásica | 8/8 | 0,72 [0,54–0,89] | 0,048 [0,009–0,083] | 0,22 | 0,12 | 0,62 | 0,55 (0,32) | 0,029 | 1,52 (2,47) |
| Ambient | 8/8 | 0,75 [0,62–0,84] | 0,031 [0,007–0,048] | 0,24 | 0,15 | 0,76 | 0,69 (0,30) | 0,016 | 1,62 (2,23) |

Hay varios rasgos que coinciden con la intención:

- **Jazz** es el género más quieto con ritmo (0,016) y en calma (0,008), lo que encaja con su "movimiento fluido, orgánico, nada de cortes secos".
- **Metal** es el más oscuro (brillo 0,13) y su `quemado` es 0,000, como pide su regla de fotosensibilidad.
- **Electrónica** y **Hip-Hop** son los que más se mueven en calma (0,072 y 0,070), por sus fases continuas.

Hay también rasgos que **no** coinciden:

- **Ambient** y **Clásica** tienen la mayor reacción media (0,75 y 0,72), aunque sus caídas son las más largas. Una caída larga produce una envolvente más suave que sigue bien a una señal de graves que también es suave, y la correlación de Pearson no castiga eso.
- **Pop** tiene el menor colorido (0,08), aunque su paleta declarada está "saturada". El probador mide (max − min) por píxel sobre toda la pantalla, y Pop tiene fondos oscuros y tonos pastel claros.

La correlación de Spearman entre la t½ de graves de cada género y la media del género (n = 12, exploratoria, sin corrección) fue ρ = 0,70 con el brillo, 0,37 con la reacción, 0,07 con el movimiento y −0,27 con el colorido. Los géneros de caída larga resultan más brillantes, lo cual es plausible porque la envolvente pasa más tiempo alta. Con n = 12 y una sola señal de prueba esto no es evidencia de causalidad. Además, la t½ usada es la del valor por defecto; en Clásica los presets usan caídas algo más cortas (sección 5.3.2), lo que no cambia su posición relativa entre los géneros lentos pero sí resta precisión al cálculo.

### 5.5.3 v1 contra v2 (E5.4)

*Tabla 5.3. Comparación global (n = 96 contra 96). Fuente: `v1_vs_v2.json`.*

| Métrica | v1 media | v2 media | Δ | p (perm.) | δ de Cliff |
|---|---|---|---|---|---|
| ritmo · reacción | 0,642 | 0,658 | +0,016 | 0,40 | 0,08 |
| ritmo · movimiento | 0,0164 | 0,0447 | +0,0283 | < 0,001 | **0,74** |
| ritmo · brillo | 0,196 | 0,192 | −0,004 | 0,74 | 0,01 |
| ritmo · colorido | 0,182 | 0,206 | +0,025 | 0,09 | 0,10 |
| ritmo · con imagen | 0,704 | 0,646 | −0,058 | 0,07 | −0,17 |
| ritmo · ms | 1,32 | 1,46 | +0,14 | 0,04 | 0,19 |
| calma · movimiento | 0,0127 | 0,0367 | +0,0240 | < 0,001 | **0,67** |
| calma · con imagen | 0,681 | 0,591 | −0,091 | 0,007 | −0,23 |
| criterios aprobados | 96/96 | 96/96 | | | |

![Métricas v1 contra v2](figuras/fig05_1_metricas_v1_v2.png)

*Figura 5.2. Cada punto es un preset. Naranja: v1. Azul: v2. Las líneas discontinuas son los umbrales de `validar.py` (reacción ≥ 0,35, movimiento ≥ 0,004).*

El cambio más grande y más consistente es el **movimiento**: v2 se mueve más en los 12 géneros. La mediana pasa de 0,012 a 0,044 con ritmo y de 0,007 a 0,033 en calma. Muchos presets de v1 estaban justo sobre el umbral de 0,004 (Figura 5.2): 26 de 96 por debajo de 0,006, contra ninguno en v2 (mínimo 0,0065). Eran escenas casi estáticas con elementos que pulsan. Los de v2 son campos de retroalimentación que fluyen siempre.

La **reacción** al bombo no cambió: v2 supera a v1 en 6 de 12 géneros. Abstraer no costó sincronía, pero tampoco la mejoró. El brillo y el colorido globales son estadísticamente indistinguibles. v2 llena algo menos la pantalla (`con_imagen` −0,06 con ritmo y −0,09 en calma), porque tiene más fondo negro entre trazos. El costo de render subió 0,14 ms por cuadro de media, en línea con el uso más intenso del shader *warp*.

Además, **v1 pasa los mismos criterios que v2 (96/96)**. Los criterios automáticos se diseñaron para descartar presets rotos (negros, quemados, inmóviles, sordos o lentos), y eso lo cumplen las dos versiones. No miden si un preset parece hecho por una IA.

### 5.5.4 Color: ¿se reconoce el género? (E5.5)

![Tono por género](figuras/fig05_3_tono_por_genero.png)

*Figura 5.3. Histograma de tono medio de las 8 miniaturas de cada género (la altura es relativa al máximo de cada fila).*

*Tabla 5.4. Color medido en v2 (fuente: `color_genero.csv`). La concentración es la longitud del vector medio de tono: 1 es un solo tono y 0 son tonos repartidos por todo el círculo.*

| Género | tono medio | concentración | saturación (píxeles vivos) | 3 tonos dominantes (°) |
|---|---|---|---|---|
| Metal | 7° | 0,99 | 0,85 | 7, 352, 22 |
| Rock | 21° | 0,98 | 0,89 | 22, 7, 37 |
| Salsa | 359° | 0,96 | 0,90 | 7, 352, 337 |
| Ambient | 224° | 0,82 | 0,50 | 232, 217, 247 |
| Regional Mex. | 24° | 0,82 | 0,69 | 7, 22, 352 |
| Reggaetón | 260° | 0,80 | 0,68 | 292, 277, 262 |
| Hip-Hop | 18° | 0,64 | 0,65 | 37, 22, 277 |
| Electrónica | 231° | 0,48 | 0,69 | 202, 217, 277 |
| Pop | 286° | 0,45 | 0,43 | 262, 322, 277 |
| Clásica | 22° | 0,39 | 0,51 | 37, 232, 22 |
| Cumbia | 141° | 0,24 | 0,75 | 142, 52, 322 |
| Jazz | 321° | 0,04 | 0,50 | 232, 37, 217 |

Las paletas medidas reproducen las declaradas:

- Metal, Rock y Salsa son monocromas cálidas (concentración ≥ 0,96).
- Ambient es azul (224°) y Reggaetón es morado y magenta (260–292°).
- Cumbia es el único género con verde dominante (142°).
- Jazz y Clásica son bicromas, con ámbar (37°) y azul cobalto (232°) en oposición. Por eso su concentración es baja aunque solo usen dos tonos.

*Tabla 5.5. Separabilidad por género (fuente: `diversidad.json`).*

| Medida | v1 | v2 |
|---|---|---|
| distancia de tono dentro del género (media) | 0,626 | **0,540** |
| distancia de tono entre géneros (media) | 0,816 | 0,813 |
| razón entre / dentro (tono) | 1,30 | **1,51** |
| acierto del género por tono, LOO (azar por permutación) | 38,5 % (8,9 %), p ≤ 0,001 | **55,2 %** (8,7 %), p ≤ 0,001 |
| acierto del género por las 7 métricas del probador | 29,2 % (8,7 %), p ≤ 0,001 | 28,1 % (8,6 %), p ≤ 0,001 |
| razón entre / dentro (forma, luminancia 32×18) | 1,008 | 1,013 |
| géneros con diagonal < media de su fila (matriz de tono) | 12/12 | 12/12 |

![Distancias de tono v2](figuras/fig05_4_distancia_tono_v2.png)

*Figura 5.4. Distancia media de tono entre géneros en v2 (diagonal: dentro del género). La versión v1 está en [`fig05_4b_distancia_tono_v1.png`](figuras/fig05_4b_distancia_tono_v1.png).*

La v2, sin un solo objeto, permite adivinar el género a partir del color *mejor* que la v1 con sus acordeones y bolas de espejos (55 % contra 39 %). Una explicación compatible con la Figura 5.1 es que en v1 muchos géneros comparten fondos nocturnos violetas y oscuros, y la identidad recae en el objeto, no en el color. La v2 obliga a que la paleta cargue toda la identidad, y los agentes la hicieron más pura.

La **forma** (dónde hay luz en el cuadro) no lleva información de género en ninguna versión: la razón entre y dentro es ≈ 1,01. Esto coincide con el diseño de v2, donde cada preset de un género debía usar una técnica distinta.

El clasificador por métricas dinámicas (reacción, movimiento, brillo, etc.) acierta un 28–29 %. Supera al azar, pero no mejora de v1 a v2. Con una sola señal de 124 BPM para todos los géneros, el *carácter rítmico* que se diseñó por género apenas se ve en estas métricas.

Las confusiones de color son las esperables. Los pares de géneros más cercanos en v2 son Regional–Rock (0,52), Rock–Metal (0,56), Salsa–Metal (0,57) y Salsa–Regional (0,58): todos comparten el rojo y el naranja (0–40°). Los más lejanos son Reggaetón contra los cálidos y Rock contra Ambient (≈ 1,00, paletas disjuntas). Seis de los doce géneros tienen su tono medio en el arco de 359° a 24° (Salsa, Metal, Hip-Hop, Rock, Clásica y Regional Mexicano). **El color solo no basta para distinguir Salsa, Rock, Metal y Regional Mexicano.** Para eso quedan el movimiento y el patrón rítmico (clave, oompah), que estas métricas no capturan.

### 5.5.5 Diversidad dentro de cada género (E5.5, E5.6)

La distancia de tono dentro del género en v2 va de 0,22 (Metal) y 0,26 (Rock) hasta 0,73 (Cumbia), 0,70 (Electrónica) y 0,69 (Clásica). En Metal y Rock casi toda la variedad está en la forma: su distancia de forma intra-género es de 0,97 y 0,93, cerca de la de presets sin relación. Salsa es el género más homogéneo en forma (0,63): varios presets son curvas brillantes sobre negro con giro central.

El **código** de v2 es *más* parecido dentro de cada género que el de v1: la distancia de Jaccard dentro del género es 0,64 contra 0,77, y entre géneros es 0,92 en v2 y 0,94 en v1. En gran parte es un artefacto deseado: en v2 cada script comparte un bloque de sincronía (`ritmo()`/`envolventes()`) que se repite en sus ocho presets. El par más parecido de v2 ("Regional Mexicano – Rosa de Dos Tiempos" y "Zapateado Lissajous", distancia 0,36) comparte la técnica de curvas de Lissajous además del bloque común. Es el candidato más claro a una revisión de diversidad.

El código de v2 también es más corto: 52 líneas de media contra 72 en v1 (media de las medias por género de `estructura.csv`). Ambient tiene 35 y Regional de v1 tenía 110.

## 5.6 Discusión

**¿Puede un visual "sonar" a un género sin iconografía?** Los datos permiten una respuesta parcial y modesta. Lo que se puede medir es si el género es *recuperable* a partir del visual. Con el color solo, lo es en el 55 % de los casos, frente a un 8,7 % de azar. Eso significa que hay una firma visual consistente por género.

Que esa firma *evoque* el género para una persona es otra cuestión. La literatura sugiere un mecanismo por el que podría funcionar sin iconos: las asociaciones entre música y color en personas sin sinestesia están mediadas por la emoción. Música rápida, en tono mayor y enérgica se asocia a colores más saturados, claros y cálidos (Palmer et al., 2013), dentro del fenómeno más general de las correspondencias intermodales (Spence, 2011).

Las paletas de v2 son en parte de ese tipo emocional (cálidas y saturadas para Salsa y Metal, frías y poco saturadas para Ambient: saturación 0,50 contra 0,85–0,90) y en parte **culturales**: el neón de sonidero en Cumbia, el verde, blanco y rojo en Regional Mexicano. Las culturales son iconografía de bajo nivel, sin objetos pero con referencia, y su eficacia depende de quién mira. El carácter rítmico (clave 3+2, dembow, oompah, swing) es la parte más "musical" del diseño, y es justo la que el probador actual no puede evaluar: su señal de prueba es un 4/4 de 124 BPM para todos. Evaluarla exigiría música real del género y una referencia de pulsos, por ejemplo la salida de un seguidor de pulso clásico o neuronal (Scheirer, 1998; Ellis, 2007; Böck y Schedl, 2011), contra la cual medir cuándo reacciona el visual. Nótese también la asimetría con la clasificación automática de género *a partir del audio* (Tzanetakis y Cook, 2002): aquí el género no se infiere, lo fija la carpeta que elige el usuario.

**Las métricas automáticas son necesarias pero no suficientes.** Ambas versiones pasan 96/96. El rechazo de v1 no fue por algo que el probador mida. Lo que más diferencia a v2 en los números (2,7× más movimiento) es una consecuencia de pasar de escenas a campos de retroalimentación, no el motivo de la preferencia. "Se veía demasiado IA" es un juicio sobre estilo, originalidad y quizá sobre lo literal de la metáfora visual. Ninguna correlación de Pearson lo captura. El bucle de agentes con crítica independiente ayudó a cumplir la especificación, pero la especificación de v1 era la equivocada, y solo una persona la corrigió. Por eso la evaluación estética final de projectK es y debe ser humana: el probador filtra lo roto y la persona decide lo bello.

**Para la sincronía**, la abstracción no costó reacción (Δ = +0,016, no significativo). Las constantes de caída por género ordenan los géneros como se pretendía (Tabla 5.1). Que 8 de los 12 scripts no normalicen la caída por fps es una deuda técnica concreta: con menos de 60 fps, sus presets se vuelven más "lentos" de lo diseñado.

## 5.7 Limitaciones y amenazas a la validez

1. **Señal de prueba única.** Las métricas dinámicas se midieron con un único 4/4 sintético de 124 BPM y una calma armónica. No se probó con música real de cada género ni con sus tempos (Hip-Hop a 70–100, Electrónica hasta 175, doble bombo en Metal). `probador.exe` no admite otra señal y no se modificó el código. **No se pudo medir** si las caídas por género mejoran la sincronía con su propio género.
2. **La reacción es una correlación de Pearson** entre el cambio de imagen y los graves que entrega projectM, a 60 fps. No es una medida de latencia ni de alineación con el golpe percibido. Para la sincronía temporal fina, ver los artículos basados en el simulador. Este artículo no corrió el simulador.
3. **Miniatura única.** El color y la forma se midieron en un solo cuadro por preset (a 2/3 de la señal con ritmo), en 320×180. Los presets que cambian de paleta con el tiempo (contadores de golpes en Electrónica o Hip-Hop) quedan representados por un instante.
4. **No hay evaluación con personas.** No se midió si alguien reconoce el género, si v2 gusta más que v1 ni si "se ve menos IA". La única evidencia de preferencia es el rechazo de v1 por un usuario (n = 1). Un experimento de emparejamiento a ciegas visual–género con varios participantes es el siguiente paso natural.
5. **Comparación v1–v2 no pareada.** Los presets de v1 y v2 son distintos. Las pruebas comparan distribuciones y no pares, y los criterios de `validar.py` pudieron cambiar durante el desarrollo de v1. Aquí ambas versiones se validaron con los criterios actuales.
6. **No determinismo parcial.** 11 de 96 presets dan métricas distintas entre corridas (hasta 0,11 en `con_imagen`). Las tablas usan la corrida r1. Las conclusiones globales no cambian con r2 o r3, pero los valores por preset tienen ese margen. `ms` depende de la carga de la máquina (un caso de 4,19 ms en una corrida con otra carga). Durante la revisión, otros procesos del proyecto (probador, simulador y AIMP) se ejecutaban en paralelo, así que los `ms` de la corrida de revisión tampoco son de máquina limpia.
10. **Una corrida incompleta sin diagnóstico.** El primer intento de reproducción de la revisión (`validar.py` sobre `presets_projectK`) terminó tras 20 de 96 presets, sin mensaje de error en la salida, con otros procesos de projectM ejecutándose a la vez. El preset siguiente se probó por separado sin fallo y una segunda corrida completa terminó 96/96. No se investigó la causa; cualquier cifra de este artículo procede de corridas completas.
7. **El proceso de agentes no está registrado.** El número de rondas diseño→crítica→revisión por género, las objeciones de la crítica y el tiempo invertido no se conservaron en el repositorio, así que **no se pudieron medir**. El flujo se describe a partir de la guía, de los docstrings y del historial de trabajo, no de un registro auditable.
8. **Métricas de diversidad simples.** Variación total entre histogramas de tono, 1 − r sobre 32×18 y Jaccard de 5-gramas son aproximaciones gruesas a la similitud perceptual y estructural. No se usaron métricas perceptuales aprendidas. La similitud de código está inflada por el bloque de sincronía compartido.
9. **Los géneros son etiquetas amplias.** "Cumbia" incluye vallenato, bachata y merengue según su script, y "Regional Mexicano" agrupa banda, norteño y mariachi. Un visual por género no puede representar toda esa variedad.

## 5.8 Conclusiones

- Los 96 presets de v2 pasan todos los criterios automáticos, con un margen mínimo de reacción de 0,039. Funcionan con una sola tubería de generación por código y validación con projectM real.
- Pasar de figurativo a abstracto multiplicó el movimiento por 2,7–2,9, mantuvo la reacción al ritmo y aumentó la separabilidad del género por color (de 39 % a 55 % de acierto, con 8,7 % de azar). La forma no distingue géneros en ninguna versión.
- El mapeo género→parámetros es explícito y extraíble del código: vida media de graves de 32 ms (Metal) a 110 ms (Ambient), paleta declarada que se verifica en las miniaturas, y patrones métricos propios (clave, dembow, oompah, swing) que aún no se pueden evaluar con la señal de prueba actual.
- Las métricas automáticas filtran lo roto, pero no detectaron lo que hizo fallar a v1. El juicio estético es humano y debe seguir siéndolo.

## Referencias

- Böck, S., y Schedl, M. (2011). Enhanced beat tracking with context-aware neural networks. *Proc. 14th Int. Conference on Digital Audio Effects (DAFx-11)*, París.
- Cliff, N. (1993). Dominance statistics: Ordinal analyses to answer ordinal questions. *Psychological Bulletin*, 114(3), 494–509.
- Ebert, D. S., Musgrave, F. K., Peachey, D., Perlin, K., y Worley, S. (2003). *Texturing and Modeling: A Procedural Approach* (3.ª ed.). Morgan Kaufmann.
- Ellis, D. P. W. (2007). Beat tracking by dynamic programming. *Journal of New Music Research*, 36(1), 51–60.
- Geiss, R. (2001–2007). *MilkDrop* (1.x y 2.x), *plug-in* de visualización para Winamp, y su guía de autoría de presets. Nullsoft.
- Madaan, A., et al. (2023). Self-Refine: Iterative refinement with self-feedback. *Advances in Neural Information Processing Systems 36 (NeurIPS 2023)*.
- Palmer, S. E., Schloss, K. B., Xu, Z., y Prado-León, L. R. (2013). Music–color associations are mediated by emotion. *Proceedings of the National Academy of Sciences*, 110(22), 8836–8841. doi:10.1073/pnas.1212562110
- Perlin, K. (1985). An image synthesizer. *ACM SIGGRAPH Computer Graphics*, 19(3), 287–296.
- projectM contributors. *projectM: open-source reimplementation of MilkDrop*, libprojectM 4.1.x. https://github.com/projectM-visualizer/projectm
- Scheirer, E. D. (1998). Tempo and beat analysis of acoustic musical signals. *Journal of the Acoustical Society of America*, 103(1), 588–601.
- Shaker, N., Togelius, J., y Nelson, M. J. (2016). *Procedural Content Generation in Games*. Springer.
- Spence, C. (2011). Crossmodal correspondences: A tutorial review. *Attention, Perception, & Psychophysics*, 73(4), 971–995.
- Tzanetakis, G., y Cook, P. (2002). Musical genre classification of audio signals. *IEEE Transactions on Speech and Audio Processing*, 10(5), 293–302.
- W3C (2018). *Web Content Accessibility Guidelines (WCAG) 2.1*, criterio 2.3.1 "Three Flashes or Below Threshold".

---

*Datos y scripts: `investigacion/e5_generos/`. Figuras: `docs/articulos/figuras/fig05_*.png`. Hoja de contactos completa de v2: [`docs/presets_projectK.png`](../presets_projectK.png).*
