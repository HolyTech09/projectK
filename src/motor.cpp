#include "motor.h"
#include <GL/glew.h>
#include <GL/wglew.h>
#include <projectM-4/projectM.h>
#include <projectM-4/playlist.h>
#include <algorithm>
#include <cmath>
#include <cstring>
#include <chrono>
#include <dbghelp.h>
#include <malloc.h>   // _resetstkoflw

// Definido en nuestro parche de projectM (patches/projectm_projectK.patch). Es por hilo:
// un hilo abandonado no puede pisar el FBO del hilo nuevo.
extern "C" thread_local unsigned int projectm_target_fbo;
// Parche projectK: niveles del último cuadro (bass, mid, treb, vol).
extern "C" void projectm_projectk_get_levels(projectm_handle instance, float* levels4);
// También del parche (playlist): aviso antes de cargar cada preset, para saber a quién culpar
// si la carga truena o se congela. Es por hilo.
extern "C" thread_local void (*projectm_projectk_antes_de_cargar)(const char* archivo, void* datos);
extern "C" thread_local void* projectm_projectk_antes_de_cargar_datos;

// Si el render lleva más de esto sin terminar un cuadro, se considera congelado.
static const ULONGLONG LIMITE_CONGELADO_MS = 10000;

// ---------------------------------------------------------------------------
// Ejecución protegida: atrapa excepciones de hardware (acceso inválido, etc.)
// y excepciones C++ que escapen de projectM. No usa objetos con destructor
// dentro del __try, como exige MSVC.
// ---------------------------------------------------------------------------
typedef void (*Funcion)(void*);

static thread_local void* g_dir_crash = nullptr;

static int filtro(EXCEPTION_POINTERS* ep, unsigned long* salida) {
    unsigned long codigo = ep->ExceptionRecord->ExceptionCode;
    if (codigo == EXCEPTION_STACK_OVERFLOW) return EXCEPTION_CONTINUE_SEARCH;
    *salida = codigo;
    g_dir_crash = ep->ExceptionRecord->ExceptionAddress;
    return EXCEPTION_EXECUTE_HANDLER;
}

static bool protegido(Funcion f, void* ctx, unsigned long* codigo) {
    __try {
        f(ctx);
        return true;
    } __except (filtro(GetExceptionInformation(), codigo)) {
        return false;
    }
}

// Red exterior del hilo de render: atrapa TODO, incluso el desbordamiento de pila (después de
// restaurar la página de guarda con _resetstkoflw). Si no se puede restaurar, g_pila_rota avisa
// que el hilo ya no es confiable y hay que abandonarlo.
static thread_local bool g_pila_rota = false;

static int filtro_red(EXCEPTION_POINTERS* ep, unsigned long* salida) {
    *salida = ep->ExceptionRecord->ExceptionCode;
    g_dir_crash = ep->ExceptionRecord->ExceptionAddress;
    return EXCEPTION_EXECUTE_HANDLER;
}

static bool protegido_red(Funcion f, void* ctx, unsigned long* codigo) {
    __try {
        f(ctx);
        return true;
    } __except (filtro_red(GetExceptionInformation(), codigo)) {
        if (*codigo == EXCEPTION_STACK_OVERFLOW && !_resetstkoflw()) g_pila_rota = true;
        return false;
    }
}

template <class F> static bool proteger_red(F& f, unsigned long* codigo) {
    return protegido_red([](void* p) { (*(F*)p)(); }, &f, codigo);
}

// Igual que protegido(), para lambdas con captura: el trampolín no captura y recibe el objeto.
template <class F> static bool proteger(F& f, unsigned long* codigo) {
    return protegido([](void* p) { (*(F*)p)(); }, &f, codigo);
}

// Las fallas provocadas a propósito (PROJECTK_PRUEBA_CRASH / _CONGELAR) no deben culpar a ningún preset.
// PROJECTK_PRUEBA_CULPAR=1 las trata como reales, para probar la lista negra de punta a punta.
static int variable_prueba(const char* nombre) {
    char v[16] = {};
    return GetEnvironmentVariableA(nombre, v, sizeof v) ? atoi(v) : 0;
}
static bool hay_fallas_de_prueba() {
    static const bool s = (variable_prueba("PROJECTK_PRUEBA_CRASH") > 0 || variable_prueba("PROJECTK_PRUEBA_CONGELAR") > 0 ||
                           variable_prueba("PROJECTK_PRUEBA_CRASH_CARGA") > 0 ||
                           variable_prueba("PROJECTK_PRUEBA_CONGELAR_CARGA") > 0 ||
                           variable_prueba("PROJECTK_PRUEBA_CRASH_FUERA") > 0) && variable_prueba("PROJECTK_PRUEBA_CULPAR") == 0;
    return s;
}

// "aimp_projectK.dll+0x1234 Funcion (archivo.cpp:123)" o "nvoglv64.dll+0x1234" si no hay símbolos.
static std::string describir_direccion(void* dir) {
    char out[512];
    HMODULE mod = nullptr;
    char nombre_mod[MAX_PATH] = "?";
    if (GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT,
                           (LPCSTR)dir, &mod)) {
        GetModuleFileNameA(mod, nombre_mod, MAX_PATH);
        char* b = strrchr(nombre_mod, '\\');
        if (b) memmove(nombre_mod, b + 1, strlen(b));
    }
    snprintf(out, sizeof out, "%s+0x%llX", nombre_mod, (unsigned long long)((char*)dir - (char*)mod));

    static std::mutex m;
    std::lock_guard<std::mutex> g(m);   // dbghelp no es seguro entre hilos
    static bool sym = [] {
        SymSetOptions(SYMOPT_UNDNAME | SYMOPT_DEFERRED_LOADS | SYMOPT_LOAD_LINES);
        return SymInitialize(GetCurrentProcess(), nullptr, TRUE) != FALSE;
    }();
    if (sym) {
        alignas(SYMBOL_INFO) char buf[sizeof(SYMBOL_INFO) + 256];
        SYMBOL_INFO* si = (SYMBOL_INFO*)buf;
        si->SizeOfStruct = sizeof(SYMBOL_INFO);
        si->MaxNameLen = 255;
        DWORD64 desp = 0;
        if (SymFromAddr(GetCurrentProcess(), (DWORD64)dir, &desp, si)) {
            IMAGEHLP_LINE64 linea{sizeof linea};
            DWORD d2 = 0;
            size_t n = strlen(out);
            if (SymGetLineFromAddr64(GetCurrentProcess(), (DWORD64)dir, &d2, &linea)) {
                const char* f = strrchr(linea.FileName, '\\');
                snprintf(out + n, sizeof out - n, " %s (%s:%lu)", si->Name, f ? f + 1 : linea.FileName, linea.LineNumber);
            } else {
                snprintf(out + n, sizeof out - n, " %s", si->Name);
            }
        }
    }
    return out;
}

// describir_direccion usa dbghelp, que también puede fallar con el proceso dañado.
static std::string describir_seguro(void* dir) {
    std::string s = "?";
    auto f = [&] { s = describir_direccion(dir); };
    unsigned long c = 0;
    proteger(f, &c);
    return s;
}

