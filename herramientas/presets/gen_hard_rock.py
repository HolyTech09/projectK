"""Genera los presets projectK de Hard Rock (hard rock clasico, rock de estadio, heavy blues).

Uso: python gen_hard_rock.py   -> regenera todo en presets_projectK/Hard Rock

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
tuneles, plasma, moire, espirografos, recursion). Nada figurativo: ni objetos, ni escenarios,
ni texto. El genero se nota solo en la paleta (rojo, ambar y plateado sobre negro), en el
caracter del movimiento (amplio, pesado, con empuje: todo llena el formato ancho) y en como
responde al ritmo:
- graves (q1)   -> bombo de estadio: pulso de escala/zoom y brillo con caida larga;
- medios (q2)   -> el riff: giro, torsion y forma (las guitarras mandan en este genero);
- agudos (q3)   -> platillos: destellos plateados finos;
- q6 cuenta golpes de bombo; q7 envolvente del ultimo golpe contado. Cada 8 golpes (un compas
  doble de rock) varios presets cambian de forma o de sentido.

Tecnicas (una distinta por preset):
  1. Muro de Estadio       - osciloscopio ancho reflejado en 4 cuadrantes con estela que se abre.
  2. Tunel de Potencia     - tunel procedural de seccion cuadrada (1/max|x|,|y|) en el comp.
  3. Caleidoscopio Ambar   - feedback liquido doblado en 8 pliegues espejo.
  4. Plasma Escalonado     - plasma posterizado en bandas duras con filos plateados.
  5. Interferencia de Riff - moire de anillos contra una rejilla lineal que gira con el riff.
  6. Espirografo Rugiente  - epitrocoides abiertos que cambian de lazos cada 8 golpes, eco espejo.
  7. Recursion Escalonada  - poligonos de borde grueso anidados al infinito por zoom+giro.
  8. Vortice Incandescente - dos vortices opuestos arrastran chispas; rampa rojo-ambar-plata.

Aspecto (medido en el probador): en shaders se usa (uv - 0.5)/aspect.yx (coordenadas en alturas);
en olas un circulo de radio R va con R*q19 en los dos ejes; en figuras x se escala por q8 e y por q9.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Hard Rock")
GENERO = "Hard Rock"
DOSPI = 6.2832


def ritmo(kb=0.86, km=0.88, kt=0.72, refr=0.2, umbral=1.2):
    """Bloque per_frame comun (hard rock: bombo de estadio con caida larga, riff sostenido).

    q1 graves, q2 medios, q3 agudos (lo que pasa por encima del nivel normal, con caida),
    q6 contador de golpes de bajo (0..239), q7 envolvente del ultimo golpe contado,
    q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de ancho (1 en 16:9, 2 en la
    ventana chica de AIMP) para estirar en x lo que deba llenar el formato ancho.
    Variables: dt (60/fps), golpe, tg, cuenta.
    """
    return f"""
    dt = 60/max(fps, 15);
    eb = max(bass - max(1.1, bass_att*0.9), 0);
    em = max(mid - max(1.0, mid_att*0.9), 0);
    et = max(treb - max(1.0, treb_att*0.9), 0);
    vb = max(vb*pow({kb}, dt), min(eb*2.2, 1.2));
    vm = max(vm*pow({km}, dt), min(em*2.2, 1.2));
    vt = max(vt*pow({kt}, dt), min(et*2.2, 1.2));
    golpe = above(bass, max(1.2, bass_att*{umbral}))*above(time, tg + {refr});
    tg = if(golpe, time, tg);
    cuenta = cuenta + golpe;
    cuenta = cuenta - int(cuenta/240)*240;
    vg = if(golpe, 1, vg*pow({kb}, dt));
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    sent = if(above(cuenta % 16, 7.5), -1, 1);
    """


def acota(var, periodo):
    """Corta un acumulador a un multiplo de su periodo visual (evita perdida de precision)."""
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def final(ganancia=1.4, pulso=0.2):
    """Cierre del comp: pulso de brillo con los graves y mapeo suave que no quema."""
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# --------------------------------------------------------------------------- 1
def muro_de_estadio():
    """Osciloscopio ancho (dos trazos: ambar y plateado) reflejado en los cuatro cuadrantes;
    el feedback abre la estela hacia afuera con cada bombo y la tiñe de rojo al apagarse.
    El riff inclina y ondula los trazos."""
    p = nuevo("Muro de Estadio")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    ti = ti + (0.008 + 0.05*q2)*dt*sent;
    {acota("ti", DOSPI*10)}
    q4 = ti;
    zoom = 1.025 + 0.09*q1;
    rot = 0;
    """
    p.pixel = """
    sy = 1.0 + 0.02*q1;
    dy = 0.004*sin(x*7 + q4);
    """
    traz = """
    u = sample*2 - 1;
    sc = 0.6 + 0.6*q1;
    x = 0.5 + u*0.5*q18;
    y = 0.5 + ({off} + value1*0.22*sc + 0.04*sin(u*5 + q4*{f}) + u*0.06*sin(q4))*q19;
    r = {r}; g = {g}; b = {b}; a = {a};
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=True, smoothing=0.5,
                      por_punto=traz.format(off="0.04", f="1", r="1", g="0.55", b="0.1",
                                            a="0.6 + 0.4*min(q1, 1)")))
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto=traz.format(off="-0.05", f="-1.4", r="0.8", g="0.82", b="0.9",
                                            a="0.25 + 0.75*min(q3, 1)")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.96, 0.84, 0.78) - 0.012;
}"""
    p.comp = """shader_body
{
    float2 m = float2(0.5 + abs(uv.x - 0.5), 0.5 + abs(uv.y - 0.5));
    float3 c = tex2D(sampler_main, m).xyz + GetBlur1(m)*float3(0.35, 0.1, 0.05);
    c += float3(0.025, 0.004, 0.0);
""" + final(1.3) + "\n}"
    return p


