"""Genera los presets projectK de Banda (banda sinaloense, tamborazo, quebradita).

Uso: python gen_banda.py   -> regenera todo en presets_projectK/Banda

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
remolinos, espirografos, plasma, moire, recursion). Nada figurativo: ni objetos, ni paisajes,
ni texto. El genero se nota solo en la paleta (verde esmeralda, dorado, blanco y rosa mexicano),
en el caracter del movimiento (rebote pesado en dos tiempos, explosivo, mucha energia) y en como
responde al ritmo:
- graves (q1)      -> pulso de escala/zoom y brillo;
- tuba (q10)       -> rebote con signo: cada golpe de bajo alterna "oom" (+1) y "pah" (-1), con
                      caida; empuja hacia afuera en un tiempo y hacia adentro en el otro;
- tambora (q11)    -> envolvente de golpes GRANDES (bajo muy por encima de su promedio), caida
                      mas larga: saltos de escala;
- medios (q2)      -> giro y torsion;
- agudos (q3)      -> trinos de clarinete: ondulacion fina de alta frecuencia y destellos;
- q12              -> fase del trino (avanza rapido con los agudos), q14 = paridad suavizada.

Las 8 tecnicas:
  1. Rebote Esmeralda     - tunel de anillos por feedback: el zoom por pixel rebota afuera/adentro
                            en dos tiempos; el anillo semilla vibra con los trinos.
  2. Caleido de Tambora   - feedback liquido doblado en 8 pliegues en el comp; la tambora acerca
                            la lente del caleidoscopio de golpe.
  3. Trino de Clarinete   - dos espirografos abiertos con ondulacion fina de alta frecuencia en los
                            agudos; estelas que giran con los medios.
  4. Plasma Tamborazo     - plasma procedural de bandas finas con frentes de choque radiales que
                            salen con cada golpe grande.
  5. Moire de Dos Tiempos - interferencia de dos familias de anillos cuyos centros saltan arriba y
                            abajo alternando con la tuba.
  6. Recursion Dorada     - poligonos de contorno anidados al infinito (zoom < 1 + giro) cuyo
                            sentido de giro se invierte en cada tiempo.
  7. Vortice Rosa         - dos vortices per_pixel que intercambian sentido con el oom-pah y
                            enroscan chispas en espirales; rampa rosa / esmeralda.
  8. Cascada Fractal      - sistema de funciones iteradas en el warp (cuatro copias giradas) que
                            se abre con la tambora.

Aspecto: en shaders (uv - 0.5)/aspect.yx (coordenadas en alturas); en olas un circulo de radio R
va con R*q19 en los dos ejes; q18 estira en x para llenar el formato ancho.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Banda")
GENERO = "Banda"
DOSPI = 6.2832


def ritmo(kb=0.82, km=0.86, kt=0.72, refr=0.16, umbral=1.2):
    """Bloque per_frame comun.

    q1 graves, q2 medios, q3 agudos (con caida normalizada por fps), q6 cuenta de golpes,
    q7 envolvente del ultimo golpe, q10 rebote de tuba con signo (oom +1 / pah -1),
    q11 tambora (golpes grandes), q12 fase de trino, q14 paridad suavizada (0..1),
    q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de ancho. Variables: dt, golpe.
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
    par = cuenta % 2;
    vg = if(golpe, 1, vg*pow({kb}, dt));
    bote = if(golpe, if(par, -1, 1), bote*pow(0.86, dt));
    ebig = max(bass - max(1.35, bass_att*1.3), 0);
    tam = max(tam*pow(0.9, dt), min(ebig*3, 1.3));
    tri = tri + (0.15 + 1.2*vt)*dt;
    tri = tri - int(tri/62.832)*62.832;
    ps = ps + (par - ps)*min(0.25*dt, 1);
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg;
    q10 = bote; q11 = tam; q12 = tri; q14 = ps;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


