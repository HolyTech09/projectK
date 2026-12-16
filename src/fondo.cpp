// projectK Fondo: los visuales de projectK como fondo de pantalla vivo, detrás de los íconos del
// escritorio y en todos los monitores. Es un programa aparte de AIMP: si algo truena aquí, AIMP
// ni se entera. Oye todo el sonido de la PC (WASAPI loopback) y se pausa solo cuando hay un juego
// o video en pantalla completa.
//
// Hilos:
//   - principal: ventana de control (ícono junto al reloj), ventana hija de WorkerW, revisión de
//     pantalla completa. Solo bombea mensajes: la ventana hija es de explorer y su cola de entrada
//     queda unida a este hilo, así que aquí nunca se hace trabajo pesado.
//   - render: OpenGL + projectM. Dibuja en la ventana hija.
//   - audio: captura lo que suena en la salida predeterminada.
#include <windows.h>
#include <shellapi.h>
#include <shlobj.h>
#include <mmdeviceapi.h>
#include <audioclient.h>
#include <timeapi.h>
#include <GL/glew.h>
#include <GL/wglew.h>
#include <projectM-4/projectM.h>
#include <projectM-4/playlist.h>
#include <algorithm>
#include <atomic>
#include <cmath>
#include <memory>
#include <mutex>
#include <string>
#include <thread>
#include <vector>
#include "ajustes.h"

// Del parche de projectM: FBO destino por hilo.
extern "C" thread_local unsigned int projectm_target_fbo;

static const wchar_t* NOMBRE = L"projectK Fondo";
static const UINT WM_ICONO = WM_APP + 1;
static const UINT_PTR TIMER_REVISAR = 1;
enum { MENU_SIGUIENTE = 100, MENU_PAUSA, MENU_INICIO, MENU_SALIR };

static HINSTANCE g_inst = nullptr;
static HWND g_control = nullptr;       // ventana oculta: ícono y mensajes del sistema
static HWND g_fondo = nullptr;         // ventana hija de WorkerW donde se dibuja
static HWND g_padre = nullptr;         // el WorkerW (o Progman) que la contiene
static UINT g_msg_taskbar = 0;         // "TaskbarCreated": explorer se reinició
static std::wstring g_carpeta;         // carpeta del .exe (con '\')
static Ajustes g_aj;

// ---------------------------------------------------------------------------
// Ejecución protegida (igual que en el plugin): un crash dentro de projectM o del driver se vuelve
// "saltar preset", no "cerrar el programa". Sin objetos con destructor dentro del __try.
// ---------------------------------------------------------------------------
typedef void (*Funcion)(void*);
static int filtro(EXCEPTION_POINTERS* ep, unsigned long* salida) {
    *salida = ep->ExceptionRecord->ExceptionCode;
    return *salida == EXCEPTION_STACK_OVERFLOW ? EXCEPTION_CONTINUE_SEARCH : EXCEPTION_EXECUTE_HANDLER;
}
static bool protegido(Funcion f, void* ctx, unsigned long* codigo) {
    __try {
        f(ctx);
        return true;
    } __except (filtro(GetExceptionInformation(), codigo)) {
        return false;
    }
}
template <class F> static bool proteger(F& f, unsigned long* codigo) {
    return protegido([](void* p) { (*(F*)p)(); }, &f, codigo);
}

