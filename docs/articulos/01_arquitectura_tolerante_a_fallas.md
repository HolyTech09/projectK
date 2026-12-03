# 1. Arquitectura tolerante a fallas para un plugin de visualización en proceso: cómo projectK evita tumbar o colgar a AIMP

**Resumen.** projectK es un plugin de visualización para AIMP que se carga como DLL dentro del proceso del reproductor y dibuja presets MilkDrop con libprojectM 4.1.8 sobre OpenGL. Un preset defectuoso o un driver de video atorado no puede llegar a cerrar ni a congelar AIMP. Este artículo describe la arquitectura que da esa garantía: un hilo de render propio con ventana WGL oculta y contexto/FBO por hilo, un presupuesto de espera de 25 ms por cuadro en `Draw`, ejecución protegida con SEH, un vigía de congelamiento que abandona el hilo y lo vuelve a crear, una lista negra automática y una bitácora con símbolos. Después la medimos inyectando fallas con un anfitrión instrumentado que imita a AIMP y registra cada llamada a `Draw` (21 corridas: 12 con el anfitrión, de 13 a 45 s, y 9 con `simulador.exe`, de 30 s; más una réplica independiente de 4 escenarios). En funcionamiento normal, `Draw` bloquea al anfitrión una mediana de 1,9–2,1 ms (p99 3,2–5,5 ms; máximo 8–26 ms); mientras el render arranca (0,3–0,6 s) cada `Draw` agota su espera y dura unos 29 ms (máximo 41 ms). Ante un crash inyectado (`EXCEPTION_ACCESS_VIOLATION`), la imagen se recupera en 203–248 ms y se pierden 6–7 cuadros; el `Draw` más largo dura 34–41 ms. Ante un congelamiento inyectado (`Sleep(INFINITE)` en el hilo de render), el vigía lo detecta a los 10 015 ms y la imagen vuelve a los 10,25–10,29 s. En ese lapso AIMP nunca se bloquea más de 50,7–52,5 ms por llamada, aunque su ritmo de `Draw` baja de 60 a 31,8 por segundo. La debilidad principal que encontramos: si el render está congelado cuando AIMP llama a `Finalize`, el hilo de AIMP se bloquea 5,01 s en las tres repeticiones. También medimos que la lista negra, al usar solo el nombre de archivo, descarta de golpe hasta 3 archivos por cada falla, porque 1120 de los 1910 presets clásicos comparten su nombre con otro.

---

## 1.1 Problema

AIMP carga los plugins de visualización como DLL en su propio proceso y llama a `IAIMPExtensionEmbeddedVisualization::Draw(HDC, datos)` unas 60 veces por segundo para que el plugin pinte en un lienzo GDI. Lo que haga el plugin en esa llamada ocurre en el hilo de AIMP y con su memoria. El plugin original `aimp_projectM` sigue el diseño directo: crea el contexto OpenGL, compila el preset y dibuja dentro de `Draw`. En ese diseño, cualquier falla de projectM, de los presets (miles de archivos `.milk` escritos por terceros desde 2001, con ecuaciones y shaders HLSL traducidos a GLSL) o del driver de video se vuelve una falla de AIMP: un acceso inválido cierra el reproductor y la música se corta, y un driver que no regresa congela la interfaz.

El requisito número uno de projectK es **nunca tumbar ni colgar AIMP**. Lo hacemos operativo así:

- **R1 (no tumbar).** Ninguna excepción de hardware originada en projectM, en un preset o en el driver termina el proceso.
- **R2 (no colgar).** Ninguna llamada de AIMP al plugin (`Draw`, `Click`, `Initialize`, `Finalize`) bloquea su hilo más de un presupuesto acotado. Este artículo mide cuál es ese presupuesto en la práctica.
- **R3 (recuperarse).** Tras una falla, la visualización vuelve sola, sin reiniciar AIMP, y la causa no se repite.
- **R4 (diagnosticar).** Queda registro de qué preset falló, dónde (módulo+desplazamiento y, si hay PDB, función y línea) y cuándo.

## 1.2 Modelo de fallas

Usamos la taxonomía de Avižienis et al. [1]: la *falla* es la causa (un preset o un driver), el *error* es el estado incorrecto y la *avería* es lo que ve el usuario. Lo que buscamos es que ninguna falla del render se vuelva una avería de AIMP. Consideramos cuatro clases:

| Clase | Ejemplo típico | Cómo se manifiesta | Mecanismo de projectK |
|---|---|---|---|
| F1. Crash en el render | Acceso inválido o división entera por cero dentro de projectM o del driver al dibujar o cargar un preset | Excepción SEH síncrona en el hilo de render | `protegido()` (SEH) → `manejar_crash()` → lista negra + reinicio del render |
| F2. Cuelgue | Bucle infinito en el driver, un shader que el compilador del driver no termina, una espera de GPU que no regresa | El hilo de render no vuelve de una llamada | Vigía en `Draw` (10 s; 60 s mientras arranca) → abandono del hilo + hilo nuevo + lista negra |
| F3. Preset que no carga | Sintaxis inválida, shader que no compila, excepción C++ interna de projectM | projectM avisa por callback `preset_switch_failed` | `al_fallar()` → lista negra; la playlist reintenta con otro (hasta 10) |
| F4. Entorno sin soporte | Sin OpenGL 3.3, sin presets | `iniciar()` falla, o `cargar_playlist()` encuentra 0 presets | `rendido_ = true`: mensaje en el lienzo con GDI; no se reintenta en bucle |

¿Qué tan frecuentes son en la práctica? Corrimos `build\probador.exe` sobre una muestra determinista de 382 presets clásicos (1 de cada 5 de los 1910 que trae el plugin projectM) a 640×360 (§1.4.3). Resultado: 381 cargan y dibujan, **1 no carga** (projectM reporta "Unknown exception" por el callback, es decir F3) y **0 truenan** al cargar o al dibujar. Esto concuerda con que la lista negra persistente de un usuario real se llene despacio. También muestra que no podemos esperar a observar F1 y F2 "en la naturaleza" para validar los mecanismos: hay que inyectarlas.

## 1.3 Arquitectura

