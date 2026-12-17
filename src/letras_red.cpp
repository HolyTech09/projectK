#include "letras_red.h"
#include <windows.h>
#include <winhttp.h>
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cwctype>
#include <fstream>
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

const Valor* elegir(const Valor& lista, double duracion, double tolerancia) {
    std::vector<const Valor*> sincs;
    std::vector<std::vector<double>> huellas;
    for (const Valor& v : lista.lista) {
        if (v.tipo != Valor::OBJETO || v.texto("syncedLyrics").empty()) continue;
        if (duracion > 0 && std::fabs(v.numero("duration") - duracion) > std::min(tolerancia, 3.0)) continue;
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
    // Quitar número de pista al inicio: "03 - ", "03. ", "03 ".
    size_t k = 0;
    while (k < n.size() && iswdigit(n[k])) k++;
    if (k > 0 && k <= 3 && k < n.size() && (n[k] == L' ' || n[k] == L'.' || n[k] == L'-')) n = recortar(n.substr(k));
    size_t g = n.find(L" - ");
    if (g == std::wstring::npos) { artista.clear(); titulo = recortar(n); return; }
    artista = recortar(n.substr(0, g));
    titulo = recortar(n.substr(g + 3));
}

Letra buscar_letra(const Cancion& c, const std::wstring& carpeta_cache, bool ignorar_cache, bool solo_cache) {
    Letra l;
    t_diag.clear();
    std::wstring artista = recortar(c.artista), titulo = recortar(c.titulo);
    // Etiquetas malas: sin título, o título que es el nombre del archivo ("Pista 01", "Track 5").
    std::wstring art_arch, tit_arch;
    if (!c.archivo.empty()) adivinar_de_archivo(c.archivo, art_arch, tit_arch);
    std::wstring tl = minusculas(titulo);
    if (titulo.empty() || tl.rfind(L"pista", 0) == 0 || tl.rfind(L"track", 0) == 0) {
        titulo = tit_arch;
        if (artista.empty()) artista = art_arch;
    }
    if (artista.empty()) artista = art_arch;
    if (titulo.empty()) { l.tipo = Letra::NO_HAY; return l; }

    CreateDirectoryW(carpeta_cache.c_str(), nullptr);
    std::wstring cache = archivo_cache(carpeta_cache, artista, titulo, c.duracion);
    if (!ignorar_cache && leer_cache(cache, l)) return l;
    if (solo_cache) return Letra();

    l.de_donde = L"LRCLIB";
    bool hubo_red = false, sin_red = false;
    std::string cuerpo;
    auto obtener = [&](const std::string& ruta, Valor& v) -> bool {
        int st = pedir(ruta, cuerpo);
        if (st < 0) { sin_red = true; return false; }
        hubo_red = true;
        if (st != 200) return false;
        Lector lec(cuerpo);
        return lec.leer(v);
    };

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
    // 3) Búsquedas, cada vez más sueltas. La duración decide entre los resultados: así una canción
    //    con etiquetas malas igual encuentra su letra si el título se parece.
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
    if (c.duracion > 0 && !tit_arch.empty() && minusculas(tit_arch) != minusculas(titulo))
        intentos.push_back({"/api/search?q=" + codificar_url(sin_parentesis(art_arch + L" " + tit_arch)), 3});

    for (const Intento& in : intentos) {
        Valor v;
        if (!obtener(in.ruta, v) || v.tipo != Valor::LISTA) {
            if (sin_red && !hubo_red) break;   // sin internet: no tiene caso seguir
            continue;
        }
        t_diag = "paso=3 suelta " + std::to_string(&in - intentos.data() + 1) + " ";
        const Valor* m = elegir(v, c.duracion, in.tolerancia);
        if (m && convertir(*m, l, cache)) return l;
    }
    t_diag.clear();
    if (!hubo_red) { l.tipo = Letra::SIN_RED; return l; }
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

std::string diagnostico_letra() { return t_diag; }
