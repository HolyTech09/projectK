"""Genera los presets projectK de Trova (trova, nueva trova, cantautor con guitarra acustica).

Uso: python gen_trova.py   -> regenera todo en presets_projectK/Trova

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
remolinos, espirografos, moire, recursion). Nada figurativo: ni objetos, ni paisajes, ni texto.
El genero se nota solo en:
- la paleta: marron madera, crema, azul tinta y verde musgo, sobre fondo oscuro calido;
- el caracter: intimo y pausado, giros lentos y poeticos, caidas largas;
- la respuesta al ritmo: el punteo de una guitarra sola se traduce en PUNTOS y LINEAS FINAS
  (nunca manchas gruesas). graves (q1) -> pulso de escala/zoom y brillo; medios (q2) -> giro y
  forma; agudos (q3) -> chispas finas; q20 es una envolvente corta solo para el brillo.

Las 8 tecnicas:
  1. Punteo de Tinta       - puntos sembrados en el centro que el zoom del feedback estira en
                             rayos finos (cada punteo deja una lluvia radial).
  2. Moire de Hilos        - dos rejillas de lineas finas que giran despacio; su interferencia
                             (moire) late con el bajo; los cruces chispean con los agudos.
  3. Vetas del Silencio    - anillos con dominio deformado (plasma de bandas) que se doblan y
                             corren lento; bandas madera/musgo con hilos crema.
  4. Caleido de Musgo      - feedback liquido (remolino per_pixel) de un trazo fino de espectro,
                             doblado en caleidoscopio de 6 pliegues en el comp.
  5. Espirografo Lento     - dos hipotrocoides de razon no entera, finos, con estela que se
                             hunde girando hacia el centro.
  6. Tinta en Agua         - tres gotas de puntos que un campo de flujo suave arrastra y difunde
                             (desenfoque en el warp): filamentos que serpentean.
  7. Recursion Callada     - dos poligonos de contorno fino con feedback de zoom < 1 y giro:
                             tunel de copias anidadas al infinito que se tinen de azul tinta.
  8. Armonografo           - curva de pendulos amortiguados dibujada con puntos y reflejada en 4
                             cuadrantes; caida corta: encaje punteado que cambia con cada nota.

Aspecto: en shaders se usa (uv - 0.5)/aspect.yx (coordenadas en alturas); en olas un circulo de
radio R va con R*q19 en los dos ejes; en figuras x se escala por q8 e y por q9.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Trova")
GENERO = "Trova"
DOSPI = 6.2832


def ritmo(kb=0.90, km=0.93, kt=0.80, refr=0.22, umbral=1.2):
    """Bloque per_frame comun (trova: ataques del punteo claros, caidas largas y pausadas).

    q1 graves, q2 medios, q3 agudos (lo que pasa por encima del nivel normal, con caida),
    q6 contador de golpes de bajo (0..239), q7 envolvente del ultimo golpe contado,
    q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de ancho, q20 envolvente corta
    de graves+agudos (brillo del punteo). Variables: dt (60/fps), golpe, tg.
    """
    return f"""
    dt = 60/max(fps, 15);
    eb = max(bass - max(1.05, bass_att*0.9), 0);
    em = max(mid - max(1.0, mid_att*0.9), 0);
    et = max(treb - max(1.0, treb_att*0.9), 0);
    vb = max(vb*pow({kb}, dt), min(eb*2.0, 1.1));
    vm = max(vm*pow({km}, dt), min(em*2.0, 1.1));
    vt = max(vt*pow({kt}, dt), min(et*2.0, 1.1));
    golpe = above(bass, max(1.15, bass_att*{umbral}))*above(time, tg + {refr});
    tg = if(golpe, time, tg);
    cuenta = cuenta + golpe;
    cuenta = cuenta - int(cuenta/240)*240;
    vg = if(golpe, 1, vg*pow({kb}, dt));
    vr = max(vr*pow(0.8, dt), min((eb + 0.5*et)*2.0, 1.1));
    q1 = vb; q2 = vm; q3 = vt; q20 = vr;
    q6 = cuenta; q7 = vg;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


