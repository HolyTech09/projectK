# 2. Sincronía audio-imagen en projectK: cadena de latencia, selección de capturas, limitador de fps y el sesgo de Jensen al medir fps

**Resumen.** Medí la sincronía entre el audio que AIMP entrega a projectK y la reacción de los
niveles `bass/mid/treb` de projectM. Usé la DLL compilada (`build/aimp_projectK.dll`) dentro del
simulador de AIMP (`build/simulador.exe`) en 15 condiciones con 3 réplicas cada una (45 corridas de
30 s, `debug_audio=2`). Las señales fueron sintéticas: bombo y hi-hat a 95, 120 y 170 BPM, y un tono
fijo, a volumen 1,0 y 0,2, con Draw a 30, 60 y 240 por segundo. Hallazgos principales:
(1) Dentro del plugin, la latencia es pequeña y estable. Entre que el bombo entra en una captura y
`bass` pasa de 2 (el doble de su media larga) hay una mediana de −1,4 a +0,2 ms a 60 Draw/s, con
p5 ≈ −8 ms y p95 ≈ +13 ms. El valor negativo sale de que la captura cubre los 11,6 ms que siguen al
Draw. AIMP espera en `Draw` 1,2–2,2 ms de mediana según la condición (p95 2,3–4,4 ms); con
`fps_max=45` a 240 Draw/s, donde casi ningún Draw dibuja, la mediana baja a 0,3 ms.
(2) `audio_delay_ms` retrasa la reacción lo pedido más ~10 ms de cuantización: con 100 ms se
midieron 111–113 ms y con 250 ms, 260 ms. A 240 Draw/s y 400 ms pedidos, el retraso se queda en
261–263 ms, porque el anillo de 64 capturas solo cubre 63 Draws.
(3) El tempo por autocorrelación de la envolvente de `bass` acierta a menos de 0,1 % cuando acierta
el nivel métrico, pero ese acierto **no es estable**. En la serie original, las 3 réplicas a 170 BPM
dieron 85 BPM; en la reproducción de la revisión (§2.3.1), 4 corridas a 170 BPM dieron 113,2, 56,6,
170,6 y 170,2 BPM, y 1 de 4 corridas a 120 BPM dio 60,0. Una regla de "primer pico" que corrige
170 BPM convierte 95 BPM en 190 (6 de 6 corridas). La ambigüedad de nivel métrico es propia de la
señal (autocorrelación casi igual en *T* y *2T*), no del plugin.
(4) Los niveles relativos no cambian con el volumen (×0,2), con una excepción: una banda casi
vacía cae bajo el piso de 0,001 de projectM y se queda fija en 1,0.
(5) Con el Draw del simulador a 60/s e intervalos irregulares (CV 0,39), la media de 1000/dt da
87,7 fps [87,0; 88,5] cuando la tasa real es 60,0: es la desigualdad de Jensen. El sesgo depende del
patrón de Draw: en 5 de 12 corridas de la revisión, el simulador sí obtuvo Draws regulares
(CV 0,04–0,14) y la misma media dio 60,1–64,8 fps.
(6) El limitador de plazo fijo de `motor.cpp` da 30,0 y 45,0 fps cuando se piden 30 y 45. El
ingenuo, en el mismo modelo, da 21 y 35. Con 50 pedidos, la DLL logra 45,6 fps [45,2; 45,9]
(46,3 en la reproducción), porque los Draw llegan cuantizados a ~15,6 ms. Un modelo numérico
alimentado con los instantes medidos predice 45,9 fps.

---

## 2.1 Introducción y alcance

Un visualizador musical es "bueno" si el destello coincide con el golpe que se *oye*, no con el que
se decodifica. En projectK (plugin de AIMP sobre libprojectM 4.1.8), el audio llega en `Draw`
(`TAIMPVisualData.WaveForm`, 512 muestras por canal). `Motor::dibujar` lo copia en un anillo de 64
capturas con sello QPC y despierta al hilo de render. El render elige **una** captura y la manda
completa a projectM (`src/motor.cpp:169-186`, `:501`). Este artículo separa la cadena en piezas:
mide en el simulador las que dependen del plugin, deriva del código las que son deterministas y deja
señaladas las que solo se pueden medir con AIMP y un micrófono. También analiza tres decisiones de
diseño: la selección de captura (la más fresca, con caída a la más antigua), el limitador `fps_max`
de plazo fijo y la estimación de fps que se informa a los presets.

## 2.2 Modelo de la cadena de latencia

Sea *t₀* el instante en que un golpe está en la señal que AIMP entrega en `WaveForm`. El golpe llega
al oído en *t₀ + L_a* y a la retina en *t₀ + L_v*. La asincronía percibida es *Δ = L_v − L_a*.