static std::string prefijo_carpeta(const std::wstring& dir) {
    if (dir.empty()) return {};
    std::string p = clave_preset(a_utf8(dir));
    if (!p.empty() && p.back() != '\\') p += '\\';
    return p;
}

ULONGLONG ms_reloj() {
    ULONGLONG t = 0;
    QueryUnbiasedInterruptTime(&t);   // en unidades de 100 ns, sin el tiempo de suspensión
    return t / 10000;
}

std::string Config::clave(const std::string& ruta) const {
    if (ruta.empty()) return {};
    std::string k = clave_preset(ruta);
    std::string pc = prefijo_carpeta(dir_presets), pp = prefijo_carpeta(dir_propios);
    if (!pp.empty() && k.compare(0, pp.size(), pp) == 0) return "propios\\" + k.substr(pp.size());
    if (!pc.empty() && k.compare(0, pc.size(), pc) == 0) return "clasicos\\" + k.substr(pc.size());
    return k;
}

// ===========================================================================
// Render: vive entero dentro de su hilo (ventana oculta, contexto GL, projectM).
// ===========================================================================
class Render {
public:
    Render(Config cfg, std::shared_ptr<Compartido> c) : cfg_(std::move(cfg)), c_(std::move(c)) {}
    void correr();

private:
    bool iniciar();
    void cargar_playlist();
    void destruir(bool tras_crash);
    void producir(int w, int h, bool audio_fresco, int accion);
    void medir_fps(LONGLONG ahora);
    void ajustar_tamano(int w, int h);
    void aplicar_accion(int accion);
    // culpar = false cuando la falla no viene de un preset (configuración, lista, audio, etc.).
    void manejar_crash(unsigned long codigo, const char* donde, bool culpar = true);
    void culpar_falla(const char* motivo, bool culpar, bool& vetado);
    void abandonar_recursos(const char* por_que);
    void publicar(bool cuadro_nuevo);
    void avisar(const std::wstring& texto, double segundos);

    static void al_cambiar(bool hard_cut, unsigned int indice, void* yo);
    static void al_fallar(const char* archivo, const char* mensaje, void* yo);
    static void antes_de_cargar(const char* archivo, void* yo);
    void publicar_cargando();

    Config cfg_;
    std::shared_ptr<Compartido> c_;

    HWND hwnd_ = nullptr;
    HDC dc_ = nullptr;
    HGLRC rc_ = nullptr;
    unsigned fbo_ = 0, rbo_ = 0;
    int rw_ = 0, rh_ = 0;
    std::vector<unsigned char> px_;

    projectm* pm_ = nullptr;
    projectm_playlist* pl_ = nullptr;
    std::string preset_actual_;
    std::string cargando_;                      // preset que projectM está cargando ahora mismo
    std::string saliente_;                      // preset que se desvanece durante un soft cut
    ULONGLONG transicion_hasta_ = 0;
    bool manejando_crash_ = false;              // para no contar dos veces una falla durante la recuperación
    uint32_t total_presets_ = 0;

    bool listo_ = false;
    bool rendido_ = false;
    std::wstring error_;
    int crashes_seguidos_ = 0;
    ULONGLONG ultimo_crash_ = 0;

    // Audio y ritmo de cuadros
    float pcm_[AIMP_VISUAL_WAVEFORM_MAX * 2];   // la captura elegida, intercalada estéreo
    unsigned long long ultima_captura_ = 0;     // número de la última captura enviada a projectM
    LONGLONG ultimo_render_ = 0;                // QPC del último cuadro dibujado
    LONGLONG proximo_cuadro_ = 0;               // fps_max: QPC a partir del cual toca el siguiente cuadro
    bool audio_pendiente_ = false;              // llegó audio nuevo desde el último cuadro dibujado
    double fps_media_ = 0;                      // fps reales (media móvil)
    double dt_media_ = 0;                       // intervalo medio entre cuadros, ms
    LONGLONG ultimo_aviso_fps_ = 0;
    unsigned fps_informados_ = 0;
    bool hubo_carga_ = false;                   // hubo cambio de preset en este cuadro
    LONGLONG inicio_ = 0;
    MedidorRender medidor_;
};

void Render::correr() {
    bitacora("Hilo de render iniciado");
    inicio_ = qpc_ahora();
    if (cfg_.aj.debug_audio >= 2) medidor_.abrir_csv(cfg_.carpeta_datos + L"niveles.csv");
    const LONGLONG retraso = qpc_desde_ms(cfg_.aj.audio_delay_ms);
    while (true) {
        int w, h, accion;
        bool fresco = false;
        // La ventana oculta de OpenGL es de este hilo: hay que atender sus mensajes, o un
        // programa que envíe un mensaje a todas las ventanas se quedaría esperando.
        MSG msg;
        while (PeekMessageW(&msg, nullptr, 0, 0, PM_REMOVE)) DispatchMessageW(&msg);
        {
            std::unique_lock<std::mutex> lk(c_->mtx);
            if (!c_->cv_trabajo.wait_for(lk, std::chrono::milliseconds(50), [&] { return c_->salir || c_->pedido; }))
                continue;
            if (c_->salir) break;
            c_->pedido = false;
            w = c_->pedir_w;
            h = c_->pedir_h;
            accion = c_->accion;
            c_->accion = 0;

            // Elegir UNA captura: la más nueva que ya "debió sonar" según audio_delay_ms.
            // Se envía completa y sola, así la ventana de análisis de projectM es audio continuo.
            LONGLONG objetivo = qpc_ahora() - retraso;
            // Si ninguna guardada es tan vieja (Draw muy rápido con retraso grande), se usa la más vieja.
            unsigned long long n = c_->capturas_escritas, elegida = 0;
            for (unsigned long long k = n; k > 0 && n - k < CAPTURAS_GUARDADAS; k--) {
                elegida = k;
                if (c_->capturas[(k - 1) % CAPTURAS_GUARDADAS].qpc <= objetivo) break;
            }
            if (elegida > ultima_captura_) {
                const Captura& cap = c_->capturas[(elegida - 1) % CAPTURAS_GUARDADAS];
                for (int i = 0; i < AIMP_VISUAL_WAVEFORM_MAX; i++) {
                    pcm_[2 * i] = cap.L[i];
                    pcm_[2 * i + 1] = cap.R[i];
                }
                ultima_captura_ = elegida;
                fresco = true;
            }
        }
        // Arrancar (buscar presets, compilar el primero) puede tardar con muchos presets o un
        // disco lento: se le dan 60 s en vez de 10 antes de considerarlo congelado.
        c_->ocupado_desde = ms_reloj() + (listo_ ? 0 : 50000);
        LONGLONG antes = ultimo_render_;
        // Última red: cualquier falla en una llamada a projectM/OpenGL que no tenga su propia
        // protección (configurar, cargar la lista, pasar el audio, leer pixeles...) cae aquí.
        auto paso = [&] { producir(w, h, fresco, accion); };
        unsigned long codigo = 0;
        if (!proteger_red(paso, &codigo)) {
            if (g_pila_rota) {
                abandonar_recursos("desbordamiento de pila sin poder restaurar la pila");
            } else if (manejando_crash_) {
                // Falló la propia recuperación de una falla anterior: no se reintenta nada.
                abandonar_recursos("falló la recuperación de una falla");
            } else {
                auto recuperar = [&] { manejar_crash(codigo, "en el hilo de render", false); };
                unsigned long c2 = 0;
                if (!proteger_red(recuperar, &c2)) abandonar_recursos("falló la recuperación de una falla");
            }
        }
        c_->ocupado_desde = 0;
        publicar(ultimo_render_ != antes);
    }
    auto cerrar = [&] { destruir(false); };
    unsigned long codigo = 0;
    if (!proteger_red(cerrar, &codigo))
        bitacora("Aviso: falla 0x%08lX al cerrar el render; los recursos se abandonan", codigo);
    bitacora("Hilo de render terminado");
    {
        std::lock_guard<std::mutex> g(c_->mtx);
        c_->terminado = true;
    }
    c_->cv_cuadro.notify_all();
}