def acota(var, periodo):
    """Corta un acumulador a un multiplo de su periodo visual (evita perdida de precision)."""
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def final(ganancia=1.4, pulso=0.35):
    """Cierre del comp: respiracion de brillo con el punteo y mapeo suave que no quema."""
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1 + 0.6*q20, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def punteo_de_tinta():
    """Puntos finos sembrados cerca del centro; el zoom del feedback los estira en rayos que se
    abren hacia los bordes. Cada punteo (agudos/graves) enciende mas puntos."""
    p = nuevo("Punteo de Tinta")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.002 + 0.012*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    zoom = 1.0; rot = 0;
    """
    p.pixel = """
    zoom = 1.025 + 0.04*q1 + 0.05*rad;
    rot = 0.004*sin(q4) + 0.012*q2*(1 - rad);
    """
    p.olas.append(Ola(samples=48, aditiva=True, grueso=False, puntos=True, por_punto="""
    k = int(sample*3);
    an = rand(1000)*0.006283 + q4;
    rr = 0.03 + rand(100)*0.0025 + 0.02*abs(value1);
    x = 0.5 + rr*cos(an)*q19*q18;
    y = 0.5 + rr*sin(an)*q19;
    r = if(equal(k,0), 0.95, if(equal(k,1), 0.45, 0.35));
    g = if(equal(k,0), 0.86, if(equal(k,1), 0.58, 0.5));
    b = if(equal(k,0), 0.66, if(equal(k,1), 0.28, 0.95));
    a = 0.35 + 0.65*min(q3 + q20 + 0.3*q2, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = dot(c, float3(0.33, 0.34, 0.33));
    c = lerp(c, l*float3(1.0, 0.62, 0.34), 0.03);
    ret = c*0.975 - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.3 + GetBlur1(uv)*float3(0.15, 0.12, 0.1);
    c += float3(0.035, 0.022, 0.014);
""" + final(1.6) + "\n}"
    return p


def moire_de_hilos():
    """Dos rejillas de lineas finas (crema y azul tinta) que giran despacio en sentidos opuestos;
    la segunda se curva con el radio. El moire que forman late con el bajo y los cruces chispean
    en verde musgo con los agudos."""
    p = nuevo("Moire de Hilos")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.0015 + 0.008*q2)*dt;
    {acota("gi", DOSPI*10)}
    ph = ph + (0.003 + 0.01*q1)*dt;
    {acota("ph", DOSPI*10)}
    q4 = gi; q5 = ph;
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 0.95; g = 0.88; b = 0.7; a = min(q3*1.2, 1);
    """))
    p.warp = """shader_body
{
    ret = tex2D(sampler_main, uv).xyz*0.86 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float a1 = q4;
    float a2 = 0.2 - q4*0.7;
    float f = 60.0*(1.0 - 0.1*q1);
    float s1 = d.x*cos(a1) + d.y*sin(a1);
    float s2 = d.x*cos(a2) + d.y*sin(a2) + 0.04*sin(length(d)*7.0 - q5);
    float l1 = pow(abs(sin(s1*f)), 10.0);
    float l2 = pow(abs(sin(s2*f*1.07)), 10.0);
    float3 c = float3(0.85, 0.74, 0.52)*l1*0.55 + float3(0.22, 0.36, 0.85)*l2*0.6;
    c += float3(0.4, 0.58, 0.24)*l1*l2*(0.6 + 1.5*q3);
    c += float3(0.05, 0.032, 0.02) + tex2D(sampler_main, uv).xyz;
""" + final(1.4) + "\n}"
    return p


def vetas_del_silencio():
    """Anillos sobre un dominio deformado: bandas anchas madera/musgo con hilos crema finos que se
    doblan y corren lento hacia afuera; el bajo aprieta los anillos y los medios los tuercen."""
    p = nuevo("Vetas del Silencio")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.003 + 0.015*q2)*dt;
    {acota("fl", DOSPI*10)}
    co = co + (0.006 + 0.02*q1)*dt;
    {acota("co", DOSPI*10)}
    q4 = fl; q5 = co;
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=160, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 0.95; g = 0.9; b = 0.75; a = min(q3*1.3, 1);
    """))
    p.warp = """shader_body
{
    ret = tex2D(sampler_main, uv).xyz*0.88 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float2 w = d + 0.12*float2(sin(d.y*5.0 + q4), cos(d.x*4.0 - q4*0.8));
    w += 0.05*float2(sin(w.y*11.0 - q5), sin(w.x*9.0 + q5*0.7));
    float r = length(w*float2(0.8, 1.4));
    float v = sin(r*30.0*(1.0 + 0.12*q1) - q5*3.0);
    float fino = pow(abs(v), 24.0);
    float banda = 0.5 + 0.5*sin(r*4.0 - q4*1.5);
    float3 col = lerp(float3(0.42, 0.24, 0.1), float3(0.26, 0.4, 0.17), banda);
    float3 c = col*(0.22 + 0.35*(0.5 + 0.5*v)) + float3(0.9, 0.82, 0.62)*fino*(0.45 + 0.5*q20);
    c += float3(0.2, 0.32, 0.7)*pow(1.0 - banda, 6.0)*0.25;
    c += tex2D(sampler_main, uv).xyz;
""" + final(1.3) + "\n}"
    return p


def caleido_de_musgo():
    """Un trazo fino de espectro que gira despacio; un remolino per_pixel lo arrastra en estelas
    liquidas y el comp lo dobla en un caleidoscopio de seis pliegues."""
    p = nuevo("Caleido de Musgo")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.002 + 0.015*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    zoom = 1.0; rot = 0;
    """
    p.pixel = """
    rot = 0.015*sin(rad*8 - q4*2)*(0.4 + q2);
    zoom = 1.012 + 0.05*q1 - 0.01*rad;
    dx = 0.002*sin(y*10 + q4);
    dy = 0.002*cos(x*8 - q4);
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=False, smoothing=0.2, por_punto="""
    u = sample*2 - 1;
    an = q4*1.3;
    qx = u*0.48;
    qy = value1*0.06 + 0.08*sin(u*3 + q4);
    x = 0.5 + (qx*cos(an) - qy*sin(an))*q19;
    y = 0.5 + (qx*sin(an) + qy*cos(an))*q19;
    r = 0.55 + 0.4*abs(u); g = 0.7 + 0.2*abs(u); b = 0.35 + 0.35*abs(u);
    a = 0.6 + 0.4*min(q20 + q3, 1);
    """))
    # anillo punteado que se abre con el bajo (el caleido lo vuelve estrella de puntos)
    p.olas.append(Ola(samples=180, aditiva=True, grueso=False, puntos=True, por_punto="""
    t = sample*6.2832;
    rr = 0.08 + 0.25*q20 + 0.02*value1;
    x = 0.5 + rr*cos(t + q4)*q19;
    y = 0.5 + rr*sin(t + q4)*q19;
    r = 0.95; g = 0.86; b = 0.64; a = min(q20*1.5, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.98, 0.976, 0.96) - 0.005;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x);
    float sec = 1.0472;
    float f = abs(frac(a/sec) - 0.5)*sec;
    float2 m = 0.5 + float2(cos(f), sin(f))*r*aspect.yx;
    float3 c = tex2D(sampler_main, m).xyz + GetBlur1(m)*float3(0.15, 0.18, 0.25);
    c = float3(c.r*0.9, c.g, c.b*0.85) + float3(0.035, 0.024, 0.016);
