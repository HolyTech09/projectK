#include "letras_red.h"
#include <windows.h>
#include <winhttp.h>
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cwctype>
#include <fstream>
#include <functional>
#include <sstream>
#include "ajustes.h"

// ---------------------------------------------------------------------------
// JSON mínimo (solo lo que devuelve LRCLIB).
// ---------------------------------------------------------------------------
namespace {

struct Valor {
    enum Tipo { NULO, BOOL, NUM, TEXTO, LISTA, OBJETO } tipo = NULO;
    bool b = false;
    double n = 0;
    std::string s;
    std::vector<Valor> lista;
    std::vector<std::pair<std::string, Valor>> obj;
    const Valor* campo(const char* k) const {
        for (auto& p : obj) if (p.first == k) return &p.second;
        return nullptr;
    }
    std::string texto(const char* k) const { const Valor* v = campo(k); return v && v->tipo == TEXTO ? v->s : ""; }
    double numero(const char* k) const { const Valor* v = campo(k); return v && v->tipo == NUM ? v->n : 0; }
    bool verdad(const char* k) const { const Valor* v = campo(k); return v && v->tipo == BOOL && v->b; }
};

class Lector {
public:
    explicit Lector(const std::string& t) : t_(t) {}
    bool leer(Valor& v, int prof = 0) {
        if (prof > 32) return false;
        espacios();
        if (i_ >= t_.size()) return false;
        char c = t_[i_];
        if (c == '{') {
            v.tipo = Valor::OBJETO;
            i_++;
            espacios();
            if (i_ < t_.size() && t_[i_] == '}') { i_++; return true; }
            while (true) {
                espacios();
                std::string k;
                if (!cadena(k)) return false;
                espacios();
                if (i_ >= t_.size() || t_[i_] != ':') return false;
                i_++;
                Valor x;
                if (!leer(x, prof + 1)) return false;
                v.obj.emplace_back(std::move(k), std::move(x));
                espacios();
                if (i_ < t_.size() && t_[i_] == ',') { i_++; continue; }
                if (i_ < t_.size() && t_[i_] == '}') { i_++; return true; }
                return false;
            }
        }
        if (c == '[') {
            v.tipo = Valor::LISTA;
            i_++;
            espacios();
            if (i_ < t_.size() && t_[i_] == ']') { i_++; return true; }
            while (true) {
                Valor x;
                if (!leer(x, prof + 1)) return false;
                v.lista.push_back(std::move(x));
                espacios();
                if (i_ < t_.size() && t_[i_] == ',') { i_++; continue; }
                if (i_ < t_.size() && t_[i_] == ']') { i_++; return true; }
                return false;
            }
        }
        if (c == '"') { v.tipo = Valor::TEXTO; return cadena(v.s); }
        if (t_.compare(i_, 4, "true") == 0) { v.tipo = Valor::BOOL; v.b = true; i_ += 4; return true; }
        if (t_.compare(i_, 5, "false") == 0) { v.tipo = Valor::BOOL; i_ += 5; return true; }
        if (t_.compare(i_, 4, "null") == 0) { i_ += 4; return true; }
        char* fin = nullptr;
        v.n = strtod(t_.c_str() + i_, &fin);
        if (fin == t_.c_str() + i_) return false;
        v.tipo = Valor::NUM;
        i_ = fin - t_.c_str();
        return true;
    }

private:
    void espacios() { while (i_ < t_.size() && (unsigned char)t_[i_] <= ' ') i_++; }
    static void utf8(std::string& o, unsigned cp) {
        if (cp < 0x80) o += (char)cp;
        else if (cp < 0x800) { o += (char)(0xC0 | (cp >> 6)); o += (char)(0x80 | (cp & 0x3F)); }
        else if (cp < 0x10000) { o += (char)(0xE0 | (cp >> 12)); o += (char)(0x80 | ((cp >> 6) & 0x3F)); o += (char)(0x80 | (cp & 0x3F)); }
        else { o += (char)(0xF0 | (cp >> 18)); o += (char)(0x80 | ((cp >> 12) & 0x3F)); o += (char)(0x80 | ((cp >> 6) & 0x3F)); o += (char)(0x80 | (cp & 0x3F)); }
    }
    bool hex4(unsigned& cp) {
        if (i_ + 4 > t_.size()) return false;
        cp = (unsigned)strtoul(t_.substr(i_, 4).c_str(), nullptr, 16);
        i_ += 4;
        return true;
    }
    bool cadena(std::string& o) {
        if (i_ >= t_.size() || t_[i_] != '"') return false;
        i_++;
        while (i_ < t_.size()) {
            char c = t_[i_++];
            if (c == '"') return true;
            if (c != '\\') { o += c; continue; }
            if (i_ >= t_.size()) return false;
            char e = t_[i_++];
            switch (e) {
            case 'n': o += '\n'; break;
            case 't': o += '\t'; break;
            case 'r': o += '\r'; break;
            case 'b': case 'f': break;
            case 'u': {
                unsigned cp = 0;
                if (!hex4(cp)) return false;
                if (cp >= 0xD800 && cp < 0xDC00 && i_ + 6 <= t_.size() && t_[i_] == '\\' && t_[i_ + 1] == 'u') {
                    i_ += 2;
                    unsigned lo = 0;
                    if (!hex4(lo)) return false;
                    cp = 0x10000 + ((cp - 0xD800) << 10) + (lo - 0xDC00);
                }
                utf8(o, cp);
                break;
            }
            default: o += e;
            }
        }
        return false;
    }
    const std::string& t_;
    size_t i_ = 0;
};

// ---------------------------------------------------------------------------
// HTTP con WinHTTP. Tiempos cortos: si LRCLIB no responde, mejor decir "sin red" que esperar.
// ---------------------------------------------------------------------------
std::string codificar_url(const std::wstring& w) {
    std::string u = a_utf8(w), o;
    char b[4];
    for (unsigned char c : u) {
        if (isalnum(c) || c == '-' || c == '_' || c == '.' || c == '~') o += (char)c;
        else { snprintf(b, sizeof b, "%%%02X", c); o += b; }
    }
    return o;
}

// Devuelve el código HTTP (200, 404...) o -1 si no hubo conexión.
int pedir(const std::string& ruta, std::string& cuerpo) {
    cuerpo.clear();
    int codigo = -1;
    HINTERNET s = WinHttpOpen(L"projectK/1.0 (https://github.com/HolyTech09/projectK)", WINHTTP_ACCESS_TYPE_AUTOMATIC_PROXY,
                              WINHTTP_NO_PROXY_NAME, WINHTTP_NO_PROXY_BYPASS, 0);
    if (!s) return -1;
    WinHttpSetTimeouts(s, 5000, 5000, 8000, 8000);
    HINTERNET c = WinHttpConnect(s, L"lrclib.net", INTERNET_DEFAULT_HTTPS_PORT, 0);
    std::wstring wruta = de_utf8(ruta);
    HINTERNET r = c ? WinHttpOpenRequest(c, L"GET", wruta.c_str(), nullptr, WINHTTP_NO_REFERER, WINHTTP_DEFAULT_ACCEPT_TYPES,
                                         WINHTTP_FLAG_SECURE)
                    : nullptr;
    if (r && WinHttpSendRequest(r, WINHTTP_NO_ADDITIONAL_HEADERS, 0, WINHTTP_NO_REQUEST_DATA, 0, 0, 0) &&
        WinHttpReceiveResponse(r, nullptr)) {
        DWORD st = 0, tam = sizeof st;
        WinHttpQueryHeaders(r, WINHTTP_QUERY_STATUS_CODE | WINHTTP_QUERY_FLAG_NUMBER, WINHTTP_HEADER_NAME_BY_INDEX, &st, &tam,
                            WINHTTP_NO_HEADER_INDEX);
        codigo = (int)st;
        DWORD hay = 0;
        while (WinHttpQueryDataAvailable(r, &hay) && hay > 0 && cuerpo.size() < 4 * 1024 * 1024) {
            std::string trozo(hay, '\0');
            DWORD leidos = 0;
            if (!WinHttpReadData(r, trozo.data(), hay, &leidos) || leidos == 0) break;
            cuerpo.append(trozo.data(), leidos);
        }
    }
    if (r) WinHttpCloseHandle(r);
    if (c) WinHttpCloseHandle(c);
    WinHttpCloseHandle(s);
    return codigo;
}

std::wstring minusculas(std::wstring s) {
    std::transform(s.begin(), s.end(), s.begin(), [](wchar_t c) { return (wchar_t)towlower(c); });
    return s;
}

std::wstring recortar(const std::wstring& s) {
    size_t a = s.find_first_not_of(L" \t\r\n-_.");
    if (a == std::wstring::npos) return {};
    size_t b = s.find_last_not_of(L" \t\r\n-_.");
    return s.substr(a, b - a + 1);
}

// Quita "(Official Video)", "[HD]", "(Remastered 2004)"... para una búsqueda más suelta.
std::wstring sin_parentesis(const std::wstring& s) {
    std::wstring o;
    int prof = 0;
    for (wchar_t c : s) {
        if (c == L'(' || c == L'[' || c == L'{') prof++;
        else if ((c == L')' || c == L']' || c == L'}') && prof > 0) prof--;
        else if (prof == 0) o += c;
    }
    return recortar(o);
}

// Emojis y adornos (🌴, ✨, ★...) que algunos ponen en el nombre del archivo.
bool es_adorno(wchar_t c) {
    return (c >= 0xD800 && c <= 0xDFFF) || (c >= 0x2190 && c <= 0x2BFF) || c == 0xFEFF || c == 0x200D ||
           c == 0xFE0F || c == L'~' || c == L'|' || c == L'♪' || c == L'♫';
}

bool tiene_basura(const std::wstring& contenido);

// Limpia un título o nombre de archivo: quita adornos, "(Official Video)", "[LETRA]", "(MP3_160K)",
// "ft. Fulano" y palabras sueltas al final como "HD" o "Lyrics". Deja "(Salsa Version)" y similares.
std::wstring limpiar_titulo(const std::wstring& s) {
    std::wstring a;
    for (wchar_t c : s) a += es_adorno(c) ? L' ' : c;
    // Grupos entre paréntesis/corchetes con basura.
    std::wstring o;
    for (size_t i = 0; i < a.size(); i++) {
        wchar_t c = a[i];
        if (c == L'(' || c == L'[' || c == L'{') {
            wchar_t cierre = c == L'(' ? L')' : c == L'[' ? L']' : L'}';
            size_t f = a.find(cierre, i + 1);
            if (f != std::wstring::npos && tiene_basura(a.substr(i + 1, f - i - 1))) {
                o += L' ';
                i = f;
                continue;
            }
            // Sin cerrar ("Afuera (Cover Audio"): si lo que sigue es basura, se corta ahí.
            if (f == std::wstring::npos && tiene_basura(a.substr(i + 1))) break;
        }
        o += c;
    }
    // "ft. Fulano", "feat. Fulano" fuera de paréntesis: hasta el siguiente " - " o el final
    // ("KSHMR ft. Sonu Nigam - Underwater" -> "KSHMR - Underwater").
    std::wstring m = minusculas(o);
    for (const wchar_t* f : {L" ft. ", L" ft ", L" feat. ", L" feat ", L" featuring "}) {
        size_t p = m.find(f);
        if (p == std::wstring::npos) continue;
        size_t fin = m.find(L" - ", p);
        o = o.substr(0, p) + (fin == std::wstring::npos ? L"" : o.substr(fin));
        m = minusculas(o);
    }
    // Palabras de basura al final: "HD", "HQ", "Lyrics", "Letra", "Official Video"...
    static const wchar_t* finales[] = {L"hd", L"hq", L"lyrics", L"lyric", L"letra", L"official", L"oficial",
                                       L"video", L"audio", L"sound", L"mp3"};
    for (bool cambio = true; cambio;) {
        cambio = false;
        o = recortar(o);
        m = minusculas(o);
        for (const wchar_t* f : finales) {
            size_t n = wcslen(f);
            if (m.size() > n + 1 && m.compare(m.size() - n, n, f) == 0 && !iswalnum(m[m.size() - n - 1])) {
                o = o.substr(0, o.size() - n);
                cambio = true;
                break;
            }
        }
    }
    // Espacios repetidos.
    std::wstring r;
    for (wchar_t c : o) if (!(c == L' ' && !r.empty() && r.back() == L' ')) r += c;
    return recortar(r);
}

// Artista para buscar: el primero de "A; A; A" o "A; B", sin "ft. Fulano". Vacío si la etiqueta
// no sirve ("Intérprete desconocido", "18 Pista 18", "Unknown Artist").
std::wstring limpiar_artista(const std::wstring& s) {
    std::wstring a = s.substr(0, s.find(L';'));
    a = limpiar_titulo(a);
    std::wstring m = minusculas(a);
    if (m.find(L"desconocido") != std::wstring::npos || m.find(L"unknown") != std::wstring::npos ||
        m.find(L"pista") != std::wstring::npos || m.find(L"track") != std::wstring::npos ||
        m == L"various artists" || m == L"varios artistas" || m == L"artista")
        return {};
    bool solo_numeros = true;
    for (wchar_t c : a) if (!iswdigit(c) && c != L' ') solo_numeros = false;
    return solo_numeros ? std::wstring() : a;
}

// Para comparar nombres: minúsculas, sin acentos, solo letras y números separados por un espacio.
std::wstring normalizar(const std::wstring& s, bool quitar_parentesis = true) {
    static const std::wstring con = L"áàäâãéèëêíìïîóòöôõúùüûñç", sin = L"aaaaaeeeeiiiiooooouuuunc";
    std::wstring r;
    for (wchar_t c : minusculas(quitar_parentesis ? sin_parentesis(s) : s)) {
        size_t p = con.find(c);
        if (p != std::wstring::npos) c = sin[p];
        if (iswalnum(c)) r += c;
        else if (!r.empty() && r.back() != L' ') r += L' ';
    }
    while (!r.empty() && r.back() == L' ') r.pop_back();
    return r;
}

// ¿Lo que va entre paréntesis es basura? ("Official Video", "LETRA", "MP3_160K", "feat. Fulano"...)
bool tiene_basura(const std::wstring& contenido) {
    static const std::wstring palabras = L" official oficial video videoclip audio lyric lyrics letra hd hq "
        L"sound mp3 160k 320k kbps cover visualizer remaster remastered feat ft featuring ncs ";
    std::wstring n = normalizar(contenido);
    for (wchar_t& c : n) if (c == L'_') c = L' ';
    std::wistringstream in(n);
    std::wstring w;
    while (in >> w) {
        if (palabras.find(L" " + w + L" ") != std::wstring::npos) return true;
        if (w.rfind(L"mp3", 0) == 0) return true;   // "mp3_160k" llega como "mp3 160k" o pegado
    }
    return false;
}

// ¿Es el mismo título? Iguales, o uno contiene al otro y el corto es al menos la mitad del largo
// ("El Ratico" ~ "Juanes - El Ratico"; "A Ti" no ~ "Junto a Ti").
bool titulo_parecido(const std::wstring& a, const std::wstring& b) {
    std::wstring x = normalizar(a), y = normalizar(b);
    if (x.empty() || y.empty()) return false;
    if (x.size() > y.size()) std::swap(x, y);
    return (L" " + y + L" ").find(L" " + x + L" ") != std::wstring::npos && x.size() * 2 >= y.size();
}

// ¿Es el mismo artista? Uno contiene al otro, o comparten una palabra que no sea genérica.
bool artista_parecido(const std::wstring& a, const std::wstring& b) {
    std::wstring x = normalizar(a), y = normalizar(b);
    if (x.size() < 2 || y.size() < 2) return false;
    if ((L" " + y + L" ").find(L" " + x + L" ") != std::wstring::npos ||
        (L" " + x + L" ").find(L" " + y + L" ") != std::wstring::npos)
        return true;
    static const std::wstring genericas = L" conjunto orquesta sonora banda grupo trio band with feat the los las and ";
    std::wistringstream px(x);
    std::wstring w;
    while (px >> w) {
        if (w.size() < 4 || genericas.find(L" " + w + L" ") != std::wstring::npos) continue;
        if ((L" " + y + L" ").find(L" " + w + L" ") != std::wstring::npos) return true;
    }
    return false;
}

std::string hoy() {
    SYSTEMTIME st;
    GetLocalTime(&st);
    char b[16];
    snprintf(b, sizeof b, "%04u-%02u-%02u", st.wYear, st.wMonth, st.wDay);
    return b;
}

long long dias_desde(const std::string& f) {
    SYSTEMTIME st{}, ahora;
    if (sscanf_s(f.c_str(), "%4hu-%2hu-%2hu", &st.wYear, &st.wMonth, &st.wDay) != 3) return 9999;
    GetLocalTime(&ahora);
    FILETIME a, b;
    if (!SystemTimeToFileTime(&st, &a) || !SystemTimeToFileTime(&ahora, &b)) return 9999;
    auto u = [](FILETIME f) { return ((ULONGLONG)f.dwHighDateTime << 32) | f.dwLowDateTime; };
    return (long long)((u(b) - u(a)) / 864000000000ULL);
}

// ---------------------------------------------------------------------------
// Caché: un archivo por canción. Primera línea: "#projectK tipo fecha".
// ---------------------------------------------------------------------------
std::wstring archivo_cache(const std::wstring& carpeta, const std::wstring& artista, const std::wstring& titulo, double dur) {
    std::string k = a_utf8(minusculas(artista) + L"|" + minusculas(titulo) + L"|" + std::to_wstring((int)std::lround(dur)));
    unsigned long long h = 1469598103934665603ULL;   // FNV-1a
    for (unsigned char c : k) { h ^= c; h *= 1099511628211ULL; }
    wchar_t n[32];
    swprintf(n, 32, L"%016llx.txt", h);
    return carpeta + n;
}

bool leer_cache(const std::wstring& archivo, Letra& l) {
    std::ifstream f(archivo, std::ios::binary);
    if (!f) return false;
    std::string cab;
    std::getline(f, cab);
    std::stringstream ss;
    ss << f.rdbuf();
    std::string cuerpo = ss.str();
    char tipo[32] = {}, fecha[16] = {};
    if (sscanf_s(cab.c_str(), "#projectK %31s %15s", tipo, (unsigned)sizeof tipo, fecha, (unsigned)sizeof fecha) < 1) return false;
    std::string t = tipo;
    if (t == "nohay") {
        if (dias_desde(fecha) >= 7) return false;   // reintentar: a lo mejor ya la subió alguien
        l.tipo = Letra::NO_HAY;
    } else if (t == "instrumental") {
        l.tipo = Letra::INSTRUMENTAL;
    } else if (t == "sincronizada") {
        l.tipo = Letra::SINCRONIZADA;
        l.lineas = leer_lrc(cuerpo);
    } else if (t == "plana") {
        l.tipo = Letra::PLANA;
        std::istringstream lin(cuerpo);
        std::string x;
        while (std::getline(lin, x)) {
            if (!x.empty() && x.back() == '\r') x.pop_back();
            l.lineas.emplace_back(0.0, de_utf8(x));
        }
    } else {
        return false;
    }
    l.de_donde = L"caché";
    return true;
}

void escribir_cache(const std::wstring& archivo, const char* tipo, const std::string& cuerpo) {
    std::ofstream f(archivo, std::ios::binary | std::ios::trunc);
    if (!f) return;
    f << "#projectK " << tipo << " " << hoy() << "\n" << cuerpo;
}

// Tiempos de las primeras líneas con texto de una letra LRC (la "huella" de esa sincronización).
std::vector<double> huella(const std::string& lrc) {
    std::vector<double> h;
    for (const auto& p : leer_lrc(lrc)) {
        if (p.second.empty()) continue;
        h.push_back(p.first);
        if (h.size() == 4) break;
    }
    return h;
}

// Elige el mejor resultado: con tiempos antes que sin tiempos, y de la grabación correcta.
// En LRCLIB la misma canción suele estar subida varias veces por distintas personas, con tiempos
// que difieren uno o dos segundos, y a veces con la duración de otra versión (salsa vs. balada).
// Se agrupan las copias casi idénticas y gana el grupo cuya duración típica cuadra con la canción;
// dentro de él, la copia con más gemelas: así una copia mal sincronizada no pasa.
thread_local std::string t_diag;   // ver diagnostico_letra()
thread_local std::string t_busqueda;   // con qué artista/título se buscó

// acepta: filtro opcional (búsquedas sueltas: que artista y título se parezcan a los nuestros).
using Filtro = std::function<bool(const Valor&)>;

const Valor* elegir(const Valor& lista, double duracion, double tolerancia, const Filtro& acepta = nullptr,
                    int* gemelas = nullptr) {
    if (gemelas) *gemelas = 0;
    std::vector<const Valor*> sincs;
    std::vector<std::vector<double>> huellas;
    for (const Valor& v : lista.lista) {
        if (v.tipo != Valor::OBJETO || v.texto("syncedLyrics").empty()) continue;
        if (duracion > 0 && std::fabs(v.numero("duration") - duracion) > std::min(tolerancia, 3.0)) continue;
        if (acepta && !acepta(v)) continue;
        std::vector<double> h = huella(v.texto("syncedLyrics"));
        if (h.size() < 2) continue;
        sincs.push_back(&v);
        huellas.push_back(std::move(h));
    }
    if (sincs.size() >= 2) {
        // Dos copias son "gemelas" si sus primeras líneas difieren en promedio menos de 0.35 s.
        auto parecidas = [](const std::vector<double>& a, const std::vector<double>& b) {
            size_t n = std::min(a.size(), b.size());
            double d = 0;
            for (size_t k = 0; k < n; k++) d += std::fabs(a[k] - b[k]);
            return n > 0 && d / n < 0.35;
        };
        // Familia de cada copia: todas sus gemelas en TODA la lista (no solo en la ventana de
        // duración). La mediana de duración de la familia dice a qué grabación pertenecen esos
        // tiempos: p. ej. la versión salsa (312 s) y la balada (305 s) de la misma canción tienen
        // la misma letra con otros tiempos, y hay copias de la balada subidas con duración 310.
        std::vector<std::vector<double>> todas;   // huellas de todas las copias sincronizadas
        std::vector<double> durs;
        for (const Valor& v : lista.lista) {
            if (v.tipo != Valor::OBJETO || v.texto("syncedLyrics").empty()) continue;
            std::vector<double> h = huella(v.texto("syncedLyrics"));
            if (h.size() < 2) continue;
            todas.push_back(std::move(h));
            durs.push_back(v.numero("duration"));
        }
        std::vector<double> dif_familia(sincs.size(), 0);
        std::vector<int> votos(sincs.size(), 0);
        for (size_t i = 0; i < sincs.size(); i++) {
            std::vector<double> fam;
            for (size_t j = 0; j < todas.size(); j++)
                if (parecidas(huellas[i], todas[j])) fam.push_back(durs[j]);
            std::sort(fam.begin(), fam.end());
            double mediana = fam.empty() ? sincs[i]->numero("duration")
                : (fam.size() % 2 ? fam[fam.size() / 2] : (fam[fam.size() / 2 - 1] + fam[fam.size() / 2]) / 2);
            dif_familia[i] = duracion > 0 ? std::fabs(mediana - duracion) : 0;
            if (fam.size() <= 1) dif_familia[i] += 3;   // una copia sola, sin gemelas: poco confiable
            for (size_t j = 0; j < sincs.size(); j++)
                if (j != i && parecidas(huellas[i], huellas[j])) votos[i]++;
        }
        // Primero, la familia cuya duración típica se parece más a la canción; entre las que quedan
        // a menos de 1 s de la mejor, la que tiene más gemelas; empate: duración propia más parecida.
        double mejor_fam = *std::min_element(dif_familia.begin(), dif_familia.end());
        const Valor* mejor = nullptr;
        size_t im = 0;
        double mejor_puntos = 1e18;
        for (size_t i = 0; i < sincs.size(); i++) {
            if (dif_familia[i] > mejor_fam + 1.0) continue;
            double puntos = -100.0 * votos[i] + (duracion > 0 ? std::fabs(sincs[i]->numero("duration") - duracion) : 0);
            if (puntos < mejor_puntos) { mejor_puntos = puntos; mejor = sincs[i]; im = i; }
        }
        // Diagnóstico: la otra familia más cercana (con tiempos distintos a la elegida).
        double otra = -1;
        for (size_t i = 0; i < sincs.size(); i++)
            if (!parecidas(huellas[i], huellas[im]) && (otra < 0 || dif_familia[i] < otra)) otra = dif_familia[i];
        char b[160];
        sprintf_s(b, "copias=%zu gemelas=%d dif_familia=%.1f otra_familia=%.1f", sincs.size(), votos[im], dif_familia[im], otra);
        if (gemelas) *gemelas = votos[im];
        t_diag += b;
        return mejor;
    }
    t_diag += sincs.size() == 1 ? "copias=1" : "copias=0";
    const Valor* mejor = nullptr;
    double mejor_puntos = 1e18;
    for (const Valor& v : lista.lista) {
        if (v.tipo != Valor::OBJETO) continue;
        bool sinc = !v.texto("syncedLyrics").empty();
        bool plana = !v.texto("plainLyrics").empty();
        if (!sinc && !plana && !v.verdad("instrumental")) continue;
        if (acepta && !acepta(v)) continue;
        double dif = 0;
        if (duracion > 0) {
            dif = std::fabs(v.numero("duration") - duracion);
            if (dif > tolerancia) continue;
        }
        double puntos = dif + (sinc ? 0 : 100);   // prefiere sincronizada aunque dure 1-2 s distinto
        if (puntos < mejor_puntos) { mejor_puntos = puntos; mejor = &v; }
    }
    return mejor;
}

bool convertir(const Valor& v, Letra& l, const std::wstring& cache) {
    std::string sinc = v.texto("syncedLyrics"), plana = v.texto("plainLyrics");
    if (!sinc.empty()) {
        l.lineas = leer_lrc(sinc);
        if (!l.lineas.empty()) {
            l.tipo = Letra::SINCRONIZADA;
            escribir_cache(cache, "sincronizada", sinc);
            return true;
        }
    }
    if (!plana.empty()) {
        l.tipo = Letra::PLANA;
        std::istringstream lin(plana);
        std::string x;
        while (std::getline(lin, x)) l.lineas.emplace_back(0.0, de_utf8(x));
        escribir_cache(cache, "plana", plana);
        return true;
    }
    if (v.verdad("instrumental")) {
        l.tipo = Letra::INSTRUMENTAL;
        escribir_cache(cache, "instrumental", "");
        return true;
    }
    return false;
}

}  // namespace