void Render::publicar(bool cuadro_nuevo) {
    {
        std::lock_guard<std::mutex> g(c_->mtx);
        if (cuadro_nuevo) {
            c_->px.swap(px_);
            c_->fw = rw_;
            c_->fh = rh_;
            c_->cuadro_id++;
        }
        c_->atendido_id++;
        c_->rendido = rendido_;
        c_->error = error_;
    }
    c_->cv_cuadro.notify_all();
}

void Render::avisar(const std::wstring& texto, double segundos) {
    std::lock_guard<std::mutex> g(c_->mtx);
    c_->aviso = texto;
    c_->aviso_hasta = GetTickCount64() + (ULONGLONG)(segundos * 1000);
}

bool Render::iniciar() {
    HINSTANCE inst = nullptr;
    GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT,
                       (LPCWSTR)&protegido, &inst);

    static const wchar_t* CLASE = L"projectK_GL";
    WNDCLASSW wc{};
    wc.style = CS_OWNDC;
    wc.lpfnWndProc = DefWindowProcW;
    wc.hInstance = inst;
    wc.lpszClassName = CLASE;
    RegisterClassW(&wc);   // si ya existía, no pasa nada

    hwnd_ = CreateWindowExW(WS_EX_TOOLWINDOW, CLASE, L"", WS_POPUP, 0, 0, 16, 16, nullptr, nullptr, inst, nullptr);
    if (!hwnd_) { error_ = L"No se pudo crear la ventana OpenGL."; return false; }
    dc_ = GetDC(hwnd_);

    PIXELFORMATDESCRIPTOR pfd{};
    pfd.nSize = sizeof pfd;
    pfd.nVersion = 1;
    pfd.dwFlags = PFD_DRAW_TO_WINDOW | PFD_SUPPORT_OPENGL | PFD_DOUBLEBUFFER;
    pfd.iPixelType = PFD_TYPE_RGBA;
    pfd.cColorBits = 32;
    pfd.cDepthBits = 24;
    pfd.cStencilBits = 8;
    int fmt = ChoosePixelFormat(dc_, &pfd);
    if (!fmt || !SetPixelFormat(dc_, fmt, &pfd)) { error_ = L"La tarjeta de video no aceptó el formato OpenGL."; return false; }

    HGLRC temporal = wglCreateContext(dc_);
    if (!temporal || !wglMakeCurrent(dc_, temporal)) { error_ = L"No se pudo abrir OpenGL."; return false; }
    auto crear = (PFNWGLCREATECONTEXTATTRIBSARBPROC)wglGetProcAddress("wglCreateContextAttribsARB");
    int attrs[] = {
        WGL_CONTEXT_MAJOR_VERSION_ARB, 3,
        WGL_CONTEXT_MINOR_VERSION_ARB, 3,
        WGL_CONTEXT_PROFILE_MASK_ARB, WGL_CONTEXT_CORE_PROFILE_BIT_ARB,
        0};
    rc_ = crear ? crear(dc_, nullptr, attrs) : nullptr;
    wglMakeCurrent(nullptr, nullptr);
    wglDeleteContext(temporal);
    if (!rc_ || !wglMakeCurrent(dc_, rc_)) { error_ = L"La tarjeta de video no soporta OpenGL 3.3."; return false; }

    glewExperimental = GL_TRUE;
    if (glewInit() != GLEW_OK) { error_ = L"No se pudieron cargar las funciones de OpenGL."; return false; }
    while (glGetError() != GL_NO_ERROR) {}

    glGenFramebuffers(1, &fbo_);
    glGenRenderbuffers(1, &rbo_);
    rw_ = rh_ = 0;

    unsigned long codigo = 0;
    if (!protegido([](void* p) { ((Render*)p)->pm_ = projectm_create(); }, this, &codigo) || !pm_) {
        error_ = L"projectM no pudo arrancar (¿driver de video?).";
        return false;
    }
    projectm_projectk_antes_de_cargar = &Render::antes_de_cargar;
    projectm_projectk_antes_de_cargar_datos = this;
    const Ajustes& aj = cfg_.aj;
    projectm_set_beat_sensitivity(pm_, (float)aj.beat_sensitivity);
    projectm_set_mesh_size(pm_, aj.mesh_width, aj.mesh_height);
    projectm_set_preset_duration(pm_, aj.preset_duration > 0 ? aj.preset_duration : 1e9);
    projectm_set_soft_cut_duration(pm_, aj.softcut_duration);
    projectm_set_hard_cut_enabled(pm_, aj.hardcut);
    projectm_set_hard_cut_duration(pm_, aj.hardcut_duration);
    projectm_set_hard_cut_sensitivity(pm_, (float)aj.hardcut_sensitivity);
    projectm_set_aspect_correction(pm_, aj.aspectCorrection);
    projectm_set_preset_locked(pm_, aj.preset_duration <= 0);
    projectm_set_fps(pm_, 60);   // valor inicial; luego se informa el ritmo real medido
    fps_informados_ = 60;

    std::string tex = a_utf8(cfg_.dir_texturas);
    const char* rutas[] = {tex.c_str()};
    projectm_set_texture_search_paths(pm_, rutas, 1);

    listo_ = true;
    cargar_playlist();   // si el primer preset truena, manejar_crash() deja listo_ = false
    return true;
}

