"""Genera los presets projectK de Math Rock (math rock, midwest emo tecnico, post-rock anguloso).

Uso: python gen_math_rock.py   -> regenera todo en presets_projectK/Math Rock

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
moire, tuneles, plasma, recursion). Nada figurativo: ni objetos, ni paisajes, ni texto.
El genero se nota solo en:
- la paleta: verde agua, coral, amarillo y blanco (el blanco solo en crestas finas);
- el caracter del movimiento: geometria precisa que avanza a saltos exactos (tapping) y dos
  patrones casi iguales que corren a velocidades ligeramente distintas y se desfasan;
- la respuesta al ritmo con compases cambiantes: los golpes de bajo se cuentan en compases de
  7, 5, 6 y 4 tiempos que se alternan; el primer tiempo de cada compas (acento) da un empujon
  extra y la cantidad de tiempos del compas decide numero de lados, sectores o brazos.

Sincronia comun (ver ritmo()):
  q1 graves (pulso de escala/zoom/brillo), q2 medios (giro/forma), q3 agudos (chispa fina,
  tapping), q6 cuenta de golpes, q7 envolvente del ultimo golpe, q10 posicion en el compas,
  q11 envolvente del acento (primer tiempo), q13 tiempos del compas actual (7/5/6/4),
  q12 escalon suavizado que avanza una fraccion exacta por golpe; q8/q9 aspecto de figuras,
  q19 aspecto de olas, q18 factor de ancho. Caidas normalizadas por fps (dt = 60/fps).

Tecnicas (una distinta por preset):
  1. Desfase de Reich      - moire de dos fuentes de anillos con frecuencias casi iguales que se
                             desfasan; el bajo empuja los anillos.
  2. Compas Impar          - poligono estrellado {n/k} (n = tiempos del compas) que gira a saltos
                             exactos en cada golpe, con estela de feedback que se expande.
  3. Tapping Cristalino    - caleidoscopio de 6 sectores sobre feedback liquido sembrado con
                             chispas de los agudos.
  4. Rejilla Desfasada     - celosia de rombos dibujada en el warp: cada fila corre a otra
                             velocidad (desfase) y salta un paso por golpe; estela con zoom.
  5. Tunel Poliritmico     - tunel procedural (1/r, angulo) con tantos sectores como tiempos del
                             compas; el bajo acelera el viaje.
  6. Recursion Angular     - dos poligonos de borde fino anidados al infinito por feedback con
                             zoom hacia dentro y giro que avanza a saltos desfasados.
  7. Plasma Escalonado     - plasma de interferencia cuantizado en terrazas de color con curvas
                             de nivel; la fase salta en cada golpe.
  8. Vortices Contrapuestos - dos vortices que giran en sentidos opuestos arrastran chispas;
                             intercambian sentido en cada acento.

Aspecto: en shaders se usa (uv - 0.5)/aspect.yx (coordenadas en alturas); en olas un circulo de
radio R va con R*q19 en los dos ejes; en figuras x se escala por q8 e y por q9.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Math Rock")
GENERO = "Math Rock"
DOSPI = 6.2832


def ritmo(kb=0.78, km=0.84, kt=0.66, refr=0.12, umbral=1.2):
    """Bloque per_frame comun: envolventes, contador de golpes y compases cambiantes.

    q1 graves, q2 medios, q3 agudos (lo que pasa por encima del nivel normal, con caida),
    q6 contador de golpes (0..239), q7 envolvente del ultimo golpe, q10 posicion en el compas,
    q11 acento (primer tiempo), q13 tiempos del compas (7, 5, 6, 4 en ciclo), q12 escalon
    suavizado (avanza 1/q13 de vuelta por golpe), q8/q9 aspecto de figuras, q19 aspecto de olas,
    q18 factor de ancho. Variables: dt (60/fps), golpe, tg, posc, lenc, med, esc, escv.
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
    vg = if(golpe, 1, vg*pow({kb}, dt));
    lenc = if(below(lenc, 1), 7, lenc);
    posc = posc + golpe;
    nuevo = golpe*above(posc, lenc - 0.5);
    posc = if(nuevo, 0, posc);
    med = (med + nuevo) % 4;
    lenc = if(nuevo, if(equal(med, 0), 7, if(equal(med, 1), 5, if(equal(med, 2), 6, 4))), lenc);
    acento = golpe*equal(posc, 0);
    va = if(acento, 1, va*pow(0.86, dt));
    esc = esc + golpe/lenc;
    escv = escv + (esc - escv)*min(0.35*dt, 1);
    envu = above(esc, 40)*40;
    esc = esc - envu; escv = escv - envu;
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg;
    q10 = posc; q11 = va; q12 = escv; q13 = lenc;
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
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1 + 0.5*q11, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def desfase_de_reich():
    """Moire: dos fuentes de anillos con frecuencia casi igual (40 y 41.5) que se mueven en
    orbitas desfasadas; donde coinciden nacen franjas amarillas. El bajo empuja los anillos."""
    p = nuevo("Desfase de Reich")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    o1 = o1 + (0.006 + 0.03*q2)*dt;
    {acota("o1", DOSPI*10)}
    o2 = o2 + (0.006 + 0.03*q2)*dt*1.07;
    {acota("o2", DOSPI*10)}
    em1 = em1 + (0.05 + 0.5*q1 + 0.3*q11)*dt;
    {acota("em1", DOSPI*20)}
    q4 = o1; q5 = o2; q14 = em1;
    zoom = 1.0; rot = 0;
    """
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float2 c1 = float2(0.22*sin(q4), 0.12*cos(q4*1.3));
    float2 c2 = float2(-0.22*sin(q5), -0.12*cos(q5*1.3));
    float r1 = length(d - c1);
    float r2 = length(d - c2);
    float g1 = pow(abs(sin(r1*40.0 - q14)), 4.0);
    float g2 = pow(abs(sin(r2*41.5 - q14*1.06)), 4.0);
    float mo = g1*g2;
    float3 c = float3(0.05, 0.75, 0.62)*g1*0.55 + float3(1.0, 0.42, 0.32)*g2*0.55;
    c += float3(1.0, 0.85, 0.3)*mo*(0.5 + 0.8*q1 + 0.4*q11);
    c += float3(0.9, 1.0, 1.0)*pow(mo, 6.0)*q3*0.6;
""" + final(1.3, 0.35) + "\n}"
    return p


