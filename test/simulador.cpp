// Simulador mínimo de AIMP para probar projectK sin abrir AIMP.
// Uso: simulador.exe <ruta\aimp_projectK.dll> <carpeta_perfil> <carpeta_salida>
// Carga el plugin, registra la visualización, la dibuja ~10 s desde otro hilo con audio sintético,
// hace clics, guarda capturas BMP y mide si la imagen se mueve.
#include <windows.h>
#include <cstdio>
#include <cmath>
#include <string>
#include <vector>
#include <thread>
#include "apiPlugin.h"
#include "apiVisuals.h"
#include <algorithm>
#include <timeapi.h>
#pragma comment(lib, "winmm.lib")

class Cadena : public IAIMPString {
    LONG ref_ = 1;
    std::wstring s_;
public:
    HRESULT WINAPI QueryInterface(REFIID, void** o) override { *o = nullptr; return E_NOINTERFACE; }
    ULONG WINAPI AddRef() override { return ++ref_; }
    ULONG WINAPI Release() override { LONG r = --ref_; if (!r) delete this; return r; }
    HRESULT WINAPI GetChar(int, TChar*) override { return E_NOTIMPL; }
    TChar* WINAPI GetData() override { return s_.data(); }
    int WINAPI GetLength() override { return (int)s_.size(); }
    int WINAPI GetHashCode() override { return 0; }
    HRESULT WINAPI SetChar(int, TChar) override { return E_NOTIMPL; }
    HRESULT WINAPI SetData(TChar* c, int n) override { s_.assign(c, n); return S_OK; }
    HRESULT WINAPI Add(IAIMPString*) override { return E_NOTIMPL; }
    HRESULT WINAPI Add2(TChar*, int) override { return E_NOTIMPL; }
    HRESULT WINAPI ChangeCase(int) override { return E_NOTIMPL; }
    HRESULT WINAPI Clone(IAIMPString**) override { return E_NOTIMPL; }
    HRESULT WINAPI Compare(IAIMPString*, int*, BOOL) override { return E_NOTIMPL; }
    HRESULT WINAPI Compare2(TChar*, int, int*, BOOL) override { return E_NOTIMPL; }
    HRESULT WINAPI Delete(int, int) override { return E_NOTIMPL; }
    HRESULT WINAPI Find(IAIMPString*, int*, int, int) override { return E_NOTIMPL; }
    HRESULT WINAPI Find2(TChar*, int, int*, int, int) override { return E_NOTIMPL; }
    HRESULT WINAPI Insert(int, IAIMPString*) override { return E_NOTIMPL; }
    HRESULT WINAPI Insert2(int, TChar*, int) override { return E_NOTIMPL; }
    HRESULT WINAPI Replace(IAIMPString*, IAIMPString*, int) override { return E_NOTIMPL; }
    HRESULT WINAPI Replace2(TChar*, int, TChar*, int, int) override { return E_NOTIMPL; }
    HRESULT WINAPI SubString(int, int, IAIMPString**) override { return E_NOTIMPL; }
};

class Nucleo : public IAIMPCore {
    LONG ref_ = 1;
public:
    std::wstring perfil;
    IUnknown* extension = nullptr;
    HRESULT WINAPI QueryInterface(REFIID, void** o) override { *o = nullptr; return E_NOINTERFACE; }
    ULONG WINAPI AddRef() override { return ++ref_; }
    ULONG WINAPI Release() override { return --ref_; }
    HRESULT WINAPI CreateObject(REFIID iid, void** o) override {
        if (iid == IID_IAIMPString) { *o = static_cast<IAIMPString*>(new Cadena()); return S_OK; }
        return E_NOTIMPL;
    }
    HRESULT WINAPI GetPath(int, IAIMPString** v) override {
        auto* c = new Cadena();
        c->SetData(perfil.data(), (int)perfil.size());
        *v = c;
        return S_OK;
    }
    HRESULT WINAPI RegisterExtension(REFIID servicio, IUnknown* ext) override {
        if (servicio != IID_IAIMPServiceVisualizations) return E_FAIL;
        extension = ext;
        ext->AddRef();
        return S_OK;
    }
    HRESULT WINAPI RegisterService(IUnknown*) override { return E_NOTIMPL; }
    HRESULT WINAPI UnregisterExtension(IUnknown*) override { return E_NOTIMPL; }
};

static const int W = 640, H = 360;

