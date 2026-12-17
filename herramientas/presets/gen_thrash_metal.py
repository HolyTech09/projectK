"""Genera los presets projectK de Thrash Metal (Bay Area, thrash aleman, crossover, speed metal).

Uso: python gen_thrash_metal.py   -> regenera todo en presets_projectK/Thrash Metal

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
remolinos, espirografos, plasma, moire, recursion). Nada figurativo: ni objetos, ni paisajes,
ni texto, ni simbolos. El genero se nota solo en:
- la paleta: negro de fondo, amarillo, rojo y plata (gris frio metalico);
- el caracter del movimiento: velocidad y agresion, avances a saltos (staccato) en vez de
  giros continuos, bordes duros, cambios de sentido bruscos;
- la respuesta al ritmo: el riff en palm-mute (medios-agudos entrecortados) se detecta como
  "chug" (q21, caida muy corta) y cada chug hace avanzar una fase escalonada (q4); el bombo
  (q1) da pulso de escala/zoom/brillo; los platillos (q3) dan destellos finos.

Capas de sincronia (ver ritmo(); caidas normalizadas por fps con pow(k, dt)):
  q1 graves (bombo), q2 medios (guitarras), q3 agudos (platillos),
  q4 fase escalonada (salta con cada chug y avanza lento en calma),
  q5 fase continua lenta, q6 cuenta de golpes de bajo (0..239), q7 envolvente del golpe,
  q20 cuenta de chugs (0..239), q21 envolvente de chug (muy corta),
  q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de ancho.

Las 8 tecnicas:
  1. Espiral Entrecortada   - tunel de feedback (zoom por pixel) cuyo giro salta con cada chug;
                              rayos amarillo/rojo y un anillo dentado hecho con la forma de onda.
  2. Furia en Espejo        - caleidoscopio de 6 pliegues en el comp sobre un zigzag de
                              osciloscopio retorcido por un remolino per_pixel.
  3. Plasma Ferroso         - plasma de interferencia posterizado (bandas duras plata/amarillo/
                              rojo) cuya fase da saltos con el riff.
  4. Moire de Acero         - moire de dos rejillas de anillos finos cuyos centros tiemblan con
                              los chugs; plata, con tinte rojo/amarillo en el bombo.
  5. Recursion Brutal       - sistema de funciones iteradas en el warp (4 copias giradas),
                              atractor fractal que se abre con el bombo.
  6. Vortice Staccato       - dos vortices contrarios arrastran chispas; el sentido se invierte
                              cada 8 chugs.
  7. Velocidad Letal        - flujo horizontal en espejo (estelas que corren a los lados) con
                              osciloscopios apilados: pura velocidad.
  8. Espirografo Rabioso    - epitrocoides de muchos lazos que cambian de numero cada 16 chugs,
                              con eco de video espejo.

Aspecto: en shaders (uv - 0.5)/aspect.yx (coordenadas en alturas); en olas un circulo de radio R
va con R*q19 en los dos ejes; q18 estira en x lo que debe llenar el formato ancho.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Thrash Metal")
GENERO = "Thrash Metal"
DOSPI = 6.2832


def ritmo(kb=0.76, km=0.80, kt=0.68, kc=0.55, refr=0.11, umbral=1.22, paso=0.35):
    """Bloque per_frame comun (thrash: caidas muy cortas, tempo alto).

    chug = golpe de medios-agudos (palm-mute) con refractario corto (0.07 s); q4 salta 'paso'
    radianes en cada chug y avanza lento siempre (vida en calma). Variables: dt, golpe, chug.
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
    mt = mid + treb*0.6;
    mta = mid_att + treb_att*0.6;
    chug = above(mt, max(1.75, mta*1.12))*above(time, tc + 0.07);
    tc = if(chug, time, tc);
    nc = nc + chug;
    nc = nc - int(nc/240)*240;
    vc = if(chug, 1, vc*pow({kc}, dt));
    fs = fs + {paso}*chug + 0.004*dt;
    fs = fs - int(fs/(6.2832*20))*(6.2832*20);
    fsu = fsu + (fs - fsu - int((fs - fsu)/62.832)*62.832)*min(0.45*dt, 1);
    fl = fl + (0.004 + 0.01*q2)*dt;
    fl = fl - int(fl/(6.2832*10))*(6.2832*10);
    q1 = vb; q2 = vm; q3 = vt;
    q4 = fsu; q5 = fl;
    q6 = cuenta; q7 = vg;
    q20 = nc; q21 = vc;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


