"""Genera los presets projectK de Drill (drill de Chicago, UK drill, NY drill).

Uso: python gen_drill.py   -> regenera todo en presets_projectK/Drill

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
remolinos, espirografos, plasma, moire, recursion). Nada figurativo: ni objetos, ni paisajes,
ni texto. El genero se nota solo en:
- la paleta: negro, gris azulado y blanco frio (acero, escarcha), casi sin saturacion;
- el caracter del movimiento: oscuro, contenido, con tension (derivas lentas, giros que se
  frenan, nada alegre);
- la respuesta al ritmo:
  * graves (q1)  -> pulso de escala/zoom y brillo;
  * el 808 que DESLIZA (q20/q23): en cada golpe de bajo se elige un nuevo "tono" y una variable
    se desliza hacia el (portamento). Ese deslizamiento (q20 = posicion, q23 = velocidad del
    glide con signo) curva tuneles, cambia frecuencias de moire y tuerce las figuras: el
    "grave que cambia de tono" se ve como una deformacion continua, no como un salto;
  * medios (q2)  -> giro y forma;
  * agudos (q3)  -> destellos finos; q21 = envolvente de cada hi-hat (muy corta) y q22 = su
    posicion en un ciclo de tres (los hi-hats sincopados en tresillo): los destellos se mueven
    a saltos 1-2-3.

Las 8 tecnicas:
  1. Glide de Acero        - tunel procedural (1/r, angulo) en el comp cuya curvatura sigue el
                             glide del 808; anillos gris azulado, filos blancos con los hi-hats.
  2. Simetria Helada       - feedback liquido (remolino per_pixel) doblado en caleidoscopio de
                             6 pliegues; el angulo de los pliegues salta en tresillo con los hats.
  3. Interferencia Tensa   - moire de dos fuentes de anillos finos cuya separacion y frecuencia
                             se deslizan con el 808.
  4. Espirografo Nocturno  - dos epitrocoides abiertos blanco frio y azul acero con estelas que
                             se encogen; el glide cambia el numero de lazos.
  5. Isolineas de Sombra   - curvas de nivel de un plasma dibujadas en el warp: estelas torcidas
                             que se arrastran, en grises azulados.
  6. Recursion Cuadrada    - poligonos finos anidados al infinito por zoom+giro en el feedback;
                             el giro se frena y se invierte con el glide (tension).
  7. Vortice de Escarcha   - chispas finas arrastradas por dos vortices que orbitan; los
                             hi-hats sincopados siembran rafagas.
  8. Fractal de Hielo      - sistema de funciones iteradas en el warp (tres copias giradas):
                             un atractor que se abre con el bajo y se tuerce con el glide.

Aspecto (igual que Salsa): en shaders (uv - 0.5)/aspect.yx; en olas un circulo de radio R va
con R*q19 en los dos ejes y q18 estira en x para el formato ancho; en figuras x por q8, y por q9.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Drill")
GENERO = "Drill"
DOSPI = 6.2832


def ritmo(kb=0.84, km=0.86, kt=0.70, refr=0.16, umbral=1.22, glide=0.05):
    """Bloque per_frame comun (drill: ~140 BPM en medio tiempo, 808 largos, hats rapidos).

    q1 graves, q2 medios, q3 agudos (envolventes con caida normalizada por fps),
    q6 contador de golpes de bajo, q7 envolvente del ultimo golpe,
    q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de ancho,
    q20 posicion del glide del 808 (0..1), q23 velocidad del glide (-1..1),
    q21 envolvente del hi-hat, q22 posicion del hat en el ciclo de tres (0,1,2).
    Variables: dt (60/fps), golpe, hat.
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
    obj = if(golpe, obj + 0.29 + rand(100)*0.0042, obj);
    obj = obj - int(obj);
    sl0 = sl;
    sl = sl + (obj - sl)*min({glide}*dt, 1);
    vel = min(max((sl - sl0)/max(dt, 0.1)*14, -1), 1);
    hat = above(treb, max(1.15, treb_att*1.18))*above(time, th + 0.07);
    th = if(hat, time, th);
    ch = ch + hat;
    ch = ch - int(ch/3)*3;
    vh = if(hat, 1, vh*pow(0.55, dt));
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg;
    q20 = sl; q23 = vel; q21 = vh; q22 = ch;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