struct Lienzo {
    HDC dc;
    HBITMAP bmp;
    unsigned* px;
    Lienzo() {
        BITMAPINFO bi{};
        bi.bmiHeader = {sizeof(BITMAPINFOHEADER), W, -H, 1, 32, BI_RGB};
        dc = CreateCompatibleDC(nullptr);
        bmp = CreateDIBSection(dc, &bi, DIB_RGB_COLORS, (void**)&px, nullptr, 0);
        SelectObject(dc, bmp);
    }
    std::vector<unsigned> copia() const { GdiFlush(); return std::vector<unsigned>(px, px + W * H); }
};

static void guardar_bmp(const std::wstring& ruta, const std::vector<unsigned>& p) {
    BITMAPFILEHEADER fh{0x4D42};
    BITMAPINFOHEADER ih{sizeof ih, W, -H, 1, 32, BI_RGB};
    fh.bfOffBits = sizeof fh + sizeof ih;
    fh.bfSize = fh.bfOffBits + W * H * 4;
    FILE* f = _wfopen(ruta.c_str(), L"wb");
    if (!f) return;
    fwrite(&fh, sizeof fh, 1, f);
    fwrite(&ih, sizeof ih, 1, f);
    fwrite(p.data(), 4, p.size(), f);
    fclose(f);
}

static double fraccion_no_negra(const std::vector<unsigned>& p) {
    size_t n = 0;
    for (unsigned c : p) if ((c & 0xFFFFFF) > 0x101010) n++;
    return (double)n / p.size();
}

static double diferencia(const std::vector<unsigned>& a, const std::vector<unsigned>& b) {
    double s = 0;
    for (size_t i = 0; i < a.size(); i++)
        for (int k = 0; k < 24; k += 8) s += std::abs((int)((a[i] >> k) & 255) - (int)((b[i] >> k) & 255));
    return s / (a.size() * 3.0 * 255.0);
}

// ---- Señales de prueba ----
struct Opciones {
    double bpm = 120;       // bombo + hi-hat a este tempo
    bool tono = false;      // tono fijo sin ritmo (para medir estabilidad)
    bool continuo = false;  // capturas contiguas (irreal); por defecto se toman del "tiempo real" como AIMP
    int fps = 60;           // ritmo de Draw
    double segundos = 10;   // duración de la ronda 1
    double volumen = 1.0;   // escala de la señal (imitar el volumen de AIMP)
};
static Opciones g_op;

static double ruido(long long n) {   // ruido determinista en [-1, 1]
    unsigned long long x = (unsigned long long)n * 6364136223846793005ULL + 1442695040888963407ULL;
    x ^= x >> 33; x *= 0xff51afd7ed558ccdULL; x ^= x >> 33;
    return (double)(x & 0xFFFFFF) / 8388607.5 - 1.0;
}

static double senal(double t) {
    const double PI = 3.14159265358979;
    if (g_op.tono) return 0.4 * sin(2 * PI * 440 * t) + 0.2 * sin(2 * PI * 880 * t);
    double beat = 60.0 / g_op.bpm;
    double tb = fmod(t, beat);                  // tiempo desde el último bombo
    double te = fmod(t, beat / 2);              // tiempo desde la última corchea
    double bombo = 0.9 * sin(2 * PI * (50 + 80 * exp(-tb / 0.02)) * tb) * exp(-tb / 0.12);
    double hihat = 0.15 * ruido((long long)(t * 44100)) * exp(-te / 0.03);
    double colchon = 0.05 * sin(2 * PI * 220 * t);
    return bombo + hihat + colchon;
}

static void audio(TAIMPVisualData& d, double t0) {
    memset(&d, 0, sizeof d);
    float pico = 0;
    for (int i = 0; i < AIMP_VISUAL_WAVEFORM_MAX; i++) {
        double v = g_op.volumen * senal(t0 + i / 44100.0);
        d.WaveForm[0][i] = (float)v;
        d.WaveForm[1][i] = (float)(v * 0.9);
        pico = (std::max)(pico, (float)fabs(v));
    }
    d.Peaks[0] = d.Peaks[1] = pico;
}

