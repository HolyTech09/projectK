// Plugin de visualización para AIMP basado en projectM, con protección contra crashes.
#include <windows.h>
#include <string>
#include "apiPlugin.h"
#include "apiCore.h"
#include "apiObjects.h"
#include "apiVisuals.h"
#include "motor.h"
#include "ajustes.h"
#include "letras.h"

static IAIMPCore* g_core = nullptr;

static std::wstring carpeta_de_este_dll() {
    HMODULE m = nullptr;
    GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT,
                       (LPCWSTR)&carpeta_de_este_dll, &m);
    wchar_t buf[MAX_PATH * 2];
    DWORD n = GetModuleFileNameW(m, buf, (DWORD)(sizeof buf / sizeof buf[0]));
    std::wstring r(buf, n);
    return r.substr(0, r.find_last_of(L'\\') + 1);
}

static std::wstring carpeta_perfil_aimp() {
    IAIMPString* s = nullptr;
    std::wstring r;
    if (g_core && SUCCEEDED(g_core->GetPath(AIMP_CORE_PATH_PROFILE, &s)) && s) {
        r.assign(s->GetData(), s->GetLength());
        s->Release();
    }
    if (r.empty()) {
        wchar_t buf[MAX_PATH];
        GetEnvironmentVariableW(L"APPDATA", buf, MAX_PATH);
        r = std::wstring(buf) + L"\\AIMP\\";
    }
    if (r.back() != L'\\') r += L'\\';
    return r;
}

// ---------------------------------------------------------------------------

class Visualizacion : public IAIMPExtensionEmbeddedVisualization {
public:
    Visualizacion() { motor_.configurar(carpeta_de_este_dll(), carpeta_perfil_aimp() + L"aimp_projectK\\"); }

    // IUnknown
    HRESULT WINAPI QueryInterface(REFIID riid, void** obj) override {
        if (!obj) return E_POINTER;
        if (riid == IID_IUnknown || riid == IID_IAIMPExtensionEmbeddedVisualization) {
            *obj = static_cast<IAIMPExtensionEmbeddedVisualization*>(this);
            AddRef();
            return S_OK;
        }
        *obj = nullptr;
        return E_NOINTERFACE;
    }
    ULONG WINAPI AddRef() override { return InterlockedIncrement(&ref_); }
    ULONG WINAPI Release() override {
        LONG r = InterlockedDecrement(&ref_);
        if (r == 0) delete this;
        return r;
    }

    // IAIMPExtensionEmbeddedVisualization
    int WINAPI GetFlags() override { return AIMP_VISUAL_FLAGS_RQD_DATA_WAVEFORM; }
    HRESULT WINAPI GetMaxDisplaySize(int*, int*) override { return E_FAIL; }   // sin límite
    HRESULT WINAPI GetName(IAIMPString** s) override {
        if (!g_core || FAILED(g_core->CreateObject(IID_IAIMPString, (void**)s)) || !*s) return E_FAIL;
        static wchar_t nombre[] = L"projectK";
        (*s)->SetData(nombre, (int)wcslen(nombre));
        return S_OK;
    }
    HRESULT WINAPI Initialize(int w, int h) override { w_ = w; h_ = h; return S_OK; }
    void WINAPI Finalize() override { motor_.finalizar(); }
    void WINAPI Click(int x, int y, int boton) override { motor_.click(x, y, boton); }
    void WINAPI Draw(HCANVAS canvas, PAIMPVisualData datos) override { motor_.dibujar(canvas, w_, h_, datos); }
    void WINAPI Resize(int w, int h) override { w_ = w; h_ = h; }

private:
    virtual ~Visualizacion() = default;
    LONG ref_ = 1;
    int w_ = 0, h_ = 0;
    Motor motor_;
};

// ---------------------------------------------------------------------------

class Plugin : public IAIMPPlugin {
public:
    HRESULT WINAPI QueryInterface(REFIID riid, void** obj) override {
        if (!obj) return E_POINTER;
        if (riid == IID_IUnknown) { *obj = this; AddRef(); return S_OK; }
        *obj = nullptr;
        return E_NOINTERFACE;
    }
    ULONG WINAPI AddRef() override { return InterlockedIncrement(&ref_); }
    ULONG WINAPI Release() override {
        LONG r = InterlockedDecrement(&ref_);
        if (r == 0) delete this;
        return r;
    }

    TChar* WINAPI InfoGet(int indice) override {
        switch (indice) {
        case AIMP_PLUGIN_INFO_NAME:              return (TChar*)L"projectK";
        case AIMP_PLUGIN_INFO_AUTHOR:            return (TChar*)L"ProgramasHechosPorMi";
        case AIMP_PLUGIN_INFO_SHORT_DESCRIPTION: return (TChar*)L"Visualizaciones MilkDrop que no tumban AIMP";
        case AIMP_PLUGIN_INFO_FULL_DESCRIPTION:
            return (TChar*)L"Visualizaciones projectM. Si un preset truena, se salta, se anota en la lista negra y la "
                           L"visualización sigue. Clic: siguiente. Shift+clic: anterior. Ctrl+clic: descartar preset. "
                           L"Clic central: mostrar nombre.";
        }
        return (TChar*)L"";
    }
    LongWord WINAPI InfoGetCategories() override { return AIMP_PLUGIN_CATEGORY_VISUALS; }

    HRESULT WINAPI Initialize(IAIMPCore* core) override {
        g_core = core;
        g_core->AddRef();
        Visualizacion* v = new Visualizacion();
        HRESULT hr = g_core->RegisterExtension(IID_IAIMPServiceVisualizations, v);
        v->Release();   // AIMP guarda su propia referencia
        bitacora("Plugin cargado por AIMP (registro 0x%08lX)", (unsigned long)hr);
        anotar_version_aimp();
        letras::iniciar(g_core, carpeta_perfil_aimp() + L"aimp_projectK\\");   // ventanita de letras (no afecta al visual)
        return hr;
    }
    HRESULT WINAPI Finalize() override {
        bitacora("Plugin descargado por AIMP");
        letras::finalizar();
        if (g_core) { g_core->Release(); g_core = nullptr; }
        return S_OK;
    }
    void WINAPI SystemNotification(int, IUnknown*) override {}

private:
    // Deja en la bitácora con qué versión de AIMP se cargó: si una versión nueva de AIMP rompe
    // algo, se ve de inmediato desde cuál empezó.
    static void anotar_version_aimp() {
        IAIMPServiceVersionInfo* vi = nullptr;
        if (!g_core || FAILED(g_core->QueryInterface(IID_IAIMPServiceVersionInfo, (void**)&vi)) || !vi) {
            bitacora("Versión de AIMP: desconocida (sin IAIMPServiceVersionInfo)");
            return;
        }
        std::string texto;
        IAIMPString* s = nullptr;
        if (SUCCEEDED(vi->FormatInfo(&s)) && s) {
            texto = a_utf8(std::wstring(s->GetData(), s->GetLength()));
            s->Release();
        }
        bitacora("Versión de AIMP: %s (id %d, compilación %d)", texto.empty() ? "?" : texto.c_str(),
                 vi->GetVersionID(), vi->GetBuildNumber());
        vi->Release();
    }

    LONG ref_ = 1;
};

extern "C" HRESULT WINAPI AIMPPluginGetHeader(IAIMPPlugin** header) {
    if (!header) return E_POINTER;
    *header = new Plugin();
    return S_OK;
}