// ---------------------------------------------------------------------------
// Audio: WASAPI loopback de la salida predeterminada. Si cambia el dispositivo (audífonos,
// bocinas) o se desconecta, se vuelve a abrir solo.
// ---------------------------------------------------------------------------
class Audio {
public:
    void arrancar() { hilo_ = std::thread([this] { correr(); }); }
    void detener() { salir_ = true; if (hilo_.joinable()) hilo_.join(); }
    // Saca hasta `max_cuadros` cuadros estéreo intercalados.
    size_t tomar(float* destino, size_t max_cuadros) {
        std::lock_guard<std::mutex> g(m_);
        size_t n = std::min(max_cuadros, anillo_.size() / 2);
        std::copy(anillo_.begin(), anillo_.begin() + n * 2, destino);
        anillo_.erase(anillo_.begin(), anillo_.begin() + n * 2);
        return n;
    }
    void vaciar() { std::lock_guard<std::mutex> g(m_); anillo_.clear(); }

private:
    void meter(const float* lr, size_t cuadros) {
        std::lock_guard<std::mutex> g(m_);
        anillo_.insert(anillo_.end(), lr, lr + cuadros * 2);
        const size_t max = 48000 * 2;   // ~1 s: si el render se atrasa, se tira lo viejo
        if (anillo_.size() > max) anillo_.erase(anillo_.begin(), anillo_.end() - max);
    }
    static std::wstring id_predeterminado(IMMDeviceEnumerator* en) {
        IMMDevice* d = nullptr;
        std::wstring r;
        if (SUCCEEDED(en->GetDefaultAudioEndpoint(eRender, eConsole, &d)) && d) {
            LPWSTR id = nullptr;
            if (SUCCEEDED(d->GetId(&id)) && id) { r = id; CoTaskMemFree(id); }
            d->Release();
        }
        return r;
    }
    void correr() {
        CoInitializeEx(nullptr, COINIT_MULTITHREADED);
        IMMDeviceEnumerator* en = nullptr;
        CoCreateInstance(__uuidof(MMDeviceEnumerator), nullptr, CLSCTX_ALL, __uuidof(IMMDeviceEnumerator), (void**)&en);
        bool avisado = false;
        while (!salir_ && en) {
            if (!capturar(en) && !avisado) { bitacora("Audio: no se pudo abrir la salida de sonido; reintento cada 2 s"); avisado = true; }
            for (int i = 0; i < 20 && !salir_; i++) Sleep(100);
        }
        if (en) en->Release();
        CoUninitialize();
    }
    // Captura hasta que falle, cambie el dispositivo predeterminado o haya que salir.
    bool capturar(IMMDeviceEnumerator* en) {
        IMMDevice* dev = nullptr;
        IAudioClient* cli = nullptr;
        IAudioCaptureClient* cap = nullptr;
        WAVEFORMATEX* fmt = nullptr;
        bool ok = false;
        std::wstring id = id_predeterminado(en);
        if (SUCCEEDED(en->GetDefaultAudioEndpoint(eRender, eConsole, &dev)) &&
            SUCCEEDED(dev->Activate(__uuidof(IAudioClient), CLSCTX_ALL, nullptr, (void**)&cli)) &&
            SUCCEEDED(cli->GetMixFormat(&fmt)) &&
            SUCCEEDED(cli->Initialize(AUDCLNT_SHAREMODE_SHARED, AUDCLNT_STREAMFLAGS_LOOPBACK, 2000000, 0, fmt, nullptr)) &&
            SUCCEEDED(cli->GetService(__uuidof(IAudioCaptureClient), (void**)&cap)) && SUCCEEDED(cli->Start())) {
            ok = true;
            // Formato: el SubFormat de WAVE_FORMAT_EXTENSIBLE lleva la etiqueta en Data1.
            WORD etiqueta = fmt->wFormatTag;
            if (etiqueta == WAVE_FORMAT_EXTENSIBLE) etiqueta = (WORD)((WAVEFORMATEXTENSIBLE*)fmt)->SubFormat.Data1;
            const int canales = fmt->nChannels, bits = fmt->wBitsPerSample;
            bitacora("Audio: capturando la salida predeterminada (%d Hz, %d canales, %d bits, %s)", (int)fmt->nSamplesPerSec,
                     canales, bits, etiqueta == WAVE_FORMAT_IEEE_FLOAT ? "float" : "entero");
            std::vector<float> lr;
            ULONGLONG ultima_revision = GetTickCount64();
            while (!salir_) {
                Sleep(10);
                UINT32 paquete = 0;
                HRESULT hr = cap->GetNextPacketSize(&paquete);
                if (FAILED(hr)) break;   // dispositivo desconectado: se reabre
                while (paquete > 0) {
                    BYTE* datos = nullptr;
                    UINT32 cuadros = 0;
                    DWORD banderas = 0;
                    if (FAILED(cap->GetBuffer(&datos, &cuadros, &banderas, nullptr, nullptr))) { paquete = 0; break; }
                    lr.assign((size_t)cuadros * 2, 0.0f);
                    if (!(banderas & AUDCLNT_BUFFERFLAGS_SILENT)) {
                        for (UINT32 i = 0; i < cuadros; i++) {
                            for (int c = 0; c < 2; c++) {
                                int canal = std::min(c, canales - 1);
                                const BYTE* p = datos + ((size_t)i * canales + canal) * (bits / 8);
                                float v = 0;
                                if (etiqueta == WAVE_FORMAT_IEEE_FLOAT && bits == 32) v = *(const float*)p;
                                else if (bits == 16) v = *(const short*)p / 32768.0f;
                                else if (bits == 24) v = ((int)((p[0] << 8) | (p[1] << 16) | (p[2] << 24)) >> 8) / 8388608.0f;
                                else if (bits == 32) v = *(const int*)p / 2147483648.0f;
                                lr[(size_t)i * 2 + c] = v;
                            }
                        }
                    }
                    cap->ReleaseBuffer(cuadros);
                    meter(lr.data(), cuadros);
                    if (FAILED(cap->GetNextPacketSize(&paquete))) paquete = 0;
                }
                if (GetTickCount64() - ultima_revision > 2000) {
                    ultima_revision = GetTickCount64();
                    if (id_predeterminado(en) != id) { bitacora("Audio: cambió la salida de sonido; reabriendo"); break; }
                }
            }
            cli->Stop();
        }
        if (cap) cap->Release();
        if (fmt) CoTaskMemFree(fmt);
        if (cli) cli->Release();
        if (dev) dev->Release();
        return ok;
    }

    std::thread hilo_;
    std::atomic<bool> salir_{false};
    std::mutex m_;
    std::vector<float> anillo_;
};
static Audio g_audio;

// ---------------------------------------------------------------------------
// Render: projectM dibuja UNA vez en un lienzo interno y ese lienzo se copia a cada monitor
// (recortado al tamaño de cada uno para no deformarlo).
// ---------------------------------------------------------------------------
class Render {
public:
    std::atomic<bool> salir{false};
    std::atomic<bool> pausado_usuario{false};
    std::atomic<bool> pausado_pantalla{false};
    std::atomic<bool> relayout{true};
    std::atomic<int> siguiente{0};

    void arrancar(HWND ventana) { hwnd_ = ventana; hilo_ = std::thread([this] { correr(); }); }
    void detener() { salir = true; if (hilo_.joinable()) hilo_.join(); }

private:
    struct Rect { int x0, y0, x1, y1; };

