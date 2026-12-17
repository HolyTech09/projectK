#pragma once
// Búsqueda de letras en LRCLIB (lrclib.net, gratis) con caché local. No depende de AIMP: se puede
// probar sola (test/prueba_letras.cpp). Todo aquí es bloqueante: se llama SOLO desde el hilo de red.
#include <string>
#include <utility>
#include <vector>

struct Cancion {
    std::wstring artista, titulo, album, archivo;
    double duracion = 0;   // segundos (0 = no se sabe)
};

struct Letra {
    enum Tipo { NADA, BUSCANDO, SINCRONIZADA, PLANA, INSTRUMENTAL, NO_HAY, SIN_RED } tipo = NADA;
    std::vector<std::pair<double, std::wstring>> lineas;   // sincronizada: (segundo, texto); plana: (0, texto)
    std::wstring de_donde;                                 // "caché" o "LRCLIB" (para la bitácora)
};

// Busca la letra: primero en la caché, luego en LRCLIB (exacta, luego por búsqueda eligiendo la de
// duración más parecida). Guarda en caché lo que encuentre, y también los "no hay" (se reintentan
// a los 7 días). Un error de red no se guarda.
// ignorar_cache: vuelve a preguntar a LRCLIB y reescribe la caché.
// solo_cache: no toca la red; si no está en caché devuelve tipo NADA.
Letra buscar_letra(const Cancion& c, const std::wstring& carpeta_cache, bool ignorar_cache = false, bool solo_cache = false);

// La letra en formato LRC ("[mm:ss.xx]texto") o texto simple si no tiene tiempos.
std::wstring letra_como_texto(const Letra& l);

// Por qué se eligió la última letra en este hilo (paso de búsqueda y grupos de copias).
// Solo para diagnóstico (prueba_letras --lote).
std::string diagnostico_letra();

// "[01:23.45]texto" -> (83.45, "texto"), ordenadas. Varias etiquetas por línea y [offset:] incluidos.
std::vector<std::pair<double, std::wstring>> leer_lrc(const std::string& utf8);

// Saca artista y título de un nombre de archivo tipo "03 - Héctor Lavoe - El Cantante (Live).mp3".
void adivinar_de_archivo(const std::wstring& archivo, std::wstring& artista, std::wstring& titulo);