def compas_impar():
    """Poligono estrellado {n/k} con n = tiempos del compas; gira a saltos exactos de una
    fraccion de vuelta por golpe (tapping) y una segunda copia corre 7 % mas rapido (desfase).
    El feedback con zoom hacia afuera deja una estela de anillos poligonales."""
    p = nuevo("Compas Impar")
    p.base.update(decay=0.92, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    q14 = q12*6.2832;
    q15 = q12*6.2832*1.07 + 0.3;
    zoom = 1.025 + 0.07*q1 + 0.03*q11;
    rot = 0.01*sin(time*0.3) + 0.03*q2*if(med % 2, 1, -1);
    """
    estrella = """
    n = q13;
    k = if(equal(n, 7), {k7}, if(equal(n, 5), 2, 1));
    lz = int(sample*3);
    s = (sample*3 - lz)*n;
    i = int(s);
    f = s - i;
    fl = {fase} + lz*(0.21 + 0.4*q2);
    a1 = i*k*6.2832/n + fl;
    a2 = (i + 1)*k*6.2832/n + fl;
    px = cos(a1)*(1 - f) + cos(a2)*f;
    py = sin(a1)*(1 - f) + sin(a2)*f;
    bo = (0.45 + 0.25*sin(time*0.4 + lz))*sin(f*3.1416);
    px = px - (cos(a2) - cos(a1))*0 + (sin(a2) - sin(a1))*bo;
    py = py - (cos(a2) - cos(a1))*bo;
    rr = {rad}*(0.75 + 0.15*lz)*(1 + 0.25*q1 + 0.1*q11) + 0.01*value1;
    x = 0.5 + px*rr*q19;
    y = 0.5 + py*rr*q19;
    r = {r}; g = {g}; b = {b}; a = 0.6 - 0.15*lz;
    """
    p.olas.append(Ola(samples=900, aditiva=True, grueso=True, smoothing=0.0,
                      por_punto=estrella.format(k7="3", fase="q14", rad="0.28",
                                                r="0.1", g="0.95", b="0.8")))
    p.olas.append(Ola(samples=900, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=estrella.format(k7="2", fase="q15", rad="0.18",
                                                r="1", g="0.45", b="0.35")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.9, 0.92, 0.88) - 0.016;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.12, 0.15, 0.1);
    c += float3(0.0, 0.015, 0.012);
""" + final(1.3) + "\n}"
    return p


def tapping_cristalino():
    """Caleidoscopio de 6 sectores sobre feedback liquido: los agudos siembran chispas (tapping)
    en un anillo, el remolino per_pixel las estira y el comp las dobla en espejo."""
    p = nuevo("Tapping Cristalino")
    p.base.update(decay=0.97, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.008 + 0.04*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q5 = q12*6.2832/6;
    zoom = 1.0;
    """
    p.pixel = """
    rot = (0.05 + 0.06*q2)*sin(rad*8 - q4*2);
    zoom = 1.03 + 0.05*q1 - 0.02*rad;
    dx = 0.004*sin(y*12 + q4);
    """
    p.olas.append(Ola(samples=110, aditiva=True, grueso=True, puntos=True, por_punto="""
    an = rand(6283)*0.001;
    rr = 0.09 + rand(1000)*0.00008 + 0.04*q1;
    x = 0.5 + rr*cos(an)*q19;
    y = 0.5 + rr*sin(an)*q19;
    k = rand(3);
    r = if(equal(k, 0), 0.05, 1); g = if(equal(k, 1), 0.4, if(equal(k, 0), 0.9, 0.8)); b = if(equal(k, 0), 0.7, if(equal(k, 1), 0.3, 0.15));
    a = 0.35 + 0.65*min(q3*1.5 + q7*0.4, 1);
    """))
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, smoothing=0.0, por_punto="""
    u = sample*2 - 1;
    an = q4*0.7;
    x = 0.5 + (u*0.35*cos(an) - value1*0.05*sin(an))*q19;
    y = 0.5 + (u*0.35*sin(an) + value1*0.05*cos(an))*q19;
    r = 1; g = 0.85; b = 0.25; a = 0.5 + 0.4*q2;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.96, 0.975, 0.97) - 0.006;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x) + q5;
    float s = 1.0472;
    float f = frac(a/s);
    a = abs(f - 0.5)*s;
    float2 m = 0.5 + float2(cos(a), sin(a))*r*aspect.yx;
    float3 c = tex2D(sampler_main, m).xyz + GetBlur1(m)*float3(0.2, 0.35, 0.3);
    c += float3(0.0, 0.02, 0.018);