    // OpenGL dibuja en una ventana oculta propia de este hilo, no en la del escritorio: en
    // Windows 11 24H2+ la ventana del escritorio es "layered" y ahí lo que presenta OpenGL sale
    // negro. El cuadro terminado se copia con GDI, que es como pinta Windows los íconos.
    bool iniciar_gl() {
        WNDCLASSW wc{};
        wc.style = CS_OWNDC;
        wc.lpfnWndProc = DefWindowProcW;
        wc.hInstance = g_inst;
        wc.lpszClassName = L"projectK_Fondo_GL";
        RegisterClassW(&wc);
        oculta_ = CreateWindowExW(WS_EX_TOOLWINDOW, wc.lpszClassName, L"", WS_POPUP, 0, 0, 16, 16, nullptr, nullptr, g_inst, nullptr);
        if (!oculta_) return false;
        dc_ = GetDC(oculta_);
        PIXELFORMATDESCRIPTOR pfd{};
        pfd.nSize = sizeof pfd;
        pfd.nVersion = 1;
        pfd.dwFlags = PFD_DRAW_TO_WINDOW | PFD_SUPPORT_OPENGL | PFD_DOUBLEBUFFER;
        pfd.iPixelType = PFD_TYPE_RGBA;
        pfd.cColorBits = 32;
        pfd.cDepthBits = 24;
        pfd.cStencilBits = 8;
        int f = ChoosePixelFormat(dc_, &pfd);
        if (!f || !SetPixelFormat(dc_, f, &pfd)) return false;
        HGLRC tmp = wglCreateContext(dc_);
        if (!tmp || !wglMakeCurrent(dc_, tmp)) return false;
        auto crear = (PFNWGLCREATECONTEXTATTRIBSARBPROC)wglGetProcAddress("wglCreateContextAttribsARB");
        int attrs[] = {WGL_CONTEXT_MAJOR_VERSION_ARB, 3, WGL_CONTEXT_MINOR_VERSION_ARB, 3,
                       WGL_CONTEXT_PROFILE_MASK_ARB, WGL_CONTEXT_CORE_PROFILE_BIT_ARB, 0};
        rc_ = crear ? crear(dc_, nullptr, attrs) : nullptr;
        wglMakeCurrent(nullptr, nullptr);
        wglDeleteContext(tmp);
        if (!rc_ || !wglMakeCurrent(dc_, rc_)) return false;
        glewExperimental = GL_TRUE;
        if (glewInit() != GLEW_OK) return false;
        while (glGetError() != GL_NO_ERROR) {}
        if (WGLEW_EXT_swap_control) wglSwapIntervalEXT(0);   // el ritmo lo pone fps, no el monitor
        glGenFramebuffers(1, &fbo_);
        glGenRenderbuffers(1, &rbo_);
        glGenFramebuffers(1, &fbo_salida_);
        glGenRenderbuffers(1, &rbo_salida_);
        return true;
    }

    static void al_cambiar(bool, unsigned int indice, void* datos) {
        Render* r = (Render*)datos;
        char* item = projectm_playlist_item(r->pl_, indice);
        if (item) { r->preset_ = item; projectm_playlist_free_string(item); }
    }

    bool iniciar_projectm() {
        unsigned long codigo = 0;
        auto crear = [&] { pm_ = projectm_create(); };
        if (!proteger(crear, &codigo) || !pm_) return false;
        projectm_set_beat_sensitivity(pm_, (float)g_aj.beat_sensitivity);
        projectm_set_mesh_size(pm_, g_aj.mesh_width, g_aj.mesh_height);
        projectm_set_preset_duration(pm_, g_aj.preset_duration > 0 ? g_aj.preset_duration : 1e9);
        projectm_set_soft_cut_duration(pm_, g_aj.softcut_duration);
        projectm_set_hard_cut_enabled(pm_, g_aj.hardcut);
        projectm_set_aspect_correction(pm_, g_aj.aspectCorrection);
        projectm_set_fps(pm_, fps());
        projectm_set_window_size(pm_, (size_t)lw_, (size_t)lh_);   // el lienzo ya se midió antes
        // Texturas: las del plugin, o las del plugin aimp_projectM vecino (igual que hace el plugin).
        std::wstring dir_tex = g_carpeta + L"textures";
        if (GetFileAttributesW(dir_tex.c_str()) == INVALID_FILE_ATTRIBUTES) dir_tex = g_carpeta + L"..\\aimp_projectM\\textures";
        std::string tex = a_utf8(dir_tex);
        const char* rutas[] = {tex.c_str()};
        projectm_set_texture_search_paths(pm_, rutas, 1);

        // Los mismos presets propios que usa el plugin, sin los de su lista negra.
        std::wstring dir = g_carpeta + L"presets_projectK";
        ListaNegra lista;
        wchar_t appdata[MAX_PATH] = {};
        GetEnvironmentVariableW(L"APPDATA", appdata, MAX_PATH);
        std::wstring datos_plugin = std::wstring(appdata) + L"\\AIMP\\aimp_projectK\\";
        lista.abrir(datos_plugin + L"lista_negra.txt");
        pl_ = projectm_playlist_create(pm_);
        projectm_playlist_set_preset_switched_event_callback(pl_, &Render::al_cambiar, this);
        projectm_playlist_set_retry_count(pl_, 10);
        projectm_playlist_set_shuffle(pl_, g_aj.shuffle);
        projectm_playlist_add_path(pl_, a_utf8(dir).c_str(), true, false);
        std::string prefijo = clave_preset(a_utf8(dir)) + "\\";
        uint32_t n = projectm_playlist_size(pl_), quitados = 0;
        for (uint32_t i = n; i-- > 0;) {
            char* item = projectm_playlist_item(pl_, i);
            if (!item) continue;
            std::string k = clave_preset(item);
            if (k.compare(0, prefijo.size(), prefijo) == 0) k = "propios\\" + k.substr(prefijo.size());
            if (lista.contiene(k)) { projectm_playlist_remove_preset(pl_, i); quitados++; }
            projectm_playlist_free_string(item);
        }
        total_ = projectm_playlist_size(pl_);
        bitacora("Presets cargados: %u (omitidos por la lista negra del plugin: %u) desde %s", total_, quitados,
                 a_utf8(dir).c_str());
        if (total_ == 0) return false;
        auto primero = [&] { projectm_playlist_play_next(pl_, true); };
        return proteger(primero, &codigo);
    }

    int fps() const { return g_aj.fps_max > 0 ? std::clamp(g_aj.fps_max, 10, 144) : 30; }