# --------------------------------------------------------------------------- 2
def tunel_de_potencia():
    """Tunel procedural de seccion cuadrada: profundidad = 1/max(|x|,|y|), marcos ambar y
    vetas rojas que corren hacia el espectador; el bombo empuja el viaje y aprieta los marcos,
    el riff tuerce la seccion, los platillos encienden aristas plateadas."""
    p = nuevo("Tunel de Potencia")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    vi = vi + (0.012 + 0.07*q1)*dt;
    {acota("vi", 40)}
    tw = tw + (0.004 + 0.03*q2)*dt*sent;
    {acota("tw", DOSPI*10)}
    q4 = vi; q5 = tw;
    q10 = 0.08*sin(time*0.23); q11 = 0.05*cos(time*0.31);
    """
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx - float2(q10, q11);
    float ca = cos(q5*0.3);
    float sa = sin(q5*0.3);
    d = float2(d.x*ca - d.y*sa, d.x*sa + d.y*ca);
    float m = max(abs(d.x), abs(d.y)) + 0.0001;
    float z = 0.3/m + q4;
    float lado = abs(d.x) - abs(d.y);
    float marco = pow(abs(sin(z*3.1416)), 8.0);
    float veta = pow(abs(sin((d.x + d.y)/m*3.0 + z*0.8 + q5)), 12.0);
    float arista = pow(saturate(1.0 - abs(lado)/m*8.0), 3.0);
    float fondo = saturate(m*5.0);
    float3 ambar = float3(1.0, 0.55, 0.08);
    float3 rojo = float3(0.85, 0.06, 0.03);
    float3 plata = float3(0.78, 0.8, 0.88);
    float3 c = ambar*marco*(0.45 + 0.8*q1) + rojo*veta*0.55 + plata*arista*(0.25 + 0.9*q3);
    c = c*fondo + rojo*0.06;
    c += tex2D(sampler_main, uv).xyz*0.3;
""" + final(1.4) + "\n}"
    return p