### 1.3.1 Separación de hilos y presupuesto de espera

Todo lo que toca OpenGL o projectM vive en una clase `Render` que se ejecuta entera en un hilo propio (`src/motor.cpp`, `Render::correr`). El lado de AIMP (`Motor::dibujar`) solo hace cuatro cosas:

1. Guarda la captura de audio (512 muestras por canal) con su marca QPC en un anillo de 64 posiciones.
2. Publica un *pedido* (ancho, alto, acción del ratón) y despierta al render con una variable de condición.
3. **Espera como máximo 25 ms** a que el render atienda ese pedido (`cv_cuadro.wait_for(..., 25ms)`).
4. Copia al `HDC` de AIMP con `StretchDIBits` el último cuadro publicado, sea nuevo o no, y pinta los textos.

El render toma el pedido, elige una captura, dibuja con `projectm_opengl_render_frame` a un FBO propio, lee los píxeles con `glReadPixels` y los publica intercambiando búferes (`px.swap`) bajo el mutex. El único estado compartido es la estructura `Compartido`, a la que ambos hilos apuntan con `shared_ptr`. Así, un hilo abandonado mantiene viva su copia y nunca escribe en la del hilo nuevo.

Elegimos esperar 25 ms en lugar de devolver siempre el cuadro anterior para no agregar un cuadro de latencia audio-visual en el caso normal: si el render tarda menos que eso, AIMP recibe el cuadro que corresponde a la captura que acaba de entregar. La consecuencia, que medimos en §1.5.1, es que en operación normal **`Draw` dura aproximadamente lo que tarda el render**, hasta un tope nominal de 25 ms más la copia (en la práctica, unos 29 ms con picos de hasta 41 ms en nuestro anfitrión, §1.5.1). El aislamiento no hace gratis a `Draw`; lo que hace es ponerle un techo.

### 1.3.2 Ventana WGL oculta, bombeo de mensajes y contexto/FBO por hilo

En Windows, un contexto OpenGL necesita un `HDC` de ventana con formato de píxel, y el `HDC` del lienzo de AIMP no sirve para eso. El render crea entonces una ventana `WS_POPUP` de 16×16 que nunca se muestra (clase `projectK_GL`, `CS_OWNDC`) y un contexto núcleo 3.3 con `wglCreateContextAttribsARB`. Toda la imagen se dibuja en un renderbuffer `GL_RGBA8` del tamaño pedido.

Hay dos detalles que no son obvios:

- **La ventana pertenece al hilo de render, así que ese hilo tiene que atender sus mensajes.** Si no lo hace, otro programa que envíe un mensaje síncrono a todas las ventanas de nivel superior (por ejemplo un `SendMessage(HWND_BROADCAST, …)` tras un cambio de configuración) se quedaría esperando. Por eso el bucle de render vacía la cola con `PeekMessage/DispatchMessage` en cada vuelta, y la espera de trabajo tiene un tope de 50 ms aunque no haya pedidos.
- **El FBO de destino es una variable `thread_local` dentro de projectM** (`projectm_target_fbo`, agregada por `patches/projectm_projectK.patch`). projectM 4.1.8 dibuja al framebuffer 0. El parche lo redirige a un FBO que el plugin elige, y como la variable es por hilo, un hilo abandonado que algún día despierte no puede redirigir el dibujo del hilo nuevo. Con la dirección de la última excepción (`g_dir_crash`) aplicamos el mismo criterio.

### 1.3.3 Ejecución protegida (SEH)

Cada entrada a projectM que puede fallar (`projectm_create`, `play_next/previous`, `render_frame`, `playlist_destroy`, `projectm_destroy`) pasa por `protegido(f, ctx, &codigo)`, una función con `__try/__except` sin objetos con destructor en su marco, como exige MSVC [2][3]. El filtro guarda el código y la dirección de la excepción y devuelve `EXCEPTION_EXECUTE_HANDLER` para todo, **salvo `EXCEPTION_STACK_OVERFLOW`**: tras un desbordamiento de pila la página de guarda ya se consumió, y seguir en ese hilo sin restaurarla convertiría el siguiente desbordamiento en un cierre sin aviso. projectK prefiere no fingir que puede recuperarse de eso (ver §1.7).

Al atrapar una excepción, `manejar_crash()` sigue cinco pasos:

1. Anota el preset activo en la lista negra.
2. Escribe en la bitácora el código, el módulo+desplazamiento y, si hay símbolos, la función y la línea (§1.3.6).
3. **Destruye todo el estado de projectM y OpenGL** (`destruir(true)`): playlist, instancia, FBO, contexto, `HDC` y ventana. Si el contexto ya no se puede activar, la instancia de projectM se abandona sin liberarla, porque liberarla sin contexto haría fallar al driver.
4. En el siguiente pedido, `producir()` vuelve a crear todo desde cero.
5. Cuenta los crashes "seguidos" (separados por menos de 20 s). Al llegar a `max_crashes` (5 por omisión) deja de intentar y pinta un mensaje con GDI.

Reiniciar todo en lugar de "continuar" es la idea del *microreboot* [4] y del software *crash-only* [5]: tras un acceso inválido no se puede confiar en el estado interno de projectM ni del contexto GL, y recrearlo cuesta poco (§1.5.2).

### 1.3.4 Vigía de congelamiento y abandono del hilo

SEH no sirve contra un cuelgue: el hilo nunca regresa. Para eso, el render escribe en un `std::atomic<ULONGLONG> ocupado_desde` la hora (`GetTickCount64`) en que empieza cada cuadro y lo pone en 0 al terminarlo. Cada `Draw` compara ese valor con el reloj. Si pasan más de `LIMITE_CONGELADO_MS = 10000` ms, el vigía sigue estos pasos:

1. Anota el preset activo en la lista negra ("congeló el render").
2. Llama a `detener_hilo(0)`: marca `salir`, despierta al hilo y espera 0 ms.
3. Como el hilo no termina, **fija el DLL en memoria** con `GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_PIN, …)` y hace `detach` del `std::thread`.
4. Crea un `Compartido` y un hilo nuevos y muestra un aviso.