    // Rectángulos de cada monitor dentro de la ventana hija, en pixeles reales.
    void calcular_monitores() {
        RECT c{};
        GetClientRect(hwnd_, &c);
        ww_ = c.right;
        wh_ = c.bottom;
        monitores_.clear();
        EnumDisplayMonitors(nullptr, nullptr, [](HMONITOR, HDC, LPRECT r, LPARAM p) -> BOOL {
            ((std::vector<RECT>*)p)->push_back(*r);
            return TRUE;
        }, (LPARAM)&pantallas_);
        int max_w = 1, max_h = 1;
        for (RECT r : pantallas_) {
            POINT pt[2] = {{r.left, r.top}, {r.right, r.bottom}};
            MapWindowPoints(HWND_DESKTOP, hwnd_, pt, 2);
            monitores_.push_back({pt[0].x, pt[0].y, pt[1].x, pt[1].y});
            max_w = std::max<int>(max_w, r.right - r.left);
            max_h = std::max<int>(max_h, r.bottom - r.top);
        }
        bitacora("Monitores: %d; ventana del fondo %dx%d", (int)monitores_.size(), ww_, wh_);
        // Salida: del tamaño de la ventana del escritorio (todos los monitores juntos).
        glBindRenderbuffer(GL_RENDERBUFFER, rbo_salida_);
        glRenderbufferStorage(GL_RENDERBUFFER, GL_RGBA8, std::max(1, ww_), std::max(1, wh_));
        glBindFramebuffer(GL_FRAMEBUFFER, fbo_salida_);
        glFramebufferRenderbuffer(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_RENDERBUFFER, rbo_salida_);
        glBindFramebuffer(GL_FRAMEBUFFER, 0);
        px_.assign((size_t)std::max(1, ww_) * std::max(1, wh_) * 4, 0);
        pantallas_.clear();
        // Lienzo interno: alto = max_resolution (720 si no se dice), con la forma del monitor más grande.
        int alto = g_aj.max_resolution > 0 ? g_aj.max_resolution : 720;
        alto = std::min(alto, max_h);
        int ancho = std::max(16, (int)std::lround((double)alto * max_w / max_h));
        if (ancho != lw_ || alto != lh_) {
            lw_ = ancho;
            lh_ = alto;
            glBindRenderbuffer(GL_RENDERBUFFER, rbo_);
            glRenderbufferStorage(GL_RENDERBUFFER, GL_RGBA8, lw_, lh_);
            glBindFramebuffer(GL_FRAMEBUFFER, fbo_);
            glFramebufferRenderbuffer(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_RENDERBUFFER, rbo_);
            glBindFramebuffer(GL_FRAMEBUFFER, 0);
            if (pm_) projectm_set_window_size(pm_, (size_t)lw_, (size_t)lh_);
            bitacora("Lienzo interno %dx%d", lw_, lh_);
        }
    }

    void copiar_a_monitores() {
        glBindFramebuffer(GL_READ_FRAMEBUFFER, fbo_);
        glBindFramebuffer(GL_DRAW_FRAMEBUFFER, fbo_salida_);
        glViewport(0, 0, ww_, wh_);
        glClearColor(0, 0, 0, 1);
        glClear(GL_COLOR_BUFFER_BIT);
        for (const Rect& m : monitores_) {
            int mw = m.x1 - m.x0, mh = m.y1 - m.y0;
            if (mw <= 0 || mh <= 0) continue;
            // Recorte centrado del lienzo con la forma de este monitor.
            int sw = lw_, sh = lh_;
            if ((double)lw_ / lh_ > (double)mw / mh) sw = (int)std::lround((double)lh_ * mw / mh);
            else sh = (int)std::lround((double)lw_ * mh / mw);
            int sx = (lw_ - sw) / 2, sy = (lh_ - sh) / 2;
            // OpenGL cuenta Y desde abajo.
            glBlitFramebuffer(sx, sy, sx + sw, sy + sh, m.x0, wh_ - m.y1, m.x1, wh_ - m.y0, GL_COLOR_BUFFER_BIT, GL_LINEAR);
        }
        // Leer el cuadro y pasarlo a la ventana del escritorio.
        glBindFramebuffer(GL_READ_FRAMEBUFFER, fbo_salida_);
        glReadBuffer(GL_COLOR_ATTACHMENT0);
        glPixelStorei(GL_PACK_ALIGNMENT, 4);
        glReadPixels(0, 0, ww_, wh_, GL_BGRA, GL_UNSIGNED_BYTE, px_.data());
        glBindFramebuffer(GL_READ_FRAMEBUFFER, 0);
        glBindFramebuffer(GL_DRAW_FRAMEBUFFER, 0);
        // Alfa a 255: en una ventana layered, GDI respeta el canal alfa de algunos efectos.
        uint32_t* p = (uint32_t*)px_.data();
        for (size_t i = 0, n = (size_t)ww_ * wh_; i < n; i++) p[i] |= 0xFF000000u;
        BITMAPINFO bi{};
        bi.bmiHeader.biSize = sizeof bi.bmiHeader;
        bi.bmiHeader.biWidth = ww_;
        bi.bmiHeader.biHeight = wh_;   // positivo: de abajo hacia arriba, como OpenGL
        bi.bmiHeader.biPlanes = 1;
        bi.bmiHeader.biBitCount = 32;
        bi.bmiHeader.biCompression = BI_RGB;
        guardar_captura_diagnostico(bi);
        HDC d = GetDC(hwnd_);
        if (d) {
            SetDIBitsToDevice(d, 0, 0, ww_, wh_, 0, 0, 0, wh_, px_.data(), &bi, DIB_RGB_COLORS);
            ReleaseDC(hwnd_, d);
        }
    }

