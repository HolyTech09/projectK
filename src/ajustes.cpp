#include "ajustes.h"
#include <windows.h>
#include <fstream>
#include <sstream>
#include <algorithm>
#include <cstdarg>
#include <cstdio>
#include <ctime>

std::string a_utf8(const std::wstring& w) {
    if (w.empty()) return {};
    int n = WideCharToMultiByte(CP_UTF8, 0, w.c_str(), (int)w.size(), nullptr, 0, nullptr, nullptr);
    std::string s(n, '\0');
    WideCharToMultiByte(CP_UTF8, 0, w.c_str(), (int)w.size(), s.data(), n, nullptr, nullptr);
    return s;
}

std::wstring de_utf8(const std::string& s) {
    if (s.empty()) return {};
    int n = MultiByteToWideChar(CP_UTF8, 0, s.c_str(), (int)s.size(), nullptr, 0);
    std::wstring w(n, L'\0');
    MultiByteToWideChar(CP_UTF8, 0, s.c_str(), (int)s.size(), w.data(), n);
    return w;
}

std::string nombre_preset(const std::string& ruta) {
    size_t p = ruta.find_last_of("/\\");
    std::string n = (p == std::string::npos) ? ruta : ruta.substr(p + 1);
    std::transform(n.begin(), n.end(), n.begin(), [](unsigned char c) { return (char)std::tolower(c); });
    return n;
}

static std::string recortar(const std::string& s) {
    size_t a = s.find_first_not_of(" \t\r\n");
    if (a == std::string::npos) return {};
    size_t b = s.find_last_not_of(" \t\r\n");
    return s.substr(a, b - a + 1);
}

Ajustes Ajustes::leer(const std::wstring& archivo) {
    Ajustes a;
    std::ifstream f(archivo);
    std::string linea;
    while (std::getline(f, linea)) {
        linea = recortar(linea);
        if (linea.empty() || linea[0] == '#') continue;
        size_t eq = linea.find('=');
        if (eq == std::string::npos) continue;
        std::string k = recortar(linea.substr(0, eq));
        std::string v = recortar(linea.substr(eq + 1));
        double d = atof(v.c_str());
        if      (k == "max_resolution")       a.max_resolution = (int)d;
        else if (k == "title_autohide_delay") a.title_autohide_delay = d;
        else if (k == "presets_clasicos")     a.presets_clasicos = d != 0;
        else if (k == "presets_propios")      a.presets_propios = d != 0;
        else if (k == "title_on_change")      a.title_on_change = d != 0;
        else if (k == "title_scaling")        a.title_scaling = std::clamp(d, 0.5, 3.0);
        else if (k == "beat_sensitivity")     a.beat_sensitivity = std::clamp(d, 0.0, 4.0);
        else if (k == "mesh_width")           a.mesh_width = std::clamp((int)d, 8, 300);
        else if (k == "mesh_height")          a.mesh_height = std::clamp((int)d, 8, 300);
        else if (k == "preset_duration")      a.preset_duration = d;
        else if (k == "softcut_duration")     a.softcut_duration = d;
        else if (k == "aspectCorrection")     a.aspectCorrection = d != 0;
        else if (k == "hardcut_duration")     a.hardcut_duration = d;
        else if (k == "hardcut_sensitivity")  a.hardcut_sensitivity = d;
        else if (k == "hardcut")              a.hardcut = d != 0;
        else if (k == "shuffle")              a.shuffle = d != 0;
        else if (k == "fps_max")              a.fps_max = std::max(0, (int)d);
        else if (k == "gdi")                  a.gdi = d != 0;
        else if (k == "icono")                a.icono = de_utf8(v);
        else if (k == "max_crashes")          a.max_crashes = std::max(1, (int)d);
        else if (k == "audio_delay_ms")       a.audio_delay_ms = std::clamp((int)d, 0, 400);
        else if (k == "debug_audio")          a.debug_audio = std::clamp((int)d, 0, 2);
    }
    return a;
}

// ---------------- Lista negra ----------------

std::string clave_preset(const std::string& ruta) {
    std::string k = ruta;
    std::transform(k.begin(), k.end(), k.begin(), [](unsigned char c) { return c == '/' ? '\\' : (char)std::tolower(c); });
    return k;
}

static bool tiene_carpeta(const std::string& s) { return s.find_first_of("/\\") != std::string::npos; }

static void quitar_bom(std::string& s) {
    if (s.size() >= 3 && (unsigned char)s[0] == 0xEF && (unsigned char)s[1] == 0xBB && (unsigned char)s[2] == 0xBF)
        s.erase(0, 3);
}

// Días desde 1601 (para la caducidad de las sospechas). "AAAA-MM-DD" -> días; -1 si no es fecha.
static long long dia_de(const std::string& f) {
    SYSTEMTIME st{};
    if (sscanf_s(f.c_str(), "%4hu-%2hu-%2hu", &st.wYear, &st.wMonth, &st.wDay) != 3) return -1;
    FILETIME ft;
    if (!SystemTimeToFileTime(&st, &ft)) return -1;
    return (long long)((((ULONGLONG)ft.dwHighDateTime << 32) | ft.dwLowDateTime) / 864000000000ULL);
}