# --------------------------------------------------------------------------- 3
def caleidoscopio_ambar():
    """Feedback liquido: un remolino per_pixel tuerce un trazo de espectro rojo/ambar y el comp
    lo dobla en 8 pliegues espejo cuyo centro deambula; el bombo hincha el remolino."""
    p = nuevo("Caleidoscopio Ambar")
    p.base.update(decay=0.96, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.006 + 0.04*q2)*dt*sent;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    q10 = 0.08*sin(q4*0.31 + time*0.05);
    q11 = 0.05*cos(q4*0.27);
    zoom = 1.02 + 0.1*q1;
    """
    p.pixel = """
    rot = 0.07*sin(rad*8 - q4*3) + 0.06*q2*cos(ang*3 + q4);
    zoom = zoom + 0.05*sin(rad*12 - q4*4)*(0.4 + q1);
    """
    p.olas.append(Ola(samples=300, espectro=True, grueso=False, aditiva=True, smoothing=0.3,
                      por_punto="""
    t = sample*6.2832;
    rr = 0.18 + 0.1*value1*(0.5 + q1) + 0.05*sin(t*3 + q4*2);
    x = 0.5 + (0.18*cos(q4*0.7) + rr*cos(t + q4)*1.3)*q19;
    y = 0.5 + (0.12*sin(q4*0.9) + rr*sin(t*2 + q4))*q19;
    r = 1; g = 0.25 + 0.4*sample; b = 0.05;
    a = 0.85;
    """))
    p.olas.append(Ola(samples=200, grueso=False, aditiva=True, smoothing=0.5, por_punto="""
    t = sample*6.2832;
    x = 0.5 + (0.28 + 0.05*value1)*cos(t*3 - q4)*sin(t + q4*0.2)*q19;
    y = 0.5 + (0.2 + 0.05*value1)*sin(t*2 + q4*0.7)*q19;
    r = 0.8; g = 0.82; b = 0.9; a = 0.2 + 0.7*min(q3, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c += (c - GetBlur1(uv))*0.08;
    ret = saturate(c*float3(0.97, 0.92, 0.88) - 0.006);
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx - float2(q10, q11);
    float r = length(d);
    float a = atan2(d.y, d.x) + q4*0.1;
    float seg = 0.7854;
    float m = abs(frac(a/seg) - 0.5)*seg;
    float2 p = float2(cos(m), sin(m))*r;
    float2 u = 0.5 + p*aspect.yx + float2(q10, q11)*0.5;
    float3 c = tex2D(sampler_main, u).xyz + GetBlur1(u)*float3(0.3, 0.12, 0.04);
    c += float3(0.02, 0.003, 0.0);
""" + final(1.3, 0.75) + "\n}"
    return p


# --------------------------------------------------------------------------- 4
def plasma_escalonado():
    """Plasma posterizado: la suma de senos se corta en bandas duras que alternan rojo, ambar y
    granate, con filos plateados entre banda y banda; el dominio gira con el riff y el bombo
    estrecha las bandas y las enciende."""
    p = nuevo("Plasma Escalonado")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.008 + 0.03*q2)*dt;
    {acota("fa", DOSPI*20)}
    gi = gi + (0.002 + 0.02*q2)*dt*sent;
    {acota("gi", DOSPI)}
    q4 = fa; q5 = gi;
    q10 = 3.0 + 1.5*min(q1, 1);
    """
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float ca = cos(q5);
    float sa = sin(q5);
    d = float2(d.x*ca - d.y*sa, d.x*sa + d.y*ca);
    float v = sin(d.x*5.0 + q4) + sin(d.y*6.0 - q4*0.7) + sin(length(d)*9.0 - q4*1.3)
            + sin((d.x - d.y)*4.0 + q4*0.5);
    float k = v*q10;
    float f = frac(k);
    float n = floor(k);
    float sel = frac(n/3.0);
    float3 rojo = float3(0.8, 0.07, 0.03);
    float3 ambar = float3(1.0, 0.5, 0.06);
    float3 gran = float3(0.35, 0.02, 0.02);
    float3 pal = lerp(lerp(gran, rojo, step(0.3, sel)), ambar, step(0.6, sel));
    float filo = pow(saturate(1.0 - min(f, 1.0 - f)*12.0), 2.0);
    float3 c = pal*(0.35 + 0.45*q1) + float3(0.78, 0.8, 0.88)*filo*(0.25 + 0.6*q3 + 0.3*q1);
""" + final(1.5) + "\n}"
    return p


# --------------------------------------------------------------------------- 5
def interferencia_de_riff():
    """Moire: anillos concentricos de dos fuentes que deambulan contra una rejilla lineal fina
    que gira con los medios; donde se cruzan aparecen franjas lentas plateadas y ambar.
    El bombo comprime la longitud de onda de los anillos."""
    p = nuevo("Interferencia de Riff")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    ph = ph + (0.03 + 0.12*q1)*dt;
    {acota("ph", DOSPI*10)}
    gr = gr + (0.002 + 0.025*q2)*dt*sent;
    {acota("gr", DOSPI)}
    q4 = ph; q5 = gr;
    q10 = 0.35*sin(time*0.17); q11 = 0.15*cos(time*0.23);
    q12 = -0.3*cos(time*0.13); q13 = 0.12*sin(time*0.29 + 1);
    q14 = 34 + 12*min(q1, 1);
    """
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float d1 = length(d - float2(q10, q11));
    float d2 = length(d - float2(q12, q13));
    float2 dir = float2(cos(q5), sin(q5));
    float an = sin(d1*q14 - q4) + sin(d2*q14*0.9 - q4*1.1);
    float rej = sin(dot(d, dir)*60.0);
    float v = an*0.5 + rej*0.5;
    float fran = pow(abs(v), 6.0);
    float lenta = 0.5 + 0.5*sin(an*0.8 + rej*0.8);
    float3 col = lerp(float3(0.9, 0.12, 0.04), float3(1.0, 0.6, 0.1), lenta);
    float3 c = col*fran*(0.55 + 0.6*q1) + float3(0.78, 0.8, 0.9)*pow(lenta, 10.0)*(0.15 + 0.7*q3);
    c += tex2D(sampler_main, uv).xyz*0.25;
""" + final(1.4) + "\n}"
    return p


# --------------------------------------------------------------------------- 6
def espirografo_rugiente():
    """Espirografo: dos epitrocoides de razon no entera (abiertos, sin cerrar en flor) en ambar
    y rojo, estirados a todo el ancho; el numero de lazos cambia cada 8 golpes, el riff hace
    girar la fase y el eco de video invertido los duplica en espejo."""
    p = nuevo("Espirografo Rugiente")
    p.base.update(decay=0.93, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.35, echo_orient=1)
    p.frame = ritmo() + f"""
    k = int(cuenta/8) % 4;
    obj = if(equal(k,0), 3, if(equal(k,1), 5, if(equal(k,2), 7, 4)));
    nk = nk + (obj - nk)*min(0.06*dt, 1);
    q10 = nk;
    fa = fa + (0.01 + 0.06*q2)*dt*sent;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 1.0 + 0.05*q1;
    rot = 0.01*sent + 0.03*q2*sent;
    """
    p.pixel = "zoom = zoom - 0.02*rad;"
    epi = """
    t = sample*6.2832*2;
    kk = q10 + {dk};
    dd = 0.9 + 0.3*sin(q4*0.3) + 0.2*q3;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t) - dd*sin(t*kk - q4*{s});
    sc = (0.42 + 0.08*q1 + 0.02*value1)/(1 + dd);
    x = 0.5 + px*sc*1.8*q18*q19;
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g}; b = {b}; a = 0.5 + 0.3*min(q1, 1);
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="1", dk="0.5", r="1", g="0.6", b="0.1")))
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="-1", dk="1.25", r="0.95", g="0.1", b="0.05")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.98, 0.88, 0.86) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.2 + GetBlur3(uv)*float3(0.1, 0.03, 0.02);
    c += float3(0.02, 0.002, 0.0);