    // Diagnóstico: PROJECTK_FONDO_CAPTURA=<ruta> guarda los cuadros 150, 300, 450 y 600 (cada ~5 s)
    // como <ruta>_1.bmp ... _4.bmp, tal como se mandan al escritorio. Sirve para revisar sin ver la pantalla.
    void guardar_captura_diagnostico(const BITMAPINFO& bi) {
        if (++cuadros_ % 150 != 0 || cuadros_ > 600) return;
        wchar_t base[MAX_PATH] = {};
        if (!GetEnvironmentVariableW(L"PROJECTK_FONDO_CAPTURA", base, MAX_PATH)) return;
        wchar_t ruta[MAX_PATH + 16];
        swprintf(ruta, MAX_PATH + 16, L"%s_%d.bmp", base, cuadros_ / 150);
        FILE* f = nullptr;
        if (_wfopen_s(&f, ruta, L"wb") || !f) return;
        BITMAPFILEHEADER fh{};
        fh.bfType = 0x4D42;
        fh.bfOffBits = sizeof fh + sizeof bi.bmiHeader;
        fh.bfSize = fh.bfOffBits + (DWORD)px_.size();
        fwrite(&fh, sizeof fh, 1, f);
        fwrite(&bi.bmiHeader, sizeof bi.bmiHeader, 1, f);
        fwrite(px_.data(), 1, px_.size(), f);
        fclose(f);
        bitacora("Captura de diagnóstico guardada (%s)", preset_.c_str());
    }

    void dar_audio() {
        const size_t max = projectm_pcm_get_max_samples();
        float buf[2 * 2048];
        for (int vueltas = 0; vueltas < 64; vueltas++) {
            size_t n = g_audio.tomar(buf, std::min<size_t>(max, 2048));
            if (n == 0) break;
            projectm_pcm_add_float(pm_, buf, (unsigned int)n, PROJECTM_STEREO);
        }
    }

    void un_cuadro() {
        unsigned long codigo = 0;
        if (relayout.exchange(false)) calcular_monitores();
        if (siguiente.exchange(0)) {
            auto f = [&] { projectm_playlist_play_next(pl_, false); };
            if (!proteger(f, &codigo)) { fallo(codigo, "al cambiar de efecto"); return; }
        }
        auto audio = [&] { dar_audio(); };
        if (!proteger(audio, &codigo)) { fallo(codigo, "al pasar el audio"); return; }
        projectm_target_fbo = fbo_;
        auto dibujar = [&] { projectm_opengl_render_frame(pm_); };
        if (!proteger(dibujar, &codigo)) { fallo(codigo, "al dibujar"); return; }
        copiar_a_monitores();
    }

    // Un crash en un preset: se anota y se salta a otro. Si truena demasiado, se detiene.
    void fallo(unsigned long codigo, const char* donde) {
        ULONGLONG ahora = GetTickCount64();
        if (ahora - primera_falla_ > 60000) { primera_falla_ = ahora; fallas_ = 0; }
        fallas_++;
        bitacora("CRASH 0x%08lX %s con %s (falla %d en el último minuto)", codigo, donde, preset_.c_str(), fallas_);
        if (fallas_ >= std::max(2, g_aj.max_crashes)) { rendido_ = true; bitacora("Demasiadas fallas: el fondo se detiene"); return; }
        unsigned long c2 = 0;
        auto f = [&] { projectm_playlist_play_next(pl_, true); };
        if (!proteger(f, &c2)) { rendido_ = true; bitacora("No se pudo saltar el preset: el fondo se detiene"); }
    }

    void correr() {
        timeBeginPeriod(1);
        if (!iniciar_gl()) { bitacora("No se pudo abrir OpenGL 3.3 en la ventana del fondo"); return; }
        calcular_monitores();
        if (!iniciar_projectm()) { bitacora("projectM no arrancó o no hay presets"); rendido_ = true; }
        relayout = true;
        const double periodo = 1000.0 / fps();
        LARGE_INTEGER fq, t0;
        QueryPerformanceFrequency(&fq);
        QueryPerformanceCounter(&t0);
        double siguiente_ms = 0;
        bool estaba_pausado = false;
        while (!salir) {
            bool pausa = pausado_usuario || pausado_pantalla || rendido_;
            if (pausa) {
                if (!estaba_pausado) bitacora(rendido_ ? "Detenido" : pausado_pantalla ? "Pausa: pantalla completa" : "Pausa del usuario");
                estaba_pausado = true;
                g_audio.vaciar();   // al volver, nada de sonido viejo
                Sleep(200);
                continue;
            }
            if (estaba_pausado) { bitacora("Sigue"); estaba_pausado = false; relayout = true; }
            un_cuadro();
            // Ritmo fijo: dormir hasta el siguiente cuadro.
            LARGE_INTEGER t;
            QueryPerformanceCounter(&t);
            double ahora = (t.QuadPart - t0.QuadPart) * 1000.0 / fq.QuadPart;
            siguiente_ms = std::max(siguiente_ms + periodo, ahora);
            double falta = siguiente_ms - ahora;
            if (falta > 1) Sleep((DWORD)falta);
        }
        unsigned long codigo = 0;
        auto limpiar = [&] {
            if (pl_) projectm_playlist_destroy(pl_);
            if (pm_) projectm_destroy(pm_);
        };
        proteger(limpiar, &codigo);
        wglMakeCurrent(nullptr, nullptr);
        if (rc_) wglDeleteContext(rc_);
        ReleaseDC(oculta_, dc_);
        DestroyWindow(oculta_);
        timeEndPeriod(1);
    }

    HWND hwnd_ = nullptr;     // ventana del escritorio (de explorer como padre); se pinta con GDI
    HWND oculta_ = nullptr;   // ventana oculta de este hilo, solo para el contexto OpenGL
    HDC dc_ = nullptr;
    GLuint fbo_salida_ = 0, rbo_salida_ = 0;
    std::vector<unsigned char> px_;
    int cuadros_ = 0;
    HGLRC rc_ = nullptr;
    GLuint fbo_ = 0, rbo_ = 0;
    int lw_ = 0, lh_ = 0, ww_ = 0, wh_ = 0;
    std::vector<RECT> pantallas_;
    std::vector<Rect> monitores_;
    projectm_handle pm_ = nullptr;
    projectm_playlist_handle pl_ = nullptr;
    uint32_t total_ = 0;
    std::string preset_;
    bool rendido_ = false;
    int fallas_ = 0;
    ULONGLONG primera_falla_ = 0;
    std::thread hilo_;
};
static std::unique_ptr<Render> g_render;

