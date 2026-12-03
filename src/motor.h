#pragma once
#include <windows.h>
#include <string>
#include <vector>
#include <memory>
#include <mutex>
#include <condition_variable>
#include <thread>
#include <atomic>
#include "ajustes.h"
#include "apiVisuals.h"
#include "medicion.h"

// Una captura de audio de AIMP (512 muestras por canal) con su hora de llegada.
struct Captura {
    float L[AIMP_VISUAL_WAVEFORM_MAX];
    float R[AIMP_VISUAL_WAVEFORM_MAX];
    LONGLONG qpc = 0;
};
static const int CAPTURAS_GUARDADAS = 64;   // ~1 s a 60 Draw/s; cubre audio_delay_ms hasta 400 ms

// Lo que comparten el hilo de AIMP (pide cuadros) y nuestro hilo de render (los produce).
struct Compartido {
    std::mutex mtx;
    std::condition_variable cv_trabajo;   // AIMP -> render: "hay trabajo"
    std::condition_variable cv_cuadro;    // render -> AIMP: "cuadro listo" / "terminé"

    // Pedido de AIMP
    bool pedido = false;
    bool salir = false;
    // Audio: anillo de las últimas capturas. El render toma UNA por cuadro (la más nueva,
    // o la que corresponde a audio_delay_ms), nunca las pega entre sí.
    Captura capturas[CAPTURAS_GUARDADAS];
    unsigned long long capturas_escritas = 0;
    int pedir_w = 0, pedir_h = 0;
    int accion = 0;

    // Resultado del render
    std::vector<unsigned char> px;        // BGRA de abajo hacia arriba
    int fw = 0, fh = 0;
    unsigned long long cuadro_id = 0;     // sube con cada cuadro nuevo
    unsigned long long atendido_id = 0;   // sube con cada pedido atendido (haya o no cuadro nuevo)
    std::string preset_actual;
    std::string preset_cargando;          // no vacío mientras projectM carga un preset (para culpar bien)
    std::string preset_saliente;          // durante un soft cut se dibujan los dos presets
    ULONGLONG transicion_hasta = 0;       // en ms_reloj()
    ULONGLONG titulo_hasta = 0;
    std::wstring aviso;
    ULONGLONG aviso_hasta = 0;
    bool rendido = false;
    std::wstring error;
    bool terminado = false;

    // Vigilancia: desde cuándo está ocupado el render (0 = esperando trabajo), en ms_reloj().
    std::atomic<ULONGLONG> ocupado_desde{0};
    // Qué hace el render ahora: el vigía solo culpa a un preset si se atoró dibujándolo o cargándolo.
    enum Fase { OTRA = 0, DIBUJANDO = 1 };
    std::atomic<int> fase{OTRA};
};

// Milisegundos de un reloj que NO avanza mientras la PC está suspendida (si no, al despertar
// el vigía creería que el render lleva horas congelado).
ULONGLONG ms_reloj();

struct Config {
    Ajustes aj;
    std::wstring dir_presets, dir_texturas, carpeta_datos;
    std::wstring dir_propios;   // presets hechos por projectK (vacío si no existe la carpeta)
    std::shared_ptr<ListaNegra> lista;
    // Clave de un preset para la lista negra: ruta relativa a su carpeta ("clasicos\..." o
    // "propios\..."), así sigue valiendo si AIMP cambia de carpeta o de unidad.
    std::string clave(const std::string& ruta) const;
};

// Fachada que usa la visualización de AIMP. Todo OpenGL/projectM vive en un hilo propio,
// así que ni un crash ni un congelamiento del driver bloquean a AIMP.
class Motor {
public:
    ~Motor() { detener_hilo(2000); }
    void configurar(const std::wstring& carpeta_plugin, const std::wstring& carpeta_datos);
    void dibujar(HDC hdc, int ancho, int alto, const TAIMPVisualData* datos);
    void click(int x, int y, int boton);
    void finalizar();

    enum Accion { NADA = 0, SIGUIENTE, ANTERIOR, DESCARTAR, TITULO };

private:
    void arrancar_hilo();
    void detener_hilo(DWORD espera_ms);
    void pintar_mensaje(HDC hdc, int w, int h, const std::wstring& texto);
    void pintar_textos(HDC hdc, int w, int h, const std::string& preset, bool titulo, const std::wstring& aviso);

    Config cfg_;
    std::mutex mtx_;                       // serializa dibujar()/finalizar()
    std::shared_ptr<Compartido> c_;
    std::thread hilo_;
    std::atomic<int> accion_{NADA};
    bool titulo_fijo_ = false;
    int reinicios_por_congelamiento_ = 0;
    bool primer_cuadro_ = true;
    MedidorAimp medidor_;
};