| # | Componente | Valor | Fuente |
|---|---|---|---|
| a1 | Búfer de salida de AIMP (de la captura a la tarjeta de sonido) | **no medido** | requiere AIMP real + lazo físico |
| a2 | Audífonos Bluetooth (SBC) | por lo general > 100 ms; del orden de 100–250 ms según el modelo | mediciones publicadas [RTINGS] (no medido aquí) |
| v1 | Espera hasta el siguiente Draw (muestreo) | U[0, P), P = 1/Draw | §2.5; P medido en el simulador |
| v2 | Ventana de análisis: 512 muestras = 11,61 ms a 44,1 kHz; la FFT lee las 480 más viejas (10,9 ms) con ventana de Hann | determinista | parche `AudioConstants.hpp`, `PCM.cpp`; revisión §A.1 |
| v3 | `audio_delay_ms`: captura más nueva con sello ≤ ahora − D | D + ~10 ms (medido) | §2.6 |
| v4 | Cola del hilo de render (espera de AIMP en `Draw`) | p50 1,2–2,2 ms, p95 2,3–4,4 ms (sin contar `fps_max=45` a 240/s) | bitácora `[audio AIMP]` |
| v5 | Render + `glReadPixels` (640×360) | p50 1,2–1,8 ms | bitácora `[render]` |
| v6 | `StretchDIBits` → composición del escritorio → monitor | **no medido** | requiere cámara o fotodiodo |

El diseño es **síncrono**: el `Draw` que lleva la captura espera (hasta 25 ms) a que el render la
atienda y pinta ese mismo cuadro (`motor.cpp:702-717`). Por eso v4+v5 no suman un cuadro entero de
retraso, como sí pasaría con una tubería o con lectura asíncrona por PBO (revisión, §A.7). El
término que domina el presupuesto lo pone el usuario: con audífonos Bluetooth, *L_a* ≫ *L_v*, la
imagen se adelanta al sonido y la única corrección posible es retrasar el audio que ve projectM
(`audio_delay_ms`).

**Comparación con la percepción.** La recomendación ITU-R BT.1359-1 fija umbrales de detección de
+45 ms (sonido adelantado a la imagen) y −125 ms (sonido atrasado), y de aceptabilidad de +90/−185 ms
[ITU98]. La asimetría (se tolera más el sonido atrasado) coincide con la literatura psicofísica
[DS80; VK10] y con la idea de una "ventana de integración" de ~200 ms [vW07]. Con audífonos SBC, el
sonido queda atrasado: un retraso de 150–250 ms supera el umbral de detección (−125 ms) y a menudo
el de aceptabilidad (−185 ms). La latencia interna medida (v1–v5, unos ±15 ms) queda muy por debajo
de ambos umbrales.

## 2.3 Método

**Plataforma.** Windows 11 Pro (compilación 26200), Ryzen 7 3700X, GeForce GTX 1650. Usé la DLL y
el simulador sin recompilar. El script copia la DLL a una carpeta de trabajo y crea una *junction*
hacia el plugin projectM instalado para tomar presets y texturas.

**Corridas** (desde la raíz del repositorio):

```
python investigacion/e2_sincronia/correr_simulador.py --trabajo %TEMP%\exp_e2_sincronia --reps 3 --segundos 30
python investigacion/e2_sincronia/analizar.py  --trabajo %TEMP%\exp_e2_sincronia
python investigacion/e2_sincronia/octava.py    --trabajo %TEMP%\exp_e2_sincronia
python investigacion/e2_sincronia/modelos.py   --trabajo %TEMP%\exp_e2_sincronia
python investigacion/e2_sincronia/figuras.py   --trabajo %TEMP%\exp_e2_sincronia
```

Cada corrida usa un perfil nuevo con `debug_audio=2`, `shuffle=0`, `preset_duration=0`, solo
presets clásicos y la condición correspondiente (`audio_delay_ms`, `fps_max`). Las 15 condiciones
están en `CONDICIONES` de `correr_simulador.py`. Las repeticiones van intercaladas (r1 de todas,
luego r2, luego r3) y nunca hubo dos corridas a la vez. El simulador hace un clic central al
segundo 1 (muestra el título), dos clics de "siguiente preset" (a 1/3 y 2/3 de la ronda) y una
segunda ronda de 2 s, que se descarta (`test/simulador.cpp:205-229`).

**Señal** (`test/simulador.cpp:133-143`). El bombo es un seno con barrido de 130 a 50 Hz, ataque
instantáneo y caída τ = 120 ms en *t = k·60/BPM*. El hi-hat es ruido con caída τ = 30 ms en cada
corchea, más un "colchón" de 220 Hz. El tono es 440 + 880 Hz. En modo "tiempo real" (el normal), la
captura de un Draw en el instante *t* contiene el audio [*t*, *t* + 11,6 ms) del reloj del
simulador. Entre Draws quedan huecos, igual que en AIMP.

**Métricas** (`analizar.py`). La ventana va de 5 s (para que la media larga de projectM, τ ≈ 4 s, se
asiente) al final de la ronda 1 (≈ 25 s y 49 bombos a 120 BPM).
- *Tempo*: autocorrelación de la envolvente `bass` remuestreada a 1 kHz, máximo entre 40 y 240 BPM
  con interpolación parabólica.
