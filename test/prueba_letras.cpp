// Prueba de la búsqueda de letras sin AIMP:
//   prueba_letras.exe "<artista>" "<título>" <duración_s> ["<archivo>"] [carpeta_caché]
#include <windows.h>
#include <cstdio>
#include "letras_red.h"
#include "ajustes.h"

int wmain(int argc, wchar_t** argv) {
    SetConsoleOutputCP(CP_UTF8);
    if (argc < 4) { printf("uso: prueba_letras artista titulo duracion [archivo] [cache]\n"); return 2; }
    Cancion c;
    c.artista = argv[1];
    c.titulo = argv[2];
    c.duracion = _wtof(argv[3]);
    if (argc > 4) c.archivo = argv[4];
    std::wstring cache = argc > 5 ? argv[5] : L"cache_letras\\";
    DWORD t0 = GetTickCount();
    Letra l = buscar_letra(c, cache);
    const char* tipos[] = {"NADA", "BUSCANDO", "SINCRONIZADA", "PLANA", "INSTRUMENTAL", "NO_HAY", "SIN_RED"};
    printf("tipo=%s de=%s lineas=%zu ms=%lu\n", tipos[l.tipo], a_utf8(l.de_donde).c_str(), l.lineas.size(), GetTickCount() - t0);
    for (size_t i = 0; i < l.lineas.size() && i < 6; i++)
        printf("  [%7.2f] %s\n", l.lineas[i].first, a_utf8(l.lineas[i].second).c_str());
    // Lo que recibe la caja de letras de AIMP (con los adornos).
    std::wstring t = letra_como_texto(l);
    printf("--- para AIMP ---\n%s\n", a_utf8(t.substr(0, 160)).c_str());
    return 0;
}
