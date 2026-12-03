// Probador de presets: carga cada .milk en projectM (sin AIMP), lo dibuja con dos señales
// de prueba (con ritmo y en calma) usando un reloj simulado, y mide:
//   - si carga (o falla / truena),
//   - brillo, fracción con imagen, fracción quemada en blanco, colorido,
//   - movimiento entre cuadros,
//   - reacción al ritmo: correlación entre los golpes de graves y el cambio de la imagen.
// Escribe una línea JSON por preset. Opcionalmente guarda miniaturas BMP.
//
// Uso: probador.exe <salida.jsonl> <carpeta_texturas> <preset.milk | carpeta> ... [--segundos S]
//                   [--miniaturas carpeta] [--ancho W --alto H]
#include <windows.h>
#include <GL/glew.h>
#include <GL/wglew.h>
#include <projectM-4/projectM.h>
#include <cmath>
#include <cstdio>
#include <string>
#include <vector>
#include <algorithm>

extern "C" thread_local unsigned int projectm_target_fbo;
extern "C" thread_local double projectm_projectk_reloj;
extern "C" void projectm_projectk_get_levels(projectm_handle instance, float* levels4);

static int W = 320, H = 180;
static const int FPS = 60, SR = 44100, MUESTRAS_CUADRO = SR / FPS;   // 735

// ---------------------------------------------------------------------------
// Señales de prueba
// ---------------------------------------------------------------------------
static double ruido(long long n) {
    unsigned long long x = (unsigned long long)n * 6364136223846793005ULL + 1442695040888963407ULL;
    x ^= x >> 33; x *= 0xff51afd7ed558ccdULL; x ^= x >> 33;
    return (double)(x & 0xFFFFFF) / 8388607.5 - 1.0;
}

// Con ritmo: 124 BPM, bombo en cada tiempo, tarola en 2 y 4, hi-hat en corcheas, bajo y acordes.
static double ritmo(double t, long long n) {
    const double PI = 3.14159265358979, beat = 60.0 / 124.0;
    double tb = fmod(t, beat), te = fmod(t, beat / 2), tc = fmod(t, 2 * beat);
    double bombo = 0.8 * sin(2 * PI * (48 + 90 * exp(-tb / 0.015)) * tb) * exp(-tb / 0.11);
    double tarola = (tc >= beat ? 0.35 * ruido(n) * exp(-(tc - beat) / 0.07) : 0.0);
    double hihat = 0.08 * ruido(n * 7 + 3) * exp(-te / 0.025);
    int compas = (int)(t / (4 * beat)) % 4;
    static const double raiz[4] = {55.0, 43.65, 49.0, 41.2};
    double bajo = 0.25 * sin(2 * PI * raiz[compas] * t) * (0.6 + 0.4 * exp(-te / 0.2));
    double acorde = 0.06 * (sin(2 * PI * raiz[compas] * 4 * t) + sin(2 * PI * raiz[compas] * 5 * t) + sin(2 * PI * raiz[compas] * 6 * t));
    return bombo + tarola + hihat + bajo + acorde;
}

// En calma: acordes suaves que crecen y bajan (balada / clásica), sin batería.
static double calma(double t, long long) {
    const double PI = 3.14159265358979;
    double env = 0.25 + 0.2 * sin(2 * PI * t / 6.0);
    double f = 220.0 * (1 + 0.003 * sin(2 * PI * 5 * t));
    return env * (0.5 * sin(2 * PI * f * t) + 0.3 * sin(2 * PI * f * 1.25 * t) + 0.25 * sin(2 * PI * f * 1.5 * t) +
                  0.1 * sin(2 * PI * f * 0.5 * t));
}