- *Retraso por umbral*: primer cuadro con `bass ≥ 2` desde *kT − T/4*.
- *Retraso por perfil*: `bass` plegado sobre el periodo de golpe (rejilla de 1 ms), correlación
  circular contra el perfil medio de la condición de referencia (120 BPM, D = 0, 60 Draw/s). Esta
  medida existe porque, con D = 250 ms a 120 BPM, el bombo retrasado cae justo donde estaba el
  hi-hat a contratiempo, y el método por umbral se confunde (§2.6).
- *Frescura*: % de cuadros dibujados con una captura nueva.

El reloj del CSV empieza al arrancar el hilo de render, dentro del primer `Draw`, y el del simulador
justo antes de ese `Draw`. La diferencia no se midió directamente. Por construcción es la creación
de un hilo (submilisegundo) y no afecta el retraso por perfil, que es relativo a la referencia.

### 2.3.1 Reproducción independiente (revisión)

Para comprobar las cifras principales, el revisor repitió corridas con la misma DLL y los mismos
scripts. `analizar.py` y `octava.py` aceptan ahora `--salida` para no sobrescribir los resultados
originales:

```
python investigacion/e2_sincronia/correr_simulador.py --trabajo %TEMP%\exp_e2_revision --reps 1 --segundos 30 --solo bpm120 bpm120_fps240_delay400 bpm120_fpsmax50 bpm170
python investigacion/e2_sincronia/analizar.py --trabajo %TEMP%\exp_e2_revision --salida %TEMP%\exp_e2_revision
python investigacion/e2_sincronia/correr_simulador.py --trabajo %TEMP%\exp_e2_revision_tempo --reps 3 --segundos 30 --solo bpm95 bpm120 bpm170
python investigacion/e2_sincronia/analizar.py --trabajo %TEMP%\exp_e2_revision_tempo --salida %TEMP%\exp_e2_revision_tempo
python investigacion/e2_sincronia/octava.py   --trabajo %TEMP%\exp_e2_revision_tempo --salida %TEMP%\exp_e2_revision_tempo
python investigacion/e2_sincronia/revision/exceso_y_sesgo.py --trabajo %TEMP%\exp_e2_sincronia
```

Los resultados están en `investigacion/e2_sincronia/revision/` (`rev_a_resultados.csv`,
`rev_b_resultados.csv`, `rev_b_octava.csv`, `exceso_y_sesgo.json`). Durante estas corridas había
procesos `simulador.exe`/`probador.exe` de otros experimentos en la misma máquina. En la primera
tanda (`rev_a`) la referencia del retraso por perfil es una sola corrida `bpm120`.

**Tabla 0.** Reproducción de la revisión frente a la serie original.

| Medida | Original (3 réplicas) | Revisión |
|---|---|---|
| Tope de `audio_delay_ms` (240 Draw/s, D = 400) | 261–263 ms | 259 ms (1 corrida) |
| `fps_max=50` a 60 Draw/s | 45,21–45,93 fps | 46,34 fps (1 corrida) |
| Tempo, 120 BPM | 119,92–120,01 | 120,04 / 120,00 / 120,00 / **60,02** |
| Tempo, 170 BPM | 85,04–85,08 | **56,63** / **113,22** / 170,62 / 170,17 |
| Tempo, 95 BPM | 95,00–95,04 | 95,03 / 94,93 / 94,90 |
| Retraso por umbral p50, 60 Draw/s, D = 0 (por corrida) | −5,1 a +2,9 ms (medias por condición −1,4 a +0,2) | −1,1 a +1,7 ms (11 corridas) |
| media(1000/dt) a 60 Draw/s, sin limitador | 82,4–89,6 (las 27 corridas con CV 0,37–0,40) | 85,8–91,8 con CV 0,34–0,39 (6 corridas); 60,1–64,8 con CV 0,04–0,14 (5 corridas) |

El tope del anillo, el limitador y el retraso por umbral se reproducen. El tempo y el sesgo de
Jensen no: dependen de si el simulador obtiene Draws regulares (intervalos de 16,7 ms) o
cuantizados a 15,6 ms, y eso cambió de una corrida a otra sin que el revisor cambiara nada. Con
Draw regular, las autocorrelaciones subieron a 0,93–0,97 y los tres tempos salieron correctos.

## 2.4 Tempo por autocorrelación de la envolvente de graves

**Tabla 1.** Tempo detectado en la serie original (media [mín; máx] de 3 réplicas, 60 Draw/s salvo que se indique). Las filas de 120 y 170 BPM **no se reprodujeron** de forma estable (Tabla 0).

| Condición | BPM real | BPM detectado | Error | Pico de autocorrelación |
|---|---|---|---|---|
| 95 BPM | 95 | 95,01 [95,00; 95,04] | +0,02 % | 0,90 |
| 120 BPM | 120 | 119,98 [119,92; 120,01] | −0,02 % | 0,91 |
| 120 BPM, volumen 0,2 | 120 | 120,00 [119,98; 120,02] | 0,00 % | 0,93 |
| 120 BPM, 30 Draw/s | 120 | 120,00 [119,97; 120,01] | 0,00 % | 0,91 |
| 120 BPM, 240 Draw/s | 120 | 120,02 [120,01; 120,02] | +0,01 % | 0,95 |
| 170 BPM | 170 | **85,06** [85,04; 85,08] | −50 % (octava) | 0,88 |
| 120 BPM, 240 Draw/s, `fps_max=45` | 120 | **60,00** [59,99; 60,01] | −50 % (octava) | 0,88 |
| 120 BPM, `--continuo` | 83,59 (reloj) | 83,60 [83,58; 83,64] | +0,01 % | 0,94 |

