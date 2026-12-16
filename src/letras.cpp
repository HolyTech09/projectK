// Proveedor de letras LRCLIB para la caja de letras de AIMP (ver letras.h).
#include "letras.h"
#include <windows.h>
#include <string>
#include "apiCore.h"
#include "apiObjects.h"
#include "apiFileManager.h"
#include "apiLyrics.h"
#include "letras_red.h"
#include "ajustes.h"

namespace {

// ---------------------------------------------------------------------------
// Protección SEH (sin objetos con destructor dentro del __try).
// ---------------------------------------------------------------------------
typedef void (*Funcion)(void*);
int filtro(EXCEPTION_POINTERS* ep, unsigned long* salida) {
    *salida = ep->ExceptionRecord->ExceptionCode;
    return *salida == EXCEPTION_STACK_OVERFLOW ? EXCEPTION_CONTINUE_SEARCH : EXCEPTION_EXECUTE_HANDLER;
}
bool protegido(Funcion f, void* ctx, unsigned long* codigo) {
    __try {
        f(ctx);
        return true;
    } __except (filtro(GetExceptionInformation(), codigo)) {
        return false;
    }
}
template <class F> bool proteger(F& f, unsigned long* codigo) {
    return protegido([](void* p) {
        try { (*(F*)p)(); } catch (...) { RaiseException(0xE0000001, 0, 0, nullptr); }
    }, &f, codigo);
}

IAIMPCore* g_core = nullptr;
IUnknown* g_proveedor = nullptr;
std::wstring g_cache;
DWORD g_hilo_aimp = 0;

const char* nombre_tipo(Letra::Tipo t) {
    static const char* n[] = {"nada", "buscando", "sincronizada", "sin tiempos", "instrumental", "no hay", "sin red"};
    return n[t];
}

std::wstring texto_aimp(IAIMPPropertyList* p, int id) {
    IAIMPString* s = nullptr;
    std::wstring r;
    if (SUCCEEDED(p->GetValueAsObject(id, IID_IAIMPString, (void**)&s)) && s) {
        r.assign(s->GetData(), s->GetLength());
        s->Release();
    }
    return r;
}

// Búsqueda en segundo plano (solo si AIMP pidiera la letra desde su hilo principal): llena la
// caché para la siguiente vez. El hilo mantiene cargado el DLL hasta terminar.
struct Fondo { Cancion c; std::wstring cache; HMODULE modulo; };
DWORD WINAPI hilo_busqueda(void* p) {
    Fondo* f = (Fondo*)p;
    HMODULE m = f->modulo;
    unsigned long codigo = 0;
    auto buscar = [&] {
        Letra l = buscar_letra(f->c, f->cache);
        bitacora("Letras (segundo plano): %s - %s: %s", a_utf8(f->c.artista).c_str(), a_utf8(f->c.titulo).c_str(), nombre_tipo(l.tipo));
        delete f;
    };
    if (!proteger(buscar, &codigo)) bitacora("Letras: falla 0x%08lX buscando en segundo plano (se ignora)", codigo);
    FreeLibraryAndExitThread(m, 0);
}

class Proveedor : public IAIMPExtensionLyricsProvider {
public:
    HRESULT WINAPI QueryInterface(REFIID riid, void** obj) override {
        if (!obj) return E_POINTER;
        if (riid == IID_IUnknown || riid == IID_IAIMPExtensionLyricsProvider) {
            *obj = static_cast<IAIMPExtensionLyricsProvider*>(this);
            AddRef();
            return S_OK;
        }
        *obj = nullptr;
        return E_NOINTERFACE;
    }
    ULONG WINAPI AddRef() override { return InterlockedIncrement(&ref_); }
    ULONG WINAPI Release() override { LONG r = InterlockedDecrement(&ref_); if (r == 0) delete this; return r; }
    LongWord WINAPI GetCategory() override { return AIMP_LYRICS_PROVIDER_CATEGORY_INTERNET; }