""" + final(1.15) + "\n}"
    return p


# --------------------------------------------------------------------------- 7
def recursion_escalonada():
    """Recursion clasica de MilkDrop: dos poligonos de borde grueso (ambar y plateado) que giran
    en sentidos opuestos; el feedback los repite hacia adentro (zoom < 1 con giro) formando un
    pozo infinito de marcos. El bombo agranda los poligonos, el riff acelera el giro."""
    p = nuevo("Recursion Escalonada")
    p.base.update(decay=0.97, wave_alpha=0.0, tex_wrap=0)
    p.frame = ritmo() + f"""
    gi = gi + (0.006 + 0.05*q2)*dt*sent;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    q10 = 3 + int(cuenta/8) % 4;
    zoom = 1.05 + 0.07*q1;
    rot = 0.03*sent + 0.05*q2*sent;
    """
    p.figuras.append(Figura(lados=4, rad=0.4, a=0.0, a2=0.0, borde_a=1.0, borde_grueso=True,
                            por_cuadro="""
    sides = q10;
    rad = 0.2 + 0.08*min(q1, 1);
    ang = q4;
    border_r = 1; border_g = 0.5 + 0.2*q7; border_b = 0.08;
    border_a = 0.8 + 0.2*q1;
    """))
    p.figuras.append(Figura(lados=6, rad=0.3, a=0.0, a2=0.0, borde_a=0.7, borde_grueso=True,
                            por_cuadro="""
    sides = q10 + 2;
    rad = 0.26 + 0.05*q1;
    ang = -q4*1.3;
    border_r = 0.8; border_g = 0.82; border_b = 0.9;
    border_a = 0.25 + 0.7*min(q3, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.955, 0.84, 0.78) - 0.011;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.3, 0.1, 0.05);
    c += float3(0.02, 0.0, 0.0);