Cuando la octava es correcta, el error queda por debajo de 0,1 % con 25 s de señal, incluso a
30 Draw/s (37 % de cobertura, §2.5). El problema es la octava. `octava.csv` muestra que la
autocorrelación en *T* y en *2T* es casi igual en todas las corridas: 0,84 contra 0,87 a 170 BPM y
0,91 contra 0,87 a 120 BPM (medias de 3 réplicas). Con una señal estrictamente periódica, el máximo global depende de
detalles del muestreo. La regla alternativa de "primer máximo local ≥ 0,9·máx." corrige 170 → 169,97
y el caso `fps_max=45` → 120,0, pero convierte 95 → 190 en las 3 réplicas. A 95 BPM, el hi-hat a
contratiempo también sube `bass` (Fig. 1), y el pico en *T/2* supera el umbral. Esta es la conocida
ambigüedad de nivel métrico: los rastreadores de pulso la resuelven con un sesgo de tempo
[Sch98; Ell07] o con modelos del compás [BKW16], no con la autocorrelación sola. Un dato
práctico: con el sesgo log-gaussiano típico (centro 120 BPM, σ = 1,4 octavas), 85 y 170 BPM reciben
casi el mismo peso (0,939 contra 0,938; `revision/exceso_y_sesgo.json`). Los parámetros
τ₀ = 0,5 s y σ = 1,4 octavas son los que [Ell07] reporta como mejores. Ese sesgo tampoco decide este
caso. La reproducción (Tabla 0) muestra además errores de 1/3 y 2/3 del tempo (56,6 y 113,2 a
170 BPM), no solo de octava.

El modo `--continuo` concatena capturas como si fueran contiguas: el audio avanza 512 muestras por
Draw y no 735. El tempo aparente en tiempo de reloj es 120·512/735 = 83,59 BPM, y eso es lo que se
detecta. Así queda cuantificado por qué el simulador antiguo, que solo tenía este modo, no podía
reproducir el comportamiento real de AIMP (plan, "Limitación del simulador").

![Fig. 1](figuras/02_traza_niveles.png)

*Fig. 1. `bass` y `treb` por cuadro, 120 BPM, 60 Draw/s, réplica 1. Líneas discontinuas: bombo. Punteadas: hi-hat
a contratiempo. `bass` sube igual con el hi-hat que con el bombo, y ambos llegan al recorte en 4,0.*

Lo que muestra la Fig. 1 es un resultado en sí mismo. La banda `bass` de projectM (el primer sexto
del espectro, ≈ 0–3,7 kHz) **no es específica del bombo**: un hi-hat de ruido la satura igual. La
altura media de pico es 3,94 en el bombo y 3,98 en `treb` para el hi-hat. Ambas están en el tope de
4,0 que impone el parche, así que la altura de pico no sirve para distinguir golpes.

## 2.5 Capturas no contiguas: cobertura, muestreo y frescura

La bitácora (`[audio AIMP]`, primeros 15 s) clasifica cada captura según su correlación con la
anterior.

**Tabla 2.** Continuidad, cobertura y regularidad de los picos por golpe (media de 3 réplicas).
"Cobertura estimada" es la que imprime `medicion.cpp:77`: 512 muestras divididas entre la
**mediana** del intervalo entre Draws. Con intervalos irregulares no es la fracción de tiempo
cubierta: la cobertura media sería Draw/s × 11,61 ms = 35 %, 70 % y 279 % (con solapes) a 30, 60 y
240 Draw/s. A 240 Draw/s la mediana del intervalo es ~2,4 ms y la estimación es inestable (460 % en la
serie original, 681 % en una corrida de la revisión).

| Draw/s | Cobertura estimada (p50) | Sin solape / solapadas | CV altura de pico `bass` | CV altura de pico `treb` (hi-hat) | Retraso por umbral p50 [p5; p95] |
|---|---|---|---|---|---|
| 30 | 37 % | 310 / 140 | 0,075 | 0,149 | +5,1 ms [−2,2; +12,1] |
| 60 | 73 % | 727 / 173 | 0,044 | 0,022 | −1,0 ms [−8,4; +12,3] |
| 240 | 460 % | 258 / 3341 | 0,012 | 0,002 | −4,2 ms [−8,4; +4,4] |

Con menos Draws, más golpes caen en huecos. Un hi-hat de 30 ms que empieza en un hueco se ve ya
decaído, y su pico en `treb` varía de golpe a golpe: CV 14,9 % a 30 Draw/s contra 2,2 % a 60. El
bombo (τ = 120 ms) lo sufre menos. Los CV quedan subestimados por el recorte en 4,0.