def acota(var, periodo):
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def final(ganancia=1.4, pulso=0.2):
    """Cierre del comp: pulso de brillo con el bombo y mapeo suave que no quema."""
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def espiral_entrecortada():
    """Tunel de feedback: la imagen sale disparada hacia afuera y el giro avanza a saltos con
    cada chug (fase escalonada q4). Rayos alternos amarillo/rojo y un anillo dentado plata que
    dibuja la forma de onda."""
    p = nuevo("Espiral Entrecortada")
    p.base.update(decay=0.93, wave_alpha=0.0)
    p.frame = ritmo() + """
    zoom = 1.0;
    q10 = 0.05 + 0.35*q21;
    """
    p.pixel = """
    zoom = 1.045 + 0.08*q1 - 0.035*rad;
    rot = q10*(1.1 - rad);
    """
    p.olas.append(Ola(samples=640, aditiva=True, grueso=False, smoothing=0.0, por_punto="""
    k = int(sample*8);
    u = sample*8 - k;
    an = k*0.7854 + q4;
    rr = 0.03 + u*(0.42 + 0.1*q1)/q19 + value1*0.012;
    x = 0.5 + rr*cos(an)*q19;
    y = 0.5 + rr*sin(an)*q19;
    r = 1; g = if(k % 2, 0.05, 0.82); b = if(k % 2, 0.02, 0.05);
    a = (1 - u*0.55)*0.9*below(u, 0.98);
    """))
    p.olas.append(Ola(samples=360, aditiva=True, grueso=False, smoothing=0.0, por_punto="""
    t = sample*6.2832;
    rr = 0.06 + 0.04*q1 + 0.035*value1 + 0.012*q3*sin(t*40);
    x = 0.5 + rr*cos(t - q4*0.5)*q19;
    y = 0.5 + rr*sin(t - q4*0.5)*q19;
    r = 0.8; g = 0.84; b = 0.9; a = 0.55 + 0.45*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.84, 0.72) - 0.02;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.2, 0.12, 0.04);
""" + final(1.35) + "\n}"
    return p


def furia_en_espejo():
    """Caleidoscopio: un zigzag de osciloscopio (forma de onda real) retorcido por un remolino
    per_pixel; el comp lo dobla en 6 pliegues espejo cuyo angulo salta con los chugs."""
    p = nuevo("Furia en Espejo")
    p.base.update(decay=0.92, wave_alpha=0.0)
    p.frame = ritmo() + """
    zoom = 1.025 + 0.06*q1;
    q10 = 0.05*sin(q5*0.7);
    q11 = 0.04*cos(q5*0.53);
    """
    p.pixel = """
    rot = 0.06*sin(rad*8 - q5*3) + 0.08*q2*cos(ang*3 + q4);
    dx = 0.004*sin(y*13 + q4);
    """
    p.olas.append(Ola(samples=320, aditiva=True, grueso=True, smoothing=0.0, por_punto="""
    u = sample*2 - 1;
    an = q4*0.6;
    qx = u*0.42;
    qy = value1*(0.12 + 0.1*q2) + 0.03*sin(u*30 + q4)*q21;
    x = 0.5 + (qx*cos(an) - qy*sin(an))*q19*q18;
    y = 0.5 + (qx*sin(an) + qy*cos(an))*q19;
    r = 1; g = 0.75 + 0.2*q3; b = 0.08; a = 0.85;
    """))
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, smoothing=0.0, por_punto="""
    t = sample*6.2832;
    rr = 0.18 + 0.05*value2 + 0.04*q1;
    x = 0.5 + rr*cos(t*3 + q5)*cos(t)*q19*1.6;
    y = 0.5 + rr*cos(t*3 + q5)*sin(t)*q19;
    r = 0.95; g = 0.05; b = 0.03; a = 0.6;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c += (c - GetBlur1(uv))*0.08;
    ret = saturate(c*float3(0.96, 0.88, 0.8) - 0.008);
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx - float2(q10, q11);
    float r = length(d);
    float a = atan2(d.y, d.x) + q4*0.5236;
    float seg = 1.0472;
    float m = abs(frac(a/seg) - 0.5)*seg;
    float2 u = 0.5 + float2(cos(m), sin(m))*r*aspect.yx;
    float3 c = tex2D(sampler_main, u).xyz + GetBlur1(u)*float3(0.35, 0.18, 0.06);
    float3 pl = float3(0.75, 0.78, 0.84)*pow(saturate(1.0 - abs(dot(c, float3(0.33, 0.33, 0.33))*2.0 - 1.0)), 6.0)*0.25;
    c += pl;
""" + final(1.4) + "\n}"
    return p


def plasma_ferroso():
    """Plasma de interferencia posterizado: cuatro ondas cruzadas forman bandas de bordes duros
    (negro / rojo / amarillo / plata). La fase salta con cada chug y el bombo empuja anillos."""
    p = nuevo("Plasma Ferroso")
    p.base.update(decay=0.88, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fb = fb + (0.02 + 0.18*q1)*dt;
    {acota("fb", DOSPI*20)}
    q10 = fb;
    zoom = 1.0 + 0.02*q1; rot = 0;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=False, smoothing=0.0, por_punto="""
    t = sample*6.2832;
    x = 0.5 + 0.44*sin(t*3 + q4)*q19*q18;
    y = 0.5 + (0.3*sin(t*5 - q5) + value1*0.06)*q19;
    r = 0.85; g = 0.88; b = 0.95; a = 0.2 + 0.6*q3;
    """))
    p.warp = """shader_body
{
    float2 d = uv - 0.5;
    float3 c = tex2D(sampler_main, 0.5 + d*0.98).xyz;
    ret = c*0.9 - 0.012;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float v = sin(d.x*9.0 + q4) + sin(d.y*11.0 - q4*0.7) + sin(r*18.0 - q10*2.0)
            + sin((d.x - d.y)*7.0 + q5*1.5);
    float b = frac(v*0.9 + q4*0.1);
    float3 col = float3(0.0, 0.0, 0.0);
    col = lerp(col, float3(0.75, 0.04, 0.02), step(0.35, b));
    col = lerp(col, float3(1.0, 0.78, 0.05), step(0.62, b));
    col = lerp(col, float3(0.78, 0.8, 0.86), step(0.86, b));
    float borde = pow(abs(sin(v*2.83)), 24.0);
    float3 c = col*(0.35 + 0.35*q1 + 0.15*q21) + float3(0.9, 0.9, 1.0)*borde*(0.15 + 0.5*q3);
    c += tex2D(sampler_main, uv).xyz*0.8;
""" + final(1.3) + "\n}"
    return p


def moire_de_acero():
    """Moire: dos rejillas de anillos muy finos con centros que tiemblan en cada chug; su
    interferencia crea franjas plateadas que se mueven rapido. El bombo tine de rojo/amarillo."""
    p = nuevo("Moire de Acero")
    p.base.update(decay=0.85, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    jx = if(chug, (rand(100) - 50)*0.0012, jx*pow(0.7, dt));
    jy = if(chug, (rand(100) - 50)*0.0012, jy*pow(0.7, dt));
    q10 = 0.22*sin(q5*0.9) + jx;
    q11 = 0.12*cos(q5*0.7) + jy;
    q12 = -0.22*sin(q5*0.9 + 1.3) - jx;
    q13 = -0.12*cos(q5*0.6) - jy;
    fb = fb + (0.03 + 0.2*q1)*dt;
    {acota("fb", DOSPI*20)}
    q14 = fb;
    zoom = 1.0; rot = 0;
    """
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.8 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r1 = length(d - float2(q10, q11));
    float r2 = length(d - float2(q12, q13));
    float g1 = 0.5 + 0.5*sin(r1*150.0 - q14*3.0);
    float g2 = 0.5 + 0.5*sin(r2*150.0 + q14*2.0);
    float m = g1*g2;
    float f = 0.5 + 0.5*sin((r1 - r2)*150.0 - q14);
    float3 plata = float3(0.72, 0.76, 0.84);
    float3 tinte = lerp(float3(0.9, 0.08, 0.02), float3(1.0, 0.8, 0.08), 0.5 + 0.5*sin(q4));
    float3 c = plata*m*(0.35 + 0.2*q21) + tinte*pow(f, 4.0)*(0.15 + 0.6*q1);
    c *= saturate(1.3 - length(d)*0.8);
    c += tex2D(sampler_main, uv).xyz*0.5;
""" + final(1.4) + "\n}"
    return p


def recursion_brutal():
    """Fractal por recursion (IFS en el warp): cada cuadro la pantalla se vuelve cuatro copias
    suyas reducidas y giradas; el giro del conjunto salta con los chugs y el bombo lo abre."""
    p = nuevo("Recursion Brutal")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo(paso=0.22) + f"""
    orb = orb + (0.003 + 0.012*q3)*dt;
    {acota("orb", DOSPI)}
    q10 = q4;
    q11 = 2.05 - 0.3*q1;
    dd = 0.26 + 0.03*sin(time*0.2);
    q12 = dd*cos(orb); q13 = dd*sin(orb);
    q14 = dd*cos(orb + 1.5708); q15 = dd*sin(orb + 1.5708);
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, smoothing=0.0, por_punto="""
    t = sample*6.2832;
    rr = 0.09 + 0.05*q1 + value1*0.05;
    x = 0.5 + rr*cos(t*2 + q5)*q19*1.8;
    y = 0.5 + rr*sin(t*3)*q19*1.8;
    r = 1; g = 0.85; b = 0.15 + 0.5*q3; a = 1;
    """))
    p.warp = """shader_body
{
    float2 p = uv - 0.5;
    float ca = cos(q10);
    float sa = sin(q10);
    float2 d1 = (p - float2(q12, q13))*q11;
    float2 d2 = (p + float2(q12, q13))*q11;
    float2 d3 = (p - float2(q14, q15))*q11;
    float2 d4 = (p + float2(q14, q15))*q11;
    float2 u1 = 0.5 + float2(d1.x*ca - d1.y*sa, d1.x*sa + d1.y*ca);
    float2 u2 = 0.5 + float2(d2.x*ca + d2.y*sa, -d2.x*sa + d2.y*ca);
    float2 u3 = 0.5 + float2(d3.x*sa - d3.y*ca, d3.x*ca + d3.y*sa);
    float2 u4 = 0.5 + float2(-d4.x*sa + d4.y*ca, -d4.x*ca - d4.y*sa);
    float m1 = step(abs(u1.x - 0.5), 0.49)*step(abs(u1.y - 0.5), 0.49);
    float m2 = step(abs(u2.x - 0.5), 0.49)*step(abs(u2.y - 0.5), 0.49);
    float m3 = step(abs(u3.x - 0.5), 0.49)*step(abs(u3.y - 0.5), 0.49);
    float m4 = step(abs(u4.x - 0.5), 0.49)*step(abs(u4.y - 0.5), 0.49);
    float3 c = tex2D(sampler_main, u1).xyz*m1*float3(1.0, 0.8, 0.3);
    c = max(c, tex2D(sampler_main, u2).xyz*m2*float3(1.0, 0.3, 0.2));
    c = max(c, tex2D(sampler_main, u3).xyz*m3*float3(0.85, 0.88, 0.95));
    c = max(c, tex2D(sampler_main, u4).xyz*m4*float3(1.0, 0.9, 0.5));
    ret = c*0.99 - 0.003;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.2 + GetBlur1(uv)*0.8 + GetBlur2(uv)*float3(0.5, 0.08, 0.03);
    c = float3(c.r, c.g*0.85, c.b*0.7);
""" + final(1.7) + "\n}"
    return p


def vortice_staccato():
    """Dos vortices contrarios que orbitan y arrastran chispas en espirales; el sentido se
    invierte de golpe cada 8 chugs y cada chug da un tiron de velocidad."""
    p = nuevo("Vortice Staccato")
    p.base.update(decay=0.97, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    sent = if(below(q20 % 16, 8), 1, -1);
    orb = orb + (0.005 + 0.03*q21)*dt*sent;
    {acota("orb", DOSPI)}
    q10 = 0.5 + 0.3*cos(orb)*q8;  q11 = 0.5 + 0.3*sin(orb)*q9;
    q12 = 0.5 - 0.3*cos(orb)*q8;  q13 = 0.5 - 0.3*sin(orb)*q9;
    q14 = (0.004 + 0.008*q21 + 0.004*q1)*sent;
    zoom = 1.0;
    """
    p.pixel = """
    ax = x - q10; ay = y - q11; d1 = ax*ax + ay*ay + 0.008;
    bx = x - q12; by = y - q13; d2 = bx*bx + by*by + 0.008;
    dx = q14*(-ay/d1 + by/d2);
    dy = q14*(ax/d1 - bx/d2);
    zoom = 1.003 + 0.035*q1 - 0.012*rad;
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=True, puntos=True, por_punto="""
    k = int(sample*8);
    u = sample*8 - k;
    an = k*0.7854 + q4;
    rr = 0.06 + u*0.62 + value1*0.03;
    x = 0.5 + rr*cos(an)*q19*1.7;
    y = 0.5 + rr*sin(an)*q19;
    r = 1; g = if(k % 2, 0.8, 0.1) + 0.15*q3; b = if(k % 2, 0.1, 0.03) + 0.4*q3;
    a = (0.4 + 0.6*min(q1 + q21*0.5, 1))*below(u, 0.97);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.988, 0.96, 0.93) - 0.004;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = dot(c, float3(0.33, 0.33, 0.33));
    float3 pl = float3(0.75, 0.78, 0.85)*saturate(l*2.0 - 1.1);
    c = c + pl + GetBlur1(uv)*float3(0.6, 0.25, 0.06) + GetBlur2(uv)*float3(0.35, 0.1, 0.03);
""" + final(2.1) + "\n}"
    return p


def velocidad_letal():
    """Flujo horizontal en espejo: todo corre desde el centro hacia los lados a velocidad que
    sube con los chugs, dejando estelas largas; osciloscopios apilados (amarillo, rojo, plata)
    alimentan el flujo. Un pliegue senoidal vertical lo vuelve liquido."""
    p = nuevo("Velocidad Letal")
    p.base.update(decay=0.96, wave_alpha=0.0)
    p.frame = ritmo() + """
    q10 = 0.012 + 0.03*q21 + 0.015*q1;
    zoom = 1.0;
    """
    p.pixel = """
    sx2 = x - 0.5;
    dx = q10*sign(sx2)*(0.4 + abs(sx2)*2);
    dy = 0.006*sin(x*14 + q4)*(0.5 + q2);
    """
    for i, (yy, col) in enumerate(((0.0, "r = 1; g = 0.8; b = 0.08;"),
                                    (0.11, "r = 1; g = 0.06; b = 0.02;"),
                                    (-0.11, "r = 0.8; g = 0.84; b = 0.92;"))):
        p.olas.append(Ola(samples=256, aditiva=True, grueso=(i == 0), smoothing=0.0,
                          por_punto=f"""
    u = sample - 0.5;
    x = 0.5 + u*0.34;
    y = 0.5 + ({yy} + value1*(0.06 + 0.06*q2) + 0.02*sin(sample*40 + q4)*q21)*q19*(1 + 0.4*q1);
    {col} a = 0.9;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.985, 0.94, 0.88) - 0.006;
}"""
    p.comp = """shader_body
{
    float2 m = float2(uv.x, 0.5 + abs(uv.y - 0.5));
    float2 m2 = float2(uv.x, 0.5 - abs(uv.y - 0.5));
    float3 c = max(tex2D(sampler_main, m).xyz, tex2D(sampler_main, m2).xyz);
    c += GetBlur1(uv)*float3(0.25, 0.1, 0.03);
""" + final(1.3) + "\n}"
    return p


def espirografo_rabioso():
    """Espirografo: dos epitrocoides de muchos lazos (rojo y amarillo) cuyo numero de lazos
    cambia cada 16 chugs; se dibujan con eco de video espejo y estelas que giran a saltos."""
    p = nuevo("Espirografo Rabioso")
    p.base.update(decay=0.92, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.45, echo_orient=1)
    p.frame = ritmo() + """
    k = int(q20/16) % 4;
    obj = if(equal(k,0), 7, if(equal(k,1), 11, if(equal(k,2), 9, 13)));
    nk = nk + (obj - nk)*min(0.25*dt, 1);
    q10 = nk;
    zoom = 1.0 + 0.05*q1;
    rot = 0.01 + 0.12*q21;
    """
    p.pixel = "zoom = zoom - 0.025*rad;"
    epi = """
    t = sample*6.2832*{v};
    kk = q10 + {dk};
    dd = 0.7 + 0.25*sin(q5*0.5) + 0.25*q3;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t*{fy}) - dd*sin(t*kk - q4*{s});
    sc = (0.38 + 0.06*q1 + 0.02*value1)/(1 + dd);
    ccx = 0.14*sin(q5*{fx});
    ccy = 0.07*cos(q5*1.3);
    x = 0.5 + (ccx + px*sc*{ex}*q18)*q19;
    y = 0.5 + (ccy + py*sc)*q19;
    r = {r}; g = {g}; b = {b}; a = 0.55 + 0.3*q1;
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(v="1", s="1", dk="0.37", ex="1.9", fy="2", fx="1",
                                           r="1", g="0.78", b="0.1")))
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(v="2", s="-1", dk="1.21", ex="1.6", fy="3", fx="-1.4",
                                           r="1", g="0.06", b="0.03")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.9, 0.86) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.25 + GetBlur3(uv)*float3(0.12, 0.12, 0.14);
""" + final(1.2) + "\n}"
    return p


PRESETS = [espiral_entrecortada, furia_en_espejo, plasma_ferroso, moire_de_acero,
           recursion_brutal, vortice_staccato, velocidad_letal, espirografo_rabioso]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