    HRESULT WINAPI Get(IAIMPTaskOwner* owner, IAIMPFileInfo* info, LongWord flags, IAIMPLyrics* lyrics) override {
        if (!info || !lyrics) return E_INVALIDARG;
        HRESULT hr = E_FAIL;
        unsigned long codigo = 0;
        auto f = [&] { hr = obtener(owner, info, flags, lyrics); };
        if (!proteger(f, &codigo)) {
            bitacora("Letras: falla 0x%08lX al dar la letra a AIMP (se contesta \"no hay\")", codigo);
            hr = E_FAIL;
        }
        return hr;
    }

private:
    HRESULT obtener(IAIMPTaskOwner* owner, IAIMPFileInfo* info, LongWord flags, IAIMPLyrics* lyrics) {
        Cancion c;
        c.artista = texto_aimp(info, AIMP_FILEINFO_PROPID_ARTIST);
        c.titulo = texto_aimp(info, AIMP_FILEINFO_PROPID_TITLE);
        c.album = texto_aimp(info, AIMP_FILEINFO_PROPID_ALBUM);
        c.archivo = texto_aimp(info, AIMP_FILEINFO_PROPID_FILENAME);
        info->GetValueAsFloat(AIMP_FILEINFO_PROPID_DURATION, &c.duracion);
        const bool ignorar_cache = (flags & AIMP_SERVICE_LYRICS_FLAGS_NOCACHE) != 0;

        Letra l;
        if (GetCurrentThreadId() == g_hilo_aimp) {
            // Hilo principal de AIMP: nunca esperar a la red aquí (regla #1).
            l = buscar_letra(c, g_cache, false, true);
            if (l.tipo == Letra::NADA) {
                HMODULE yo = nullptr;
                GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS, (LPCWSTR)&hilo_busqueda, &yo);
                Fondo* fo = new Fondo{c, g_cache, yo};
                HANDLE h = CreateThread(nullptr, 0, hilo_busqueda, fo, 0, nullptr);
                if (h) CloseHandle(h);
                else { delete fo; FreeLibrary(yo); }
                return E_PENDING;
            }
        } else {
            if (owner && owner->IsCanceled()) return E_ABORT;
            l = buscar_letra(c, g_cache, ignorar_cache);
        }
        bitacora("Letras: %s - %s (%.0f s): %s (%s)", a_utf8(c.artista).c_str(), a_utf8(c.titulo).c_str(), c.duracion,
                 nombre_tipo(l.tipo), a_utf8(l.de_donde).c_str());
        if (owner && owner->IsCanceled()) return E_ABORT;

        std::wstring texto;
        int formato = AIMP_LYRICS_FORMAT_TXT;
        if (l.tipo == Letra::SINCRONIZADA) { texto = letra_como_texto(l); formato = AIMP_LYRICS_FORMAT_LRC; }
        else if (l.tipo == Letra::PLANA) texto = letra_como_texto(l);
        else if (l.tipo == Letra::INSTRUMENTAL) texto = L"♪ Instrumental ♪";
        else return E_FAIL;   // no hay o sin red: AIMP prueba con sus otras fuentes y, si nada, lo dice en la caja

        IAIMPString* s = nullptr;
        if (FAILED(g_core->CreateObject(IID_IAIMPString, (void**)&s)) || !s) return E_FAIL;
        s->SetData((TChar*)texto.c_str(), (int)texto.size());
        HRESULT hr = lyrics->LoadFromString(s, formato);
        s->Release();
        if (SUCCEEDED(hr)) {
            lyrics->SetValueAsInt32(AIMP_LYRICS_PROPID_TYPE, formato == AIMP_LYRICS_FORMAT_LRC ? AIMP_LYRICS_TYPE_SYNCED : AIMP_LYRICS_TYPE_UNSYNCED);
            if (IAIMPString* app = nullptr; SUCCEEDED(g_core->CreateObject(IID_IAIMPString, (void**)&app)) && app) {
                app->SetData((TChar*)L"projectK (LRCLIB)", 17);
                lyrics->SetValueAsObject(AIMP_LYRICS_PROPID_APP, app);
                app->Release();
            }
        }
        return hr;
    }
    LONG ref_ = 1;
};

}  // namespace

namespace letras {

void iniciar(IAIMPCore* core, const std::wstring& carpeta_datos) {
    unsigned long codigo = 0;
    auto f = [&] {
        g_core = core;
        g_core->AddRef();
        g_hilo_aimp = GetCurrentThreadId();
        CreateDirectoryW(carpeta_datos.c_str(), nullptr);
        g_cache = carpeta_datos + L"letras\\";
        Proveedor* p = new Proveedor();
        HRESULT hr = g_core->RegisterExtension(IID_IAIMPServiceLyrics, static_cast<IAIMPExtensionLyricsProvider*>(p));
        if (SUCCEEDED(hr)) g_proveedor = p;
        else p->Release();
        bitacora("Letras: proveedor LRCLIB para la caja de letras de AIMP %s (0x%08lX)", SUCCEEDED(hr) ? "registrado" : "NO registrado",
                 (unsigned long)hr);
    };
    if (!proteger(f, &codigo)) bitacora("Letras: falla 0x%08lX al iniciar; letras apagadas", codigo);
}

void finalizar() {
    unsigned long codigo = 0;
    auto f = [&] {
        if (g_proveedor && g_core) g_core->UnregisterExtension(g_proveedor);
        if (g_proveedor) { g_proveedor->Release(); g_proveedor = nullptr; }
        if (g_core) { g_core->Release(); g_core = nullptr; }
    };
    if (!proteger(f, &codigo)) bitacora("Letras: falla 0x%08lX al cerrar (se ignora)", codigo);
}

}  // namespace letras
