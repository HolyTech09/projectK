"""Genera los presets projectK de Funk (funk clasico, P-Funk, funk soul, boogie).

Uso: python gen_funk.py   -> regenera todo en presets_projectK/Funk

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
remolinos, espirografos, plasma, moire, tuneles, recursion). Nada figurativo: ni objetos, ni
paisajes, ni texto. El genero se nota solo en la paleta (naranja, morado, verde lima, dorado), en
el caracter del movimiento (contoneo elastico, tirones cortos y secos) y en como responde al ritmo:
- "el uno" (q10): el primer golpe de cada grupo de cuatro pega mucho mas fuerte (empujon de zoom,
  cambio de fase, salto de tamano) y su envolvente cae lento;
- bajo slap (q1, q11): cada golpe que NO es el uno da un tiron lateral sincopado (q11 con signo
  alterno y caida rapida): la imagen se contonea de un lado a otro;
- medios (q2)  -> giro y torsion de las curvas;
- agudos (q3)  -> rasgueo seco de guitarra: destellos finos con caida muy corta.

Los 8 presets, cada uno con una tecnica distinta:
  1. Contoneo en Espejo   - caleidoscopio de 7 pliegues sobre un feedback que gira; el uno abre los
                            pliegues y los tirones del slap mueven el centro.
  2. Tunel del Uno        - tunel procedural (1/r, angulo) en el comp con franjas torcidas; el uno
                            lo empuja hacia adelante de golpe.
  3. Plasma Sincopado     - plasma de interferencia de manchas grandes; el slap desplaza la fase.
  4. Moire de Rasgueo     - moire de dos fuentes de anillos finos que orbitan; los agudos encienden
                            las lineas.
  5. Espirografo Elastico - dos hipotrocoides con eco espejo; cambian de lobulos en cada uno.
  6. Remolino Lima        - chispas arrastradas por dos vortices que dan tirones con el slap.
  7. Recursion Dorada     - poligonos de borde fino anidados al infinito por zoom hacia afuera y
                            giro (feedback recursivo).
  8. Fractal de Groove    - sistema de funciones iteradas (dos copias giradas en el warp) que se
                            abre con el bajo y cambia de giro en el uno.

Aspecto: en shaders se usa (uv - 0.5)/aspect.yx (coordenadas en alturas); en olas un circulo de
radio R va con R*q19 en los dos ejes; en figuras x se escala por q8 e y por q9.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Funk")
GENERO = "Funk"
DOSPI = 6.2832


def ritmo(kb=0.82, km=0.86, kt=0.6, refr=0.12, umbral=1.22):
    """Bloque per_frame comun (funk: graves con caida media, agudos secos).

    q1 graves, q2 medios, q3 agudos (caida muy corta), q6 contador de golpes (0..239),
    q7 envolvente del ultimo golpe, q10 envolvente del "uno" (primer golpe de cada cuatro, caida
    lenta), q11 tiron del slap (golpes que no son el uno, signo alterno, caida rapida),
    q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de ancho.
    Variables: dt (60/fps), golpe, uno, lado.
    """
    return f"""
    dt = 60/max(fps, 15);
    eb = max(bass - max(1.1, bass_att*0.9), 0);
    em = max(mid - max(1.0, mid_att*0.9), 0);
    et = max(treb - max(1.0, treb_att*0.9), 0);
    vb = max(vb*pow({kb}, dt), min(eb*2.2, 1.2));
    vm = max(vm*pow({km}, dt), min(em*2.2, 1.2));
    vt = max(vt*pow({kt}, dt), min(et*2.4, 1.2));
    golpe = above(bass, max(1.2, bass_att*{umbral}))*above(time, tg + {refr});
    tg = if(golpe, time, tg);
    cuenta = cuenta + golpe;
    cuenta = cuenta - int(cuenta/240)*240;
    uno = golpe*equal(cuenta % 4, 1);
    slap = golpe*(1 - uno);
    lado = if(slap, if(above(lado, 0), -1, 1), if(uno, 1, lado));
    vg = if(golpe, 1, vg*pow({kb}, dt));
    vu = if(uno, 1, vu*pow(0.92, dt));
    vs = if(slap, 1, vs*pow(0.72, dt));
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg;
    q10 = vu; q11 = vs*lado;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