void Render::cargar_playlist() {
    pl_ = projectm_playlist_create(pm_);
    projectm_playlist_set_preset_switched_event_callback(pl_, &Render::al_cambiar, this);
    projectm_playlist_set_preset_switch_failed_event_callback(pl_, &Render::al_fallar, this);
    projectm_playlist_set_retry_count(pl_, 10);
    projectm_playlist_set_shuffle(pl_, cfg_.aj.shuffle);

    if (!cfg_.dir_presets.empty()) projectm_playlist_add_path(pl_, a_utf8(cfg_.dir_presets).c_str(), true, false);
    if (!cfg_.dir_propios.empty()) projectm_playlist_add_path(pl_, a_utf8(cfg_.dir_propios).c_str(), true, false);
    uint32_t n = projectm_playlist_size(pl_);

    // Quitar los de la lista negra (de atrás hacia adelante para no mover índices).
    uint32_t quitados = 0;
    for (uint32_t i = n; i-- > 0;) {
        char* item = projectm_playlist_item(pl_, i);
        if (item) {
            // Por clave relativa; también por ruta completa, por si alguien la pegó a mano.
            if (cfg_.lista->contiene(cfg_.clave(item)) || cfg_.lista->contiene(item)) {
                projectm_playlist_remove_preset(pl_, i);
                quitados++;
            }
            projectm_playlist_free_string(item);
        }
    }
    total_presets_ = projectm_playlist_size(pl_);
    bitacora("Presets cargados: %u (omitidos por lista negra: %u)", total_presets_, quitados);

    if (total_presets_ == 0) {
        error_ = L"No hay presets. Copia archivos .milk en la carpeta «presets» del plugin.";
        rendido_ = true;
        return;
    }
    unsigned long codigo = 0;
    if (!protegido([](void* p) { projectm_playlist_play_next(((Render*)p)->pl_, true); }, this, &codigo))
        manejar_crash(codigo, "al cargar el primer preset", false);   // si fue al cargar, cargando_ dice cuál
}

void Render::publicar_cargando() {
    std::lock_guard<std::mutex> g(c_->mtx);
    c_->preset_cargando = cargando_;
}

void Render::antes_de_cargar(const char* archivo, void* yo) {
    Render* r = (Render*)yo;
    r->cargando_ = archivo ? archivo : "";
    r->publicar_cargando();
    if (r->cfg_.aj.debug_audio >= 1) bitacora("Cargando: %s", r->cargando_.c_str());
    // Solo para pruebas: PROJECTK_PRUEBA_CRASH_CARGA=N truena y PROJECTK_PRUEBA_CONGELAR_CARGA=N
    // se congela durante la carga número N (cuenta global: ocurre una sola vez).
    static const int carga_crash = variable_prueba("PROJECTK_PRUEBA_CRASH_CARGA");
    static const int carga_congelar = variable_prueba("PROJECTK_PRUEBA_CONGELAR_CARGA");
    static std::atomic<int> cargas{0};
    const int carga = ++cargas;
    if (carga_congelar > 0 && carga == carga_congelar) Sleep(INFINITE);
    if (carga_crash > 0 && carga == carga_crash) *(volatile int*)nullptr = 0;
}

void Render::al_cambiar(bool hard_cut, unsigned int indice, void* yo) {
    Render* r = (Render*)yo;
    r->hubo_carga_ = true;
    r->cargando_.clear();
    // En un soft cut projectM dibuja un rato los DOS presets: una falla en ese lapso es ambigua.
    if (!hard_cut && !r->preset_actual_.empty() && r->cfg_.aj.softcut_duration > 0) {
        r->saliente_ = r->preset_actual_;
        r->transicion_hasta_ = ms_reloj() + (ULONGLONG)(r->cfg_.aj.softcut_duration * 1000) + 500;
    } else {
        r->saliente_.clear();
        r->transicion_hasta_ = 0;
    }
    char* item = projectm_playlist_item(r->pl_, indice);
    if (item) {
        r->preset_actual_ = item;
        projectm_playlist_free_string(item);
    }
    if (r->cfg_.aj.debug_audio >= 1) bitacora("Preset activo: %s", r->preset_actual_.c_str());
    // Se publica de inmediato: si este preset congela el render, AIMP ya sabe cuál fue.
    std::lock_guard<std::mutex> g(r->c_->mtx);
    r->c_->preset_actual = r->preset_actual_;
    r->c_->preset_cargando.clear();
    r->c_->preset_saliente = r->saliente_;
    r->c_->transicion_hasta = r->transicion_hasta_;
    if (r->cfg_.aj.title_on_change && r->cfg_.aj.title_autohide_delay > 0)
        r->c_->titulo_hasta = GetTickCount64() + (ULONGLONG)(r->cfg_.aj.title_autohide_delay * 1000);
}

void Render::al_fallar(const char* archivo, const char* mensaje, void* yo) {
    Render* r = (Render*)yo;
    r->cargando_.clear();
    r->publicar_cargando();
    // Un preset que no compila no tumba nada, pero se anota para no volver a intentarlo.
    r->cfg_.lista->agregar(r->cfg_.clave(archivo ? archivo : ""), mensaje ? mensaje : "no carga");
    bitacora("Preset no carga: %s | %s", archivo ? archivo : "?", mensaje ? mensaje : "");
}

void Render::ajustar_tamano(int w, int h) {
    // Limitar la resolución de render si se pidió (al copiar a AIMP se estira).
    const Ajustes& aj = cfg_.aj;
    if (aj.max_resolution > 0 && h > aj.max_resolution) {
        w = std::max(1, (int)std::lround((double)w * aj.max_resolution / h));
        h = aj.max_resolution;
    }
    w = std::max(w, 16);
    h = std::max(h, 16);
    if (w == rw_ && h == rh_) return;
    rw_ = w;
    rh_ = h;
    // Esto es del driver (memoria de video, tamaño): projectm_set_window_size solo guarda el tamaño,
    // el preset rehace sus texturas en el siguiente cuadro. No se culpa a ningún preset.
    auto cambiar = [&] {
        glBindRenderbuffer(GL_RENDERBUFFER, rbo_);
        glRenderbufferStorage(GL_RENDERBUFFER, GL_RGBA8, w, h);
        glBindFramebuffer(GL_FRAMEBUFFER, fbo_);
        glFramebufferRenderbuffer(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_RENDERBUFFER, rbo_);
        glBindFramebuffer(GL_FRAMEBUFFER, 0);
        projectm_set_window_size(pm_, (size_t)w, (size_t)h);
    };
    unsigned long codigo = 0;
    if (!proteger(cambiar, &codigo)) manejar_crash(codigo, "al cambiar el tamaño", false);
}

void Render::aplicar_accion(int accion) {
    unsigned long codigo = 0;
    switch (accion) {
    case Motor::SIGUIENTE:
        if (!protegido([](void* p) { projectm_playlist_play_next(((Render*)p)->pl_, true); }, this, &codigo))
            manejar_crash(codigo, "al cambiar de preset", false);
        break;
    case Motor::ANTERIOR:
        if (!protegido([](void* p) { projectm_playlist_play_previous(((Render*)p)->pl_, true); }, this, &codigo))
            manejar_crash(codigo, "al regresar de preset", false);
        break;
    case Motor::DESCARTAR:
        if (!preset_actual_.empty()) {
            cfg_.lista->agregar(cfg_.clave(preset_actual_), "descartado por el usuario");
            bitacora("Descartado por el usuario: %s", preset_actual_.c_str());
            auto quitar = [&] { projectm_playlist_remove_preset(pl_, projectm_playlist_get_position(pl_)); };
            if (!proteger(quitar, &codigo)) { manejar_crash(codigo, "al descartar", false); break; }
            avisar(L"Preset descartado: no volverá a salir", 2.5);
        }
        if (!protegido([](void* p) { projectm_playlist_play_next(((Render*)p)->pl_, true); }, this, &codigo))
            manejar_crash(codigo, "al cambiar de preset", false);
        break;
    }
}