El periodo de gracia al iniciar se implementa con `ocupado_desde = ahora + 50 000` mientras `listo_` sea falso, lo que da 60 s en lugar de 10. Así, enumerar miles de presets en un disco lento y compilar el primero no se confunde con un cuelgue. Los reinicios por congelamiento se cuentan aparte y tienen el mismo tope de `max_crashes`.

**Por qué no se mata el hilo.** `TerminateThread` no libera las secciones críticas que posee el hilo, no libera el candado del montículo si el hilo estaba reservando memoria, no ejecuta las notificaciones `DLL_THREAD_DETACH` y puede dejar inconsistente el estado de kernel32 en el proceso; la propia documentación de Microsoft la reserva para casos extremos [6]. Un hilo atorado dentro de un ICD de OpenGL está, casi por definición, en una de esas situaciones: dentro del driver, con candados internos del driver y probablemente con memoria a medio reservar. Matarlo arriesga un *deadlock* del proceso entero la próxima vez que cualquier hilo de AIMP reserve memoria o entre al driver, una avería peor que una visualización congelada. Lo que hace projectK es **pedirle al hilo que salga, dejarlo de esperar y aislarlo**:

- No comparte con el hilo nuevo el estado del cuadro: su `Compartido` es otro, y su FBO y su dirección de crash son `thread_local`. Sí comparte dos objetos protegidos por mutex: la `ListaNegra` (el `shared_ptr` viaja en su copia de `Config`) y la bitácora global (ver riesgos residuales en §1.6).
- El DLL fijado impide que un `FreeLibrary` de AIMP desmapee el código que el hilo todavía ejecuta, lo que cerraría el proceso en cuanto el hilo despertara.
- Si el driver llega a regresar, el hilo termina su cuadro, encuentra `salir == true` y se destruye limpiamente con su propio contexto.

El precio es una fuga acotada por cada abandono: un contexto GL, una instancia de projectM, la ventana y la pila del hilo. A escala de sistema, Windows aplica la misma filosofía con TDR (*Timeout Detection and Recovery*): si la GPU no responde en un plazo (2 s por omisión), el sistema reinicia el driver en lugar de colgar el escritorio [7].

### 1.3.5 Lista negra automática

`ListaNegra` es un archivo de texto (`%APPDATA%\AIMP\aimp_projectK\lista_negra.txt`, una línea `nombre<TAB>motivo`) que se lee al configurar y se consulta al armar la playlist: los presets anotados se quitan antes del primer cuadro. Se anota en cuatro casos: crash (F1), congelamiento (F2), no carga (F3) y descarte del usuario con Ctrl+clic. La clave es **el nombre de archivo en minúsculas, sin la ruta** (`nombre_preset()` en `src/ajustes.cpp`). Esto hace que la lista sobreviva a que los presets se cambien de carpeta. Su efecto colateral se cuantifica en §1.5.4.

### 1.3.6 Bitácora con símbolos

La bitácora (`bitacora.txt`, que se reinicia al pasar de 1 MB) recibe una línea por evento. Para los crashes, `describir_direccion()` resuelve la dirección de la excepción con `GetModuleHandleEx(FROM_ADDRESS)` → `módulo+0xDESPL` y, si dbghelp encuentra el PDB, con `SymFromAddr` + `SymGetLineFromAddr64` → función y `archivo:línea`. Las llamadas a dbghelp se serializan con un mutex porque esa biblioteca no es segura entre hilos [8]. En nuestras corridas, la línea producida por el crash inyectado fue:

```
CRASH atrapado (0xC0000005) al dibujar (prueba) en aimp_projectK.dll+0x6270
<lambda_…>::<lambda_invoker_cdecl> (motor.cpp:526). Preset: …\Aderrasi - Contortion.milk
```

Es decir, la resolución con el PDB funciona hasta la línea exacta de la inyección. Para crashes dentro del driver solo se obtiene `nvoglv64.dll+0x…` o equivalente, porque los fabricantes no publican símbolos.

## 1.4 Método

### 1.4.1 Anfitrión instrumentado

`build\simulador.exe` (`test/simulador.cpp`) imita a AIMP, pero solo reporta si la imagen final "se mueve"; no registra cuánto tarda cada `Draw`. Como no podíamos modificar ni recompilar el código, escribimos un segundo anfitrión en Python con `ctypes`, `investigacion/e1_robustez/anfitrion.py`, que hace lo siguiente:

- Implementa las vtables mínimas de `IAIMPCore` e `IAIMPString`.
- Carga **el mismo binario** `aimp_projectK.dll`, llama a `AIMPPluginGetHeader → Initialize → RegisterExtension`.
- Llama a `Draw` en serie a 60 Hz, desde su hilo principal, con audio sintético (bombo y hi-hat a 120 BPM, como el simulador) sobre un DIB de 640×360.
- Para cada llamada registra la duración con `perf_counter_ns` y el CRC32 del lienzo después de la llamada.

El CRC distingue si AIMP recibió una imagen nueva o la anterior. Llamamos **atasco** a un intervalo de más de 150 ms entre cambios de CRC; dos atascos separados por menos de 300 ms se funden en uno, porque el aviso de texto que pinta el plugin produce un cambio aislado en medio. Los **cuadros perdidos** son los `Draw` dentro del atasco. La **recuperación** es el fin del atasco principal.

### 1.4.2 Escenarios e inyección

Las fallas se inyectan con los ganchos de prueba que ya trae el DLL (`Render::producir`):

- `PROJECTK_PRUEBA_CRASH=N` escribe en la dirección nula, dentro de `protegido`, en el cuadro de render N.
- `PROJECTK_PRUEBA_CONGELAR=N` llama a `Sleep(INFINITE)` en el cuadro N.

Cada corrida es un proceso nuevo con un perfil limpio (lista negra vacía), la configuración de fábrica (`aimp_projectK.cfg`, `debug_audio=0`) y los 1910 presets clásicos más los 96 propios. En total, 2006 presets en orden aleatorio.