// ---------------------------------------------------------------------------
// OpenGL fuera de pantalla
// ---------------------------------------------------------------------------
static bool abrir_gl() {
    WNDCLASSW wc{};
    wc.style = CS_OWNDC;
    wc.lpfnWndProc = DefWindowProcW;
    wc.hInstance = GetModuleHandleW(nullptr);
    wc.lpszClassName = L"probador_GL";
    RegisterClassW(&wc);
    HWND hwnd = CreateWindowExW(WS_EX_TOOLWINDOW, wc.lpszClassName, L"", WS_POPUP, 0, 0, 16, 16, nullptr, nullptr, wc.hInstance, nullptr);
    HDC dc = GetDC(hwnd);
    PIXELFORMATDESCRIPTOR pfd{sizeof pfd, 1, PFD_DRAW_TO_WINDOW | PFD_SUPPORT_OPENGL | PFD_DOUBLEBUFFER, PFD_TYPE_RGBA, 32};
    pfd.cDepthBits = 24;
    pfd.cStencilBits = 8;
    if (!SetPixelFormat(dc, ChoosePixelFormat(dc, &pfd), &pfd)) return false;
    HGLRC tmp = wglCreateContext(dc);
    wglMakeCurrent(dc, tmp);
    auto crear = (PFNWGLCREATECONTEXTATTRIBSARBPROC)wglGetProcAddress("wglCreateContextAttribsARB");
    int attrs[] = {WGL_CONTEXT_MAJOR_VERSION_ARB, 3, WGL_CONTEXT_MINOR_VERSION_ARB, 3,
                   WGL_CONTEXT_PROFILE_MASK_ARB, WGL_CONTEXT_CORE_PROFILE_BIT_ARB, 0};
    HGLRC rc = crear ? crear(dc, nullptr, attrs) : nullptr;
    wglMakeCurrent(nullptr, nullptr);
    wglDeleteContext(tmp);
    if (!rc || !wglMakeCurrent(dc, rc)) return false;
    glewExperimental = GL_TRUE;
    if (glewInit() != GLEW_OK) return false;
    while (glGetError() != GL_NO_ERROR) {}
    return true;
}

static GLuint g_fbo = 0, g_rbo = 0;
static void preparar_fbo() {
    glGenFramebuffers(1, &g_fbo);
    glGenRenderbuffers(1, &g_rbo);
    glBindRenderbuffer(GL_RENDERBUFFER, g_rbo);
    glRenderbufferStorage(GL_RENDERBUFFER, GL_RGBA8, W, H);
    glBindFramebuffer(GL_FRAMEBUFFER, g_fbo);
    glFramebufferRenderbuffer(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_RENDERBUFFER, g_rbo);
    projectm_target_fbo = g_fbo;
}

// ---------------------------------------------------------------------------
static bool g_fallo = false;
static std::string g_motivo;
static void al_fallar(const char*, const char* msg, void*) {
    g_fallo = true;
    g_motivo = msg ? msg : "no carga";
}

static int render_protegido(projectm_handle pm) {
    __try {
        projectm_opengl_render_frame(pm);
        return 0;
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        return (int)GetExceptionCode();
    }
}

static int cargar_protegido(projectm_handle pm, const char* ruta) {
    __try {
        projectm_load_preset_file(pm, ruta, false);
        return 0;
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        return (int)GetExceptionCode();
    }
}

static double correlacion(const std::vector<double>& a, const std::vector<double>& b) {
    size_t n = std::min(a.size(), b.size());
    if (n < 3) return 0;
    double ma = 0, mb = 0;
    for (size_t i = 0; i < n; i++) { ma += a[i]; mb += b[i]; }
    ma /= n; mb /= n;
    double xy = 0, xx = 0, yy = 0;
    for (size_t i = 0; i < n; i++) {
        xy += (a[i] - ma) * (b[i] - mb);
        xx += (a[i] - ma) * (a[i] - ma);
        yy += (b[i] - mb) * (b[i] - mb);
    }
    return (xx > 1e-12 && yy > 1e-12) ? xy / sqrt(xx * yy) : 0;
}

static void guardar_bmp(const std::wstring& ruta, const std::vector<unsigned char>& rgba) {
    BITMAPFILEHEADER fh{0x4D42};
    BITMAPINFOHEADER ih{sizeof ih, W, H, 1, 32, BI_RGB};   // de abajo hacia arriba, como glReadPixels
    fh.bfOffBits = sizeof fh + sizeof ih;
    fh.bfSize = fh.bfOffBits + W * H * 4;
    std::vector<unsigned char> bgra(rgba);
    for (size_t i = 0; i < bgra.size(); i += 4) std::swap(bgra[i], bgra[i + 2]);
    FILE* f = _wfopen(ruta.c_str(), L"wb");
    if (!f) return;
    fwrite(&fh, sizeof fh, 1, f);
    fwrite(&ih, sizeof ih, 1, f);
    fwrite(bgra.data(), 1, bgra.size(), f);
    fclose(f);
}

struct Medida {
    double brillo = 0, con_imagen = 0, quemado = 0, colorido = 0, movimiento = 0, reaccion = 0, ms = 0;
    int codigo = 0;
};