// A quién se culpa:
//  - si projectM estaba cargando un preset (cargando_), a ese, aunque la falla saliera "al cambiar";
//  - si no, solo cuando `culpar` (la falla fue al dibujar): al preset activo, o a los dos si está
//    en pleno soft cut (sin vetar a ninguno a la primera);
//  - nunca en fallas de prueba ni desde un hilo ya abandonado (el vigía ya culpó).
void Render::culpar_falla(const char* motivo, bool culpar, bool& vetado) {
    vetado = false;
    bool abandonado;
    {
        std::lock_guard<std::mutex> g(c_->mtx);
        abandonado = c_->salir;
    }
    const bool en_carga = !cargando_.empty();
    const bool en_transicion = !en_carga && !saliente_.empty() && ms_reloj() < transicion_hasta_;
    if (abandonado) { bitacora("Hilo abandonado: no se culpa a ningún preset"); return; }
    if (!en_carga && (!culpar || preset_actual_.empty())) {
        bitacora("No se culpa a ningún preset (la falla no fue al cargarlo ni al dibujarlo)");
        return;
    }
    if (hay_fallas_de_prueba()) { bitacora("Falla de prueba: no se anota en la lista negra"); return; }
    auto anotar = [&](const std::string& preset) {
        int n = cfg_.lista->sospechar(cfg_.clave(preset), motivo);
        bool v = n >= ListaNegra::FALLAS_PARA_VETAR;
        bitacora(v ? "Preset a la lista negra (%d fallas): %s" : "Preset sospechoso (falla %d; se veta a la segunda): %s",
                 n, preset.c_str());
        vetado = vetado || v;
    };
    if (en_carga) {
        anotar(cargando_);
    } else if (en_transicion) {
        bitacora("La falla fue durante un soft cut: se sospecha de los dos presets");
        anotar(saliente_);
        anotar(preset_actual_);
    } else {
        anotar(preset_actual_);
    }
}

void Render::manejar_crash(unsigned long codigo, const char* donde, bool culpar) {
    manejando_crash_ = true;
    const bool en_carga = !cargando_.empty();
    const std::string& culpable = en_carga ? cargando_ : preset_actual_;
    char motivo[96];
    snprintf(motivo, sizeof motivo, "crash 0x%08lX %s", codigo, donde);
    bitacora("CRASH atrapado (0x%08lX) %s en %s. Preset: %s%s", codigo, donde,
             describir_seguro(g_dir_crash).c_str(), culpable.empty() ? "(desconocido)" : culpable.c_str(),
             en_carga ? " (cargándose)" : "");
    bool vetado = false;
    culpar_falla(motivo, culpar, vetado);

    ULONGLONG ahora = GetTickCount64();
    crashes_seguidos_ = (ahora - ultimo_crash_ < 20000) ? crashes_seguidos_ + 1 : 1;
    ultimo_crash_ = ahora;
    destruir(true);

    if (crashes_seguidos_ >= cfg_.aj.max_crashes) {
        rendido_ = true;
        error_ = L"El visualizador falló varias veces seguidas y se detuvo para no tumbar AIMP.\n"
                 L"Revisa bitacora.txt. Cámbialo de visualización y regresa para reintentar.";
        bitacora("Demasiados crashes seguidos: se detiene.");
    } else {
        avisar(vetado ? L"Un preset falló: se saltó y no volverá a salir" : L"Un preset falló: se saltó", 3.0);
    }
    manejando_crash_ = false;
}

// Último recurso cuando ni la recuperación funciona: no se vuelve a tocar OpenGL ni projectM
// (se pierden sus recursos) y el visualizador se detiene con un mensaje. AIMP sigue vivo.
void Render::abandonar_recursos(const char* por_que) {
    bitacora("Render detenido sin liberar recursos: %s", por_que);
    pl_ = nullptr;
    pm_ = nullptr;
    c_->fase = Compartido::OTRA;
    fbo_ = rbo_ = 0;
    rc_ = nullptr;
    dc_ = nullptr;
    hwnd_ = nullptr;
    rw_ = rh_ = 0;
    projectm_projectk_antes_de_cargar = nullptr;
    projectm_projectk_antes_de_cargar_datos = nullptr;
    listo_ = false;
    rendido_ = true;
    manejando_crash_ = false;
    error_ = L"El visualizador tuvo una falla grave y se detuvo para no tumbar AIMP.\n"
             L"Revisa bitacora.txt. Cámbialo de visualización y regresa para reintentar.";
}

void Render::destruir(bool tras_crash) {
    // Con el driver dañado cualquier paso puede fallar: cada uno va protegido y su variable se
    // pone en cero ANTES de liberarlo, así una segunda pasada nunca repite la llamada que falló.
    unsigned long codigo = 0;
    bool contexto = false;
    if (rc_ && dc_) {
        auto activar = [&] { contexto = wglMakeCurrent(dc_, rc_) != FALSE; };
        proteger(activar, &codigo);
    }
    if (pl_) {
        projectm_playlist* pl = pl_;
        pl_ = nullptr;
        auto f = [&] { projectm_playlist_destroy(pl); };
        proteger(f, &codigo);
    }
    if (pm_) {
        projectm* pm = pm_;
        pm_ = nullptr;
        // Sin contexto válido, liberar projectM haría que el driver truene: mejor se abandona.
        if (contexto) {
            auto f = [&] { projectm_destroy(pm); };
            if (!proteger(f, &codigo) && !tras_crash)
                bitacora("Aviso: projectm_destroy falló (0x%08lX) en %s", codigo, describir_seguro(g_dir_crash).c_str());
        } else {
            bitacora("Aviso: sin contexto OpenGL al cerrar; projectM se abandona sin liberar");
        }
    }
    unsigned fbo = fbo_, rbo = rbo_;
    fbo_ = rbo_ = 0;
    if (contexto && (fbo || rbo)) {
        auto f = [&] {
            if (fbo) glDeleteFramebuffers(1, &fbo);
            if (rbo) glDeleteRenderbuffers(1, &rbo);
        };
        proteger(f, &codigo);
    }
    HGLRC rc = rc_;
    rc_ = nullptr;
    if (rc) {
        auto f = [&] {
            wglMakeCurrent(nullptr, nullptr);
            wglDeleteContext(rc);
        };
        proteger(f, &codigo);
    }
    HDC dc = dc_;
    HWND hw = hwnd_;
    dc_ = nullptr;
    hwnd_ = nullptr;
    if (hw) {
        auto f = [&] {
            if (dc) ReleaseDC(hw, dc);
            DestroyWindow(hw);
        };
        proteger(f, &codigo);
    }
    rw_ = rh_ = 0;
    saliente_.clear();
    transicion_hasta_ = 0;
    {
        // Que el vigía no culpe con datos viejos si el siguiente arranque se atora.
        std::lock_guard<std::mutex> g(c_->mtx);
        c_->preset_actual.clear();
        c_->preset_saliente.clear();
        c_->transicion_hasta = 0;
    }
    c_->fase = Compartido::OTRA;
    preset_actual_.clear();
    cargando_.clear();
    publicar_cargando();
    projectm_projectk_antes_de_cargar = nullptr;
    projectm_projectk_antes_de_cargar_datos = nullptr;
    listo_ = false;
}