""" + final(1.3, 0.8) + "\n}"
    return p


def espirografo_lento():
    """Dos hipotrocoides de razon no entera (crema y azul tinta), finos, que cambian de forma muy
    despacio; la estela se hunde girando hacia el centro."""
    p = nuevo("Espirografo Lento")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.003 + 0.02*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 0.992 - 0.01*q1;
    rot = 0.003 + 0.012*q2;
    """
    epi = """
    t = sample*6.2832*3;
    kk = {k} + 0.25*sin(q4*0.11);
    dd = 1.3 + 0.3*sin(q4*0.3) + 0.2*q3;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t) - dd*sin(t*kk + q4*{s});
    sc = (0.42 + 0.06*q1 + 0.01*value1)/(1 + dd);
    x = 0.5 + px*sc*q19*1.6*q18;
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g}; b = {b}; a = 0.55 + 0.35*min(q20, 1);
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(k="2.38", s="1", r="0.95", g="0.86", b="0.64")))
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(k="3.62", s="-0.7", r="0.3", g="0.45", b="0.95")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = dot(c, float3(0.33, 0.34, 0.33));
    c = lerp(c, l*float3(0.7, 0.5, 0.3), 0.04);
    ret = c*0.955 - 0.004;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.3 + GetBlur3(uv)*float3(0.12, 0.08, 0.05);
    c += float3(0.03, 0.02, 0.014);
""" + final(1.3) + "\n}"
    return p