El retraso por umbral sigue el modelo v1+v2: el golpe se detecta en el primer Draw cuya ventana
contiene suficiente bombo. Eso ocurre hasta ~9 ms *antes* del golpe (la ventana mira hacia adelante
11,6 ms y la FFT usa sus primeros 10,9 ms) y hasta un intervalo de Draw después. Un modelo
uniforme grueso predice una mediana de −9 + P/2: −1,2 ms con P = 15,6 ms y +7,7 ms con P = 33,3 ms. Se
midieron −1,0 y +5,1 ms. El término −9 ms es una estimación a ojo del adelanto de la ventana, no
una medición independiente, así que este acuerdo solo es cualitativo. El signo negativo es una **convención del simulador**: en AIMP real, la captura
probablemente es audio que ya se decodificó y que todavía no sale por el altavoz (a1). No se pudo
verificar sin AIMP.

**Selección de captura.** Con D = 0, la frescura fue de 100 % en todas las condiciones: cada cuadro
dibujado recibió una captura nueva. Con D > 0 bajó: 77,5 % [76,6; 78,5] con D = 100 ms y 83,7 %
[83,0; 84,2] con D = 250 ms (60 Draw/s). La causa es que los Draw del simulador llegan en intervalos
irregulares (§2.7). Cuando el Draw de "ahora" llega más rápido que los Draws de hace D ms, dos
renders seguidos encuentran la misma captura como "la más nueva con sello ≤ ahora − D", y el segundo
dibuja sin audio nuevo. A 240 Draw/s con D = 400 ms, la frescura fue de 100 %, pero porque se activa
la caída a la más antigua (siguiente sección).

**Detector de continuidad.** Con tono fijo, `medicion.cpp` clasificó 897 de 900 capturas como
"solapadas" y ninguna "sin solape". En una señal periódica, siempre existe un desfase con
correlación > 0,995, así que el detector no sirve con tonos. Es una limitación de la medición, no del
audio.

## 2.6 `audio_delay_ms`: retraso efectivo y tope del anillo

![Fig. 2](figuras/02_retraso_vs_delay.png)

*Fig. 2. Retraso por perfil (media; las 3 réplicas caen dentro del marcador) contra `audio_delay_ms`. Azul: 60 Draw/s. Naranja: 240 Draw/s.*

**Tabla 3.** Retraso efectivo (correlación circular del perfil contra D = 0).

| Draw/s | D pedido | Retraso medido | Correlación del perfil | Frescura |
|---|---|---|---|---|
| 60 | 0 | 0,0 [−2; +1] ms (referencia) | 0,999 | 100 % |
| 60 | 100 | 112,3 [111; 113] ms | 0,997 | 77,5 % |
| 60 | 250 | 260,0 [260; 260] ms | 0,997 | 83,7 % |
| 240 | 0 | 0,7 [0; 1] ms | 0,980 | 100 % |
| 240 | 400 | **262,0** [261; 263] ms | 0,987 | 100 % |

La regla elige la captura más nueva con sello ≤ ahora − D. Su edad cae en [D, D + I), donde *I* es
el intervalo entre Draws en ese punto del pasado. El exceso esperado es E[I²]/(2E[I]), 9,6 ms con
los intervalos medidos en `bpm120` (media 16,67 ms, CV 0,39; `revision/exceso_y_sesgo.json`), y el
exceso medido fue de 10–12 ms. Para el usuario, el ajuste es
"D más medio Draw".

El tope es estructural: `CAPTURAS_GUARDADAS = 64` y el bucle recorre hasta 63 capturas hacia atrás
(`motor.cpp:174`). Si ninguna es lo bastante vieja, se queda con la más antigua. A 240 Draw/s, 63
intervalos son 63/240 = 262,5 ms, y eso fue exactamente lo medido con D = 400. El comentario de
`motor.h` ("~1 s a 60 Draw/s; cubre audio_delay_ms hasta 400 ms") solo vale si Draw va a ≤ 157/s,
porque con D = 400 ms hacen falta 63 intervalos de al menos 6,35 ms. La caída a la más antigua evita
dejar a projectM sin audio, pero **recorta el retraso en silencio**: con Bluetooth y AIMP pidiendo
muchos cuadros, el usuario no obtendría lo que configuró.

## 2.7 El sesgo de Jensen al estimar fps

**Planteamiento.** Si *X* son los intervalos entre cuadros, con media μ, la tasa real es N/ΣX = 1/μ.
Como f(x) = 1/x es convexa en x > 0, la desigualdad de Jensen [Jen06] da E[1/X] ≥ 1/E[X], con
igualdad solo si X es constante. Desarrollando 1/X alrededor de μ:

E[1/X] ≈ (1/μ)·(1 + σ²/μ²) = (1/μ)·(1 + CV²).