""" + final(1.4) + "\n}"
    return p


def rejilla_desfasada():
    """Celosia de rombos dibujada dentro del warp (entra al feedback): cada fila corre a una
    velocidad un poco distinta (desfase) y salta un paso por golpe; el zoom hacia afuera deja
    estelas que se cruzan como moire."""
    p = nuevo("Rejilla Desfasada")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    dr = dr + (0.01 + 0.03*q2)*dt;
    {acota("dr", 160)}
    q4 = dr;
    q5 = q12*2;
    q14 = 0.18 + 0.2*q1 + 0.1*q11;
    zoom = 1.0;
    """
    p.pixel = "zoom = 1.012 + 0.04*q1; rot = 0.004*sin(time*0.2);"
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*0.94 - 0.006;
    float2 d = (uv - 0.5)/aspect.yx;
    float fy = d.y*7.0 + 3.5;
    float fila = fy - frac(fy);
    float vel = 1.0 + fila*0.0625;
    float gx = frac(d.x*7.0 + q4*vel + q5*(1.0 + fila*0.5));
    float gy = frac(fy);
    float dm = abs(gx - 0.5) + abs(gy - 0.5);
    float borde = saturate(1.0 - abs(dm - q14)*9.0);
    float lado = frac(fila*0.5);
    float3 col = lerp(float3(0.1, 0.85, 0.7), float3(1.0, 0.45, 0.35), step(0.25, lado));
    col = lerp(col, float3(1.0, 0.85, 0.3), saturate(q3*0.8));
    ret = saturate(c + col*borde*0.22);
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.5 + GetBlur1(uv)*0.5;
""" + final(1.3) + "\n}"
    return p


def tunel_poliritmico():
    """Tunel procedural (1/r, angulo) con tantos sectores como tiempos del compas; los anillos
    alternan verde agua y coral y los bordes encienden amarillo. El bajo acelera el viaje, los
    medios tuercen los sectores y el giro avanza a saltos por golpe."""
    p = nuevo("Tunel Poliritmico")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    vi = vi + (0.3 + 2.5*q1 + 0.8*q11)*dt/60;
    {acota("vi", 40)}
    tw = tw + (0.1 + 0.6*q2)*dt/60;
    {acota("tw", DOSPI*10)}
    q4 = vi; q5 = tw;
    q14 = q12*6.2832/7;
    q15 = 0.06*sin(time*0.37);
    q16 = 0.04*cos(time*0.29);
    """
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx - float2(q15, q16);
    float r = length(d) + 0.001;
    float z = 0.25/r + q4;
    float a = atan2(d.y, d.x)/6.2832 + 0.5;
    float u = a*q13 + z*0.15*sin(q5) + q14;
    float fu = frac(u);
    float fz = frac(z);
    float anillo = frac(z*0.5);
    float3 col = lerp(float3(0.05, 0.8, 0.65), float3(1.0, 0.42, 0.3), step(0.5, anillo));
    float borde = saturate(1.0 - min(min(fu, 1.0 - fu), min(fz, 1.0 - fz))*14.0);
    float3 c = col*0.35*step(0.5, frac(u*0.5 + z*0.5 + 0.25)) + float3(1.0, 0.88, 0.35)*borde*(0.6 + 0.6*q3);
    float prof = saturate(r*3.0);
    c *= prof*prof;