def tinta_en_agua():
    """Tres gotas de puntos (azul tinta, musgo, crema) que orbitan despacio; un campo de flujo
    suave las arrastra y el warp las difunde: filamentos que serpentean como tinta."""
    p = nuevo("Tinta en Agua")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.004 + 0.02*q2)*dt;
    {acota("fl", DOSPI*10)}
    orb = orb + (0.002 + 0.006*q2)*dt;
    {acota("orb", DOSPI)}
    q4 = fl; q10 = orb;
    q5 = 0.0025 + 0.004*q2 + 0.004*q1;
    zoom = 1.0;
    """
    p.pixel = """
    dx = q5*(sin(y*5 + q4) + 0.6*sin(y*13 - x*4 + q4*1.3));
    dy = q5*(cos(x*4 - q4*0.8) + 0.6*cos(x*11 + y*3 - q4));
    zoom = 1.0 + 0.015*q1;
    """
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, puntos=True, por_punto="""
    k = int(sample*3);
    an = q10 + k*2.094;
    ccx = 0.5 + 0.28*cos(an)*q8;
    ccy = 0.5 + 0.22*sin(an*1.3)*q9;
    ra = rand(1000)*0.006283;
    rr = rand(100)*0.0009*(1 + q20);
    x = ccx + rr*cos(ra)*q19;
    y = ccy + rr*sin(ra)*q19;
    r = if(equal(k,0), 0.12, if(equal(k,1), 0.3, 0.6));
    g = if(equal(k,0), 0.22, if(equal(k,1), 0.45, 0.4));
    b = if(equal(k,0), 0.7, if(equal(k,1), 0.12, 0.2));
    a = 0.2 + 0.5*min(q20 + q3, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c = lerp(c, GetBlur1(uv), 0.07);
    ret = c*0.988 - 0.0022;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.1 + GetBlur2(uv)*float3(0.1, 0.12, 0.18);
    c += float3(0.04, 0.026, 0.016);
""" + final(1.2) + "\n}"
    return p


def recursion_callada():
    """Dos poligonos de contorno fino (hexagono crema, triangulo madera) que giran en sentidos
    opuestos; el feedback con zoom < 1 y giro los repite anidados al infinito hacia el centro y
    las copias viejas se tinen de azul tinta. Los agudos encienden un anillo de puntos."""
    p = nuevo("Recursion Callada")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.004 + 0.02*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    zoom = 0.975 - 0.015*q1;
    rot = 0.02 + 0.04*q2;
    """
    p.figuras.append(Figura(lados=6, aditiva=True, a=0.0, a2=0.0, borde_a=0.9,
                            borde_r=0.95, borde_g=0.86, borde_b=0.64, por_cuadro="""
    rad = 0.75 + 0.1*q1;
    ang = q4;
    border_a = 0.6 + 0.4*min(q20, 1);
    """))
    p.figuras.append(Figura(lados=3, aditiva=True, a=0.0, a2=0.0, borde_a=0.9,
                            borde_r=0.7, borde_g=0.45, borde_b=0.22, por_cuadro="""
    rad = 0.62 + 0.08*q1;
    ang = -q4*1.4;
    border_a = 0.5 + 0.5*min(q20, 1);
    """))
    p.figuras.append(Figura(lados=8, instancias=12, aditiva=True, rad=0.006,
                            r=0.5, g=0.7, b=0.35, a=1.0, r2=0.5, g2=0.7, b2=0.35, a2=0.0,
                            por_cuadro="""
    an = instance*0.5236 + q4*0.5;
    x = 0.5 + 0.4*cos(an)*q8;
    y = 0.5 + 0.4*sin(an)*q9;
    a = min(q3*1.4, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c = float3(c.r*0.95, c.g*0.96, c.b*0.985 + c.r*0.03);
    ret = c*0.995 - 0.002;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.25;
    c += float3(0.035, 0.024, 0.016);
""" + final(1.3) + "\n}"
    return p


def armonografo():
    """Curva de pendulos amortiguados (armonografo) dibujada con puntos, reflejada en cuatro
    cuadrantes; caida corta: un encaje punteado que se rehace con cada nota. El bajo la abre,
    los medios desfasan los pendulos y los agudos encienden los puntos."""
    p = nuevo("Armonografo")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.004 + 0.02*q2)*dt;
    {acota("fa", DOSPI*10)}
    fb = fb + (0.0013 + 0.006*q3)*dt;
    {acota("fb", DOSPI*10)}
    q4 = fa; q5 = fb;
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, puntos=True, por_punto="""
    t = sample*40;
    e = exp(-sample*2.0);
    px = (sin(t*2.0 + q4)*0.6 + sin(t*3.01 + q5)*0.4)*e;
    py = (sin(t*3.0 + q4*0.7 + 1.0)*0.6 + sin(t*2.02 - q5)*0.4)*e;
    sc = 0.48 + 0.07*q1 + 0.01*value1;
    x = 0.5 + px*sc*q19*q18;
    y = 0.5 + py*sc*q19;
    r = 0.95 - 0.5*sample; g = 0.86 - 0.28*sample; b = 0.64 - 0.4*sample;
    a = 0.5 + 0.5*min(q3 + q20, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = dot(c, float3(0.33, 0.34, 0.33));
    c = lerp(c, l*float3(0.3, 0.42, 0.9), 0.08);
    ret = c*0.92 - 0.004;
}"""
    p.comp = """shader_body
{
    float2 a = uv;
    float2 b = float2(1.0 - uv.x, uv.y);
    float2 e = float2(uv.x, 1.0 - uv.y);
    float2 f = 1.0 - uv;
    float3 c = max(max(tex2D(sampler_main, a).xyz, tex2D(sampler_main, b).xyz),
                   max(tex2D(sampler_main, e).xyz, tex2D(sampler_main, f).xyz));
    c += GetBlur1(uv)*0.3 + GetBlur2(uv)*float3(0.12, 0.1, 0.08);
    c += float3(0.035, 0.024, 0.016);
""" + final(1.5) + "\n}"
    return p


PRESETS = [punteo_de_tinta, moire_de_hilos, vetas_del_silencio, caleido_de_musgo,
           espirografo_lento, tinta_en_agua, recursion_callada, armonografo]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