Para que la media de 1/dt dé 80 fps a 60 Draw/s, basta CV ≈ √(80/60 − 1) = 0,577. Un ejemplo exacto
de dos puntos: intervalos que alternan 8,33 y 25,0 ms tienen media 16,67 ms (60 fps), pero
½(120 + 40) = **80 fps** (`modelos.json`, `dos_puntos_para_80fps`).

**Medición.** En el simulador, los Draw a 60/s no son regulares. Los intervalos entre cuadros
tuvieron p5 = 2,6, p50 = 15,7 y p95 = 30,7 ms (CV 0,388; Fig. 3), porque `Sleep()` no bajó de
~15,6 ms en esas corridas, aunque el simulador llama a `timeBeginPeriod(1)`. `modelos.py` midió
`Sleep(1)` = 15,65 ms de media (p5 15,2; p95 16,4) en un proceso de Python sin ventanas, y 15,64 ms
aun después de `timeBeginPeriod(1)`. La documentación [MS-tBP] dice que, desde Windows 11, no se
garantiza la resolución pedida a un proceso con ventanas que queda oculto, minimizado o inaudible;
la DLL crea una ventana emergente oculta en el proceso del simulador. Que esa sea la causa es una
hipótesis: la documentación no habla de procesos sin ventana, y en la reproducción (§2.3.1) el
mismo simulador obtuvo Draws regulares (p50 16,7 ms, CV 0,04) en 5 de 12 corridas, sin cambios
visibles. El patrón irregular es mayormente 15,6 ms, con algún intervalo de 31,2 ms seguido de uno
corto de recuperación.

![Fig. 3](figuras/02_intervalos_jensen.png)

*Fig. 3. Histograma de intervalos entre cuadros a "60 Draw/s" (3 réplicas, t ≥ 5 s).*

**Tabla 4.** Estimadores de fps sobre los intervalos medidos (media [mín; máx] de 3 réplicas).

| Draw/s | 1000/media(dt) | media(1000/dt) | EMA(1000/dt) final | 1000/EMA(dt) final | `[render]` en bitácora |
|---|---|---|---|---|---|
| 30 | 30,00 | 30,58 [30,57; 30,60] | 30,37–30,74 | 29,74–30,19 | 29,9 [29,6; 30,2] |
| 60 | 60,00 | **87,70** [86,97; 88,54] | 86,1–95,0 | 58,8–59,7 | 59,8 [58,8; 61,1] |
| 240 | 240,06 | **384,9** [363,4; 399,8] | 330–379 | 225–248 | 244,7 [232,3; 252,1] |

La aproximación de segundo orden (CV = 0,388 → 69 fps) se queda corta frente a los 87,7 medidos. El
sesgo lo dominan los pocos intervalos de ~2,6 ms, que aportan ~385 fps cada uno, y la serie de
Taylor no capta bien esa cola. A 30 Draw/s no hay intervalos cortos (p5 = 30,5 ms) y el sesgo es de
solo 2 %. `motor.cpp:466-469` promedia el intervalo (EMA con α = 0,05) y reporta 1000/EMA(dt), que es
el estimador correcto de la tasa. Lo que llega a los presets (`projectm_set_fps`, recortado a
10–240 y actualizado ≤ 1 vez/s) coincide con la tasa real a ±2 % a 30 y 60 Draw/s, y a ±5 % a 240.

El comentario de `motor.cpp:467` indica que una versión anterior promediaba 1/dt. Una cifra de
"~80 fps a 60 Draw/s" con esa versión sería compatible con cualquier patrón de intervalos con
CV ≳ 0,5, pero el repositorio no conserva ese dato ni trazas de AIMP real: es una explicación
posible, no comprobada.

## 2.8 Limitador de fps: plazo fijo contra regla ingenua

`fps_max` no duerme: decide en cada `Draw` si dibuja un cuadro nuevo o reutiliza el anterior. La
regla de `motor.cpp:509-513` mantiene un "próximo turno" fijo que avanza +P en cada cuadro dibujado.
Tolera 2 ms de anticipo y se resincroniza si va atrasada un periodo completo. La regla ingenua
("dibujar si ahora − último ≥ P") pierde lo que se pasa de P en cada cuadro, y con Draws discretos
eso equivale a redondear el periodo al múltiplo de Draw de arriba.

**Tabla 5.** Cuadros/s logrados. "DLL" es la medición real en el simulador. Las otras columnas son el
modelo de `modelos.py` alimentado con los instantes de cuadro medidos sin limitador (3 réplicas).

| Entrada | `fps_max` | DLL (medido) | Modelo de plazo fijo | Ingenuo | Ingenuo ±2 ms | GetTickCount64 + P entero |
|---|---|---|---|---|---|---|
| Draw 60/s | 30 | 29,99 [29,97; 30,00] | 30,01 | 21,0 | 24,6 | 20,3 |
| Draw 60/s | 50 | **45,64** [45,21; 45,93] | 45,85 [45,43; 46,28] | 31,0 | 31,0 | 30,8 |
| Draw 240/s | 45 | 45,01 [45,00; 45,02] | 45,00 | 34,6 | 37,0 | 31,9 |
| Draw 240/s | 60 | — | 59,95 | 45,6 | 57,4 | 31,9 |