void Render::medir_fps(LONGLONG ahora) {
    // fps reales (media móvil). Los presets que usan la variable "fps" para su velocidad
    // ven el valor medido, no el objetivo; se actualiza como mucho una vez por segundo.
    if (ultimo_render_) {
        double dt = qpc_ms(ultimo_render_, ahora);
        // Se promedia el intervalo (no 1/intervalo): con jitter, la media de 1/dt sale inflada.
        if (dt > 0 && dt < 1000) {
            dt_media_ = dt_media_ ? dt_media_ * 0.95 + dt * 0.05 : dt;
            fps_media_ = 1000.0 / dt_media_;
        }
    }
    if (fps_media_ > 0 && qpc_ms(ultimo_aviso_fps_, ahora) >= 1000) {
        unsigned f = (unsigned)std::clamp((int)std::lround(fps_media_), 10, 240);
        if (f != fps_informados_) {
            projectm_set_fps(pm_, f);
            fps_informados_ = f;
        }
        ultimo_aviso_fps_ = ahora;
    }
}

void Render::producir(int w, int h, bool audio_fresco, int accion) {
    if (rendido_ || w <= 0 || h <= 0) return;
    if (!listo_) {
        error_.clear();
        if (!iniciar()) {
            bitacora("No se pudo iniciar: %s", a_utf8(error_).c_str());
            destruir(false);
            rendido_ = true;
            return;
        }
        if (!listo_ || rendido_) return;   // tronó o no hay presets; se reintenta en el siguiente pedido
    }

    ajustar_tamano(w, h);
    if (!listo_) return;   // el cambio de tamaño provocó un crash
    if (accion != Motor::NADA) aplicar_accion(accion);
    if (!listo_) return;   // la acción provocó un crash; se reinicia en el siguiente pedido

    // Una sola captura completa (512 muestras = el anillo entero de projectM parcheado):
    // la ventana de análisis queda con audio continuo, sin uniones entre capturas.
    if (audio_fresco) projectm_pcm_add_float(pm_, pcm_, AIMP_VISUAL_WAVEFORM_MAX, PROJECTM_STEREO);
    audio_pendiente_ = audio_pendiente_ || audio_fresco;

    // Limitar FPS (solo si se pidió): si AIMP pide más rápido, se reusa el último cuadro.
    // Se lleva un "siguiente turno" fijo (no se mide desde el último cuadro): así 50 fps con
    // Draw a 60/s da 50 y no 30.
    LONGLONG ahora = qpc_ahora();
    const int fps = cfg_.aj.fps_max;
    if (fps > 0) {
        const LONGLONG periodo = qpc_desde_ms(1000.0 / fps), tolerancia = qpc_desde_ms(2.0);
        if (proximo_cuadro_ && ahora < proximo_cuadro_ - tolerancia) return;
        proximo_cuadro_ = (proximo_cuadro_ && ahora - proximo_cuadro_ < periodo) ? proximo_cuadro_ + periodo : ahora + periodo;
    }
    audio_fresco = audio_pendiente_;
    audio_pendiente_ = false;

    unsigned long codigo = 0;
    // Solo para pruebas: PROJECTK_PRUEBA_CRASH=N provoca un acceso inválido en el cuadro N,
    // PROJECTK_PRUEBA_CONGELAR=N congela el render en el cuadro N.
    static const int cuadro_crash = variable_prueba("PROJECTK_PRUEBA_CRASH");
    static const int cuadro_congelar = variable_prueba("PROJECTK_PRUEBA_CONGELAR");
    // PROJECTK_PRUEBA_CRASH_FUERA=N: acceso inválido en el cuadro N FUERA de toda protección
    // propia (como si fallara projectm_pcm_add_float): lo debe atrapar la red de correr().
    static const int cuadro_fuera = variable_prueba("PROJECTK_PRUEBA_CRASH_FUERA");
    static std::atomic<int> cuadros{0};   // global: cada falla de prueba ocurre una sola vez
    const int cuadro = ++cuadros;
    if (cuadro_congelar > 0 && cuadro == cuadro_congelar) Sleep(INFINITE);
    if (cuadro_fuera > 0 && cuadro == cuadro_fuera) *(volatile int*)nullptr = 0;
    if (cuadro_crash > 0 && cuadro == cuadro_crash) {
        if (!protegido([](void*) { *(volatile int*)nullptr = 0; }, nullptr, &codigo)) {
            manejar_crash(codigo, "al dibujar (prueba)");
            return;
        }
    }

    medir_fps(ahora);
    projectm_target_fbo = fbo_;
    LONGLONG t0 = qpc_ahora();
    c_->fase = Compartido::DIBUJANDO;
    const bool dibujo_ok = protegido([](void* p) { projectm_opengl_render_frame(((Render*)p)->pm_); }, this, &codigo);
    c_->fase = Compartido::OTRA;
    if (!dibujo_ok) {
        manejar_crash(codigo, "al dibujar");
        return;
    }
    px_.resize((size_t)rw_ * rh_ * 4);
    glBindFramebuffer(GL_READ_FRAMEBUFFER, fbo_);
    glReadBuffer(GL_COLOR_ATTACHMENT0);
    glPixelStorei(GL_PACK_ALIGNMENT, 4);
    glReadPixels(0, 0, rw_, rh_, GL_BGRA, GL_UNSIGNED_BYTE, px_.data());
    glBindFramebuffer(GL_READ_FRAMEBUFFER, 0);
    ultimo_render_ = ahora;
    if (crashes_seguidos_ && GetTickCount64() - ultimo_crash_ > 20000) crashes_seguidos_ = 0;

    if (cfg_.aj.debug_audio >= 1) {
        LONGLONG t1 = qpc_ahora();
        float niveles[4];
        projectm_projectk_get_levels(pm_, niveles);
        medidor_.cuadro(qpc_ms(t0, t1), hubo_carga_, audio_fresco, niveles);
        if (cfg_.aj.debug_audio >= 2) medidor_.csv(qpc_ms(inicio_, ahora), audio_fresco, niveles);
        medidor_.reportar_si_toca(t1, fps_media_);
    }
    hubo_carga_ = false;
}

// ===========================================================================
// Motor: lado de AIMP.
// ===========================================================================