def acota(var, periodo):
    """Corta un acumulador a un multiplo de su periodo visual (evita perdida de precision)."""
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def final(ganancia=1.4, pulso=0.2):
    """Cierre del comp: pulso de brillo con graves y con el uno, mapeo suave que no quema."""
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1 + q10*0.5, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def contoneo_en_espejo():
    """Caleidoscopio: un lissajous lima y otro naranja dejan estelas en un feedback que gira; el
    comp dobla la pantalla en 7 pliegues espejo. El uno abre los pliegues (zoom fuerte) y el slap
    empuja el centro de un lado a otro."""
    p = nuevo("Contoneo en Espejo")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.01 + 0.04*q2 + 0.03*q10)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    cxs = cxs + (q11*0.06 - cxs)*min(0.25*dt, 1);
    q12 = cxs;
    q13 = 0.04*sin(fa*0.37);
    zoom = 1.02 + 0.04*q1 + 0.08*q10;
    rot = 0.01 + 0.03*q2;
    """
    p.pixel = """
    rot = rot + 0.07*sin(rad*8 - q4*2)*(0.4 + q2);
    zoom = zoom + 0.03*sin(ang*3 + q4)*(0.3 + q1);
    """
    liss = """
    t = sample*6.2832;
    px = sin(t*{a} + q4)*(0.30 + 0.06*q1);
    py = sin(t*{b} - q4*0.7)*(0.22 + 0.05*q1) + value1*0.04;
    x = 0.5 + px*q19*q18;
    y = 0.5 + py*q19;
    r = {r}; g = {g} + 0.25*q3; b = {bb};
    a = 0.6 + 0.3*q1;
    """
    p.olas.append(Ola(samples=360, aditiva=True, grueso=False, smoothing=0.2,
                      por_punto=liss.format(a="3", b="4", r="0.55", g="1", bb="0.1")))
    p.olas.append(Ola(samples=360, aditiva=True, grueso=False, smoothing=0.2,
                      por_punto=liss.format(a="5", b="3", r="1", g="0.45", bb="0.05")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.9, 0.97) - 0.008;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx - float2(q12, q13);
    float r = length(d);
    float a = atan2(d.y, d.x) + q4*0.2;
    float seg = 0.8976;
    float m = abs(frac(a/seg) - 0.5)*seg;
    float2 u = 0.5 + float2(cos(m), sin(m))*r*(0.9 - 0.15*q10)*aspect.yx;
    float3 c = tex2D(sampler_main, u).xyz + GetBlur1(u)*float3(0.35, 0.15, 0.45);
    c += float3(0.03, 0.0, 0.04);
""" + final(1.4) + "\n}"
    return p


def tunel_del_uno():
    """Tunel procedural: profundidad 1/r y angulo, con franjas torcidas en naranja y morado; el
    uno lo empuja hacia adelante de golpe y el slap tuerce las franjas. Un anillo lima vibra con
    los agudos en la boca."""
    p = nuevo("Tunel del Uno")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fz = fz + (0.012 + 0.03*q1 + 0.10*q10)*dt;
    {acota("fz", DOSPI*10)}
    tw = tw + (0.004 + 0.02*q2)*dt;
    {acota("tw", DOSPI*10)}
    q4 = fz; q5 = tw;
    q12 = 3 + 0.8*q11;
    zoom = 1.0;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.09 + 0.03*q1 + value1*0.02*(0.5 + q3);
    x = 0.5 + rr*cos(t)*q19;
    y = 0.5 + rr*sin(t)*q19;
    r = 0.6; g = 1; b = 0.15; a = 0.35 + 0.6*q3;
    """))
    p.warp = """shader_body
{
    float2 d = uv - 0.5;
    float3 c = tex2D(sampler_main, 0.5 + d*0.97).xyz;
    ret = c*0.9 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d) + 0.002;
    float a = atan2(d.y, d.x);
    float z = 0.3/r + q4*3.0;
    float s = sin(z*2.0 + a*q12 + q5*2.0);
    float f = pow(abs(s), 4.0);
    float k = 0.5 + 0.5*sin(z*0.5 + a);
    float3 pal = lerp(float3(0.45, 0.05, 0.6), float3(1.0, 0.45, 0.0), k);
    float niebla = smoothstep(0.03, 0.35, r);
    float3 c = pal*(0.12 + 0.75*f*(0.7 + 0.5*q1))*niebla;
    c += float3(0.9, 0.7, 0.1)*pow(abs(sin(z*8.0 - a*2.0)), 30.0)*q3*niebla;
    c += tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.3, 0.4, 0.1);
