#pragma once
// Letras sincronizadas para la caja de letras de AIMP ("Lyrics Box"): projectK se registra como
// proveedor de letras de AIMP (IAIMPExtensionLyricsProvider) y las saca de LRCLIB, con caché local.
// La caja es de AIMP: se arrastra, se pega y se esconde como el ecualizador.
//
// Reglas para no tumbar ni colgar AIMP:
//   - AIMP pide la letra desde un hilo de trabajo suyo; ahí sí se puede esperar a la red (con
//     tiempos límite cortos). Si algún día la pidiera desde su hilo principal, solo se contesta
//     con lo que haya en caché y la búsqueda se hace en un hilo aparte.
//   - Todo va dentro de protección SEH: una falla se vuelve "no hay letra", nunca un crash.
//   - Los hilos propios mantienen cargado el DLL mientras viven (FreeLibraryAndExitThread).
struct IAIMPCore;
#include <string>

namespace letras {
void iniciar(IAIMPCore* core, const std::wstring& carpeta_datos);   // hilo de AIMP, en Plugin::Initialize
void finalizar();                                                   // hilo de AIMP, en Plugin::Finalize
}