static std::string hoy() {
    SYSTEMTIME st;
    GetLocalTime(&st);
    char b[16];
    snprintf(b, sizeof b, "%04u-%02u-%02u", st.wYear, st.wMonth, st.wDay);
    return b;
}

static std::string limpiar_motivo(const char* motivo) {
    std::string m = motivo ? motivo : "";
    std::replace(m.begin(), m.end(), '\n', ' ');
    std::replace(m.begin(), m.end(), '\t', ' ');
    return m;
}

void ListaNegra::abrir(const std::wstring& archivo, const std::wstring& archivo_sospechas) {
    std::lock_guard<std::timed_mutex> g(mtx_);
    archivo_ = archivo;
    archivo_sospechas_ = archivo_sospechas;
    rutas_.clear();
    nombres_.clear();
    sospechas_.clear();
    std::string linea;
    {
        // Formato: ruta_o_nombre.milk<TAB>motivo
        std::ifstream f(archivo);
        bool primera = true;
        while (std::getline(f, linea)) {
            if (primera) { quitar_bom(linea); primera = false; }   // el Bloc de notas guarda con BOM
            size_t t = linea.find('\t');
            std::string n = recortar(t == std::string::npos ? linea : linea.substr(0, t));
            if (n.empty() || n[0] == '#') continue;
            if (tiene_carpeta(n)) rutas_.insert(clave_preset(n));
            else nombres_.insert(nombre_preset(n));
        }
    }
    if (!archivo_sospechas_.empty()) {
        // Formato: ruta<TAB>AAAA-MM-DD<TAB>motivo (una línea por falla; se cuentan las recientes).
        const long long limite = dia_de(hoy()) - DIAS_SOSPECHA;
        std::ifstream f(archivo_sospechas_);
        bool primera = true;
        while (std::getline(f, linea)) {
            if (primera) { quitar_bom(linea); primera = false; }
            size_t t = linea.find('\t');
            std::string n = recortar(t == std::string::npos ? linea : linea.substr(0, t));
            if (n.empty() || n[0] == '#') continue;
            long long d = t == std::string::npos ? -1 : dia_de(linea.substr(t + 1, 10));
            if (d >= 0 && d < limite) continue;   // sospecha vieja: ya no cuenta
            sospechas_[clave_preset(n)]++;
        }
    }
}

#define CANDADO(m, si_no)                                                          \
    std::unique_lock<std::timed_mutex> g(m, std::chrono::milliseconds(250));       \
    if (!g.owns_lock()) return si_no

bool ListaNegra::contiene(const std::string& preset) const {
    CANDADO(mtx_, false);
    return rutas_.count(clave_preset(preset)) > 0 || nombres_.count(nombre_preset(preset)) > 0;
}

void ListaNegra::agregar_sin_candado(const std::string& clave, const char* motivo) {
    if (!rutas_.insert(clave).second) return;
    std::ofstream f(archivo_, std::ios::app);
    f << clave << '\t' << limpiar_motivo(motivo) << '\n';
}

void ListaNegra::agregar(const std::string& preset, const char* motivo) {
    if (preset.empty()) return;
    CANDADO(mtx_, );
    agregar_sin_candado(clave_preset(preset), motivo);
}

int ListaNegra::sospechar(const std::string& preset, const char* motivo, int para_vetar) {
    if (preset.empty()) return 0;
    CANDADO(mtx_, 0);
    std::string k = clave_preset(preset);
    if (rutas_.count(k) || nombres_.count(nombre_preset(k))) return std::max(para_vetar, 1);   // ya vetado
    int n = ++sospechas_[k];
    if (!archivo_sospechas_.empty()) {
        std::ofstream f(archivo_sospechas_, std::ios::app);
        f << k << '\t' << hoy() << '\t' << limpiar_motivo(motivo) << '\n';
    }
    if (n >= para_vetar) agregar_sin_candado(k, motivo);
    return n;
}

size_t ListaNegra::tamano() const {
    CANDADO(mtx_, 0);
    return rutas_.size() + nombres_.size();
}

// ---------------- Bitácora ----------------

static std::wstring g_bitacora;
static std::timed_mutex g_bitacora_mtx;

void bitacora_abrir(const std::wstring& archivo) {
    CANDADO(g_bitacora_mtx, );
    g_bitacora = archivo;
    // Que no crezca sin fin: si pasa de 1 MB, se empieza de nuevo.
    WIN32_FILE_ATTRIBUTE_DATA d{};
    if (GetFileAttributesExW(archivo.c_str(), GetFileExInfoStandard, &d) && d.nFileSizeLow > 1024 * 1024)
        DeleteFileW(archivo.c_str());
}

void bitacora(const char* fmt, ...) {
    char buf[1024];
    va_list ap;
    va_start(ap, fmt);
    vsnprintf(buf, sizeof buf, fmt, ap);
    va_end(ap);
    CANDADO(g_bitacora_mtx, );
    if (g_bitacora.empty()) return;
    FILE* f = nullptr;
    if (_wfopen_s(&f, g_bitacora.c_str(), L"a") != 0 || !f) return;
    time_t t = time(nullptr);
    tm lt{};
    localtime_s(&lt, &t);
    char ts[32];
    strftime(ts, sizeof ts, "%Y-%m-%d %H:%M:%S", &lt);
    fprintf(f, "%s  %s\n", ts, buf);
    fclose(f);
}