def acota(var, periodo):
    """Corta un acumulador a un multiplo de su periodo visual (evita perdida de precision)."""
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def final(ganancia=1.4, pulso=0.22):
    """Cierre del comp: pulso de brillo con los graves y mapeo suave que no quema."""
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def glide_de_acero():
    """Tunel procedural en el comp: profundidad 1/r y angulo; el eje del tunel se curva siguiendo
    el glide del 808 (el centro se arrastra mientras el tono se desliza) y los anillos laten con
    el bajo. Los hi-hats encienden filos blancos en un sector que salta 1-2-3."""
    p = nuevo("Glide de Acero")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    pr = pr + (0.012 + 0.05*q1)*dt;
    {acota("pr", DOSPI*20)}
    gi = gi + (0.002 + 0.01*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = pr; q5 = gi;
    q10 = 0.12*sin(q20*6.2832);
    q11 = 0.07*cos(q20*6.2832*1.5);
    zoom = 1.0 + 0.03*q1; rot = 0;
    """
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, por_punto="""
    t = sample*6.2832;
    rr = 0.05 + 0.03*q1 + value1*0.02;
    x = 0.5 + rr*cos(t)*q19;
    y = 0.5 + rr*sin(t)*q19;
    r = 0.7; g = 0.8; b = 1; a = 0.5;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.9 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float2 e = d - float2(q10, q11)*saturate(r*3.0);
    float re = length(e) + 0.02;
    float a = atan2(e.y, e.x);
    float z = 0.35/re + q4;
    float anillo = pow(abs(sin(z*3.0)), 6.0);
    float rayo = pow(abs(sin(a*4.0 + q5 + z*0.3*q23)), 14.0);
    float sector = step(0.5, sin(a*1.5 + q22*2.094)) * q21;
    float prof = saturate(re*1.6);
    float3 gris = float3(0.30, 0.38, 0.50);
    float3 frio = float3(0.78, 0.88, 1.0);
    float3 c = gris*anillo*(0.35 + 0.5*q1) + frio*rayo*0.25 + frio*anillo*sector*0.45;
    c = c*prof + gris*0.05*prof;
    c += tex2D(sampler_main, uv).xyz*0.6;
""" + final(1.5) + "\n}"
    return p


def simetria_helada():
    """Caleidoscopio de 6 pliegues sobre un feedback liquido: un remolino per_pixel arrastra
    curvas finas; el comp dobla la imagen en sectores cuyo angulo salta con los hi-hats en
    tresillo y gira despacio con los medios."""
    p = nuevo("Simetria Helada")
    p.base.update(decay=0.96, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.006 + 0.025*q2)*dt;
    {acota("fl", DOSPI*10)}
    sa = sa + ((q22*0.35) - sa)*min(0.3*dt, 1);
    q4 = fl; q5 = sa + 0.15*sin(time*0.07);
    zoom = 1.01 + 0.05*q1;
    """
    p.pixel = """
    rot = 0.03*sin(rad*8 - q4*2)*(0.5 + q2) + 0.02*q23;
    dx = 0.004*sin(y*10 + q4);
    dy = 0.004*cos(x*8 - q4*1.3);
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, smoothing=0.3, por_punto="""
    t = sample*6.2832;
    rr = 0.12 + 0.08*sin(t*3 + q4*2) + 0.06*q1 + value1*0.05;
    x = 0.5 + rr*cos(t + q4)*q19;
    y = 0.5 + rr*sin(t*2 - q4)*q19;
    r = 0.55 + 0.4*q3; g = 0.68 + 0.3*q3; b = 0.95; a = 0.6;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.965, 0.98) - 0.006;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x) + q5;
    float s = 1.0472;
    float k = a/s;
    float f = abs(frac(k) - 0.5)*s;
    float2 p = float2(cos(f), sin(f))*r;
    float2 m = 0.5 + p*aspect.yx;
    float3 c = tex2D(sampler_main, m).xyz*1.2 + GetBlur1(m)*float3(0.25, 0.3, 0.4);
    float l = dot(c, float3(0.3, 0.4, 0.3));
    c = lerp(float3(l, l, l), c, 0.5)*float3(0.75, 0.88, 1.1);
    c += float3(0.02, 0.025, 0.04);