// ---------------------------------------------------------------------------

std::vector<std::pair<double, std::wstring>> leer_lrc(const std::string& utf8) {
    std::vector<std::pair<double, std::wstring>> r;
    double offset = 0;
    std::istringstream in(utf8);
    std::string linea;
    while (std::getline(in, linea)) {
        if (!linea.empty() && linea.back() == '\r') linea.pop_back();
        std::vector<double> tiempos;
        size_t i = 0;
        while (i < linea.size() && linea[i] == '[') {
            size_t f = linea.find(']', i);
            if (f == std::string::npos) break;
            std::string et = linea.substr(i + 1, f - i - 1);
            int mm = 0;
            double ss = 0;
            if (et.compare(0, 7, "offset:") == 0) offset = atof(et.c_str() + 7) / 1000.0;
            else if (sscanf_s(et.c_str(), "%d:%lf", &mm, &ss) == 2) tiempos.push_back(mm * 60 + ss);
            i = f + 1;
        }
        if (tiempos.empty()) continue;
        std::wstring texto = de_utf8(linea.substr(i));
        while (!texto.empty() && texto.front() == L' ') texto.erase(texto.begin());
        for (double t : tiempos) r.emplace_back(t, texto);
    }
    // [offset:+500] adelanta la letra medio segundo (convención LRC).
    for (auto& p : r) p.first = std::max(0.0, p.first - offset);
    std::stable_sort(r.begin(), r.end(), [](const auto& a, const auto& b) { return a.first < b.first; });
    return r;
}