// Dibuja `segundos` con la señal dada. Devuelve las medidas; `miniatura` recibe un cuadro intermedio.
static Medida correr(projectm_handle pm, double (*senal)(double, long long), double segundos, double t_inicio,
                     std::vector<unsigned char>* miniatura) {
    Medida m;
    int cuadros = (int)(segundos * FPS);
    std::vector<unsigned char> px((size_t)W * H * 4), previo;
    std::vector<double> mov, graves, brillo;
    std::vector<float> pcm(MUESTRAS_CUADRO * 2);
    long long n0 = (long long)(t_inicio * SR);
    LARGE_INTEGER fq, a, b;
    QueryPerformanceFrequency(&fq);
    double ms_total = 0;
    int medidos = 0;
    for (int f = 0; f < cuadros; f++) {
        for (int i = 0; i < MUESTRAS_CUADRO; i++) {
            long long n = n0 + (long long)f * MUESTRAS_CUADRO + i;
            float v = (float)senal(n / (double)SR, n);
            pcm[2 * i] = v;
            pcm[2 * i + 1] = v * 0.95f;
        }
        projectm_pcm_add_float(pm, pcm.data(), MUESTRAS_CUADRO, PROJECTM_STEREO);
        projectm_projectk_reloj = t_inicio + f / (double)FPS;
        glBindFramebuffer(GL_FRAMEBUFFER, g_fbo);
        QueryPerformanceCounter(&a);
        int c = render_protegido(pm);
        if (c) { m.codigo = c; return m; }
        if (f < FPS) continue;   // el primer segundo es de arranque
        glBindFramebuffer(GL_READ_FRAMEBUFFER, g_fbo);
        glReadPixels(0, 0, W, H, GL_RGBA, GL_UNSIGNED_BYTE, px.data());
        QueryPerformanceCounter(&b);
        ms_total += (b.QuadPart - a.QuadPart) * 1000.0 / fq.QuadPart;
        medidos++;

        double s = 0, d = 0, col = 0;
        size_t vivos = 0, blancos = 0, pix = (size_t)W * H;
        for (size_t i = 0; i < pix; i++) {
            int r = px[4 * i], g = px[4 * i + 1], bb = px[4 * i + 2];
            double l = (0.2126 * r + 0.7152 * g + 0.0722 * bb) / 255.0;
            s += l;
            if (l > 0.06) vivos++;
            if (r > 245 && g > 245 && bb > 245) blancos++;
            col += (std::max({r, g, bb}) - std::min({r, g, bb})) / 255.0;
            if (!previo.empty()) d += (abs(r - previo[4 * i]) + abs(g - previo[4 * i + 1]) + abs(bb - previo[4 * i + 2])) / 765.0;
        }
        m.brillo += s / pix;
        m.con_imagen += (double)vivos / pix;
        m.quemado += (double)blancos / pix;
        m.colorido += col / pix;
        brillo.push_back(s / pix);
        if (!previo.empty()) {
            mov.push_back(d / pix);
            float niv[4];
            projectm_projectk_get_levels(pm, niv);
            graves.push_back(niv[0]);
        }
        previo = px;
        if (miniatura && f == cuadros * 2 / 3) *miniatura = px;
    }
    if (medidos) {
        m.brillo /= medidos; m.con_imagen /= medidos; m.quemado /= medidos; m.colorido /= medidos;
        m.ms = ms_total / medidos;
    }
    double sm = 0;
    for (double x : mov) sm += x;
    m.movimiento = mov.empty() ? 0 : sm / mov.size();
    // Reacción: el cambio de imagen o el brillo siguen a los graves (se toma la mejor de las dos).
    std::vector<double> b2(brillo.begin() + 1, brillo.end());
    m.reaccion = std::max(correlacion(mov, graves), correlacion(b2, graves));
    return m;
}

static void listar(const std::wstring& ruta, std::vector<std::wstring>& out) {
    DWORD at = GetFileAttributesW(ruta.c_str());
    if (at == INVALID_FILE_ATTRIBUTES) return;
    if (!(at & FILE_ATTRIBUTE_DIRECTORY)) { out.push_back(ruta); return; }
    WIN32_FIND_DATAW fd;
    HANDLE h = FindFirstFileW((ruta + L"\\*").c_str(), &fd);
    if (h == INVALID_HANDLE_VALUE) return;
    do {
        std::wstring n = fd.cFileName;
        if (n == L"." || n == L"..") continue;
        std::wstring p = ruta + L"\\" + n;
        if (fd.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) listar(p, out);
        else if (n.size() > 5 && _wcsicmp(n.c_str() + n.size() - 5, L".milk") == 0) out.push_back(p);
    } while (FindNextFileW(h, &fd));
    FindClose(h);
}

static std::string utf8(const std::wstring& w) {
    int n = WideCharToMultiByte(CP_UTF8, 0, w.c_str(), (int)w.size(), nullptr, 0, nullptr, nullptr);
    std::string s(n, 0);
    WideCharToMultiByte(CP_UTF8, 0, w.c_str(), (int)w.size(), s.data(), n, nullptr, nullptr);
    return s;
}