""" + final(1.4, 0.4) + "\n}"
    return p


def recursion_angular():
    """Dos poligonos de borde fino (lados = tiempos del compas y dos menos) giran a saltos
    desfasados; el feedback con zoom hacia dentro los anida al infinito hacia el centro."""
    p = nuevo("Recursion Angular")
    p.base.update(decay=0.97, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    q14 = q12*6.2832;
    q15 = -q12*6.2832*0.93;
    zoom = 1.05 + 0.06*q1;
    rot = 0.015 + 0.03*q2;
    """
    for lados, fase, rr, col in (("q13", "q14", 0.16, (0.1, 0.95, 0.8)),
                                 ("max(q13 - 2, 3)", "q15", 0.11, (1.0, 0.45, 0.35))):
        p.figuras.append(Figura(lados=6, aditiva=True, borde_grueso=True, a=0.0, a2=0.0,
                                borde_r=col[0], borde_g=col[1], borde_b=col[2], borde_a=1.0,
                                por_cuadro=f"""
    sides = {lados};
    ang = {fase};
    rad = {rr}*(1 + 0.18*q1 + 0.08*q11);
    border_a = (0.5 + 0.5*min(q1 + q11, 1))*above(sin(time*50.27), 0.2);
    border_g = {col[1]} + 0.1*q3;
    """))
    p.olas.append(Ola(samples=64, aditiva=True, grueso=True, puntos=True, por_punto="""
    an = sample*6.2832 + q14*2;
    rr = 0.4 + 0.02*value1;
    x = 0.5 + rr*cos(an)*q19*q18;
    y = 0.5 + rr*sin(an)*q19;
    r = 1; g = 0.9; b = 0.4; a = q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.945, 0.96, 0.955) - 0.007;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.06, 0.07, 0.06);
    c += float3(0.0, 0.012, 0.01);
""" + final(1.3) + "\n}"
    return p


def plasma_escalonado():
    """Plasma de interferencia cuantizado en terrazas (verde agua / coral / amarillo / blanco)
    con curvas de nivel finas; la fase da un salto exacto por golpe y deriva lento entre ellos."""
    p = nuevo("Plasma Escalonado")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.006 + 0.03*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    q5 = q12*1.5;
    """
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float v = sin(d.x*5.0 + q4) + sin(d.y*7.0 - q4*0.8 + q5) + sin(length(d)*11.0 - q5*2.0)
            + sin((d.x - d.y)*6.0 + q4*1.3);
    float w = v*0.6 + q5*0.5 + q4*0.2;
    float niv = frac(w);
    float esc = frac((w - niv)*0.25);
    float3 col = float3(0.05, 0.7, 0.58);
    col = lerp(col, float3(1.0, 0.4, 0.3), step(0.24, esc));
    col = lerp(col, float3(0.95, 0.8, 0.25), step(0.49, esc));
    col = lerp(col, float3(0.1, 0.35, 0.4), step(0.74, esc));
    float linea = saturate(1.0 - min(niv, 1.0 - niv)*18.0);
    float3 c = col*(0.3 + 0.3*niv) + float3(1.0, 0.95, 0.85)*linea*(0.25 + 0.6*q3);
""" + final(1.3, 0.45) + "\n}"
    return p


def vortices_contrapuestos():
    """Dos vortices que giran en sentidos opuestos y orbitan desfasados arrastran chispas en
    espirales; en cada acento (primer tiempo del compas) intercambian sentido."""
    p = nuevo("Vortices Contrapuestos")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    sg = if(acento, -sg, if(equal(sg, 0), 1, sg));
    sv = sv + (sg - sv)*min(0.2*dt, 1);
    orb = orb + (0.004 + 0.02*q2)*dt;
    {acota("orb", DOSPI)}
    q4 = orb;
    q14 = 0.5 + 0.2*cos(orb)*q8;          q15 = 0.5 + 0.2*sin(orb*1.07)*q9;
    q16 = 0.5 - 0.2*cos(orb*1.07)*q8;     q17 = 0.5 - 0.2*sin(orb)*q9;
    q5 = (0.004 + 0.006*q1 + 0.002*q2)*sv;
    zoom = 1.0;
    """
    p.pixel = """
    ax = x - q14; ay = y - q15; d1 = ax*ax + ay*ay + 0.008;
    bx = x - q16; by = y - q17; d2 = bx*bx + by*by + 0.008;
    dx = q5*(-ay/d1 + by/d2);
    dy = q5*(ax/d1 - bx/d2);
    zoom = 1.003 + 0.03*q1 - 0.01*rad;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=True, puntos=True, por_punto="""
    k = int(sample*8);
    u = sample*8 - k;
    an = k*0.7854 + q4*3;
    rr = 0.03 + u*0.45 + value1*0.02;
    x = 0.5 + rr*cos(an)*q19*1.6*q18;
    y = 0.5 + rr*sin(an)*q19;
    r = if(k % 2, 1, 0.1); g = if(k % 2, 0.45, 0.9) + 0.2*q3; b = if(k % 2, 0.35, 0.75);
    a = (0.4 + 0.6*min(q1 + q7*0.5, 1))*below(u, 0.97);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.96, 0.975, 0.97) - 0.007;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.35;
    float l = dot(c, float3(0.33, 0.33, 0.33));
    c += float3(1.0, 0.85, 0.3)*saturate(l*2.0 - 1.2)*0.4;
    c += float3(0.0, 0.015, 0.012);
""" + final(1.4) + "\n}"
    return p


PRESETS = [desfase_de_reich, compas_impar, tapping_cristalino, rejilla_desfasada,
           tunel_poliritmico, recursion_angular, plasma_escalonado, vortices_contrapuestos]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