""" + final(1.3) + "\n}"
    return p


def plasma_sincopado():
    """Plasma: suma de senos de baja frecuencia forma manchas grandes y blandas que se derriten
    entre morado, naranja, lima y dorado; el slap empuja la fase de lado y el uno hace hervir."""
    p = nuevo("Plasma Sincopado")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.008 + 0.03*q2 + 0.04*q10)*dt;
    {acota("fa", DOSPI*20)}
    sh = sh + q11*0.05*dt;
    sh = sh*pow(0.995, dt);
    q4 = fa; q5 = sh;
    zoom = 1.0 + 0.02*q1;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=False, smoothing=0.1, por_punto="""
    x = sample;
    y = 0.5 + value1*0.18*(0.6 + q3);
    r = 1; g = 0.85; b = 0.3; a = 0.2 + 0.6*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv + float2(0.0, 0.004)).xyz;
    ret = c*0.88 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    d.x += q5;
    float v = sin(d.x*3.0 + q4) + sin(d.y*4.0 - q4*0.7) + sin((d.x + d.y)*2.5 + q4*1.3)
            + sin(length(d - float2(0.3*sin(q4*0.5), 0.2*cos(q4*0.4)))*6.0 - q4*1.5);
    v = v*(0.8 + 0.3*q1);
    float3 c1 = float3(0.5, 0.05, 0.65);
    float3 c2 = float3(1.0, 0.45, 0.0);
    float3 c3 = float3(0.5, 1.0, 0.1);
    float3 c4 = float3(1.0, 0.8, 0.15);
    float t = 0.5 + 0.5*sin(v*1.2);
    float u = 0.5 + 0.5*sin(v*0.7 + 2.0);
    float3 pal = lerp(lerp(c1, c2, t), lerp(c3, c4, t), u*u);
    float iso = pow(abs(sin(v*3.0 + q4)), 3.0);
    float3 c = pal*(0.15 + 0.55*iso*(0.8 + 0.4*q1)) + tex2D(sampler_main, uv).xyz*0.8;
""" + final(1.2) + "\n}"
    return p


def moire_de_rasgueo():
    """Moire: dos fuentes de anillos muy finos que orbitan se multiplican y dibujan franjas de
    interferencia; los agudos (rasgueo) encienden las lineas, el bajo cambia la frecuencia y el
    slap separa las fuentes."""
    p = nuevo("Moire de Rasgueo")
    p.base.update(decay=0.85, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.006 + 0.03*q2)*dt;
    {acota("orb", DOSPI*10)}
    q4 = orb;
    sep = 0.18 + 0.06*q11 + 0.05*q10;
    q12 = sep*cos(orb);      q13 = sep*0.7*sin(orb*1.3);
    q14 = -sep*cos(orb);     q15 = -sep*0.7*sin(orb*1.3);
    q16 = 70 + 18*q1;
    zoom = 1.0;
    """
    p.warp = """shader_body
{
    ret = tex2D(sampler_main, uv).xyz*0.8 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r1 = length(d - float2(q12, q13));
    float r2 = length(d - float2(q14, q15));
    float a1 = 0.5 + 0.5*sin(r1*q16 - q4*4.0);
    float a2 = 0.5 + 0.5*sin(r2*q16 + q4*3.0);
    float m = a1*a2;
    float beat = 0.5 + 0.5*sin((r1 - r2)*q16*0.5);
    float lin = pow(m, 3.0);
    float3 col = lerp(float3(0.55, 0.05, 0.7), float3(1.0, 0.5, 0.0), beat);
    float3 c = col*(0.22 + lin*(0.9 + 0.8*q3)) + float3(0.9, 0.75, 0.15)*pow(m, 12.0)*(0.2 + q3);
    c *= smoothstep(1.6, 0.3, length(d));
    c += tex2D(sampler_main, uv).xyz;
""" + final(1.3) + "\n}"
    return p


