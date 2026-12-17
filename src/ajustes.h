#pragma once
#include <string>
#include <set>
#include <map>
#include <mutex>
#include <chrono>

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
    std::wstring icono;                 // projectK Fondo: ícono propio (.ico o .png) para la bandeja; vacío = el de fábrica
    bool   gdi = false;                 // projectK Fondo: pintar con GDI en vez de la GPU (DirectComposition)
    int    debug_audio = 0;             // 1 = estadísticas en la bitácora; 2 = además niveles.csv por cuadro

    static Ajustes leer(const std::wstring& archivo);
};

// Lista negra de presets que tronaron o que el usuario descartó. Se guarda en disco.
// Las entradas nuevas llevan la ruta del archivo relativa a su carpeta de presets
// ("clasicos\sub\x.milk", "propios\Salsa\y.milk"): solo vetan ESE archivo, no sus copias con
// el mismo nombre en otras carpetas, y siguen valiendo si AIMP cambia de carpeta o de unidad.
// Las líneas sin carpeta (formato viejo o escritas a mano) siguen vetando por nombre.
// Un crash no veta a la primera: la culpa puede ser del driver y no del preset. Se anota como
// sospecha (sospechosos.txt, caduca a los 30 días) y se veta cuando el mismo archivo vuelve a fallar.
class ListaNegra {
public:
    static const int FALLAS_PARA_VETAR = 2;
    static const int DIAS_SOSPECHA = 30;
    void abrir(const std::wstring& archivo, const std::wstring& archivo_sospechas = L"");
    bool contiene(const std::string& preset) const;
    void agregar(const std::string& preset, const char* motivo);
    // Anota una falla atribuida a este preset; devuelve cuántas lleva. Al llegar a
    // `para_vetar` (o si ya estaba vetado) queda en la lista negra.
    int sospechar(const std::string& preset, const char* motivo, int para_vetar = FALLAS_PARA_VETAR);
    size_t tamano() const;
private:
    void agregar_sin_candado(const std::string& clave, const char* motivo);
    std::wstring archivo_, archivo_sospechas_;
    std::set<std::string> rutas_;       // clave ("clasicos\...", "propios\..." o ruta completa) en minúsculas
    std::set<std::string> nombres_;     // nombre de archivo, sin carpeta, en minúsculas (formato viejo)
    std::map<std::string, int> sospechas_;
    // Con tiempo límite: si el hilo de render murió con el candado tomado (falla atrapada a media
    // escritura), el hilo de AIMP no se queda esperando para siempre; solo se omite la operación.
    mutable std::timed_mutex mtx_;
};

std::string clave_preset(const std::string& ruta);    // ruta en minúsculas y con '\'

// Bitácora simple en texto (para saber qué preset tronó y por qué).
void bitacora_abrir(const std::wstring& archivo);
void bitacora(const char* fmt, ...);

std::string a_utf8(const std::wstring& w);
std::wstring de_utf8(const std::string& s);
std::string nombre_preset(const std::string& ruta);   // "carpeta/Autor - X.milk" -> "autor - x.milk"
