#pragma once
// Mediciones de diagnóstico (fase 0): cómo llega el audio desde AIMP y cómo va el render.
// Solo se usan con debug_audio >= 1; cada ~15 s escriben un resumen en la bitácora.
#include <windows.h>
#include <vector>
#include <string>
#include <cstdio>

// Reloj de alta resolución.
LONGLONG qpc_ahora();
double qpc_ms(LONGLONG desde, LONGLONG hasta);
LONGLONG qpc_desde_ms(double ms);

// Percentil p (0..100) de una lista (la reordena).
double percentil(std::vector<double>& v, double p);

// Lado de AIMP: ritmo de Draw, continuidad entre capturas, volumen.
class MedidorAimp {
public:
    void captura(const float* L, const float* R, int n, LONGLONG qpc);
    void espera(double ms) { esperas_.push_back(ms); }
    void reportar_si_toca(LONGLONG ahora);

private:
    std::vector<float> previa_;
    LONGLONG qpc_previa_ = 0, inicio_ = 0;
    std::vector<double> intervalos_, esperas_, rms_;
    int solapadas_ = 0, repetidas_ = 0, sin_solape_ = 0, silencio_ = 0, total_ = 0;
    double solape_suma_ = 0;
};

// Lado del render: duración de cuadros y cargas de preset, frescura del audio, niveles.
class MedidorRender {
public:
    void cuadro(double ms_render, bool hubo_carga, bool audio_fresco, const float niveles[4]);
    void reportar_si_toca(LONGLONG ahora, double fps_reales);
    void abrir_csv(const std::wstring& ruta);
    void csv(double t_ms, bool fresco, const float niveles[4]);
    ~MedidorRender();

private:
    LONGLONG inicio_ = 0;
    std::vector<double> render_, cargas_;
    int frescos_ = 0, total_ = 0;
    double suma_[4] = {}, suma2_[4] = {};
    FILE* csv_ = nullptr;
};
