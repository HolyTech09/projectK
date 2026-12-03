#pragma once
#include <string>
#include <set>
#include <mutex>

// Ajustes leídos de aimp_projectK.cfg (mismo formato que el plugin original).
struct Ajustes {
    int    max_resolution = 0;          // 0 = sin límite
    double title_autohide_delay = 5.0;
    double title_scaling = 1.0;
    double beat_sensitivity = 1.0;
    int    mesh_width = 32, mesh_height = 24;
    double preset_duration = 30.0;
    double softcut_duration = 3.0;
    bool   aspectCorrection = true;
    double hardcut_duration = 20.0;
    double hardcut_sensitivity = 2.0;
    bool   hardcut = false;
    // Nuevos de este plugin
    bool   shuffle = true;
    bool   title_on_change = false;
    bool   presets_clasicos = true;     // los de projectM/MilkDrop
    bool   presets_propios = true;      // los hechos por projectK (presets_projectK)     // mostrar el nombre al cambiar de preset (si no, solo con clic central)
    int    fps_max = 0;                 // 0 = sin límite (el render va al ritmo en que AIMP pide cuadros)
    int    max_crashes = 5;             // crashes seguidos antes de rendirse
    int    audio_delay_ms = 0;          // retrasa el audio que ve projectM (salidas con mucho búfer, Bluetooth)
    int    debug_audio = 0;             // 1 = estadísticas en la bitácora; 2 = además niveles.csv por cuadro

    static Ajustes leer(const std::wstring& archivo);
};

// Lista negra de presets que tronaron o que el usuario descartó. Se guarda en disco.
class ListaNegra {
public:
    void abrir(const std::wstring& archivo);
    bool contiene(const std::string& preset) const;
    void agregar(const std::string& preset, const char* motivo);
    size_t tamano() const;
private:
    std::wstring archivo_;
    std::set<std::string> nombres_;     // nombre de archivo, sin carpeta, en minúsculas
    mutable std::mutex mtx_;
};

// Bitácora simple en texto (para saber qué preset tronó y por qué).
void bitacora_abrir(const std::wstring& archivo);
void bitacora(const char* fmt, ...);

std::string a_utf8(const std::wstring& w);
std::wstring de_utf8(const std::string& s);
std::string nombre_preset(const std::string& ruta);   // "carpeta/Autor - X.milk" -> "autor - x.milk"