def acota(var, periodo):
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def final(ganancia=1.4, pulso=0.2):
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1 + q11*0.5, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def rebote_esmeralda():
    """Tunel de anillos: un anillo semilla (esmeralda en 'oom', dorado en 'pah') se copia hacia
    afuera por feedback; el zoom por pixel rebota en dos tiempos y la tambora lo dispara."""
    p = nuevo("Rebote Esmeralda")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.004 + 0.03*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.06 + 0.06*q10 + 0.1*q11 - 0.03*rad;
    rot = 0.05*sin(q4)*(0.5 + q2) + 0.06*q10*rad + 0.03*sin(rad*10 - q4*3);
    """
    p.olas.append(Ola(samples=400, aditiva=True, grueso=True, smoothing=0.0, por_punto="""
    t = sample*6.2832;
    rr = 0.1 + 0.04*q1 + 0.012*sin(t*36 + q12*8)*q3 + 0.01*value1;
    x = 0.5 + rr*cos(t + q4)*q19;
    y = 0.5 + rr*sin(t + q4)*q19;
    r = q14*1.0 + 0.05; g = 0.85 - 0.1*q14; b = 0.45*(1 - q14) + 0.15*q14;
    a = 0.3 + 0.7*min(q7 + q11, 1);
    """))
    p.olas.append(Ola(samples=120, aditiva=True, grueso=False, puntos=True, por_punto="""
    t = sample*6.2832;
    rr = 0.03 + 0.02*q3;
    x = 0.5 + rr*cos(t*3 - q12)*q19;
    y = 0.5 + rr*sin(t*2 + q12)*q19;
    r = 1; g = 0.25 + 0.6*q3; b = 0.6 + 0.3*q3; a = 0.3 + 0.7*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c += (c - GetBlur1(uv))*0.1;
    ret = saturate(c*float3(0.94, 0.965, 0.945) - 0.012);
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur2(uv)*float3(0.05, 0.12, 0.07);
    c *= 0.4 + 1.1*min(q1 + q11*0.5, 1.0);
    c += float3(0.0, 0.015, 0.008);
""" + final(1.5, 0.3) + "\n}"
    return p


def caleido_de_tambora():
    """Feedback liquido (remolino per_pixel) con un trazo de espectro; el comp lo dobla en 8
    pliegues espejo. La tambora acerca la lente de golpe; los medios giran el caleidoscopio."""
    p = nuevo("Caleido de Tambora")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.003 + 0.02*q2)*dt + 0.01*q10*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    zl = zl + (1 - 0.35*min(q11, 1) - zl)*min(0.3*dt, 1);
    q5 = zl - 0.18*min(q1, 1);
    q13 = 0.12*sin(gi*0.31) + 0.04*sin(time*0.23);
    q15 = 0.08*cos(gi*0.27) + 0.03*cos(time*0.19);
    zoom = 1.015 + 0.05*q1 + 0.03*q10;
    """
    p.pixel = """
    rot = 0.07*sin(rad*8 - time*1.3) + 0.05*q2*cos(ang*3 + time);
    zoom = zoom + 0.04*sin(rad*12 - time*2.5)*(0.4 + q1);
    """
    p.olas.append(Ola(samples=300, espectro=True, aditiva=True, grueso=True, smoothing=0.3,
                      por_punto="""
    t = sample*6.2832;
    rr = 0.18 + 0.08*value1*(0.5 + q1) + 0.05*sin(t*3 + q4*2);
    x = 0.5 + rr*cos(t + q4)*q19*1.3;
    y = 0.5 + rr*sin(t*2 - q4)*q19;
    k = int(sample*3);
    r = if(equal(k,1), 1, 0.05 + 0.9*equal(k,2)); g = if(equal(k,1), 0.1, 0.8 - 0.05*equal(k,2));
    b = if(equal(k,1), 0.55, 0.4*equal(k,0) + 0.15*equal(k,2));
    a = 0.85;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c += (c - GetBlur1(uv))*0.08;
    ret = saturate(c*float3(0.965, 0.975, 0.97) - 0.006);
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx - float2(q13, q15);
    float r = length(d)*q5;
    float a = atan2(d.y, d.x) + q4*0.3;
    float seg = 0.7854;
    float m = abs(frac(a/seg) - 0.5)*seg;
    float2 s = float2(cos(m), sin(m))*r;
    float2 u = 0.5 + (s + float2(q13, q15)*0.5)*aspect.yx;
    float3 c = tex2D(sampler_main, u).xyz + GetBlur1(u)*float3(0.1, 0.15, 0.1);
    float lu = saturate(dot(c, float3(0.3, 0.5, 0.2))*1.3);
    float3 col = lerp(float3(0.0, 0.45, 0.25), float3(1.0, 0.05, 0.5), saturate(lu*2.2 - 0.3));
    col = lerp(col, float3(1.0, 0.78, 0.15), saturate(lu*2.5 - 1.4));
    col = lerp(col, float3(1.0, 1.0, 0.95), saturate(lu*3.0 - 2.6));
    c = col*saturate(lu*3.0);
    c *= 0.55 + 0.9*min(q1 + q11*0.5, 1.0);
""" + final(1.3, 0.3) + "\n}"
    return p


def trino_de_clarinete():
    """Espirografos abiertos (rosa mexicano y blanco dorado) con una ondulacion fina de alta
    frecuencia que solo aparece con los agudos: el trino. Estelas que giran con los medios y
    rebotan de escala con la tuba."""
    p = nuevo("Trino de Clarinete")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.008 + 0.05*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 1.0 + 0.03*q1 + 0.02*q10;
    rot = 0.006 + 0.02*q2;
    """
    p.pixel = "zoom = zoom - 0.015*rad;"
    epi = """
    t = sample*6.2832*2;
    kk = {k};
    dd = 0.9 + 0.3*sin(q4*0.4);
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t) - dd*sin(t*kk - q4*{s});
    tr = 1 + 0.04*sin(t*90 + q12*12)*q3;
    sc = (0.36 + 0.06*q1 + 0.08*q11)*tr/(1 + dd);
    x = 0.5 + px*sc*1.6*q18*q19;
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g}; b = {b}; a = 0.55 + 0.3*q1;
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(k="3.5", s="1", r="1", g="0.08", b="0.5")))
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(k="-2.25", s="-1", r="1", g="0.85", b="0.55")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.93, 0.95) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.25 + GetBlur2(uv)*float3(0.05, 0.1, 0.06);
    c += float3(0.0, 0.02, 0.01);