void Motor::configurar(const std::wstring& carpeta_plugin, const std::wstring& carpeta_datos) {
    CreateDirectoryW(carpeta_datos.c_str(), nullptr);
    bitacora_abrir(carpeta_datos + L"bitacora.txt");
    cfg_.carpeta_datos = carpeta_datos;
    cfg_.lista = std::make_shared<ListaNegra>();
    cfg_.lista->abrir(carpeta_datos + L"lista_negra.txt", carpeta_datos + L"sospechosos.txt");

    // Ajustes: primero los del usuario (carpeta de datos); si no hay, los de fábrica.
    std::wstring cfg = carpeta_datos + L"aimp_projectK.cfg";
    if (GetFileAttributesW(cfg.c_str()) == INVALID_FILE_ATTRIBUTES)
        cfg = carpeta_plugin + L"aimp_projectK.cfg";
    cfg_.aj = Ajustes::leer(cfg);

    // Presets y texturas: los nuestros; si no hay, los del plugin projectM original.
    auto existe = [](const std::wstring& d) {
        DWORD a = GetFileAttributesW(d.c_str());
        return a != INVALID_FILE_ATTRIBUTES && (a & FILE_ATTRIBUTE_DIRECTORY);
    };
    std::wstring hermano = carpeta_plugin + L"..\\aimp_projectM\\";
    cfg_.dir_presets  = existe(carpeta_plugin + L"presets")  ? carpeta_plugin + L"presets"  : hermano + L"presets";
    cfg_.dir_texturas = existe(carpeta_plugin + L"textures") ? carpeta_plugin + L"textures" : hermano + L"textures";
    cfg_.dir_propios  = existe(carpeta_plugin + L"presets_projectK") ? carpeta_plugin + L"presets_projectK" : L"";
    if (!cfg_.aj.presets_clasicos && !cfg_.dir_propios.empty()) cfg_.dir_presets.clear();
    if (!cfg_.aj.presets_propios) cfg_.dir_propios.clear();

    bitacora("Inicio. Presets: %s | Propios: %s | Lista negra: %zu", a_utf8(cfg_.dir_presets).c_str(),
             cfg_.dir_propios.empty() ? "(no)" : a_utf8(cfg_.dir_propios).c_str(), cfg_.lista->tamano());
}

void Motor::arrancar_hilo() {
    c_ = std::make_shared<Compartido>();
    Config cfg = cfg_;
    std::shared_ptr<Compartido> c = c_;
    hilo_ = std::thread([cfg, c] {
        Render r(cfg, c);
        r.correr();
    });
}

void Motor::detener_hilo(DWORD espera_ms) {
    if (!c_) return;
    std::shared_ptr<Compartido> c = c_;
    bool termino;
    {
        std::unique_lock<std::mutex> lk(c->mtx);
        c->salir = true;
        c->cv_trabajo.notify_all();
        termino = c->cv_cuadro.wait_for(lk, std::chrono::milliseconds(espera_ms), [&] { return c->terminado; });
    }
    if (hilo_.joinable()) {
        if (termino) {
            hilo_.join();
        } else {
            // Congelado dentro del driver: se abandona, no se puede matar con seguridad.
            // Se fija el DLL en memoria para que AIMP no lo descargue con ese hilo vivo
            // (eso cerraría AIMP de golpe).
            HMODULE m = nullptr;
            GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_PIN | GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS,
                               (LPCWSTR)&protegido, &m);
            bitacora("Hilo de render abandonado (no respondió en %lu ms)", espera_ms);
            hilo_.detach();
        }
    }
    c_.reset();
}

void Motor::dibujar(HDC hdc, int w, int h, const TAIMPVisualData* datos) {
    LONGLONG t_entrada = qpc_ahora();
    std::lock_guard<std::mutex> g(mtx_);
    if (w <= 0 || h <= 0) return;
    if (primer_cuadro_) {
        bitacora("Visualización activa: primer cuadro pedido (%dx%d)", w, h);
        primer_cuadro_ = false;
    }

    if (reinicios_por_congelamiento_ >= cfg_.aj.max_crashes) {
        pintar_mensaje(hdc, w, h, L"El visualizador se congeló varias veces y se detuvo para no colgar AIMP.\n"
                                  L"Revisa bitacora.txt. Cámbialo de visualización y regresa para reintentar.");
        return;
    }
    if (!c_) arrancar_hilo();

    // Vigilancia: si el render no termina un cuadro en mucho tiempo, está congelado.
    // (Reloj sin tiempo de suspensión: dormir la PC no cuenta como congelamiento.)
    ULONGLONG ahora = GetTickCount64();
    ULONGLONG reloj = ms_reloj();
    ULONGLONG ocupado = c_->ocupado_desde;
    if (ocupado && reloj > ocupado && reloj - ocupado > LIMITE_CONGELADO_MS) {
        std::string preset, saliente;
        bool en_carga, en_transicion;
        {
            std::lock_guard<std::mutex> lk(c_->mtx);
            en_carga = !c_->preset_cargando.empty();
            // Si no se atoró cargando ni dibujando un preset (arranque, tamaño, lista, audio),
            // no hay a quién culpar.
            const bool dibujando = c_->fase == Compartido::DIBUJANDO;
            preset = en_carga ? c_->preset_cargando : (dibujando ? c_->preset_actual : std::string());
            saliente = c_->preset_saliente;
            // ocupado = cuándo empezó el cuadro que se atoró: ¿empezó dentro del soft cut?
            en_transicion = !en_carga && !saliente.empty() && ocupado < c_->transicion_hasta;
        }
        bitacora("CONGELADO: el render no respondió en %llu ms. Preset: %s%s",
                 (unsigned long long)(reloj - ocupado), preset.empty() ? "(ninguno: no estaba cargando ni dibujando)" : preset.c_str(),
                 en_carga ? " (cargándose)" : "");
        bool vetado = false;
        if (!preset.empty()) {
            if (hay_fallas_de_prueba()) {
                bitacora("Falla de prueba: no se anota en la lista negra");
            } else if (en_transicion) {
                // Ambiguo (se dibujaban dos presets): sospecha de ambos, sin vetar a la primera.
                bitacora("El congelamiento fue durante un soft cut: se sospecha de los dos presets");
                for (const std::string* p : {&saliente, &preset}) {
                    int n = cfg_.lista->sospechar(cfg_.clave(*p), "congeló el render (soft cut)");
                    vetado = vetado || n >= ListaNegra::FALLAS_PARA_VETAR;
                    bitacora("Preset sospechoso (falla %d): %s", n, p->c_str());
                }
            } else {
                // Un congelamiento cuesta 10 s de imagen quieta y un hilo abandonado: si se congeló
                // AL CARGAR el preset, la culpa es clara y se veta ya; si fue dibujando, a la segunda.
                const int para_vetar = en_carga ? 1 : ListaNegra::FALLAS_PARA_VETAR;
                int n = cfg_.lista->sospechar(cfg_.clave(preset), "congeló el render", para_vetar);
                vetado = n >= para_vetar;
                bitacora(vetado ? "Preset a la lista negra (%d fallas)" : "Preset sospechoso (falla %d; se veta a la segunda)", n);
            }
        }
        detener_hilo(0);
        reinicios_por_congelamiento_++;
        if (reinicios_por_congelamiento_ >= cfg_.aj.max_crashes) return;
        arrancar_hilo();
        std::lock_guard<std::mutex> lk(c_->mtx);
        c_->aviso = vetado ? L"Un preset congeló la imagen: se saltó y no volverá a salir"
                           : L"Un preset congeló la imagen: se saltó";
        c_->aviso_hasta = ahora + 3000;
    }

    std::string preset;
    bool titulo;
    std::wstring aviso;
    {
        std::unique_lock<std::mutex> lk(c_->mtx);
        if (c_->rendido) {
            std::wstring msg = c_->error;
            lk.unlock();
            pintar_mensaje(hdc, w, h, msg);
            return;
        }

        // Audio: se guarda la captura entera (512 por canal) con su hora; el render elige una.
        if (datos) {
            Captura& cap = c_->capturas[c_->capturas_escritas % CAPTURAS_GUARDADAS];
            memcpy(cap.L, datos->WaveForm[0], sizeof cap.L);
            memcpy(cap.R, datos->WaveForm[1], sizeof cap.R);
            cap.qpc = t_entrada;
            c_->capturas_escritas++;
        }
        int accion = accion_.exchange(NADA);
        if (accion == TITULO) {
            if (cfg_.aj.title_autohide_delay > 0)
                c_->titulo_hasta = ahora + (ULONGLONG)(cfg_.aj.title_autohide_delay * 1000);
            else
                titulo_fijo_ = !titulo_fijo_;
        } else if (accion != NADA) {
            c_->accion = accion;
        }
        c_->pedir_w = w;
        c_->pedir_h = h;
        c_->pedido = true;
        c_->cv_trabajo.notify_one();

        // Esperar a que el render atienda este pedido (con o sin cuadro nuevo). Si tarda, se muestra
        // el último cuadro: AIMP nunca espera más de 25 ms.
        unsigned long long id = c_->atendido_id;
        c_->cv_cuadro.wait_for(lk, std::chrono::milliseconds(25),
                               [&] { return c_->atendido_id != id || c_->terminado || c_->rendido; });

        if (c_->fw > 0 && c_->px.size() >= (size_t)c_->fw * c_->fh * 4) {
            // OpenGL entrega las filas de abajo hacia arriba, igual que un DIB de alto positivo.
            BITMAPINFO bi{};
            bi.bmiHeader.biSize = sizeof bi.bmiHeader;
            bi.bmiHeader.biWidth = c_->fw;
            bi.bmiHeader.biHeight = c_->fh;
            bi.bmiHeader.biPlanes = 1;
            bi.bmiHeader.biBitCount = 32;
            bi.bmiHeader.biCompression = BI_RGB;
            SetStretchBltMode(hdc, (c_->fw == w && c_->fh == h) ? COLORONCOLOR : HALFTONE);
            SetBrushOrgEx(hdc, 0, 0, nullptr);
            StretchDIBits(hdc, 0, 0, w, h, 0, 0, c_->fw, c_->fh, c_->px.data(), &bi, DIB_RGB_COLORS, SRCCOPY);
        } else {
            RECT r{0, 0, w, h};
            FillRect(hdc, &r, (HBRUSH)GetStockObject(BLACK_BRUSH));
        }
        preset = c_->preset_actual;
        titulo = titulo_fijo_ || ahora < c_->titulo_hasta;
        if (ahora < c_->aviso_hasta) aviso = c_->aviso;
    }
    pintar_textos(hdc, w, h, preset, titulo, aviso);

    if (cfg_.aj.debug_audio >= 1) {
        LONGLONG t_salida = qpc_ahora();
        if (datos) medidor_.captura(datos->WaveForm[0], datos->WaveForm[1], AIMP_VISUAL_WAVEFORM_MAX, t_entrada);
        medidor_.espera(qpc_ms(t_entrada, t_salida));
        medidor_.reportar_si_toca(t_salida);
    }
}