""" + final(1.4) + "\n}"
    return p


def interferencia_tensa():
    """Moire de dos fuentes de anillos finos: la separacion entre los centros y la frecuencia de
    los anillos se deslizan con el 808, asi las franjas de interferencia se doblan y corren
    como un grave que cambia de tono. Un feedback suave deja la estela de las franjas."""
    p = nuevo("Interferencia Tensa")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.02 + 0.12*q1)*dt;
    {acota("fa", DOSPI*20)}
    gi = gi + (0.003 + 0.012*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = fa; q5 = gi;
    q10 = 0.10 + 0.18*q20;
    q11 = 38 + 22*q20;
    zoom = 1.0; rot = 0;
    """
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.85 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float2 o = float2(cos(q5), sin(q5))*q10;
    float r1 = length(d - o);
    float r2 = length(d + o);
    float v1 = sin(r1*q11 - q4*2.0);
    float v2 = sin(r2*q11 - q4*2.0 + q23*3.0);
    float m = v1*v2;
    float fino = pow(abs(m), 2.0);
    float caida = saturate(1.2 - length(d)*1.1);
    float3 gris = float3(0.35, 0.45, 0.6);
    float3 frio = float3(0.85, 0.92, 1.0);
    float3 c = lerp(gris, frio, step(0.0, m)*saturate(q3 + q21*0.6))*fino*caida*(0.6 + 0.7*q1);
    c += tex2D(sampler_main, uv).xyz*0.5;
""" + final(1.5) + "\n}"
    return p


def espirografo_nocturno():
    """Dos epitrocoides abiertos (no cierran: k no entero) en blanco frio y azul acero; el
    numero de lazos sigue el glide del 808 y el feedback los encoge hacia el centro, dejando un
    tunel de trazos finos que gira con los medios."""
    p = nuevo("Espirografo Nocturno")
    p.base.update(decay=0.93, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.008 + 0.04*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    q10 = 3.3 + 3.0*q20;
    zoom = 0.975 - 0.03*q1;
    rot = 0.006 + 0.03*q23;
    """
    epi = """
    t = sample*6.2832*2;
    kk = q10 + {dk};
    dd = 0.9 + 0.3*sin(q4*0.4);
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t) - dd*sin(t*kk - q4*{s});
    sc = (0.40 + 0.08*q1 + 0.02*value1)/(1 + dd);
    x = 0.5 + px*sc*q19*{ex};
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g}; b = {b}; a = 0.45 + 0.3*q1;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="1", dk="0", ex="1.5", r="0.85", g="0.92", b="1")))
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="-1", dk="0.5", ex="1.2", r="0.3", g="0.45", b="0.75")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.96, 0.985) - 0.005;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.2, 0.25, 0.35);
    c += GetBlur2(uv)*0.1*q21;
    c += float3(0.012, 0.016, 0.026);
""" + final(1.3) + "\n}"
    return p