![Fig. 4](figuras/02_limitador.png)

*Fig. 4. Modelo de limitadores con los instantes de Draw medidos a 60/s.*

El modelo reproduce la DLL dentro del rango de réplicas en los tres puntos medidos, y eso lo valida
para las demás filas. El plazo fijo acierta cuando la entrada es densa (240/s) o cuando el objetivo
divide a la entrada (30 de 60). Con 50 de "60" logra 45,6 y no 50, porque solo puede dibujar en un
`Draw` y los Draw del simulador están cuantizados a ~64 Hz con huecos de 31 ms. Aun así, supera por
~15 fps a la regla ingenua, que cae a 31 (la mitad de los Draw). La fila GetTickCount64 reproduce el
defecto D3 del plan: un reloj de 15,6 ms contra el periodo entero 1000/60 = 16 deja cualquier
objetivo de 45–59 en ~31 fps.

**Con `Sleep()` real** (`modelos.py`, bucle con "render" de espera activa de 2 ms, 3 × 3 s). Dormir
`Sleep(P − render)` logró 21,3 / 32,0 / 33–34 fps para objetivos de 30 / 50 / 60. Dormir hasta un
plazo absoluto logró 29,9 / 49,8 / 59,9. `timeBeginPeriod(1)` no cambió nada en este entorno. Con
144 de objetivo, ambos se quedaron en 64 fps, el techo de 1/15,6 ms. Ningún esquema basado en
`Sleep` supera la resolución del temporizador. Por eso projectK no duerme en el render: va al ritmo
de AIMP y solo descarta cuadros.

## 2.9 Normalización relativa: invariancia al volumen

projectM calcula cada banda como la suma de magnitudes de la FFT (lineal en la ganancia) y la
divide por su media larga (`Loudness.cpp:44-50`). Usa la tasa 0,992 por cuadro a 30 fps ajustada al
dt real, lo que da τ = −1/(30·ln 0,992) = 4,15 s. Un factor de ganancia *g* se cancela, salvo cuando
la media larga cae por debajo de 0,001: entonces la banda vale 1,0 fija.

**Tabla 6.** Volumen 1,0 contra 0,2 (media de 3 réplicas, 60 Draw/s).

| Señal | Métrica | Volumen 1,0 | Volumen 0,2 |
|---|---|---|---|
| 120 BPM | `bass` media / CV | 0,927 / 1,140 | 0,943 / 1,131 |
| 120 BPM | altura de pico `bass` | 3,942 | 3,948 |
| 120 BPM | tempo | 119,98 | 120,00 |
| 120 BPM | retraso por perfil | 0,0 ms | 1,3 ms |
| Tono 440+880 Hz | `bass` media / CV | 1,005 / 0,007 | 1,005 / 0,007 |
| Tono | `mid` media / CV | 1,005 / 0,357 | 0,992 / 0,358 |
| Tono | `treb` media / CV | 1,005 / 0,249 | **1,000 / 0,000** |

La invariancia se cumple dentro del ruido entre réplicas, con una excepción. Con tono a volumen 0,2,
`treb` (≈ 7,3–11 kHz, donde solo hay fuga espectral) quedó clavada en 1,000: llegó al piso de
0,001. Con el tono fijo, `bass` es casi constante (CV 0,7 %). `mid` y `treb`, en cambio, fluctúan
25–36 %, porque contienen solo fuga de la ventana de Hann y esa fuga depende de la fase del seno
dentro de cada captura, que cambia de un Draw a otro. Normalizar convierte un nivel absoluto
despreciable en una señal relativa ruidosa. Es un costo de diseño que hereda MilkDrop, no un defecto
del parche.

## 2.10 Discusión

1. **El presupuesto lo domina lo que está fuera del plugin.** Las piezas internas medidas (muestreo
   de Draw, ventana y cola de render) suman una dispersión de unos ±15 ms alrededor del golpe. Con
   Bluetooth, los 100–250 ms de a2 superan el umbral de detección de ITU-R BT.1359 por sí solos.
   `audio_delay_ms` corrige con exactitud (D + ~10 ms), pero hay que calibrarlo a oído porque a1 y
   v6 no se conocen.
2. **El tope del anillo debería escalar con el ritmo de Draw.** A 240 Draw/s, D se recorta en
   silencio a 262 ms. Hay dos salidas: dimensionar el anillo por tiempo (por ejemplo, 0,5 s según el
   ritmo medido) o escribir una línea en la bitácora cuando la caída a la más antigua se activa.
3. **La frescura < 100 % con D > 0** viene de que los Draw de hace D ms y los de ahora tienen ritmos
   distintos. Una interpolación (enviar la captura más cercana a ahora − D, no la más nueva anterior)
   la subiría a costa de unos ms de anticipo. No la probé.
4. **`bass` no es un detector de bombo.** Cualquier sincronía "musical" que se apoye en `bass` (cortes
   en el golpe, tempo) va a confundir bombo con hi-hat. En la Tabla 1, eso se ve como el error de
   octava a 95 BPM con la regla del primer pico. Un detector dedicado (flujo espectral o energía
   pasa-bajos [Bel05; BW13]) es requisito de la "fase 3" del plan.