void adivinar_de_archivo(const std::wstring& archivo, std::wstring& artista, std::wstring& titulo) {
    std::wstring n = archivo;
    size_t b = n.find_last_of(L"\\/");
    if (b != std::wstring::npos) n = n.substr(b + 1);
    size_t p = n.find_last_of(L'.');
    if (p != std::wstring::npos && n.size() - p <= 5) n = n.substr(0, p);
    std::replace(n.begin(), n.end(), L'_', L' ');
    // Los adornos separan partes: "🌴 TÍTULO 🌴 ARTISTA (MP3_160K)" -> "TÍTULO - ARTISTA".
    std::wstring sep;
    for (wchar_t c : n) {
        if (es_adorno(c)) { if (sep.empty() || sep.back() != L'\x1F') sep += L'\x1F'; }
        else sep += c;
    }
    n.clear();
    for (wchar_t c : sep) n += c == L'\x1F' ? std::wstring(L" - ") : std::wstring(1, c);
    // "Caifanes   Afuera": dos o más espacios separan artista y título (si no hay guion).
    if (n.find(L'-') == std::wstring::npos) {
        size_t e = n.find(L"  ");
        if (e != std::wstring::npos) {
            size_t f = n.find_first_not_of(L' ', e);
            if (f != std::wstring::npos) n = n.substr(0, e) + L" - " + n.substr(f);
        }
    }
    n = limpiar_titulo(n);
    // Quitar número de pista al inicio: "03 - ", "03. ", "03 ".
    size_t k = 0;
    while (k < n.size() && iswdigit(n[k])) k++;
    if (k > 0 && k <= 3 && k < n.size() && (n[k] == L' ' || n[k] == L'.' || n[k] == L'-')) n = recortar(n.substr(k));
    size_t g = n.find(L" - "), largo = 3;
    if (g == std::wstring::npos) {   // "Deep Purple-Burn", "EL CONDUCTOR-ANIVAL VELASQUEZ"
        g = n.find(L'-');
        largo = 1;
        if (g == std::wstring::npos || g == 0 || g + largo >= n.size()) { artista.clear(); titulo = recortar(n); return; }
    }
    artista = recortar(n.substr(0, g));
    titulo = recortar(n.substr(g + largo));
}