""" + final(1.2) + "\n}"
    return p


def plasma_tamborazo():
    """Plasma procedural de bandas finas esmeralda y oro; cada golpe grande lanza un frente de
    choque radial (anillo rosa) que se abre; la tuba hace respirar la escala del plasma."""
    p = nuevo("Plasma Tamborazo")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.01 + 0.05*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    disparo = above(q11, 0.3)*above(time, tch + 0.35);
    tch = if(disparo, time, tch);
    q5 = min(time - tch, 3);
    q13 = if(above(tch, 0), 1, 0);
    zoom = 1.0 + 0.02*q1;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    x = 0.5 + 0.4*sin(t*2 + q4)*q19*1.8;
    y = 0.5 + (0.32*sin(t*3 - q4) + value1*0.06)*q19;
    r = 1; g = 0.8; b = 0.3; a = 0.2 + 0.5*q3;
    """))
    p.warp = """shader_body
{
    float2 d = uv - 0.5;
    float3 c = tex2D(sampler_main, 0.5 + d*0.98).xyz;
    ret = c*float3(0.9, 0.93, 0.88) - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float k = 1.0 + 0.15*q10;
    float v = sin(d.x*6.0*k + q4) + sin(d.y*8.0*k - q4*0.7) + sin((d.x - d.y)*5.0 + q4*1.4)
            + sin(r*10.0*k - q4*1.1);
    float fino = pow(abs(sin(v*2.0)), 8.0);
    float suave = 0.5 + 0.5*sin(v*0.9 + q4*0.4);
    float3 pal = lerp(float3(0.0, 0.55, 0.3), float3(1.0, 0.72, 0.12), suave);
    float3 c = pal*(0.12 + 0.75*fino*(0.7 + 0.5*q1 + 0.5*q3));
    float fr = q5*0.9;
    float choque = exp(-abs(r - fr)*30.0)*saturate(1.0 - q5*0.5)*q13;
    c += float3(1.0, 0.1, 0.5)*choque*0.9;
    c += tex2D(sampler_main, uv).xyz*0.8;
""" + final(1.3) + "\n}"
    return p