def espirografo_elastico():
    """Espirografo: dos hipotrocoides (dorado y morado) con eco de video espejo; en cada uno
    cambian de numero de lobulos y el radio se estira como liga con el slap."""
    p = nuevo("Espirografo Elastico")
    p.base.update(decay=0.93, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.35, echo_orient=1)
    p.frame = ritmo() + f"""
    k = int(cuenta/4) % 4;
    obj = if(equal(k,0), 3, if(equal(k,1), 5, if(equal(k,2), 4, 7)));
    nk = nk + (obj - nk)*min(0.12*dt, 1);
    q12 = nk;
    fa = fa + (0.01 + 0.05*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    el = el + (q11 - el)*min(0.3*dt, 1);
    q13 = el;
    zoom = 1.0 + 0.03*q1 + 0.05*q10;
    rot = 0.006 + 0.015*q2;
    """
    p.pixel = "zoom = zoom - 0.015*rad;"
    hipo = """
    t = sample*6.2832*{v};
    kk = q12 + {dk};
    dd = 1.5 + 0.3*q13 + 0.2*q3 + 0.3*sin(q4*0.23);
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t*{fy}) - dd*sin(t*kk - q4*{s});
    sc = (0.38 + 0.05*q1 + 0.06*q10 + 0.02*value1)/(1 + dd);
    x = 0.5 + ({cx}*sin(q4*0.31) + px*sc*{ex})*q19*q18;
    y = 0.5 + (0.05*cos(q4*0.41) + py*sc)*q19;
    r = {r}; g = {g}; b = {b}; a = 0.55 + 0.25*q1;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=hipo.format(v="2", dk="0.5", s="1", ex="1.5", cx="0.12", fy="1",
                                            r="1", g="0.75", b="0.1")))
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=hipo.format(v="4", dk="0.25", s="-1.3", ex="1.1", cx="-0.15", fy="2",
                                            r="0.6", g="0.1", b="1")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.9, 0.96) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.25 + GetBlur3(uv)*float3(0.1, 0.03, 0.12);
    c += float3(0.015, 0.0, 0.02);
""" + final(1.2) + "\n}"
    return p