// ---------------------------------------------------------------------------
// Escritorio: la ventana va dentro del WorkerW que dibuja el fondo, detrás de los íconos.
// ---------------------------------------------------------------------------
// Dónde va la ventana. Dos formas de escritorio:
//   - Windows 11 24H2 en adelante: Progman tiene adentro los íconos (SHELLDLL_DefView) y un WorkerW
//     que pinta la imagen de fondo. La ventana va como hija de Progman, entre los dos, y tiene que
//     ser "layered" porque Progman ya no tiene superficie propia (WS_EX_NOREDIRECTIONBITMAP).
//   - Antes: un WorkerW de nivel superior, detrás del que tiene los íconos; la ventana va adentro.
static HWND g_iconos = nullptr;   // SHELLDLL_DefView si es la forma nueva
static HWND buscar_workerw() {
    HWND progman = FindWindowW(L"Progman", nullptr);
    if (!progman) return nullptr;
    // Este mensaje (no documentado, el mismo que usan todos los fondos animados) le pide a explorer
    // que cree el WorkerW detrás de los íconos.
    SendMessageTimeoutW(progman, 0x052C, 0xD, 0x1, SMTO_NORMAL, 1000, nullptr);
    SendMessageTimeoutW(progman, 0x052C, 0, 0, SMTO_NORMAL, 1000, nullptr);
    g_iconos = nullptr;
    if (FindWindowExW(progman, nullptr, L"WorkerW", nullptr)) {
        g_iconos = FindWindowExW(progman, nullptr, L"SHELLDLL_DefView", nullptr);
        return progman;
    }
    HWND w = nullptr;
    EnumWindows([](HWND top, LPARAM p) -> BOOL {
        if (FindWindowExW(top, nullptr, L"SHELLDLL_DefView", nullptr)) {
            *(HWND*)p = FindWindowExW(nullptr, top, L"WorkerW", nullptr);
            return FALSE;
        }
        return TRUE;
    }, (LPARAM)&w);
    return w ? w : progman;
}

// Orden dentro del padre: justo debajo de los íconos (forma nueva) o hasta abajo (forma vieja).
static void ordenar_fondo(UINT banderas) {
    RECT r{};
    GetClientRect(g_padre, &r);
    SetWindowPos(g_fondo, g_iconos ? g_iconos : HWND_BOTTOM, 0, 0, r.right, r.bottom, banderas | SWP_NOACTIVATE);
}

static LRESULT CALLBACK proc_fondo(HWND h, UINT m, WPARAM w, LPARAM l) {
    if (m == WM_ERASEBKGND) return 1;   // lo pinta el hilo de render
    if (m == WM_PAINT) { PAINTSTRUCT ps; BeginPaint(h, &ps); EndPaint(h, &ps); return 0; }
    if (m == WM_NCHITTEST) return HTTRANSPARENT;
    return DefWindowProcW(h, m, w, l);
}

static void ajustar_tamano_fondo() {
    if (!g_fondo || !g_padre) return;
    ordenar_fondo(0);
    if (g_render) g_render->relayout = true;
}

static void detener_fondo() {
    if (g_render) { g_render->detener(); g_render.reset(); }
    if (g_fondo) { DestroyWindow(g_fondo); g_fondo = nullptr; }
    // Que explorer vuelva a pintar el fondo normal.
    if (g_padre && IsWindow(g_padre)) RedrawWindow(g_padre, nullptr, nullptr, RDW_INVALIDATE | RDW_ERASE | RDW_ALLCHILDREN | RDW_UPDATENOW);
    g_padre = nullptr;
}

static bool pausa_usuario = false;

static bool arrancar_fondo() {
    detener_fondo();
    g_padre = buscar_workerw();
    if (!g_padre) { bitacora("No encontré el escritorio (Progman/WorkerW)"); return false; }
    RECT r{};
    GetClientRect(g_padre, &r);
    g_fondo = CreateWindowExW(WS_EX_NOACTIVATE | (g_iconos ? WS_EX_LAYERED : 0), L"projectK_Fondo_Lienzo", L"", WS_CHILD | WS_VISIBLE | WS_CLIPSIBLINGS, 0, 0,
                              r.right, r.bottom, g_padre, nullptr, g_inst, nullptr);
    if (!g_fondo) { bitacora("No se pudo crear la ventana del fondo (error %lu)", GetLastError()); return false; }
    if (g_iconos) SetLayeredWindowAttributes(g_fondo, 0, 255, LWA_ALPHA);
    ordenar_fondo(0);
    bitacora("Ventana del fondo montada (%s), %ldx%ld",
             g_iconos ? "Windows 11 24H2+: hija de Progman, debajo de los íconos" : "dentro de WorkerW", r.right, r.bottom);
    g_render = std::make_unique<Render>();
    g_render->pausado_usuario = pausa_usuario;
    g_render->arrancar(g_fondo);
    return true;
}

// ---------------------------------------------------------------------------
// ¿Hay un juego o video en pantalla completa? Dos pruebas: lo que reporta Windows (juegos D3D
// exclusivos, presentaciones) y si la ventana activa tapa su monitor entero (videos de YouTube,
// juegos en ventana sin bordes).
// ---------------------------------------------------------------------------
static bool hay_pantalla_completa() {
    QUERY_USER_NOTIFICATION_STATE st{};
    if (SUCCEEDED(SHQueryUserNotificationState(&st)) &&
        (st == QUNS_RUNNING_D3D_FULL_SCREEN || st == QUNS_BUSY || st == QUNS_PRESENTATION_MODE))
        return true;
    HWND fg = GetForegroundWindow();
    if (!fg || fg == g_control || IsIconic(fg)) return false;
    wchar_t clase[64] = {};
    GetClassNameW(fg, clase, 64);
    if (!wcscmp(clase, L"Progman") || !wcscmp(clase, L"WorkerW") || !wcscmp(clase, L"Shell_TrayWnd") ||
        !wcscmp(clase, L"Shell_SecondaryTrayWnd"))
        return false;
    RECT w{};
    if (!GetWindowRect(fg, &w)) return false;
    MONITORINFO mi{sizeof mi};
    if (!GetMonitorInfoW(MonitorFromWindow(fg, MONITOR_DEFAULTTONEAREST), &mi)) return false;
    return w.left <= mi.rcMonitor.left && w.top <= mi.rcMonitor.top && w.right >= mi.rcMonitor.right &&
           w.bottom >= mi.rcMonitor.bottom;
}