| Escenario | Variables | Duración | Reps |
|---|---|---|---|
| normal | — | 40 s | 3 |
| crash | `PROJECTK_PRUEBA_CRASH=900` | 40 s | 3 |
| congelar | `PROJECTK_PRUEBA_CONGELAR=900` | 45 s | 3 |
| congelar_fin | `PROJECTK_PRUEBA_CONGELAR=600`; `Finalize` 3 s después de que la imagen se detiene | hasta `Finalize` | 3 |
| sim_normal / sim_crash / sim_congelar | `simulador.exe … --segundos 30`, con `CRASH`/`CONGELAR=300` | 30 s + 2 s | 3 c/u |

Comandos, desde la raíz del repositorio:

```
python investigacion/e1_robustez/correr.py --trabajo <carpeta_temporal> --reps 3
python investigacion/e1_robustez/analizar.py --trabajo <carpeta_temporal>
```

`correr.py` arma un `Plugins\aimp_projectK` de prueba con una copia del DLL y del PDB de `build\` y uniones (`mklink /J`) a los presets y texturas del plugin projectM instalado. Los resultados por corrida están en `investigacion/e1_robustez/resumen_corridas.csv` y `resumen.json`, con los eventos de la bitácora sin rutas personales.

### 1.4.3 Costo del render (insumo para el diseño ingenuo)

Para estimar cuánto bloquearía `Draw` un diseño que dibujara en el hilo de AIMP, corrimos `probador.exe` sobre la muestra de 382 presets (`--segundos 1.5 --ancho 640 --alto 360`; reloj simulado; dos condiciones de audio, "ritmo" y "calma", de 1,5 s cada una; descarta el primer segundo de cada condición, donde caen la carga y la compilación, y reporta la media de `render_frame + glReadPixels` en los 0,5 s restantes; tomamos por preset la mayor de las dos medias) y lo resumimos con `python investigacion/e1_robustez/modelo_de_fallas.py --jsonl …` → `modelo_de_fallas.json`.

**Equipo:** Windows 11 Pro 26200, Python 3.14.7. Las corridas se hicieron en serie, sin otros procesos pesados de este experimento en paralelo.

### 1.4.4 Réplica independiente

Un revisor repitió, en otra tanda y con la misma máquina, una corrida de `normal`, `crash`, `congelar` y `congelar_fin` (`correr.py --reps 1 --solo anfitrion --escenarios normal,crash,congelar,congelar_fin`) y la resumió con `python investigacion/e1_robustez/replicacion.py --trabajo <carpeta>` → `replicacion_revision.json`, sin tocar los datos originales. Resultados: `Finalize` con render congelado 5009,3 ms; congelamiento detectado a los 10 015 ms, 10 257,6 ms sin imagen nueva, 326 cuadros perdidos, 31,8 `Draw`/s durante el atasco y `Draw` máximo 40,2 ms; crash con 235,6 ms sin imagen nueva, 7 cuadros perdidos y `Draw` máximo 33,7 ms; normal con `Draw` p50 2,43 ms, p99 4,43 ms y máximo 20,4 ms. Todos caen dentro de los rangos de §1.5 salvo la mediana normal (2,43 frente a 1,9–2,1 ms), que depende de qué presets salen al azar.

## 1.5 Resultados

### 1.5.1 Funcionamiento normal

| Métrica (3 corridas de 40 s) | r1 | r2 | r3 |
|---|---|---|---|
| Primer cuadro con imagen (ms desde el primer `Draw`) | 345 | 644 | 504 |
| `Draw` durante el arranque: p50 / máx (ms) | 29,5 / 30,2 | 28,7 / 41,0 | 28,8 / 35,0 |
| `Draw` estable: p50 (ms) | 1,88 | 2,02 | 2,13 |
| `Draw` estable: p99 (ms) | 3,18 | 3,94 | 5,52 |
| `Draw` estable: máx (ms) | 8,1 | 9,7 | 26,1 |
| Fracción de `Draw` > 16,7 ms | 0 | 0 | 0,08 % |
| Cuadros nuevos por segundo | 60,3 | 60,5 | 59,3 |
| `Finalize` (ms) | 20,8 | 27,8 | 21,6 |

Mientras el render arranca (entre 345 y 644 ms con 2006 presets), cada `Draw` agota su presupuesto de espera y AIMP recibe un rectángulo negro. El valor medido es de unos 29 ms y no de 25: `wait_for` se apoya en temporizadores del sistema con granularidad de milisegundos y el anfitrión no llamó a `timeBeginPeriod`. Después, `Draw` cuesta unos 2 ms.

La figura 1 (abajo, panel de congelamiento) muestra un caso que confirma el acoplamiento descrito en §1.3.1. Antes de la falla, el preset activo en `congelar_r1` era pesado. `Draw` subió a 12–20 ms (35 % de los `Draw` por encima de 16,7 ms entre 0 y 15 s), pero nunca pasó del techo de unos 30 ms.

![Duración de cada Draw y cuadros nuevos en tres corridas](figuras/01_lineas_de_tiempo_draw.png)

*Figura 1. Duración de cada llamada a `Draw` (azul) y llamadas que entregaron un cuadro nuevo (verde). Arriba: `normal_r1`. Centro: `crash_r2` (crash en el cuadro 900, t ≈ 15,2 s). Abajo: `congelar_r1` (congelamiento en t ≈ 16,7 s; el vigía actúa a los 10 s).*

### 1.5.2 Crash inyectado (F1)

| Métrica | r1 | r2 | r3 |
|---|---|---|---|
| Inicio del atasco (s) | 15,19 | 15,18 | 15,17 |
| Duración sin imagen nueva (ms) | 202,5 | 219,0 | 247,6 |
| Cuadros perdidos (`Draw` con imagen repetida) | 6 | 6 | 7 |
| `Draw` durante el atasco: p50 / máx (ms) | 29,1 / 37,0 | 29,0 / 34,2 | 28,9 / 30,2 |
| `Draw` máximo alrededor de la falla (ms) | 41,0 | 34,2 | 34,1 |
| Archivos quitados de la playlist por 1 entrada de lista negra | 1 | 2 | 3 |
| El proceso anfitrión siguió vivo | sí | sí | sí |

La recuperación de 203 a 248 ms es el costo de un *microreboot* completo: destruir el contexto, crear ventana y contexto nuevos, volver a enumerar y filtrar 2006 presets y compilar otro. Durante ese lapso AIMP sigue recibiendo el último cuadro, con el aviso "Un preset falló…" encima.

**Observación sobre la métrica.** En `crash_r1`, el primer preset elegido al azar producía un lienzo exactamente negro, así que el "primer cuadro con imagen" se reporta en 15,2 s. Eso no es un retraso de arranque: la imagen era negra de verdad. Las métricas del atasco no se ven afectadas.

### 1.5.3 Congelamiento inyectado (F2)

| Métrica | r1 | r2 | r3 |
|---|---|---|---|
| Detección del vigía (bitácora) | 10 015 ms | 10 015 ms | 10 015 ms |
| Duración sin imagen nueva (ms) | 10 286,5 | 10 288,7 | 10 252,1 |
| Recuperación después de la detección (≈ atasco − 10 015 ms) | ≈ 272 ms | ≈ 274 ms | ≈ 237 ms |
| Cuadros perdidos | 327 | 327 | 326 |
| `Draw` por segundo durante el atasco (objetivo: 60) | 31,8 | 31,8 | 31,8 |
| `Draw` durante el atasco: p50 / p99 (ms) | 29,0 / 36,5 | 29,1 / 30,9 | 29,3 / 34,3 |
| `Draw` máximo (la llamada en la que actúa el vigía) (ms) | 52,5 | 51,3 | 50,7 |
| `Finalize` al terminar la corrida (ms) | 21,3 | 22,4 | 20,2 |

Los tres `simulador.exe` con `CONGELAR=300` registraron detecciones de 10 031, 10 016 y 10 016 ms y un hilo nuevo en el mismo segundo.

Tres hallazgos:

- **R2 se cumple:** durante 10,3 s de render congelado, ninguna llamada de AIMP pasó de 52,5 ms. La más larga es la del vigía (en las tres repeticiones el máximo cae unos 10,03 s después del inicio del atasco), que en el hilo de AIMP abandona el hilo, crea otro y hace tres escrituras de archivo: dos líneas de bitácora ("CONGELADO…" y "Hilo de render abandonado…") y una de lista negra.
- **El ritmo de llamadas de AIMP se reduce a la mitad.** Cada `Draw` agota su espera (≈ 29 ms) y un anfitrión que llama en serie solo consigue 31,8 llamadas por segundo de las 60 que pide. Esto se puede mejorar sin tocar la garantía: si el pedido anterior sigue sin atender, `Draw` puede no esperar.
- **La detección es casi determinista.** En el anfitrión dio 10 015 ms en las tres repeticiones. Ambas marcas salen de `GetTickCount64`, que avanza en pasos de unos 15,6 ms, así que la diferencia solo toma valores cercanos a múltiplos de ese paso: 10 015 es el primero mayor que el umbral (`> 10000`), y los 10 031 ms de una corrida del simulador son el siguiente. La lectura es consistente con esa granularidad; no medimos el paso del reloj directamente.

![Distribución acumulada de la duración de Draw](figuras/01_cdf_draw.png)

*Figura 2. Distribución acumulada de la duración de `Draw` después del arranque, juntando las tres repeticiones de cada escenario. La línea punteada marca el presupuesto de 25 ms. En "congelar", el escalón cerca de 29 ms son los 10 s de espera agotada.*

### 1.5.4 `Finalize` con el render congelado y efecto colateral de la lista negra

En `congelar_fin`, AIMP "cambia de visualización" mientras el render está congelado. **`Finalize` bloqueó al hilo llamador 5013,3, 5013,0 y 5007,4 ms.** Es exactamente el `detener_hilo(5000)` de `Motor::finalizar`, seguido del abandono del hilo ("no respondió en 5000 ms"). Mientras tanto, los `Draw` de esos 3 s de atasco dieron una mediana de 29 ms y un máximo de 34–41 ms. Es el único punto medido en el que el plugin bloquea a AIMP durante segundos. El destructor de `Motor` tiene la misma estructura con 2000 ms; no lo medimos.

En cuanto a la lista negra: de los 1910 `.milk` clásicos, **493 nombres están repetidos y abarcan 1120 archivos** (hasta 4 copias del mismo nombre en carpetas distintas). Como la clave es el nombre, una sola anotación quitó 1, 2 o 3 archivos de la playlist en las corridas `crash` (tabla de §1.5.2), y entre 1 y 3 en las de `simulador.exe`. Si las copias son idénticas, es el comportamiento deseado. Si no lo son, se descartan presets sanos.

### 1.5.5 Simulador

Las 9 corridas de `simulador.exe` terminaron con el proceso vivo, la visualización activa en su segunda ronda y la bitácora completa. Siete reportaron `RESULTADO: OK` y dos `revisar`: `sim_normal_r2` (sin falla inyectada) y `sim_crash_r3`. En ambas, la captura final del simulador tenía solo 0,6 % y 3,1 % de píxeles con imagen, es decir, un preset oscuro en ese instante. El criterio del simulador ("imagen negra o congelada") confunde presets oscuros con fallas, así que no lo usamos como métrica de recuperación.

### 1.5.6 Comparación con el diseño ingenuo

| Escenario | Ingenuo: render en el hilo de AIMP, sin SEH | Ingenuo + SEH en el mismo hilo | projectK (medido) |
|---|---|---|---|
| Normal: bloqueo por `Draw` | El costo del render. Con la muestra de 382 presets a 640×360, la media por preset tiene p50 1,57 ms, p90 3,56, p99 9,79 y máx 34,6 ms; el 0,26 % de los presets pasa de 25 ms de media. A eso se suman las cargas y compilaciones de preset, que no medimos | Igual | p50 1,9–2,1 ms; máx 26 ms en estado estable y 41 ms durante el arranque (techo nominal 25 ms + copia) |
| F1 crash | AIMP se cierra y la música se corta | Un solo `Draw` absorbe la recreación completa (≥ 200 ms, §1.5.2) | Ningún `Draw` > 41 ms; imagen de vuelta en 0,20–0,25 s |
| F2 cuelgue | AIMP colgado indefinidamente; Windows lo marca "No responde" a los 5 s sin procesar mensajes [9] | Igual: SEH no interviene | Ningún `Draw` > 52,5 ms; imagen de vuelta en 10,3 s |
| F2 + `Finalize` | No regresa nunca | No regresa nunca | 5,01 s |
| F3 no carga | projectM lo maneja; se repetiría en cada vuelta de la playlist | Igual | Se anota y no vuelve a salir |

La columna ingenua es analítica: no ejecutamos el plugin original porque los presets inyectores no aplican a él. La fila "Normal" usa datos medidos por `probador.exe`. Con presets típicos, el diseño ingenuo no es más lento que projectK, que en estado estable espera al render casi lo mismo. La diferencia está en las colas y en las fallas: el ingenuo no tiene techo.

## 1.6 Discusión

**Qué garantiza realmente la arquitectura.** R1 se cumple para toda excepción SEH síncrona en el hilo de render excepto el desbordamiento de pila. R2 se cumple con un techo empírico de unos 50 ms por llamada a `Draw`, aunque `Finalize` llega a 5 s con el render congelado. R3 se cumple en 0,2–0,25 s para crashes y en unos 10,3 s para cuelgues; este último valor lo fija el umbral de 10 s, que equilibra los falsos positivos (presets pesados en máquinas lentas, compilaciones largas de shaders) contra el tiempo de imagen congelada. R4 se cumple con resolución hasta la línea cuando hay PDB.

**El acoplamiento deliberado.** La espera de 25 ms convierte la duración de `Draw` en una función del render: el aislamiento acota el bloqueo, pero no lo elimina. Es una decisión de sincronía. Si `Draw` devolviera siempre el cuadro anterior, AIMP nunca esperaría más de lo que tarda la copia GDI (≈ 2 ms en nuestras corridas), pero cada imagen correspondería al audio de un periodo anterior, unos 16,7 ms más tarde. Los umbrales de detección de asincronía audio-visual son asimétricos (el sonido adelantado se detecta antes que el sonido atrasado) y del orden de decenas de milisegundos [10][11]; la recomendación BT.1359-1 los sitúa en unos +45 ms (sonido adelantado) y −125 ms (sonido atrasado) [11]. Un cuadro extra queda dentro de lo tolerable, pero se suma a otras fuentes de retraso (búfer de AIMP, `audio_delay_ms`, la propia ventana de análisis), y los algoritmos de detección de *onsets* y de seguimiento de pulso de los que dependen los efectos [12][13][14] ya llegan con retraso. La alternativa intermedia que sugieren los datos de §1.5.3 es esperar solo cuando el render atendió el pedido anterior a tiempo. Así se conservaría la latencia en el caso normal y la tasa de 31,8 llamadas por segundo durante un cuelgue volvería a 60.

**Abandonar el hilo frente a matarlo o aislar en otro proceso.** El abandono es la única opción segura *dentro* del proceso, y su costo es una fuga acotada por `max_crashes` = 5 por activación. Como el contador se reinicia en cada `Finalize`, un usuario que reactive la visualización una y otra vez sobre un driver defectuoso puede acumular hilos zombis sin límite. La alternativa robusta es sacar el render a otro proceso, como los navegadores multiproceso aíslan el código web en procesos del sistema operativo [15]; Nooks [16] persigue el mismo fin para controladores, aunque con dominios de protección ligeros dentro del kernel y no con procesos. Un proceso sí se puede terminar con seguridad. A cambio exige memoria compartida para los cuadros y el audio, un salto más de latencia y un ejecutable auxiliar distribuido junto al DLL. Para un plugin de visualización, el diseño en proceso con abandono cubre los modos de falla observados con mucho menos código.

**Riesgos residuales que se ven en el código.** Ninguno se pudo medir con los ganchos disponibles:

- **Candados compartidos.** El hilo de render nunca toma el mutex de `Compartido` mientras llama al driver, por eso un cuelgue en el driver no bloquea `Draw`. Pero sí comparte con el hilo de AIMP el mutex de la bitácora y el de la lista negra. Si el cuelgue ocurriera en la escritura de archivo (por ejemplo, un disco de red caído), el vigía, que también escribe, bloquearía a AIMP.
- **Punteros globales de GLEW.** GLEW se enlaza en su versión no-MX, con punteros a función globales que el hilo nuevo vuelve a inicializar con `glewInit` mientras el zombi podría usarlos. En la práctica apuntan a las mismas funciones del mismo ICD.
- **La ventana del hilo zombi.** Un hilo abandonado deja de bombear los mensajes de su ventana oculta. Un `SendMessage` a todas las ventanas desde otro programa podría esperarlo, salvo que use `SendMessageTimeout` con `SMTO_ABORTIFHUNG`, como hacen los emisores bien escritos.
- **Fallas que se reportan después.** Si el driver corrompe memoria, el error puede aparecer más tarde en otro hilo, fuera de cualquier `__try`.

## 1.7 Limitaciones y amenazas a la validez

- **Fallas sintéticas.** La inyección de crash es un acceso inválido limpio dentro de `protegido`, en un punto del código del plugin y no dentro del driver. La de cuelgue es un `Sleep(INFINITE)` que no tiene candados. Un cuelgue real del driver puede tener candados internos y bloquear también al hilo nuevo al crear su contexto. En ese caso el segundo cuelgue se detectaría a los 60 s (periodo de gracia), no a los 10 s. No lo medimos.
- **Inyección de una sola vez.** Los contadores de los ganchos de prueba son estáticos, así que cada falla ocurre una sola vez por proceso. Por eso **no pudimos probar dinámicamente el tope `max_crashes`** ni la ventana de 20 s de crashes seguidos. Solo los describimos a partir del código.
- **Lo que no medimos:** desbordamiento de pila (se deja pasar a propósito y cerraría AIMP); el destructor de `Motor` (2 s); excepciones dentro de `projectm_destroy`; una pérdida real del dispositivo por TDR; el comportamiento dentro de AIMP real, porque todo se midió en anfitriones que lo imitan. AIMP puede llamar a `Draw` desde su hilo principal y con otra resolución de temporizador, lo que movería los 29 ms medidos hacia 25 ms.
- **Anfitrión en Python.** La duración incluye el salto de `ctypes` (microsegundos) y el anfitrión no fija la resolución del temporizador. Comparado con `simulador.exe`, que sí llama a `timeBeginPeriod(1)`, es previsible que las esperas agotadas se vean más largas (≈ 29 ms frente a 25 ms).
- **Contaminación del entorno.** Otros procesos trabajaban en paralelo en la misma máquina, y la carpeta `presets_projectK` se enlazó en vivo. Durante las corridas de `simulador.exe` la playlist tenía 2003 presets en lugar de 2006, probablemente porque otro proceso estaba modificando esa carpeta. Esto no afecta a las métricas de robustez, pero cambia qué presets salen al azar.
- **Muestra del probador.** Son 382 presets (1 de 5) y 3 s simulados cada uno, de los que solo 1 s (0,5 s por condición) entra en la medición de costo. Una falla rara (< 0,3 %) puede no aparecer. Además, el costo es una media por preset, no el peor cuadro, y excluye la carga y la compilación.
- **Pocas repeticiones.** Tres por escenario: los rangos indican variabilidad, no intervalos de confianza.

## 1.8 Conclusión

Un plugin de visualización en proceso puede ofrecer una garantía fuerte de "no tumbar, no colgar" combinando cuatro piezas:

- Mover todo OpenGL a un hilo propio con su ventana, su contexto y su FBO por hilo.
- Ponerle a cada llamada del anfitrión un presupuesto de espera.
- Atrapar las excepciones del render con SEH y recrear todo tras cada una.
- Vigilar el progreso del render desde las llamadas del anfitrión, abandonando el hilo atorado en lugar de matarlo.

En nuestras mediciones, ninguna de las 15 fallas inyectadas (9 con el anfitrión instrumentado y 6 con `simulador.exe`) cerró el proceso, y en las 9 del anfitrión, el único que mide la duración de cada llamada, ningún `Draw` pasó de 52,5 ms. Las dos mejoras que los datos señalan son concretas:

- Acortar la espera de `Finalize` cuando el vigía ya sabe que el render está ocupado (hoy 5,01 s).
- No esperar en `Draw` cuando el pedido anterior sigue sin atender (hoy el ritmo baja a 31,8/s).

Una tercera es usar como clave de la lista negra algo más específico que el nombre de archivo, por ejemplo un hash del contenido.

## 1.9 Adenda: cobertura completa de SEH y atribución de culpas

Las mediciones de las secciones 1.5–1.8 corresponden a la versión anterior. El artículo 6 encontró dos huecos (§6.3.7, L4 y L5):

- más de 20 llamadas a projectM y OpenGL estaban fuera de `protegido()`;
- la lista negra culpaba al preset equivocado en todas las fallas inyectadas, y como comparaba nombres de archivo, un solo error vetaba hasta 3 archivos.

Corregirlos pasó por dos revisiones independientes del código. La primera reportó 13 defectos y la segunda, 5 más; todos se corrigieron excepto uno, que se mitigó (ver abajo). Estos son los cambios.

**Capas de protección.**

- *Red exterior en el hilo de render.* `Render::correr` envuelve cada paso (`producir`) en `protegido_red`. Este filtro atrapa cualquier excepción, incluido el desbordamiento de pila, que se recupera con `_resetstkoflw`. Una falla fuera de las protecciones finas, por ejemplo al configurar projectM, al cargar la lista o al pasar el audio, ya no llega al anfitrión: se registra, no se culpa a ningún preset y el render se reinicia.
- *Recuperación protegida e idempotente.* `destruir()` protege cada paso de GL/WGL y pone el recurso en cero **antes** de liberarlo, así una segunda pasada nunca repite la llamada que falló. Si la propia recuperación falla, o si la pila no se puede restaurar, `abandonar_recursos()` deja de tocar OpenGL y projectM y muestra un mensaje; AIMP sigue vivo. Una falla que ocurre durante la recuperación no se cuenta dos veces.
- *Candados con tiempo límite.* La bitácora y la lista negra usan `std::timed_mutex` con 250 ms. Si el hilo de render muere con el candado tomado, el hilo de AIMP omite esa escritura en vez de esperar para siempre.
- *Reloj del vigía.* El vigía mide con `QueryUnbiasedInterruptTime`, que no avanza mientras la PC está suspendida. Así, dormir el equipo no cuenta como congelamiento.

**A quién se culpa.**

1. **Aviso antes de cargar.** El aviso de "cambiado" de la playlist de projectM llega *después* de cargar el preset, por lo que un crash al cargar culpaba al preset anterior. El parche agrega `projectm_projectk_antes_de_cargar` y el render publica qué preset se está cargando. Además, la playlist ya no avisa "cambiado" con el índice de una carga que falló. Antes, cuando la carga de A fallaba y el reintento cargaba B, el último aviso era A, el preset roto.
2. **Se culpa solo cuando la falla fue al cargar o al dibujar un preset.** El vigía lee una fase publicada (`DIBUJANDO`) y no culpa a nadie si el atasco ocurrió al arrancar, al cambiar el tamaño, en la lógica de la lista o al pasar el audio.
3. **Soft cut.** Durante una transición se dibujan los dos presets. Una falla en ese lapso pone a los dos como sospechosos y no veta a ninguno a la primera.
4. **Dos fallas para vetar.** Un crash queda como sospechoso en `sospechosos.txt`, con fecha y con caducidad de 30 días, y se veta solo si el mismo archivo vuelve a fallar. La excepción es un congelamiento **al cargar**: la culpa es clara y cada congelamiento cuesta 10 s de imagen quieta más un hilo abandonado, así que se veta a la primera.
5. **Clave relativa.** La lista guarda `clasicos\…` o `propios\…` en lugar del nombre de archivo. Ya no se lleva las copias con el mismo nombre (1910 archivos, 1283 nombres distintos), y la entrada sigue valiendo si AIMP cambia de carpeta o de unidad. Las líneas antiguas que solo tienen nombre siguen funcionando, también si el archivo trae BOM.
6. **Fallas inyectadas.** Las fallas de prueba no se anotan, salvo con `PROJECTK_PRUEBA_CULPAR=1`, que existe para probar la lista negra completa.

**Verificación.** `investigacion/e1_robustez/prueba_culpa.py` arma un plugin con presets controlados: 5 "clásicos", 2 "propios" y un `.milk` que la prueba bloquea en disco para que projectM no pueda leerlo. Luego corre `build/simulador.exe` en 10 escenarios. En cuatro de ellos se agregaron fallas inyectadas nuevas, con `PROJECTK_PRUEBA_CRASH_CARGA`, `_CONGELAR_CARGA` y `_CRASH_FUERA`. Resultado: **23/23 verificaciones pasan** (`prueba_culpa_resultado.json`):

| Escenario | Qué se comprueba |
|---|---|
| Crash al cargar ×2 (mismo perfil) | Culpa al preset que se cargaba, no al activo; clave relativa con fecha; se veta a la 2.ª falla y luego se omite al cargar |
| `.milk` ilegible + crash al dibujar | Se intentó cargar el ilegible, quedó otro activo y la falla se culpa al preset que se dibujaba |
| Lista vieja (solo nombre, con BOM) | Se respeta |
| Congelamiento al cargar | El vigía culpa al que se cargaba y lo veta a la primera |
| Congelamiento fuera del dibujo | El vigía reinicia sin culpar a nadie |
| Crash fuera de toda protección fina | Lo atrapa la red exterior, no culpa a nadie y el render vuelve a arrancar |
| Fallas de prueba sin `CULPAR`; corrida normal | No se anota nada; no hay fallas |

**Lo que sigue sin cubrirse.**

- Un segundo desbordamiento de pila mientras se desenrolla el primero termina el proceso.
- Con `/EHsc`, una excepción SEH no garantiza que corran los destructores de C++. Los candados con tiempo límite solo evitan que eso cuelgue a AIMP.
- Las rutas con caracteres no ASCII caen a la clave absoluta, porque projectM las maneja en la página de códigos ANSI.
- Un congelamiento al dibujar sigue necesitando dos episodios para vetar.

## Referencias

[1] A. Avižienis, J.-C. Laprie, B. Randell, C. Landwehr. "Basic concepts and taxonomy of dependable and secure computing". *IEEE Transactions on Dependable and Secure Computing* 1(1):11–33, 2004.

[2] M. Pietrek. "A Crash Course on the Depths of Win32 Structured Exception Handling". *Microsoft Systems Journal* 12(1):41 y ss., enero de 1997.

[3] Microsoft. "Structured Exception Handling (C/C++)" y "try-except statement". Documentación de Microsoft C++ (learn.microsoft.com).

[4] G. Candea, S. Kawamoto, Y. Fujiki, G. Friedman, A. Fox. "Microreboot — A Technique for Cheap Recovery". *Proc. 6th USENIX OSDI*, pp. 31–44, 2004.

[5] G. Candea, A. Fox. "Crash-Only Software". *Proc. 9th Workshop on Hot Topics in Operating Systems (HotOS IX)*, USENIX, 2003.

[6] Microsoft. "TerminateThread function (processthreadsapi.h)". Documentación de la API Win32 (learn.microsoft.com).

[7] Microsoft. "Timeout Detection and Recovery (TDR)". Documentación de controladores de pantalla WDDM (learn.microsoft.com).

[8] Microsoft. "About DbgHelp" y páginas de referencia de DbgHelp (p. ej. `SymCleanup`), que indican que todas las funciones de DbgHelp son de un solo hilo y que las llamadas concurrentes deben sincronizarse. learn.microsoft.com.

[9] Microsoft. "IsHungAppWindow function (winuser.h)". Documentación de la API Win32 (learn.microsoft.com).

[10] N. F. Dixon, L. Spitz. "The detection of auditory visual desynchrony". *Perception* 9(6):719–721, 1980.

[11] ITU-R. Recomendación BT.1359-1 (11/1998), "Relative timing of sound and vision for broadcasting". Umbrales de detectabilidad de unos +45 ms / −125 ms.

[12] E. D. Scheirer. "Tempo and beat analysis of acoustic musical signals". *Journal of the Acoustical Society of America* 103(1):588–601, 1998.

[13] D. P. W. Ellis. "Beat Tracking by Dynamic Programming". *Journal of New Music Research* 36(1):51–60, 2007.

[14] S. Böck, F. Korzeniowski, J. Schlüter, F. Krebs, G. Widmer. "madmom: a new Python Audio and Music Signal Processing Library". *Proc. 24th ACM International Conference on Multimedia*, pp. 1174–1178, 2016.

[15] C. Reis, S. D. Gribble. "Isolating Web Programs in Modern Browser Architectures". *Proc. 4th ACM European Conference on Computer Systems (EuroSys)*, 2009.

[16] M. M. Swift, B. N. Bershad, H. M. Levy. "Improving the Reliability of Commodity Operating Systems". *Proc. 19th ACM Symposium on Operating Systems Principles (SOSP)*, 2003.

[17] projectM Visualizer. libprojectM 4.1.8, https://github.com/projectM-visualizer/projectm (LGPL 2.1).

[18] R. Geiss. MilkDrop (plugin de visualización para Winamp), 2001. https://www.geisswerks.com/milkdrop/

## Apéndice A. Archivos

- Artículo: `docs/articulos/01_arquitectura_tolerante_a_fallas.md`
- Scripts: `investigacion/e1_robustez/anfitrion.py` (anfitrión instrumentado), `correr.py` (escenarios), `analizar.py` (métricas y figuras), `modelo_de_fallas.py` (resumen del probador y nombres repetidos)
- Datos: `investigacion/e1_robustez/resumen_corridas.csv`, `resumen.json`, `modelo_de_fallas.json`, `replicacion_revision.json` (réplica, §1.4.4, generada con `replicacion.py`)
- Figuras: `docs/articulos/figuras/01_lineas_de_tiempo_draw.png`, `01_cdf_draw.png`
- Código analizado: `src/motor.cpp` (`protegido`, `Render::*`, `Motor::dibujar`, `detener_hilo`, `finalizar`), `src/ajustes.cpp` (`ListaNegra`, `bitacora`), `patches/projectm_projectK.patch` (`projectm_target_fbo` por hilo)
