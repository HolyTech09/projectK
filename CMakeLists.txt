cmake_minimum_required(VERSION 3.21)

# Todo estático (CRT incluido) para que el plugin sea un solo .dll sin dependencias.
cmake_policy(SET CMP0091 NEW)
set(CMAKE_MSVC_RUNTIME_LIBRARY "MultiThreaded$<$<CONFIG:Debug>:Debug>")

project(aimp_projectK LANGUAGES C CXX)
# Símbolos (.pdb) también en Release: la bitácora puede decir en qué función ocurrió un crash.
add_compile_options("$<$<CONFIG:Release>:/Zi>")
add_link_options("$<$<CONFIG:Release>:/DEBUG>" "$<$<CONFIG:Release>:/OPT:REF>" "$<$<CONFIG:Release>:/OPT:ICF>")
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

# GLEW compilado desde su código (deps/glew), como librería estática.
find_package(OpenGL REQUIRED)
add_library(glew_s STATIC deps/glew/src/glew.c)
target_include_directories(glew_s PUBLIC deps/glew/include)
target_compile_definitions(glew_s PUBLIC GLEW_STATIC GLEW_NO_GLU)
target_link_libraries(glew_s PUBLIC OpenGL::GL)
add_library(GLEW::glew_s ALIAS glew_s)
# FindGLEW propio (cmake/) que solo confirma que el target anterior existe.
list(PREPEND CMAKE_MODULE_PATH "${CMAKE_CURRENT_SOURCE_DIR}/cmake")

# projectM como librería estática, con su evaluador incluido.
set(BUILD_SHARED_LIBS OFF CACHE BOOL "" FORCE)
set(ENABLE_SYSTEM_PROJECTM_EVAL OFF CACHE BOOL "" FORCE)
set(ENABLE_SYSTEM_GLM OFF CACHE BOOL "" FORCE)
set(ENABLE_PLAYLIST ON CACHE BOOL "" FORCE)
set(ENABLE_INSTALL OFF CACHE BOOL "" FORCE)
# projectM toma su número de versión del proyecto principal (CMAKE_PROJECT_VERSION_*).
set(CMAKE_PROJECT_VERSION 4.1.8)
set(CMAKE_PROJECT_VERSION_MAJOR 4)
set(CMAKE_PROJECT_VERSION_MINOR 1)
set(CMAKE_PROJECT_VERSION_PATCH 8)
add_subdirectory(deps/projectm EXCLUDE_FROM_ALL)

add_library(aimp_projectK SHARED
    src/plugin.cpp
    src/motor.cpp
    src/ajustes.cpp
    src/medicion.cpp
    src/letras.cpp
    src/letras_red.cpp
    src/plugin.def
)
target_include_directories(aimp_projectK PRIVATE deps/aimp_sdk/Sources/Cpp src)
target_compile_definitions(aimp_projectK PRIVATE UNICODE _UNICODE NOMINMAX WIN32_LEAN_AND_MEAN)
target_compile_options(aimp_projectK PRIVATE /utf-8 /W3)
target_link_libraries(aimp_projectK PRIVATE
    libprojectM::playlist libprojectM::projectM
    GLEW::glew_s OpenGL::GL gdi32 user32 shell32 dbghelp winhttp)

# Simulador de AIMP para pruebas (test/simulador.cpp).
add_executable(simulador test/simulador.cpp)
target_include_directories(simulador PRIVATE deps/aimp_sdk/Sources/Cpp)
target_compile_definitions(simulador PRIVATE UNICODE _UNICODE NOMINMAX WIN32_LEAN_AND_MEAN _CRT_SECURE_NO_WARNINGS)
target_compile_options(simulador PRIVATE /utf-8)
target_link_libraries(simulador PRIVATE gdi32 user32)

# Probador de presets (test/probador.cpp): mide carga, imagen y reacción al ritmo de cada .milk.
add_executable(probador test/probador.cpp)
target_compile_definitions(probador PRIVATE UNICODE _UNICODE NOMINMAX WIN32_LEAN_AND_MEAN _CRT_SECURE_NO_WARNINGS)
target_compile_options(probador PRIVATE /utf-8)
target_link_libraries(probador PRIVATE libprojectM::projectM GLEW::glew_s OpenGL::GL gdi32 user32)

# projectK Fondo (src/fondo.cpp): fondo de pantalla vivo, programa aparte de AIMP.
add_executable(projectK_Fondo WIN32 src/fondo.cpp src/ajustes.cpp src/fondo.manifest)
set_target_properties(projectK_Fondo PROPERTIES OUTPUT_NAME "projectK Fondo")
target_include_directories(projectK_Fondo PRIVATE src)
target_compile_definitions(projectK_Fondo PRIVATE UNICODE _UNICODE NOMINMAX WIN32_LEAN_AND_MEAN)
target_compile_options(projectK_Fondo PRIVATE /utf-8 /W3)
target_link_libraries(projectK_Fondo PRIVATE
    libprojectM::playlist libprojectM::projectM
    GLEW::glew_s OpenGL::GL gdi32 user32 shell32 ole32 winmm advapi32 d3d11 dxgi dcomp dwmapi)

# Prueba de la búsqueda de letras (LRCLIB + caché) sin AIMP.
add_executable(prueba_letras test/prueba_letras.cpp src/letras_red.cpp src/ajustes.cpp)
target_include_directories(prueba_letras PRIVATE src)
target_compile_definitions(prueba_letras PRIVATE UNICODE _UNICODE NOMINMAX WIN32_LEAN_AND_MEAN)
target_compile_options(prueba_letras PRIVATE /utf-8 /W3)
target_link_libraries(prueba_letras PRIVATE winhttp)