5. **Medir fps con 1/dt promedio es un error recurrente.** Con el Draw irregular del simulador
   infla la cifra en ~46 % (60 → 87,7); con Draw regular el sesgo casi desaparece (60,1), así que
   la magnitud depende del entorno. El estimador correcto es N/Σdt o 1/EMA(dt), que es el que ya usa el código.

## 2.11 Limitaciones y amenazas a la validez

- **Señal sintética y reloj del simulador.** El bombo y el hi-hat del simulador son idealizados y su
  sello de tiempo es exacto. La convención de que "la captura cubre [t, t + 11,6 ms)" es del
  simulador. No sé qué instante representa la captura real de AIMP respecto a lo que suena (a1).
- **Ritmo de Draw no representativo.** Los Draw del simulador están cuantizados por `Sleep` a
  ~15,6 ms porque el proceso no tiene ventana visible. AIMP es una aplicación visible y su patrón
  puede ser otro: más regular, o regido por su propio temporizador. Las cifras de Jensen (87,7) y
  del limitador con 50 (45,6) dependen de ese patrón. La desigualdad y la regla de plazo fijo no.
  Además, el patrón cambió entre corridas del mismo simulador (§2.3.1): la serie original de 45
  corridas, toda con Draw cuantizado a ~15,6 ms, no cubre todos los estados del propio simulador.
- **Tempo inestable.** Las cifras de tempo de la Tabla 1 (por ejemplo, 85 BPM en 3 de 3 réplicas a
  170 BPM) no se reprodujeron; el tempo detectado depende del patrón de Draw.
- **No medido:** a1 (búfer de salida de AIMP), a2 (Bluetooth real), v6 (composición y monitor), el
  patrón real de Draw de AIMP y la percepción humana de la sincronía. Medirlos requiere AIMP, un
  micrófono o un fotodiodo y sujetos.
- **Recorte en 4,0.** Las alturas de pico están saturadas, así que los CV de la Tabla 2 subestiman
  la variabilidad real.
- **Un solo equipo y un solo preset de arranque** (orden alfabético, con dos cambios por clic). Los
  tiempos de render (1–2 ms) son de una GTX 1650 a 640×360. Con presets pesados o a 4K, el render
  puede superar el intervalo de Draw y entonces cambian la cola (v4) y la frescura.
- **Concurrencia.** Mis corridas fueron secuenciales, pero en la misma máquina trabajaban otros
  procesos ajenos a este experimento (durante la reproducción se observaron `simulador.exe` y
  `probador.exe` de otros experimentos). No controlé la carga del sistema más allá de no lanzar procesos
  propios en paralelo.
- **Retraso por perfil:** requiere que el perfil por golpe no sea simétrico ante un corrimiento de
  T/2. Las correlaciones de 0,98–0,999 y la coincidencia entre réplicas sugieren que se cumple a
  120 BPM. No lo verifiqué en otros tempos.

## 2.12 Archivos

- Scripts: `investigacion/e2_sincronia/correr_simulador.py`, `analizar.py`, `octava.py`, `modelos.py`,
  `figuras.py`.
- Datos: `investigacion/e2_sincronia/resultados_corridas.csv` (45 filas), `resumen.json` (por
  condición), `octava.csv`, `modelos.json`.
- Revisión: `investigacion/e2_sincronia/revision/` (`exceso_y_sesgo.py`, `exceso_y_sesgo.json`,
  `rev_a_resultados.csv`, `rev_b_resultados.csv`, `rev_b_octava.csv`).
- Figuras: `docs/articulos/figuras/02_traza_niveles.png`, `02_intervalos_jensen.png`,
  `02_retraso_vs_delay.png`, `02_limitador.png`.

## Referencias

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
- [RTINGS] RTINGS.com. *Test Bench 1.6 – Latency* (metodología y resultados de latencia de
  audífonos).
  https://www.rtings.com/headphones/learn/research/latency
- [Sch98] Scheirer, E. D. (1998). *Tempo and beat analysis of acoustic musical signals*. Journal of
  the Acoustical Society of America, 103(1), 588–601.
- [VK10] Vroomen, J., Keetels, M. (2010). *Perception of intersensory synchrony: A tutorial review*.
  Attention, Perception, & Psychophysics, 72(4), 871–884.
- [vW07] van Wassenhove, V., Grant, K. W., Poeppel, D. (2007). *Temporal window of integration in
  auditory-visual speech perception*. Neuropsychologia, 45(3), 598–607.
- projectM: https://github.com/projectM-visualizer/projectm (libprojectM 4.1.8, LGPL 2.1).
  MilkDrop: Ryan Geiss, https://www.geisswerks.com/milkdrop/ (origen de las variables
  `bass/mid/treb` relativas que hereda projectM).
- Documentos internos: `docs/PLAN_SINCRONIA.md` (plan) y `docs/PLAN_SINCRONIA_REVISION.md` (revisión).