def remolino_lima():
    """Advection: chispas finas repartidas en la pantalla son tragadas por dos vortices; con cada
    slap los vortices dan un tiron lateral y con el uno se aprietan; las estelas forman brazos
    espirales lima y morado."""
    p = nuevo("Remolino Lima")
    p.base.update(decay=0.98, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.004 + 0.02*q2)*dt;
    {acota("orb", DOSPI)}
    q4 = orb;
    q12 = 0.5 + (0.2*cos(orb) + 0.05*q11)*q8;   q13 = 0.5 + 0.18*sin(orb)*q9;
    q14 = 0.5 - (0.2*cos(orb) + 0.05*q11)*q8;   q15 = 0.5 - 0.18*sin(orb)*q9;
    q16 = 0.004 + 0.004*q1 + 0.006*q10;
    zoom = 1.0;
    """
    p.pixel = """
    ax = x - q12; ay = y - q13; d1 = ax*ax + ay*ay + 0.008;
    bx = x - q14; by = y - q15; d2 = bx*bx + by*by + 0.008;
    dx = q16*(-ay/d1 + by/d2);
    dy = q16*(ax/d1 - bx/d2);
    zoom = 1.003 + 0.02*q1;
    """
    p.olas.append(Ola(samples=500, aditiva=True, grueso=True, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    k = rand(2);
    r = if(k, 0.55, 0.6); g = if(k, 1, 0.1); b = if(k, 0.1, 0.95);
    a = 0.35 + 0.5*min(q1 + q3, 1);
    """))
    p.olas.append(Ola(samples=120, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 1; g = 0.8; b = 0.2; a = min(q3*1.4, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.975, 0.98, 0.97) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.3, 0.4, 0.35);
    c += float3(0.02, 0.01, 0.03);
""" + final(1.5) + "\n}"
    return p


def recursion_dorada():
    """Recursion: un cuadrado dorado y un triangulo morado de borde fino se dibujan cada cuadro y
    el feedback los agranda girando (zoom > 1): quedan anidados al infinito hacia afuera, como un
    tunel de poligonos. El uno da un empujon de zoom y abre una capa nueva; el slap invierte el giro."""
    p = nuevo("Recursion Dorada")
    p.base.update(decay=0.97, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.01 + 0.03*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    zoom = 1.045 + 0.04*q1 + 0.06*q10;
    rot = 0.02 + 0.03*q2 + 0.05*q11;
    """
    p.figuras.append(Figura(lados=4, aditiva=True, borde_grueso=True, a=0.0, a2=0.0, borde_a=1.0,
                            por_cuadro="""
    rad = 0.12 + 0.03*q1 + 0.04*q10;
    ang = q4;
    x = 0.5; y = 0.5;
    border_r = 1; border_g = 0.72 + 0.2*q3; border_b = 0.1;
    border_a = 0.55 + 0.4*q1;
    """))
    p.figuras.append(Figura(lados=3, aditiva=True, borde_grueso=False, a=0.0, a2=0.0, borde_a=1.0,
                            por_cuadro="""
    rad = 0.09 + 0.03*q1 + 0.03*q10;
    ang = -q4*1.3;
    x = 0.5; y = 0.5;
    border_r = 0.65; border_g = 0.15; border_b = 1;
    border_a = 0.45 + 0.4*q2;
    """))
    p.figuras.append(Figura(lados=6, aditiva=True, borde_grueso=False, a=0.0, a2=0.0, borde_a=1.0,
                            por_cuadro="""
    rad = 0.06 + 0.03*q3;
    ang = q4*0.6;
    x = 0.5; y = 0.5;
    border_r = 0.5; border_g = 1; border_b = 0.1;
    border_a = min(q3*1.2, 0.9);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.99, 0.96, 0.98) - 0.003;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.4, 0.25, 0.3);
    c += float3(0.02, 0.005, 0.02);
""" + final(1.3) + "\n}"
    return p


def fractal_de_groove():
    """Fractal por funciones iteradas: cada cuadro la imagen se reemplaza por dos copias suyas
    giradas y encogidas; el atractor (como un dragon de luz) se abre con el bajo, su giro se
    invierte en cada uno y el slap lo empuja de lado."""
    p = nuevo("Fractal de Groove")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    sg = if(uno, -sg + equal(sg, 0)*2, sg);
    sg = if(equal(sg, 0), 1, sg);
    sent = sent + (sg - sent)*min(0.1*dt, 1);
    gi = gi + (0.004 + 0.02*q2)*dt*sent;
    {acota("gi", DOSPI)}
    q4 = 0.785 + 0.35*sin(gi) + 0.1*q11;
    q5 = 1.45 - 0.15*q1 - 0.1*q10;
    q12 = 0.18 + 0.03*sin(time*0.13);
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=240, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.06 + 0.03*q1 + value1*0.03;
    x = 0.5 + rr*cos(t)*q19*2;
    y = 0.5 + rr*sin(t*2)*q19*2;
    r = 1; g = 0.55 + 0.3*q3; b = 0.1; a = 1;
    """))
    p.warp = """shader_body
{
    float2 p = uv - 0.5;
    float ca = cos(q4);
    float sa = sin(q4);
    float2 d1 = (p - float2(q12, 0.0))*q5;
    float2 d2 = (p + float2(q12, 0.0))*q5;
    float2 u1 = 0.5 + float2(d1.x*ca - d1.y*sa, d1.x*sa + d1.y*ca);
    float2 u2 = 0.5 + float2(-d2.x*ca + d2.y*sa, -d2.x*sa - d2.y*ca);
    float m1 = step(abs(u1.x - 0.5), 0.49)*step(abs(u1.y - 0.5), 0.49);
    float m2 = step(abs(u2.x - 0.5), 0.49)*step(abs(u2.y - 0.5), 0.49);
    float3 c = tex2D(sampler_main, u1).xyz*m1*float3(0.75, 1.0, 0.4);
    c = max(c, tex2D(sampler_main, u2).xyz*m2*float3(0.95, 0.5, 1.0));
    ret = c*0.995 - 0.002;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.2 + GetBlur1(uv)*0.9 + GetBlur2(uv)*float3(0.4, 0.15, 0.45);
    c += float3(0.05, 0.01, 0.06);
""" + final(1.7) + "\n}"
    return p


PRESETS = [contoneo_en_espejo, tunel_del_uno, plasma_sincopado, moire_de_rasgueo,
           espirografo_elastico, remolino_lima, recursion_dorada, fractal_de_groove]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