""" + final(1.3) + "\n}"
    return p


# --------------------------------------------------------------------------- 8
def vortice_incandescente():
    """Dos vortices que giran en sentidos opuestos y cruzan el formato ancho arrastrando miles
    de chispas; la luz acumulada se mapea a una rampa rojo -> ambar -> plata. El bombo aprieta
    los vortices y siembra mas luz; cada 8 golpes se invierte el sentido."""
    p = nuevo("Vortice Incandescente")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.003 + 0.02*q2)*dt;
    {acota("orb", DOSPI)}
    q4 = orb;
    q10 = 0.5 + 0.28*cos(orb)*q8;  q11 = 0.5 + 0.15*sin(orb*2)*q9;
    q12 = 0.5 - 0.28*cos(orb)*q8;  q13 = 0.5 - 0.15*sin(orb*2)*q9;
    q16 = (0.004 + 0.006*q1 + 0.003*q2)*sent;
    zoom = 1.0;
    """
    p.pixel = """
    ax = x - q10; ay = y - q11; d1 = ax*ax + ay*ay + 0.008;
    bx = x - q12; by = y - q13; d2 = bx*bx + by*by + 0.008;
    dx = q16*(-ay/d1 + by/d2);
    dy = q16*(ax/d1 - bx/d2);
    zoom = 1.002 + 0.02*q1;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=True, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 1; g = 0.5 + 0.3*q3; b = 0.2 + 0.3*q3;
    a = 0.5 + 0.5*min(q1 + q7*0.3, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.985 - 0.004;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = saturate(dot(c, float3(0.5, 0.35, 0.15))*1.4);
    float3 col = float3(saturate(l*2.6), saturate(l*2.4 - 0.7)*0.7, saturate(l*2.2 - 1.2)*0.85);
    col = lerp(col, float3(0.8, 0.82, 0.9)*l, saturate(l*2.0 - 1.3));
    c = col + GetBlur1(uv)*float3(0.3, 0.06, 0.02) + float3(0.02, 0.0, 0.0);
""" + final(2.2, 0.6) + "\n}"
    return p


PRESETS = [muro_de_estadio, tunel_de_potencia, caleidoscopio_ambar, plasma_escalonado,
           interferencia_de_riff, espirografo_rugiente, recursion_escalonada,
           vortice_incandescente]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