Letra buscar_letra(const Cancion& c, const std::wstring& carpeta_cache, bool ignorar_cache, bool solo_cache) {
    Letra l;
    t_diag.clear();
    t_busqueda.clear();
    std::wstring artista = limpiar_artista(recortar(c.artista)), titulo = limpiar_titulo(recortar(c.titulo));
    // Etiquetas malas: sin título, o título que es el nombre del archivo ("Pista 01", "Track 5").
    std::wstring art_arch, tit_arch;
    if (!c.archivo.empty()) adivinar_de_archivo(c.archivo, art_arch, tit_arch);
    std::wstring tl = minusculas(titulo);
    if (titulo.empty() || tl.rfind(L"pista", 0) == 0 || tl.rfind(L"track", 0) == 0) {
        titulo = tit_arch;
        if (artista.empty()) artista = art_arch;
    } else if (artista.empty() && titulo.find(L" - ") != std::wstring::npos) {
        // Título con forma "Artista - Título" y sin artista (la etiqueta es el nombre del archivo).
        size_t g = titulo.find(L" - ");
        artista = recortar(titulo.substr(0, g));
        titulo = recortar(titulo.substr(g + 3));
    }
    // Sin artista y el título de la etiqueta es el nombre del archivo: mejor lo que se sacó del nombre.
    if (artista.empty() && !art_arch.empty() && normalizar(titulo) == normalizar(art_arch + L" " + tit_arch)) titulo = tit_arch;
    if (artista.empty()) artista = art_arch;
    t_busqueda = a_utf8(L" [" + artista + L" | " + titulo + L" | archivo: " + art_arch + L" | " + tit_arch + L"]");
    if (titulo.empty()) { l.tipo = Letra::NO_HAY; return l; }

    // Versión instrumental (lo dice el título o el nombre del archivo): no hay letra que buscar.
    {
        std::wstring nombre = c.archivo.substr(c.archivo.find_last_of(L"\\/") + 1);
        std::wstring todo = L" " + normalizar(c.titulo, false) + L" " + normalizar(nombre, false) + L" ";
        if (todo.find(L" instrumental ") != std::wstring::npos || todo.find(L" karaoke ") != std::wstring::npos) {
            t_diag = "nombre=instrumental";
            l.tipo = Letra::INSTRUMENTAL;
            l.de_donde = L"nombre del archivo";
            return l;
        }
    }

    CreateDirectoryW(carpeta_cache.c_str(), nullptr);
    std::wstring cache = archivo_cache(carpeta_cache, artista, titulo, c.duracion);
    if (!ignorar_cache && leer_cache(cache, l)) return l;
    if (solo_cache) return Letra();

    l.de_donde = L"LRCLIB";
    bool hubo_red = false, sin_red = false, error_servidor = false;
    std::string cuerpo;
    auto obtener = [&](const std::string& ruta, Valor& v) -> bool {
        int st = pedir(ruta, cuerpo);
        if (st < 0) { sin_red = true; return false; }
        hubo_red = true;
        if (st != 200 && st != 404) error_servidor = true;   // 429 (muchas peticiones), 5xx...
        if (st != 200) return false;
        Lector lec(cuerpo);
        return lec.leer(v);
    };

    // Sin artista casi no se arriesga: buscar solo por título trae canciones distintas con el mismo
    // nombre (p. ej. "Ana María" de otro cantante). Solo se acepta si el título es el mismo, la
    // duración cuadra y al menos 3 copias subidas por distintas personas tienen los mismos tiempos.
    if (artista.empty()) {
        Valor v;
        if (c.duracion > 0 && obtener("/api/search?track_name=" + codificar_url(sin_parentesis(titulo)), v) && v.tipo == Valor::LISTA) {
            t_diag = "sin artista ";
            Filtro mismo_titulo = [&](const Valor& r) { return titulo_parecido(titulo, de_utf8(r.texto("trackName"))); };
            int gemelas = 0;
            const Valor* m = elegir(v, c.duracion, 2, mismo_titulo, &gemelas);
            if (m && gemelas >= 2 && convertir(*m, l, cache)) return l;
        }
        t_diag = "sin artista";
        if (!hubo_red || error_servidor) { l.tipo = Letra::SIN_RED; return l; }
        l.tipo = Letra::NO_HAY;
        escribir_cache(cache, "nohay", "");
        return l;
    }

    // 1) Búsqueda por artista + título: trae todas las copias y se elige por consenso.
    if (!artista.empty()) {
        Valor v;
        if (obtener("/api/search?track_name=" + codificar_url(titulo) + "&artist_name=" + codificar_url(artista), v) &&
            v.tipo == Valor::LISTA) {
            t_diag = "paso=1 ";
            const Valor* m = elegir(v, c.duracion, 5);
            if (m && convertir(*m, l, cache)) return l;
        }
        if (sin_red && !hubo_red) { l.tipo = Letra::SIN_RED; return l; }
    }
    // 2) Exacta: artista + título (+ álbum y duración si se saben).
    if (!artista.empty()) {
        std::string ruta = "/api/get?artist_name=" + codificar_url(artista) + "&track_name=" + codificar_url(titulo);
        if (!c.album.empty()) ruta += "&album_name=" + codificar_url(c.album);
        if (c.duracion > 0) ruta += "&duration=" + std::to_string((int)std::lround(c.duracion));
        Valor v;
        t_diag = "paso=2 exacta";
        if (obtener(ruta, v) && v.tipo == Valor::OBJETO && convertir(v, l, cache)) return l;
    }
    // 3) Búsquedas, cada vez más sueltas. La duración decide entre los resultados, y además el
    //    artista y el título del resultado tienen que parecerse a los nuestros (en cualquier orden:
    //    hay archivos "Título - Artista"). Si no, mejor "no hay letra" que la letra de otra canción.
    Filtro parecido = [&](const Valor& v) {
        std::wstring ra = de_utf8(v.texto("artistName")), rt = de_utf8(v.texto("trackName"));
        auto par = [&](const std::wstring& a, const std::wstring& t) {
            if (a.empty() || t.empty()) return false;
            return (artista_parecido(a, ra) && titulo_parecido(t, rt)) || (artista_parecido(t, ra) && titulo_parecido(a, rt));
        };
        return par(artista, titulo) || par(art_arch, tit_arch);
    };
    struct Intento { std::string ruta; double tolerancia; };
    std::vector<Intento> intentos;
    std::wstring tit2 = sin_parentesis(titulo);
    if (!artista.empty()) {
        if (tit2 != titulo && !tit2.empty())
            intentos.push_back({"/api/search?track_name=" + codificar_url(tit2) + "&artist_name=" + codificar_url(artista), 5});
        intentos.push_back({"/api/search?q=" + codificar_url(artista + L" " + (tit2.empty() ? titulo : tit2)), 4});
    }
    // Solo el título: aquí la duración es la que filtra (sin duración no se arriesga).
    if (c.duracion > 0) intentos.push_back({"/api/search?track_name=" + codificar_url(tit2.empty() ? titulo : tit2), 2});
    if (c.duracion > 0 && !tit_arch.empty() &&
        (minusculas(tit_arch) != minusculas(titulo) || minusculas(art_arch) != minusculas(artista)))
        intentos.push_back({"/api/search?q=" + codificar_url(sin_parentesis(art_arch + L" " + tit_arch)), 3});

    for (const Intento& in : intentos) {
        Valor v;
        if (!obtener(in.ruta, v) || v.tipo != Valor::LISTA) {
            if (sin_red && !hubo_red) break;   // sin internet: no tiene caso seguir
            continue;
        }
        t_diag = "paso=3 suelta " + std::to_string(&in - intentos.data() + 1) + " ";
        const Valor* m = elegir(v, c.duracion, in.tolerancia, parecido);
        if (m && convertir(*m, l, cache)) return l;
        // En la búsqueda solo por título, un artista que no se parece (etiqueta mala, o el grupo
        // cambió de nombre: Panda -> PXNDX) se perdona si el título es el mismo, la duración
        // cuadra y al menos 3 copias tienen los mismos tiempos.
        if (in.ruta.find("track_name=") != std::string::npos && in.ruta.find("artist_name=") == std::string::npos) {
            Filtro mismo_titulo = [&](const Valor& r) {
                std::wstring rt = de_utf8(r.texto("trackName"));
                return titulo_parecido(titulo, rt) || titulo_parecido(tit_arch, rt);
            };
            int gemelas = 0;
            t_diag = "paso=3 consenso ";
            m = elegir(v, c.duracion, in.tolerancia, mismo_titulo, &gemelas);
            if (m && gemelas >= 2 && convertir(*m, l, cache)) return l;
        }
    }
    t_diag.clear();
    // Sin red, o el servidor falló en algún intento: no se guarda "no hay" (se vuelve a buscar).
    if (!hubo_red || error_servidor) { l.tipo = Letra::SIN_RED; return l; }
    l.tipo = Letra::NO_HAY;
    escribir_cache(cache, "nohay", "");
    return l;
}

std::wstring letra_como_texto(const Letra& l) {
    std::wstring t;
    wchar_t b[32];
    // Adorno: en la intro (si la voz tarda en entrar) y en las partes sin voz (líneas vacías del
    // LRC) se ve "♪ ♪ ♪" en vez de un hueco, así la caja de AIMP siempre marca algo al tiempo.
    if (l.tipo == Letra::SINCRONIZADA && !l.lineas.empty() && l.lineas.front().first > 4) t += L"[00:00.00]♪ ♪ ♪\r\n";
    for (const auto& p : l.lineas) {
        if (l.tipo == Letra::SINCRONIZADA) {
            int cs = (int)std::lround(p.first * 100);
            swprintf(b, 32, L"[%02d:%02d.%02d]", cs / 6000, (cs / 100) % 60, cs % 100);
            t += b;
        }
        t += (p.second.empty() && l.tipo == Letra::SINCRONIZADA) ? L"♪ ♪ ♪" : p.second;
        t += L"\r\n";
    }
    return t;
}

std::string diagnostico_letra() { return t_diag + t_busqueda; }