def moire_de_dos_tiempos():
    """Moire: dos familias de anillos concentricos finos (esmeralda y rosa) cuyos centros saltan
    arriba y abajo en contratiempo con la tuba; la frecuencia de los anillos sigue a los medios
    y los agudos encienden las crestas."""
    p = nuevo("Moire de Dos Tiempos")
    p.base.update(decay=0.85, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.02 + 0.1*q1 + 0.03*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    fr = fr + (28 + 14*q2 - fr)*min(0.1*dt, 1);
    q5 = fr;
    q13 = 0.12*q10 + 0.05*sin(time*0.37);
    zoom = 1.0;
    """
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 1; g = 0.9; b = 0.7; a = 0.5*q3;
    """))
    p.warp = """shader_body
{
    ret = tex2D(sampler_main, uv).xyz*0.88 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float2 c1 = float2(-0.25 + 0.06*sin(q4*0.2), q13);
    float2 c2 = float2(0.25 - 0.06*cos(q4*0.17), -q13);
    float r1 = length(d - c1);
    float r2 = length(d - c2);
    float a1 = 0.5 + 0.5*sin(r1*q5 - q4);
    float a2 = 0.5 + 0.5*sin(r2*q5*1.07 - q4*1.2);
    float m = a1*a2;
    float3 col = float3(0.0, 0.75, 0.4)*a1*(1.0 - a2) + float3(1.0, 0.05, 0.5)*a2*(1.0 - a1);
    col += float3(1.0, 0.8, 0.3)*pow(m, 4.0)*(0.6 + 0.6*q1);
    float vi = saturate(1.2 - length(d)*0.7);
    float3 c = col*0.75*vi + tex2D(sampler_main, uv).xyz;
""" + final(1.3) + "\n}"
    return p


def recursion_dorada():
    """Recursion: un poligono de contorno dorado y otro rosa giran en el centro; el feedback con
    zoom < 1 los anida al infinito hacia adentro. El sentido del giro se invierte con cada tiempo
    de la tuba y la tambora cambia el numero de lados."""
    p = nuevo("Recursion Dorada")
    p.base.update(decay=0.97, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.01 + 0.04*q2)*dt*(1 - 2*q14);
    {acota("gi", DOSPI*10)}
    q4 = gi;
    zoom = 0.955 - 0.05*q1 - 0.04*q11;
    rot = 0.04*(1 - 2*q14) + 0.03*q10;
    """
    p.pixel = "zoom = zoom + 0.03*rad;"
    lados = "int(cuenta/8) % 3 + 3"
    for (rr, r, g, b, fase, extra) in ((0.78, 1.0, 0.78, 0.2, "0", "0.12*q1"),
                                       (0.6, 1.0, 0.1, 0.55, "0.5236", "0.1*q11")):
        p.figuras.append(Figura(lados=4, aditiva=True, borde_grueso=True, a=0.0, a2=0.0,
                                borde_r=r, borde_g=g, borde_b=b, borde_a=1.0, por_cuadro=f"""
    sides = {lados.replace('cuenta', 'q6')};
    x = 0.5; y = 0.5;
    rad = {rr} + {extra};
    ang = q4 + {fase};
    border_a = 0.7 + 0.3*q1;
    """))
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, smoothing=0.0, por_punto="""
    t = sample*6.2832;
    rr = 0.5 + 0.012*sin(t*48 + q12*10)*q3;
    x = 0.5 + rr*cos(t - q4)*q19*q18;
    y = 0.5 + rr*sin(t - q4)*q19;
    r = 0.1; g = 0.9; b = 0.5; a = 0.4 + 0.6*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.985, 0.98, 0.975) - 0.003;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.3, 0.25, 0.15);
    c += float3(0.0, 0.02, 0.01);
""" + final(1.3) + "\n}"
    return p


def vortice_rosa():
    """Dos vortices per_pixel que orbitan y se intercambian el sentido con el oom-pah: la luz se
    enrosca en espirales enlazadas. Las chispas semilla se encienden con los agudos y la rampa de
    color va de esmeralda profundo a rosa mexicano y nucleo blanco."""
    p = nuevo("Vortice Rosa")
    p.base.update(decay=0.99, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.004 + 0.02*q2)*dt;
    {acota("orb", DOSPI)}
    q4 = orb;
    q15 = 0.5 + 0.2*cos(orb)*q8;   q16 = 0.5 + 0.2*sin(orb)*q9;
    q17 = 0.5 - 0.2*cos(orb)*q8;   q20 = 0.5 - 0.2*sin(orb)*q9;
    q21 = (0.004 + 0.006*q1)*(1 - 2*q14) + 0.003*q10;
    zoom = 1.0;
    """
    p.pixel = """
    ax = x - q15; ay = y - q16; d1 = ax*ax + ay*ay + 0.008;
    bx = x - q17; by = y - q20; d2 = bx*bx + by*by + 0.008;
    dx = q21*(-ay/d1 + by/d2);
    dy = q21*(ax/d1 - bx/d2);
    zoom = 1.004 + 0.03*q1 + 0.03*q11 - 0.015*rad;
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=True, puntos=True, por_punto="""
    k = int(sample*8);
    u = sample*8 - k;
    an = k*0.7854 + q4*2;
    rr = 0.05 + u*0.4 + value1*0.02;
    x = 0.5 + rr*cos(an)*q19*1.7;
    y = 0.5 + rr*sin(an)*q19;
    r = 1; g = 0.6 + 0.4*q3; b = 0.6 + 0.3*q3; a = (0.35 + 0.6*min(q1 + q3, 1))*below(u, 0.97);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.975 - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.4;
    float l = saturate(dot(c, float3(0.4, 0.4, 0.2))*1.2);
    float3 col = lerp(float3(0.0, 0.4, 0.22), float3(0.05, 0.85, 0.45), saturate(l*2.5));
    col = lerp(col, float3(1.0, 0.75, 0.15), saturate(l*2.5 - 1.0));
    col = lerp(col, float3(1.0, 0.95, 0.85), saturate(l*2.0 - 1.6));
    col += float3(0.9, 0.0, 0.45)*q3*saturate(l*3.0 - 1.0)*0.6;
    c = col*saturate(l*3.0) + float3(0.0, 0.03, 0.015);