// ---------------------------------------------------------------------------
// Arrancar con Windows: valor en HKCU\...\Run.
// ---------------------------------------------------------------------------
static const wchar_t* CLAVE_RUN = L"Software\\Microsoft\\Windows\\CurrentVersion\\Run";
static bool arranca_con_windows() {
    return RegGetValueW(HKEY_CURRENT_USER, CLAVE_RUN, NOMBRE, RRF_RT_REG_SZ, nullptr, nullptr, nullptr) == ERROR_SUCCESS;
}
// Si la persona lo apaga, se deja una marca para que el instalador no lo vuelva a prender.
static std::wstring marca_sin_arranque() {
    wchar_t appdata[MAX_PATH] = {};
    GetEnvironmentVariableW(L"APPDATA", appdata, MAX_PATH);
    return std::wstring(appdata) + L"\\projectK\\fondo_sin_arranque";
}
static void poner_arranque(bool si) {
    if (si) DeleteFileW(marca_sin_arranque().c_str());
    else {
        HANDLE f = CreateFileW(marca_sin_arranque().c_str(), GENERIC_WRITE, 0, nullptr, CREATE_ALWAYS, 0, nullptr);
        if (f != INVALID_HANDLE_VALUE) CloseHandle(f);
    }
    HKEY k = nullptr;
    if (RegOpenKeyExW(HKEY_CURRENT_USER, CLAVE_RUN, 0, KEY_SET_VALUE, &k) != ERROR_SUCCESS) return;
    if (si) {
        wchar_t exe[MAX_PATH * 2];
        GetModuleFileNameW(nullptr, exe, MAX_PATH * 2);
        std::wstring v = L"\"" + std::wstring(exe) + L"\"";
        RegSetValueExW(k, NOMBRE, 0, REG_SZ, (const BYTE*)v.c_str(), (DWORD)((v.size() + 1) * sizeof(wchar_t)));
    } else {
        RegDeleteValueW(k, NOMBRE);
    }
    RegCloseKey(k);
}

// ---------------------------------------------------------------------------
// Ícono junto al reloj (dibujado aquí mismo: un círculo de colores).
// ---------------------------------------------------------------------------
static HICON crear_icono() {
    const int n = 32;
    BITMAPV5HEADER bh{};
    bh.bV5Size = sizeof bh;
    bh.bV5Width = n;
    bh.bV5Height = -n;
    bh.bV5Planes = 1;
    bh.bV5BitCount = 32;
    bh.bV5Compression = BI_BITFIELDS;
    bh.bV5RedMask = 0x00FF0000;
    bh.bV5GreenMask = 0x0000FF00;
    bh.bV5BlueMask = 0x000000FF;
    bh.bV5AlphaMask = 0xFF000000;
    void* bits = nullptr;
    HDC dc = GetDC(nullptr);
    HBITMAP color = CreateDIBSection(dc, (BITMAPINFO*)&bh, DIB_RGB_COLORS, &bits, nullptr, 0);
    ReleaseDC(nullptr, dc);
    DWORD* px = (DWORD*)bits;
    for (int y = 0; y < n; y++)
        for (int x = 0; x < n; x++) {
            double dx = x - 15.5, dy = y - 15.5, r = std::sqrt(dx * dx + dy * dy);
            double a = std::atan2(dy, dx);
            double alfa = std::clamp(15.5 - r, 0.0, 1.0);
            int R = (int)(127 + 127 * std::sin(a * 3 + r * 0.4));
            int G = (int)(127 + 127 * std::sin(a * 3 + r * 0.4 + 2.1));
            int B = (int)(127 + 127 * std::sin(a * 3 + r * 0.4 + 4.2));
            BYTE A = (BYTE)(alfa * 255);
            px[y * n + x] = ((DWORD)A << 24) | ((DWORD)(R * A / 255) << 16) | ((DWORD)(G * A / 255) << 8) | (DWORD)(B * A / 255);
        }
    HBITMAP mascara = CreateBitmap(n, n, 1, 1, nullptr);
    ICONINFO ii{TRUE, 0, 0, mascara, color};
    HICON ic = CreateIconIndirect(&ii);
    DeleteObject(color);
    DeleteObject(mascara);
    return ic;
}

static HICON g_icono = nullptr;
static void poner_icono(DWORD accion) {
    NOTIFYICONDATAW d{};
    d.cbSize = sizeof d;
    d.hWnd = g_control;
    d.uID = 1;
    d.uFlags = NIF_ICON | NIF_MESSAGE | NIF_TIP;
    d.uCallbackMessage = WM_ICONO;
    d.hIcon = g_icono;
    wcscpy_s(d.szTip, pausa_usuario ? L"projectK Fondo (en pausa)" : L"projectK Fondo");
    Shell_NotifyIconW(accion, &d);
}

static void mostrar_menu() {
    HMENU m = CreatePopupMenu();
    AppendMenuW(m, MF_STRING, MENU_SIGUIENTE, L"Siguiente efecto");
    AppendMenuW(m, MF_STRING, MENU_PAUSA, pausa_usuario ? L"Reanudar" : L"Pausar");
    AppendMenuW(m, MF_SEPARATOR, 0, nullptr);
    AppendMenuW(m, MF_STRING | (arranca_con_windows() ? MF_CHECKED : 0), MENU_INICIO, L"Arrancar con Windows");
    AppendMenuW(m, MF_SEPARATOR, 0, nullptr);
    AppendMenuW(m, MF_STRING, MENU_SALIR, L"Salir (regresa el fondo normal)");
    POINT p;
    GetCursorPos(&p);
    SetForegroundWindow(g_control);
    TrackPopupMenu(m, TPM_RIGHTBUTTON, p.x, p.y, 0, g_control, nullptr);
    PostMessageW(g_control, WM_NULL, 0, 0);
    DestroyMenu(m);
}