static void texto_con_sombra(HDC hdc, const std::wstring& t, RECT r, UINT flags) {
    SetBkMode(hdc, TRANSPARENT);
    RECT s = r;
    OffsetRect(&s, 2, 2);
    SetTextColor(hdc, RGB(0, 0, 0));
    DrawTextW(hdc, t.c_str(), (int)t.size(), &s, flags);
    SetTextColor(hdc, RGB(255, 255, 255));
    DrawTextW(hdc, t.c_str(), (int)t.size(), &r, flags);
}

static HFONT fuente(int alto) {
    return CreateFontW(-alto, 0, 0, 0, FW_SEMIBOLD, 0, 0, 0, DEFAULT_CHARSET, 0, 0, CLEARTYPE_QUALITY, 0, L"Segoe UI");
}

void Motor::pintar_textos(HDC hdc, int w, int h, const std::string& preset, bool titulo, const std::wstring& aviso) {
    titulo = titulo && !preset.empty();
    if (!titulo && aviso.empty()) return;
    int alto = std::max(12, (int)(h * 0.035 * cfg_.aj.title_scaling));
    HFONT f = fuente(alto);
    HGDIOBJ antes = SelectObject(hdc, f);
    if (titulo) {
        std::wstring n = de_utf8(preset);
        size_t p = n.find_last_of(L"/\\");
        if (p != std::wstring::npos) n = n.substr(p + 1);
        if (n.size() > 5 && _wcsicmp(n.c_str() + n.size() - 5, L".milk") == 0) n.resize(n.size() - 5);
        RECT r{alto / 2, alto / 2, w - alto / 2, h};
        texto_con_sombra(hdc, n, r, DT_LEFT | DT_TOP | DT_SINGLELINE | DT_END_ELLIPSIS | DT_NOPREFIX);
    }
    if (!aviso.empty()) {
        RECT r{alto / 2, 0, w - alto / 2, h - alto / 2};
        texto_con_sombra(hdc, aviso, r, DT_CENTER | DT_BOTTOM | DT_SINGLELINE | DT_END_ELLIPSIS | DT_NOPREFIX);
    }
    SelectObject(hdc, antes);
    DeleteObject(f);
}

void Motor::pintar_mensaje(HDC hdc, int w, int h, const std::wstring& texto) {
    RECT r{0, 0, w, h};
    FillRect(hdc, &r, (HBRUSH)GetStockObject(BLACK_BRUSH));
    int alto = std::max(12, h / 28);
    HFONT f = fuente(alto);
    HGDIOBJ antes = SelectObject(hdc, f);
    RECT m{alto, alto, w - alto, h - alto};
    std::wstring t = texto.empty() ? L"projectK detenido." : texto;
    SetBkMode(hdc, TRANSPARENT);
    SetTextColor(hdc, RGB(220, 220, 220));
    DrawTextW(hdc, t.c_str(), (int)t.size(), &m, DT_CENTER | DT_WORDBREAK | DT_NOPREFIX);
    SelectObject(hdc, antes);
    DeleteObject(f);
}

void Motor::click(int, int, int boton) {
    if (boton == AIMP_VISUAL_CLICK_BUTTON_MIDDLE) { accion_ = TITULO; return; }
    bool ctrl = GetKeyState(VK_CONTROL) < 0;
    bool shift = GetKeyState(VK_SHIFT) < 0;
    accion_ = ctrl ? DESCARTAR : (shift ? ANTERIOR : SIGUIENTE);
}

void Motor::finalizar() {
    std::lock_guard<std::mutex> g(mtx_);
    bitacora("Visualización desactivada (Finalize)");
    detener_hilo(5000);
    primer_cuadro_ = true;
    // Al volver a elegir la visualización se reintenta desde cero.
    reinicios_por_congelamiento_ = 0;
    titulo_fijo_ = false;
}
