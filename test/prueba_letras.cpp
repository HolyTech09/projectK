// Prueba de la búsqueda de letras sin AIMP:
//   prueba_letras.exe "<artista>" "<título>" <duración_s> ["<archivo>"] [carpeta_caché]
// Por lotes (revisar una biblioteca completa):
//   prueba_letras.exe --lote <entrada.tsv> <salida.tsv> [carpeta_caché]
//   entrada: una canción por línea, UTF-8: ruta<TAB>artista<TAB>título<TAB>álbum<TAB>segundos
//   salida: ruta, artista, título, segundos, tipo, primera línea (s), diagnóstico de la elección
#include <windows.h>
#include <cstdio>
#include <fstream>
#include <string>
#include <vector>
#include "letras_red.h"
#include "ajustes.h"

static const char* tipos[] = {"NADA", "BUSCANDO", "SINCRONIZADA", "PLANA", "INSTRUMENTAL", "NO_HAY", "SIN_RED"};

static int lote(const wchar_t* entrada, const wchar_t* salida, const std::wstring& cache) {
    std::ifstream in(entrada, std::ios::binary);
    std::ofstream out(salida, std::ios::binary | std::ios::app);
    if (!in || !out) { printf("no pude abrir la entrada o la salida\n"); return 1; }
    std::string linea;
    int n = 0;
    while (std::getline(in, linea)) {
        if (!linea.empty() && linea.back() == '\r') linea.pop_back();
        if (linea.size() >= 3 && (unsigned char)linea[0] == 0xEF) linea = linea.substr(3);   // BOM
        std::vector<std::string> c;
        size_t i = 0, t;
        while ((t = linea.find('\t', i)) != std::string::npos) { c.push_back(linea.substr(i, t - i)); i = t + 1; }
        c.push_back(linea.substr(i));
        if (c.size() < 5) continue;
        Cancion can;
        can.archivo = de_utf8(c[0]);
        can.artista = de_utf8(c[1]);
        can.titulo = de_utf8(c[2]);
        can.album = de_utf8(c[3]);
        can.duracion = atof(c[4].c_str());
        Letra l = buscar_letra(can, cache, true);
        // LRCLIB limita a quien pide muy seguido (429): esperar y reintentar.
        for (int r = 0; r < 3 && l.tipo == Letra::SIN_RED; r++) {
            Sleep(10000 * (r + 1));
            l = buscar_letra(can, cache, true);
        }
        double primera = -1;
        for (const auto& p : l.lineas) if (!p.second.empty()) { primera = p.first; break; }
        out << c[0] << '\t' << c[1] << '\t' << c[2] << '\t' << c[4] << '\t' << tipos[l.tipo] << '\t'
            << (l.tipo == Letra::SINCRONIZADA ? std::to_string(primera) : "") << '\t' << diagnostico_letra() << '\n';
        out.flush();
        if (++n % 50 == 0) printf("%d\n", n);
        Sleep(400);   // LRCLIB es gratis: no lo saturamos (con menos pausa contesta 429)
    }
    printf("listo: %d canciones\n", n);
    return 0;
}

int wmain(int argc, wchar_t** argv) {
    SetConsoleOutputCP(CP_UTF8);
    if (argc >= 4 && std::wstring(argv[1]) == L"--lote")
        return lote(argv[2], argv[3], argc > 4 ? argv[4] : L"cache_letras\\");
    if (argc < 4) { printf("uso: prueba_letras artista titulo duracion [archivo] [cache]\n"); return 2; }
    Cancion c;
    c.artista = argv[1];
    c.titulo = argv[2];
    c.duracion = _wtof(argv[3]);
    if (argc > 4) c.archivo = argv[4];
    std::wstring cache = argc > 5 ? argv[5] : L"cache_letras\\";
    DWORD t0 = GetTickCount();
    Letra l = buscar_letra(c, cache);
    printf("tipo=%s de=%s lineas=%zu ms=%lu\n", tipos[l.tipo], a_utf8(l.de_donde).c_str(), l.lineas.size(), GetTickCount() - t0);
    printf("diagnostico: %s\n", diagnostico_letra().c_str());
    for (size_t i = 0; i < l.lineas.size() && i < 6; i++)
        printf("  [%7.2f] %s\n", l.lineas[i].first, a_utf8(l.lineas[i].second).c_str());
    // Lo que recibe la caja de letras de AIMP (con los adornos).
    std::wstring t = letra_como_texto(l);
    printf("--- para AIMP ---\n%s\n", a_utf8(t.substr(0, 160)).c_str());
    return 0;
}