static LRESULT CALLBACK proc_control(HWND h, UINT m, WPARAM w, LPARAM l) {
    if (m == g_msg_taskbar && g_msg_taskbar) {
        // Explorer se reinició: el WorkerW y el ícono ya no existen.
        bitacora("Explorer se reinició: vuelvo a montar el fondo");
        poner_icono(NIM_ADD);
        arrancar_fondo();
        return 0;
    }
    switch (m) {
    case WM_ICONO:
        if (LOWORD(l) == WM_RBUTTONUP || LOWORD(l) == WM_CONTEXTMENU) mostrar_menu();
        else if (LOWORD(l) == WM_LBUTTONDBLCLK && g_render) g_render->siguiente = 1;
        return 0;
    case WM_COMMAND:
        switch (LOWORD(w)) {
        case MENU_SIGUIENTE: if (g_render) g_render->siguiente = 1; break;
        case MENU_PAUSA:
            pausa_usuario = !pausa_usuario;
            if (g_render) g_render->pausado_usuario = pausa_usuario;
            poner_icono(NIM_MODIFY);
            break;
        case MENU_INICIO: poner_arranque(!arranca_con_windows()); break;
        case MENU_SALIR: DestroyWindow(h); break;
        }
        return 0;
    case WM_TIMER:
        if (w == TIMER_REVISAR) {
            if (g_render) {
                bool pc = hay_pantalla_completa();
                if (pc != g_render->pausado_pantalla) g_render->pausado_pantalla = pc;
            }
            // Si explorer cambió el WorkerW (por ejemplo, al cambiar la imagen de fondo), volver a montarse.
            if (g_fondo && (!IsWindow(g_padre) || GetParent(g_fondo) != g_padre)) arrancar_fondo();
        }
        return 0;
    case WM_DISPLAYCHANGE:
    case WM_DPICHANGED:
    case WM_SETTINGCHANGE:
        ajustar_tamano_fondo();
        return 0;
    case WM_ENDSESSION:
        if (w) detener_fondo();
        return 0;
    case WM_DESTROY:
        KillTimer(h, TIMER_REVISAR);
        poner_icono(NIM_DELETE);
        detener_fondo();
        PostQuitMessage(0);
        return 0;
    }
    return DefWindowProcW(h, m, w, l);
}

int WINAPI wWinMain(HINSTANCE inst, HINSTANCE, LPWSTR linea, int) {
    g_inst = inst;
    SetProcessDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2);

    // Una sola copia. "--salir" cierra la que esté corriendo (lo usa el instalador).
    bool salir = linea && wcsstr(linea, L"--salir");
    HANDLE unico = CreateMutexW(nullptr, TRUE, L"Local\\projectK_Fondo");
    if (GetLastError() == ERROR_ALREADY_EXISTS || salir) {
        if (HWND otro = FindWindowW(L"projectK_Fondo_Control", nullptr)) PostMessageW(otro, WM_CLOSE, 0, 0);
        return 0;
    }

    wchar_t exe[MAX_PATH * 2];
    GetModuleFileNameW(nullptr, exe, MAX_PATH * 2);
    g_carpeta = exe;
    g_carpeta = g_carpeta.substr(0, g_carpeta.find_last_of(L'\\') + 1);
    wchar_t appdata[MAX_PATH] = {};
    GetEnvironmentVariableW(L"APPDATA", appdata, MAX_PATH);
    std::wstring datos = std::wstring(appdata) + L"\\projectK\\";
    CreateDirectoryW(datos.c_str(), nullptr);
    bitacora_abrir(datos + L"fondo_bitacora.txt");
    g_aj = Ajustes::leer(g_carpeta + L"projectK Fondo.cfg");
    bitacora("---- projectK Fondo arranca (%s) ----", a_utf8(g_carpeta).c_str());

    WNDCLASSW wc{};
    wc.lpfnWndProc = proc_control;
    wc.hInstance = inst;
    wc.lpszClassName = L"projectK_Fondo_Control";
    RegisterClassW(&wc);
    WNDCLASSW wf{};
    wf.style = CS_OWNDC;
    wf.lpfnWndProc = proc_fondo;
    wf.hInstance = inst;
    wf.lpszClassName = L"projectK_Fondo_Lienzo";
    wf.hbrBackground = (HBRUSH)GetStockObject(BLACK_BRUSH);
    RegisterClassW(&wf);

    // Ventana de control de nivel superior pero invisible (no HWND_MESSAGE: esas no reciben
    // WM_DISPLAYCHANGE ni "TaskbarCreated").
    g_control = CreateWindowExW(WS_EX_TOOLWINDOW, wc.lpszClassName, NOMBRE, WS_POPUP, 0, 0, 0, 0, nullptr, nullptr, inst, nullptr);
    g_msg_taskbar = RegisterWindowMessageW(L"TaskbarCreated");
    ChangeWindowMessageFilterEx(g_control, g_msg_taskbar, MSGFLT_ALLOW, nullptr);
    g_icono = crear_icono();
    poner_icono(NIM_ADD);

    g_audio.arrancar();
    arrancar_fondo();
    SetTimer(g_control, TIMER_REVISAR, 1000, nullptr);

    MSG msg;
    while (GetMessageW(&msg, nullptr, 0, 0) > 0) {
        TranslateMessage(&msg);
        DispatchMessageW(&msg);
    }
    g_audio.detener();
    bitacora("projectK Fondo termina");
    if (unico) CloseHandle(unico);
    return 0;
}