""" + final(1.5) + "\n}"
    return p


def cascada_fractal():
    """Fractal por recursion: el warp convierte cada cuadro en cuatro copias suyas giradas y
    reducidas (IFS). La tambora abre el atractor (escala), la tuba lo inclina a un lado y al
    otro, los medios lo tuercen y los agudos agregan el trino fino de la semilla."""
    p = nuevo("Cascada Fractal")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.003 + 0.02*q2)*dt;
    {acota("gi", DOSPI)}
    q4 = gi + 0.25*q10;
    q5 = 2.05 - 0.25*q1 - 0.2*q11;
    dd = 0.22 + 0.03*sin(time*0.13);
    q13 = dd;
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.08 + 0.04*q1 + 0.01*sin(t*30 + q12*9)*q3 + value1*0.03;
    x = 0.5 + rr*cos(t)*q19*1.5;
    y = 0.5 + rr*sin(t)*q19*1.5;
    r = 0.3 + 0.7*q14; g = 0.95 - 0.2*q14; b = 0.55 - 0.3*q14; a = 1;
    """))
    p.warp = """shader_body
{
    float2 p = uv - 0.5;
    float ca = cos(q4);
    float sa = sin(q4);
    float dd = q13;
    float2 d1 = (p - float2(dd, 0.0))*q5;
    float2 d2 = (p - float2(-dd, 0.0))*q5;
    float2 d3 = (p - float2(0.0, dd))*q5;
    float2 d4 = (p - float2(0.0, -dd))*q5;
    float2 u1 = 0.5 + float2(d1.x*ca - d1.y*sa, d1.x*sa + d1.y*ca);
    float2 u2 = 0.5 + float2(d2.x*ca + d2.y*sa, -d2.x*sa + d2.y*ca);
    float2 u3 = 0.5 + float2(d3.x*sa - d3.y*ca, d3.x*ca + d3.y*sa);
    float2 u4 = 0.5 + float2(-d4.x*sa + d4.y*ca, d4.x*ca + d4.y*sa);
    float m1 = step(abs(u1.x - 0.5), 0.49)*step(abs(u1.y - 0.5), 0.49);
    float m2 = step(abs(u2.x - 0.5), 0.49)*step(abs(u2.y - 0.5), 0.49);
    float m3 = step(abs(u3.x - 0.5), 0.49)*step(abs(u3.y - 0.5), 0.49);
    float m4 = step(abs(u4.x - 0.5), 0.49)*step(abs(u4.y - 0.5), 0.49);
    float3 c = tex2D(sampler_main, u1).xyz*m1*float3(0.7, 1.0, 0.8);
    c = max(c, tex2D(sampler_main, u2).xyz*m2*float3(1.0, 0.85, 0.5));
    c = max(c, tex2D(sampler_main, u3).xyz*m3*float3(1.0, 0.5, 0.8));
    c = max(c, tex2D(sampler_main, u4).xyz*m4*float3(0.9, 1.0, 0.9));
    ret = c*0.99 - 0.003;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.2 + GetBlur1(uv)*0.9 + GetBlur2(uv)*float3(0.1, 0.35, 0.2);
    c += float3(0.0, 0.03, 0.015);
""" + final(1.6) + "\n}"
    return p


PRESETS = [rebote_esmeralda, caleido_de_tambora, trino_de_clarinete, plasma_tamborazo,
           moire_de_dos_tiempos, recursion_dorada, vortice_rosa, cascada_fractal]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