static std::string json_texto(const std::string& s) {
    std::string r;
    for (char c : s) {
        if (c == '"' || c == '\\') { r += '\\'; r += c; }
        else if ((unsigned char)c < 32) r += ' ';
        else r += c;
    }
    return r;
}

int wmain(int argc, wchar_t** argv) {
    setvbuf(stdout, nullptr, _IONBF, 0);
    if (argc < 4) {
        printf("uso: probador <salida.jsonl> <carpeta_texturas> <preset|carpeta>... [--segundos S] [--miniaturas dir] [--ancho W --alto H]\n");
        return 2;
    }
    double segundos = 6;
    std::wstring miniaturas;
    std::vector<std::wstring> presets;
    for (int i = 3; i < argc; i++) {
        std::wstring a = argv[i];
        if (a == L"--segundos" && i + 1 < argc) segundos = _wtof(argv[++i]);
        else if (a == L"--miniaturas" && i + 1 < argc) miniaturas = argv[++i];
        else if (a == L"--ancho" && i + 1 < argc) W = _wtoi(argv[++i]);
        else if (a == L"--alto" && i + 1 < argc) H = _wtoi(argv[++i]);
        else listar(a, presets);
    }
    if (!miniaturas.empty()) CreateDirectoryW(miniaturas.c_str(), nullptr);
    if (!abrir_gl()) { printf("FALLO: OpenGL 3.3\n"); return 1; }
    preparar_fbo();

    FILE* out = _wfopen(argv[1], L"w");
    if (!out) { printf("FALLO: no puedo escribir la salida\n"); return 1; }
    std::string tex = utf8(argv[2]);
    const char* rutas[] = {tex.c_str()};

    int i = 0;
    for (auto& p : presets) {
        i++;
        // Instancia nueva por preset: así ninguno hereda estado (texturas, q-vars) del anterior.
        projectm_projectk_reloj = 0;
        projectm_handle pm = projectm_create();
        projectm_set_window_size(pm, W, H);
        projectm_set_mesh_size(pm, 48, 32);
        projectm_set_fps(pm, FPS);
        projectm_set_preset_locked(pm, true);
        projectm_set_preset_duration(pm, 1e9);
        projectm_set_hard_cut_enabled(pm, false);
        projectm_set_texture_search_paths(pm, rutas, 1);
        projectm_set_preset_switch_failed_event_callback(pm, &al_fallar, nullptr);
        g_fallo = false;
        g_motivo.clear();
        std::string ru = utf8(p);
        int c = cargar_protegido(pm, ru.c_str());
        Medida r, k;
        std::vector<unsigned char> mini;
        if (!c && !g_fallo) {
            r = correr(pm, ritmo, segundos, 0.0, miniaturas.empty() ? nullptr : &mini);
            if (!r.codigo) k = correr(pm, calma, segundos, segundos, nullptr);
        }
        std::string nombre = utf8(p.substr(p.find_last_of(L'\\') + 1));
        std::string estado = c ? "crash_carga" : g_fallo ? "no_carga" : (r.codigo || k.codigo) ? "crash_render" : "ok";
        fprintf(out,
                "{\"preset\":\"%s\",\"estado\":\"%s\",\"motivo\":\"%s\","
                "\"ritmo\":{\"brillo\":%.3f,\"con_imagen\":%.3f,\"quemado\":%.3f,\"colorido\":%.3f,\"movimiento\":%.4f,\"reaccion\":%.3f,\"ms\":%.2f},"
                "\"calma\":{\"brillo\":%.3f,\"con_imagen\":%.3f,\"quemado\":%.3f,\"colorido\":%.3f,\"movimiento\":%.4f,\"reaccion\":%.3f,\"ms\":%.2f}}\n",
                json_texto(nombre).c_str(), estado.c_str(), json_texto(g_motivo).c_str(),
                r.brillo, r.con_imagen, r.quemado, r.colorido, r.movimiento, r.reaccion, r.ms,
                k.brillo, k.con_imagen, k.quemado, k.colorido, k.movimiento, k.reaccion, k.ms);
        fflush(out);
        if (!mini.empty()) {
            std::wstring base = p.substr(p.find_last_of(L'\\') + 1);
            guardar_bmp(miniaturas + L"\\" + base.substr(0, base.size() - 5) + L".bmp", mini);
        }
        printf("[%d/%zu] %s: %s (reaccion %.2f, movimiento %.3f, brillo %.2f)\n", i, presets.size(), nombre.c_str(),
               estado.c_str(), r.reaccion, r.movimiento, r.brillo);
        if (!c) projectm_destroy(pm);   // si tronó al cargar, mejor no tocarlo
    }
    fclose(out);
    return 0;
}