def isolineas_de_sombra():
    """Curvas de nivel de un plasma lento dibujadas en el warp: cada cuadro se suman lineas finas
    donde el plasma cruza ciertos valores y el feedback las arrastra torcidas. El glide del 808
    corre el nivel de las lineas (se deslizan como el tono) y el bajo las ensancha."""
    p = nuevo("Isolineas de Sombra")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.004 + 0.02*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    q5 = q20*6.2832;
    zoom = 1.006 + 0.03*q1;
    rot = 0.004*sin(time*0.05);
    """
    p.pixel = """
    dx = 0.003*sin(y*6 + q4*1.3);
    dy = 0.003*cos(x*5 - q4);
    """
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*0.94 - 0.004;
    float2 d = (uv_orig - 0.5)/aspect.yx;
    float v = sin(d.x*5.0 + q4) + sin(d.y*6.0 - q4*0.7) + sin(length(d)*9.0 - q4*1.4)
            + sin((d.x - d.y)*4.0 + q4*0.5);
    float lin = pow(abs(sin(v*2.5 + q5)), 40.0 - 25.0*saturate(q1));
    c += float3(0.30, 0.38, 0.52)*lin*0.25;
    ret = c;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.3 + GetBlur1(uv)*float3(0.2, 0.25, 0.35);
    float l = dot(c, float3(0.3, 0.4, 0.3));
    c = lerp(float3(0.25, 0.32, 0.45)*l*2.0, float3(0.9, 0.95, 1.0), saturate(l*1.6 - 0.9 + q21*0.15));
""" + final(1.3) + "\n}"
    return p


def recursion_cuadrada():
    """Recursion: cuadrados de borde fino dibujados en el centro y un feedback con zoom hacia
    afuera y giro dejan una serie infinita de marcos anidados. El giro se frena y cambia de
    sentido con el glide del 808 (tension) y el bajo empuja la serie hacia afuera."""
    p = nuevo("Recursion Cuadrada")
    p.base.update(decay=0.985, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    ga = ga + (0.006 + 0.02*q2)*dt;
    {acota("ga", DOSPI*10)}
    q4 = ga;
    zoom = 1.035 + 0.05*q1;
    rot = 0.02*sin(q20*6.2832) + 0.03*q23;
    """
    p.figuras.append(Figura(lados=4, instancias=1, aditiva=True, borde_grueso=False, rad=0.1,
                            r=0, g=0, b=0, a=0, por_cuadro="""
    rad = 0.06 + 0.03*q1;
    ang = q4 + 0.7854;
    border_r = 0.55 + 0.3*q3; border_g = 0.68 + 0.25*q3; border_b = 1; border_a = 0.9;
    x = 0.5; y = 0.5;
    """))
    p.figuras.append(Figura(lados=4, instancias=1, aditiva=True, borde_grueso=False, rad=0.1,
                            r=0, g=0, b=0, a=0, por_cuadro="""
    rad = 0.035 + 0.02*q21;
    ang = -q4*1.5;
    border_r = 0.85; border_g = 0.92; border_b = 1; border_a = 0.3 + 0.7*q21;
    x = 0.5; y = 0.5;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.965, 0.975, 0.99) - 0.004;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.25, 0.3, 0.42);
    c += float3(0.015, 0.02, 0.03);
