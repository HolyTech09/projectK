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
        else if (k == "max_crashes")          a.max_crashes = std::max(1, (int)d);
        else if (k == "audio_delay_ms")       a.audio_delay_ms = std::clamp((int)d, 0, 400);
        else if (k == "debug_audio")          a.debug_audio = std::clamp((int)d, 0, 2);
    }
    return a;
}

// ---------------- Lista negra ----------------

void ListaNegra::abrir(const std::wstring& archivo) {
    std::lock_guard<std::mutex> g(mtx_);
    archivo_ = archivo;
    nombres_.clear();
    std::ifstream f(archivo);
    std::string linea;
    while (std::getline(f, linea)) {
        // Formato: nombre.milk<TAB>motivo
        size_t t = linea.find('\t');
        std::string n = recortar(t == std::string::npos ? linea : linea.substr(0, t));
        if (!n.empty() && n[0] != '#') nombres_.insert(nombre_preset(n));
    }
}

bool ListaNegra::contiene(const std::string& preset) const {
    std::lock_guard<std::mutex> g(mtx_);
    return nombres_.count(nombre_preset(preset)) > 0;
}

void ListaNegra::agregar(const std::string& preset, const char* motivo) {
    std::lock_guard<std::mutex> g(mtx_);
    std::string n = nombre_preset(preset);
    if (!nombres_.insert(n).second) return;
    std::ofstream f(archivo_, std::ios::app);
    std::string m = motivo ? motivo : "";
    std::replace(m.begin(), m.end(), '\n', ' ');
    f << n << '\t' << m << '\n';
}

size_t ListaNegra::tamano() const {
    std::lock_guard<std::mutex> g(mtx_);
    return nombres_.size();
}

// ---------------- Bitácora ----------------

static std::wstring g_bitacora;
static std::mutex g_bitacora_mtx;

void bitacora_abrir(const std::wstring& archivo) {
    std::lock_guard<std::mutex> g(g_bitacora_mtx);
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
    std::lock_guard<std::mutex> g(g_bitacora_mtx);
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