int wmain(int argc, wchar_t** argv) {
    setvbuf(stdout, nullptr, _IONBF, 0);
    if (argc < 4) {
        printf("uso: simulador <dll> <perfil> <salida> [--bpm N] [--tono] [--continuo] [--fps N] [--segundos S] [--volumen V]\n");
        return 2;
    }
    for (int i = 4; i < argc; i++) {
        std::wstring a = argv[i];
        auto num = [&](double& v) { if (i + 1 < argc) v = _wtof(argv[++i]); };
        double x;
        if (a == L"--bpm") num(g_op.bpm);
        else if (a == L"--tono") g_op.tono = true;
        else if (a == L"--continuo") g_op.continuo = true;
        else if (a == L"--fps") { x = 60; num(x); g_op.fps = (std::max)(1, (int)x); }
        else if (a == L"--segundos") num(g_op.segundos);
        else if (a == L"--volumen") num(g_op.volumen);
    }
    printf("Senal: %s | Draw a %d/s | capturas %s | %.0f s\n", g_op.tono ? "tono fijo" : "bombo+hihat",
           g_op.fps, g_op.continuo ? "contiguas" : "en tiempo real (con huecos, como AIMP)", g_op.segundos);
    std::wstring salida = argv[3];
    if (salida.back() != L'\\') salida += L'\\';

    HMODULE m = LoadLibraryW(argv[1]);
    if (!m) { printf("FALLO: no carga el DLL (%lu)\n", GetLastError()); return 1; }
    auto get = (TAIMPPluginGetHeaderProc)GetProcAddress(m, "AIMPPluginGetHeader");
    if (!get) { printf("FALLO: no exporta AIMPPluginGetHeader\n"); return 1; }
    IAIMPPlugin* plugin = nullptr;
    get(&plugin);
    wprintf(L"Plugin: %s | categoria %lu\n", plugin->InfoGet(AIMP_PLUGIN_INFO_NAME), plugin->InfoGetCategories());

    Nucleo core;
    core.perfil = argv[2];
    if (FAILED(plugin->Initialize(&core)) || !core.extension) { printf("FALLO: no registro la visualizacion\n"); return 1; }
    IAIMPExtensionEmbeddedVisualization* vis = nullptr;
    if (FAILED(core.extension->QueryInterface(IID_IAIMPExtensionEmbeddedVisualization, (void**)&vis))) {
        printf("FALLO: QueryInterface\n"); return 1;
    }
    IAIMPString* nombre = nullptr;
    vis->GetName(&nombre);
    wprintf(L"Visualizacion: %s | flags %d\n", nombre->GetData(), vis->GetFlags());
    nombre->Release();

    Lienzo lz;
    int resultado = 0;
    for (int ronda = 1; ronda <= 2; ronda++) {
        vis->Initialize(W, H);
        std::vector<unsigned> a, b;
        int cuadros = ronda == 1 ? (int)(g_op.segundos * g_op.fps) : 2 * g_op.fps;
        // AIMP dibuja desde su propio hilo: lo imitamos, a ritmo fijo.
        std::thread hilo([&] {
            TAIMPVisualData d;
            LARGE_INTEGER fq, t0, t;
            QueryPerformanceFrequency(&fq);
            QueryPerformanceCounter(&t0);
            timeBeginPeriod(1);
            for (int f = 0; f < cuadros; f++) {
                QueryPerformanceCounter(&t);
                double ahora = (double)(t.QuadPart - t0.QuadPart) / fq.QuadPart;
                // Como AIMP: la captura es "lo que suena ahora"; entre Draws quedan huecos.
                audio(d, g_op.continuo ? f * AIMP_VISUAL_WAVEFORM_MAX / 44100.0 : ahora);
                vis->Draw(lz.dc, &d);
                if (f == g_op.fps) vis->Click(10, 10, AIMP_VISUAL_CLICK_BUTTON_MIDDLE);
                if (f == cuadros / 3 || f == 2 * cuadros / 3) vis->Click(10, 10, AIMP_VISUAL_CLICK_BUTTON_LEFT);
                if (f == cuadros / 2) a = lz.copia();
                if (f == cuadros - 1) b = lz.copia();
                double siguiente = (f + 1) / (double)g_op.fps;
                QueryPerformanceCounter(&t);
                double resta = siguiente - (double)(t.QuadPart - t0.QuadPart) / fq.QuadPart;
                if (resta > 0) Sleep((DWORD)(resta * 1000));
            }
            timeEndPeriod(1);
        });
        hilo.join();
        vis->Finalize();
        guardar_bmp(salida + L"ronda" + std::to_wstring(ronda) + L"_a.bmp", a);
        guardar_bmp(salida + L"ronda" + std::to_wstring(ronda) + L"_b.bmp", b);
        double fa = fraccion_no_negra(a), fb = fraccion_no_negra(b), df = diferencia(a, b);
        printf("Ronda %d: pixeles con imagen %.1f%% / %.1f%% | cambio entre capturas %.3f\n", ronda, fa * 100, fb * 100, df);
        if (fb < 0.05 || df < 0.01) { printf("  -> SOSPECHOSO: imagen negra o congelada\n"); resultado = 1; }
    }
    vis->Release();
    core.extension->Release();
    plugin->Finalize();
    plugin->Release();
    printf(resultado ? "RESULTADO: revisar\n" : "RESULTADO: OK\n");
    return resultado;
}
