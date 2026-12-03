#include "medicion.h"
#include "ajustes.h"
#include <algorithm>
#include <cmath>

static const double INTERVALO_REPORTE_MS = 15000.0;

static LONGLONG frecuencia() {
    static LONGLONG f = [] { LARGE_INTEGER x; QueryPerformanceFrequency(&x); return x.QuadPart; }();
    return f;
}

LONGLONG qpc_ahora() {
    LARGE_INTEGER x;
    QueryPerformanceCounter(&x);
    return x.QuadPart;
}

double qpc_ms(LONGLONG desde, LONGLONG hasta) {
    return (double)(hasta - desde) * 1000.0 / (double)frecuencia();
}

LONGLONG qpc_desde_ms(double ms) {
    return (LONGLONG)(ms * (double)frecuencia() / 1000.0);
}

double percentil(std::vector<double>& v, double p) {
    if (v.empty()) return 0;
    size_t k = (size_t)std::lround((p / 100.0) * (double)(v.size() - 1));
    std::nth_element(v.begin(), v.begin() + k, v.end());
    return v[k];
}

// ---------------------------------------------------------------------------

void MedidorAimp::captura(const float* L, const float* R, int n, LONGLONG qpc) {
    if (!inicio_) inicio_ = qpc;
    total_++;
    if (qpc_previa_) intervalos_.push_back(qpc_ms(qpc_previa_, qpc));
    qpc_previa_ = qpc;

    double e = 0;
    for (int i = 0; i < n; i++) e += 0.5 * ((double)L[i] * L[i] + (double)R[i] * R[i]);
    double rms = std::sqrt(e / n);
    rms_.push_back(rms);

    // Continuidad: ¿la captura nueva repite el final de la anterior (solape), es idéntica
    // (repetida) o no comparte nada (hueco, o justo contigua)? Se busca el desfase k que
    // mejor alinea anterior[k..] con nueva[0..n-k].
    if (rms < 1e-4) {
        silencio_++;
    } else if ((int)previa_.size() == n) {
        double mejor = 0;
        int mejor_k = -1;
        for (int k = 0; k <= n - 32; k++) {
            int m = n - k;
            double xy = 0, xx = 0, yy = 0;
            for (int i = 0; i < m; i++) {
                double x = previa_[k + i], y = L[i];
                xy += x * y; xx += x * x; yy += y * y;
            }
            if (xx < 1e-9 || yy < 1e-9) continue;
            double c = xy / std::sqrt(xx * yy);
            if (c > mejor) { mejor = c; mejor_k = k; }
        }
        if (mejor > 0.995 && mejor_k == 0) repetidas_++;
        else if (mejor > 0.995) { solapadas_++; solape_suma_ += n - mejor_k; }
        else sin_solape_++;
    }
    previa_.assign(L, L + n);
}

void MedidorAimp::reportar_si_toca(LONGLONG ahora) {
    if (!inicio_ || qpc_ms(inicio_, ahora) < INTERVALO_REPORTE_MS) return;
    double seg = qpc_ms(inicio_, ahora) / 1000.0;
    double p50 = percentil(intervalos_, 50);
    double cobertura = p50 > 0 ? 100.0 * 512.0 / (p50 / 1000.0 * 44100.0) : 0;
    int comparadas = solapadas_ + repetidas_ + sin_solape_;
    bitacora("[audio AIMP] %.1f Draw/s | intervalo ms p5=%.1f p50=%.1f p95=%.1f | "
             "capturas: solapadas %d (media %.0f muestras), repetidas %d, sin solape %d, silencio %d de %d | "
             "cobertura estimada a 44.1 kHz %.0f%% | RMS p50=%.4f p95=%.4f | espera en Draw ms p50=%.1f p95=%.1f",
             total_ / seg, percentil(intervalos_, 5), p50, percentil(intervalos_, 95),
             solapadas_, solapadas_ ? solape_suma_ / solapadas_ : 0.0, repetidas_, sin_solape_, silencio_, comparadas + silencio_,
             cobertura, percentil(rms_, 50), percentil(rms_, 95), percentil(esperas_, 50), percentil(esperas_, 95));
    intervalos_.clear(); esperas_.clear(); rms_.clear();
    solapadas_ = repetidas_ = sin_solape_ = silencio_ = total_ = 0;
    solape_suma_ = 0;
    inicio_ = ahora;
}

// ---------------------------------------------------------------------------

void MedidorRender::cuadro(double ms_render, bool hubo_carga, bool audio_fresco, const float niveles[4]) {
    if (!inicio_) inicio_ = qpc_ahora();
    total_++;
    if (audio_fresco) frescos_++;
    (hubo_carga ? cargas_ : render_).push_back(ms_render);
    for (int i = 0; i < 4; i++) {
        suma_[i] += niveles[i];
        suma2_[i] += (double)niveles[i] * niveles[i];
    }
}

void MedidorRender::reportar_si_toca(LONGLONG ahora, double fps_reales) {
    if (!inicio_ || qpc_ms(inicio_, ahora) < INTERVALO_REPORTE_MS || total_ == 0) return;
    double media[4], desv[4];
    for (int i = 0; i < 4; i++) {
        media[i] = suma_[i] / total_;
        desv[i] = std::sqrt(std::max(0.0, suma2_[i] / total_ - media[i] * media[i]));
    }
    bitacora("[render] %.1f fps | render ms p50=%.1f p95=%.1f max=%.1f | cargas de preset %zu (ms p50=%.0f max=%.0f) | "
             "audio fresco %.0f%% | bass %.2f±%.2f mid %.2f±%.2f treb %.2f±%.2f vol %.2f±%.2f",
             fps_reales, percentil(render_, 50), percentil(render_, 95),
             render_.empty() ? 0.0 : *std::max_element(render_.begin(), render_.end()),
             cargas_.size(), percentil(cargas_, 50), cargas_.empty() ? 0.0 : *std::max_element(cargas_.begin(), cargas_.end()),
             100.0 * frescos_ / total_, media[0], desv[0], media[1], desv[1], media[2], desv[2], media[3], desv[3]);
    render_.clear(); cargas_.clear();
    frescos_ = total_ = 0;
    for (int i = 0; i < 4; i++) suma_[i] = suma2_[i] = 0;
    inicio_ = ahora;
}

void MedidorRender::abrir_csv(const std::wstring& ruta) {
    if (csv_) return;
    // Se agrega al final (cada activación de la visualización abre una sesión nueva); t_ms reinicia en 0.
    if (_wfopen_s(&csv_, ruta.c_str(), L"a") != 0 || !csv_) { csv_ = nullptr; return; }
    fseek(csv_, 0, SEEK_END);
    if (ftell(csv_) == 0) fprintf(csv_, "t_ms,fresco,bass,mid,treb,vol\n");
}

void MedidorRender::csv(double t_ms, bool fresco, const float n[4]) {
    if (csv_) fprintf(csv_, "%.1f,%d,%.4f,%.4f,%.4f,%.4f\n", t_ms, fresco ? 1 : 0, n[0], n[1], n[2], n[3]);
}

MedidorRender::~MedidorRender() {
    if (csv_) fclose(csv_);
}