""" + final(1.4) + "\n}"
    return p


def vortice_de_escarcha():
    """Campo de flujo de dos vortices que orbitan despacio: chispas finas sembradas al azar se
    enroscan en espirales de escarcha. Los hi-hats sincopados siembran rafagas extra en un tercio
    distinto de la pantalla segun su posicion en el tresillo; el bajo aprieta los vortices."""
    p = nuevo("Vortice de Escarcha")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.003 + 0.012*q2)*dt;
    {acota("orb", DOSPI)}
    q4 = orb;
    q10 = 0.5 + 0.2*cos(orb)*q8;         q11 = 0.5 + 0.2*sin(orb)*q9;
    q12 = 0.5 - 0.2*cos(orb)*q8;         q13 = 0.5 - 0.2*sin(orb)*q9;
    q16 = 0.004 + 0.006*q1 + 0.002*abs(q23);
    zoom = 1.0;
    """
    p.pixel = """
    ax = x - q10; ay = y - q11; d1 = ax*ax + ay*ay + 0.008;
    bx = x - q12; by = y - q13; d2 = bx*bx + by*by + 0.008;
    dx = q16*(-ay/d1 - by/d2);
    dy = q16*(ax/d1 + bx/d2);
    zoom = 1.003 + 0.02*q1 - 0.01*rad;
    """
    p.olas.append(Ola(samples=400, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 0.55; g = 0.66; b = 0.85;
    a = 0.2 + 0.8*min(q1, 1);
    """))
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, puntos=True, por_punto="""
    x = (q22 + rand(1000)*0.001)/3;
    y = 0.15 + rand(1000)*0.0007;
    r = 0.9; g = 0.95; b = 1; a = q21*0.9;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.975, 0.98, 0.99) - 0.005;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = dot(c, float3(0.3, 0.4, 0.3));
    float3 col = lerp(float3(0.22, 0.3, 0.45), float3(0.9, 0.95, 1.0), saturate(l*1.5 - 0.3))*saturate(l*4.5);
    c = col*(0.85 + 0.9*q1) + GetBlur1(uv)*float3(0.15, 0.2, 0.3)*(0.5 + q1);
    c += float3(0.012, 0.016, 0.026);
""" + final(1.6, 0.5) + "\n}"
    return p


def fractal_de_hielo():
    """Sistema de funciones iteradas en el warp: cada cuadro la pantalla se reduce a tres copias
    giradas alrededor del centro; el atractor resultante se abre con cada golpe de bajo, se
    tuerce con el glide del 808 y gira despacio con los medios."""
    p = nuevo("Fractal de Hielo")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.003 + 0.02*q2)*dt;
    {acota("gi", DOSPI)}
    q4 = gi + 0.6*(q20 - 0.5);
    q5 = 1.95 - 0.22*q1;
    orb = orb + 0.002*dt;
    {acota("orb", DOSPI)}
    dd = 0.25 + 0.03*sin(time*0.13);
    q10 = dd*cos(orb);          q11 = dd*sin(orb);
    q12 = dd*cos(orb + 2.094);  q13 = dd*sin(orb + 2.094);
    q14 = dd*cos(orb + 4.189);  q15 = dd*sin(orb + 4.189);
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.10 + 0.05*q1 + value1*0.04;
    x = 0.5 + rr*cos(t*2)*cos(t)*q19*2;
    y = 0.5 + rr*cos(t*2)*sin(t)*q19*2;
    r = 0.75 + 0.25*q21; g = 0.85 + 0.15*q21; b = 1; a = 1;
    """))
    p.warp = """shader_body
{
    float2 p = uv - 0.5;
    float ca = cos(q4);
    float sa = sin(q4);
    float2 d1 = (p - float2(q10, q11))*q5;
    float2 d2 = (p - float2(q12, q13))*q5;
    float2 d3 = (p - float2(q14, q15))*q5;
    float2 u1 = 0.5 + float2(d1.x*ca - d1.y*sa, d1.x*sa + d1.y*ca);
    float2 u2 = 0.5 + float2(d2.x*ca + d2.y*sa, -d2.x*sa + d2.y*ca);
    float2 u3 = 0.5 + float2(d3.x*sa - d3.y*ca, d3.x*ca + d3.y*sa);
    float m1 = step(abs(u1.x - 0.5), 0.49)*step(abs(u1.y - 0.5), 0.49);
    float m2 = step(abs(u2.x - 0.5), 0.49)*step(abs(u2.y - 0.5), 0.49);
    float m3 = step(abs(u3.x - 0.5), 0.49)*step(abs(u3.y - 0.5), 0.49);
    float3 c = tex2D(sampler_main, u1).xyz*m1*float3(0.8, 0.88, 1.0);
    c = max(c, tex2D(sampler_main, u2).xyz*m2*float3(0.6, 0.72, 0.95));
    c = max(c, tex2D(sampler_main, u3).xyz*m3*float3(0.9, 0.95, 1.0));
    ret = c*0.995 - 0.002;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.1 + GetBlur1(uv)*0.8 + GetBlur2(uv)*float3(0.2, 0.28, 0.45);
    c = c*float3(0.8, 0.9, 1.05) + float3(0.02, 0.025, 0.04);
""" + final(1.6) + "\n}"
    return p


PRESETS = [glide_de_acero, simetria_helada, interferencia_tensa, espirografo_nocturno,
           isolineas_de_sombra, recursion_cuadrada, vortice_de_escarcha, fractal_de_hielo]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
