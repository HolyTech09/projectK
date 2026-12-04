"""Genera los presets projectK de Latin Jazz (jazz afrocubano, Cubop, descarga, latin jazz moderno).

Uso: python gen_latin_jazz.py   -> regenera todo en presets_projectK/Latin Jazz

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
tuneles, moire, plasma, recursion, espirografos). Nada figurativo: ni objetos, ni paisajes, ni
texto. El genero se nota solo en:
- la paleta: cobre, azul noche y naranja quemado;
- el caracter del movimiento: improvisado y caliente; las formas se desvian (q11 es un "desvio"
  que elige un rumbo nuevo al azar en algunos golpes y se acerca a el sin saltos), el tiempo
  avanza con swing (q10: reloj largo-corto) y el sentido de giro sigue la clave 3+2;
- como responde al ritmo:
    graves (q1)  -> pulso de escala/zoom y brillo;
    medios (q2)  -> las congas tuercen: giro y torsion de curvas y campos;
    agudos (q3)  -> destellos y detalle fino;
    q12          -> montuno: un patron repetitivo de cuatro pasos (0, 1, 0.5, 1.5) que avanza con
                    cada golpe de bajo y desplaza fases, como el vamp del piano.

Los ocho, cada uno con tecnica distinta:
  1. Clave Desviada        - lissajous abierto (razon no entera que improvisa) con espejo de
                             simetria central y estela que gira con la clave.
  2. Montuno Caleidoscopico- feedback liquido doblado en 6 pliegues; un anillo de chispas cambia
                             de fase con el patron del montuno.
  3. Tunel de Cobre        - tunel procedural (1/r, angulo) con bandas en espiral; el viaje va con
                             swing y el centro se desvia.
  4. Moire Nocturno        - interferencia de tres fuentes de anillos que vagan; el bajo comprime
                             los anillos y los medios los hacen orbitar.
  5. Plasma Improvisado    - plasma de dominio deformado con isolineas finas de cobre sobre azul
                             noche; el desvio dobla el campo.
  6. Espiral de Swing      - recursion de poligonos: un contorno sellado a pulsos se abre al infinito por zoom y
                             giro; los lados siguen el montuno y el color pasa de cobre a azul.
  7. Remolino de Congas    - dos vortices que se tragan chispas; los medios aprietan el remolino
                             y la clave invierte uno de ellos.
  8. Espirografo Errante   - hipotrocoide no entero que no cierra nunca, con eco de video
                             volteado y estelas que se derriten.

Aspecto (convencion del probador): en shaders (uv - 0.5)/aspect.yx (coordenadas en alturas);
en olas un circulo de radio R va con R*q19 en los dos ejes; en figuras x se escala por q8 e y
por q9; q18 estira en x lo que deba llenar el formato ancho.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Latin Jazz")
GENERO = "Latin Jazz"
DOSPI = 6.2832

COBRE = "float3(0.86, 0.46, 0.22)"
NOCHE = "float3(0.03, 0.06, 0.20)"
NARANJA = "float3(0.82, 0.32, 0.05)"


def ritmo(kb=0.84, km=0.87, kt=0.76, refr=0.15, umbral=1.22):
    """Bloque per_frame comun.

    q1 graves, q2 medios, q3 agudos (lo que pasa por encima del nivel normal, con caida
    normalizada por fps), q6 contador de golpes (0..239), q7 envolvente del ultimo golpe,
    q10 reloj con swing, q11 desvio improvisado (-1..1), q12 paso del montuno (suavizado),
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
    vg = if(golpe, 1, vg*pow({kb}, dt));
    sw = sw + (0.006 + 0.02*vm + 0.01*vb)*dt*(1 + 0.45*cos(sw*6.2832));
    sw = sw - int(sw/100)*100;
    cambia = golpe*below(rand(100), 40);
    meta = if(cambia, (rand(201) - 100)*0.01, meta);
    des = des + (meta + 0.3*sin(time*0.13) - des)*min(0.03*dt, 1);
    paso = cuenta % 4;
    mobj = if(equal(paso, 0), 0, if(equal(paso, 1), 1, if(equal(paso, 2), 0.5, 1.5)));
    mon = mon + (mobj - mon)*min(0.2*dt, 1);
    fase5 = cuenta % 5;
    objetivo = if(below(fase5, 2.5), 1, -1);
    sent = sent + (objetivo - sent)*min(0.12*dt, 1);
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg;
    q10 = sw; q11 = des; q12 = mon;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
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


# ---------------------------------------------------------------------------
def clave_desviada():
    p = nuevo("Clave Desviada")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.006 + 0.045*q2)*dt*sent;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    zoom = 1.01 + 0.05*q1;
    rot = 0.004*sent + 0.012*q2*sent;
    """
    p.pixel = """
    zoom = zoom + 0.012*sin(ang*2 + q4)*(0.5 + q2);
    """
    curva = """
    t = sample*6.2832*2;
    fa = {fa} + 0.45*q11;
    fb = {fb} + 0.25*sin(q10*1.3);
    s = 0.85 + 0.3*q1 + 0.06*value1;
    x = 0.5 + sin(t*fa + q4)*{ex}*q18*s*q19;
    y = 0.5 + sin(t*fb - q4*0.6 + q12)*{ey}*s*q19;
    r = {r}; g = {g} + 0.3*q3; b = {b};
    a = 0.85;
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.2,
                      por_punto=curva.format(fa="3", fb="2", ex="0.62", ey="0.34",
                                             r="1", g="0.5", b="0.22")))
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.2,
                      por_punto=curva.format(fa="2", fb="5", ex="0.45", ey="0.28",
                                             r="0.35", g="0.5", b="1")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.92, 0.82, 0.78) - 0.02;
}"""
    p.comp = """shader_body
{
    float2 u2 = 1.0 - uv;
    float3 c = max(tex2D(sampler_main, uv).xyz, tex2D(sampler_main, u2).xyz);
    c += GetBlur1(uv)*float3(0.35, 0.18, 0.1) + GetBlur2(u2)*float3(0.05, 0.08, 0.25);
    c += """ + NOCHE + """*0.5;
""" + final(1.3) + "\n}"
    return p


def montuno_caleidoscopico():
    p = nuevo("Montuno Caleidoscopico")
    p.base.update(decay=0.96, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.005 + 0.03*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q5 = q10*0.4 + q11*0.3;
    zoom = 1.02 + 0.05*q1;
    """
    p.pixel = """
    rot = 0.05*sin(rad*8 - q4*2)*(0.4 + q2) + 0.01*q2;
    zoom = zoom + 0.03*sin(rad*12 - q4*3)*(0.3 + q1);
    dx = 0.004*sin(y*9 + q4);
    dy = 0.004*cos(x*7 - q4);
    """
    p.olas.append(Ola(samples=240, aditiva=True, grueso=True, puntos=True, por_punto="""
    k = int(sample*12);
    t = sample*6.2832;
    rr = 0.10 + 0.08*q1 + 0.05*sin(k*1.7 + q12*3.1416) + value1*0.03;
    x = 0.5 + rr*cos(t + q4 + q12*0.5236)*q19*1.4;
    y = 0.5 + rr*sin(t + q4 + q12*0.5236)*q19*1.4;
    sel = (k + int(q12*2)) % 3;
    r = if(equal(sel, 2), 0.35, 1); g = if(equal(sel, 0), 0.55, if(equal(sel, 1), 0.3, 0.5));
    b = if(equal(sel, 2), 1, 0.15); a = 0.5 + 0.5*min(q1 + q3, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c += (c - GetBlur1(uv))*0.08;
    ret = saturate(c*float3(0.965, 0.93, 0.95) - 0.006);
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x) + q5;
    float seg = 1.0472;
    float m = abs(frac(a/seg) - 0.5)*seg;
    float2 k = float2(cos(m), sin(m))*r;
    float2 u = 0.5 + k*aspect.yx;
    float3 c = tex2D(sampler_main, u).xyz*1.2 + GetBlur1(u)*float3(0.3, 0.15, 0.12);
    c *= 0.6 + 0.9*q1;
    c += """ + NOCHE + """*(0.4 + 0.6*saturate(r));
""" + final(1.4, 0.3) + "\n}"
    return p


def tunel_de_cobre():
    p = nuevo("Tunel de Cobre")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + """
    viaje = viaje + (0.35 + 1.8*q1)*(1 + 0.4*cos(q10*6.2832))/max(fps, 15);
    viaje = viaje - int(viaje/40)*40;
    q4 = viaje;
    tw = tw + (0.15 + 0.9*q2)*sent/max(fps, 15);
    tw = tw - int(tw/62.83)*62.83;
    q5 = tw;
    q13 = 0.10*q11 + 0.04*sin(time*0.37);
    q14 = 0.06*cos(time*0.29) + 0.03*q11;
    """
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx - float2(q13, q14);
    float r = length(d) + 0.0001;
    float a = atan2(d.y, d.x);
    float z = 0.22/r + q4;
    float aa = a + q5 + z*0.5;
    float anillos = pow(abs(sin(z*6.2832 + q12*0.8)), 14.0);
    float brazos = pow(abs(sin(aa*3.0)), 10.0);
    float fino = pow(abs(sin(aa*12.0 - z*9.0)), 30.0)*q3;
    float lum = (anillos*0.7 + brazos*0.5 + fino*1.2)*saturate(r*3.0);
    float t = 0.5 + 0.5*sin(z*0.9 + q12);
    float3 pal = lerp(""" + NARANJA + """, """ + COBRE + """*1.2, t);
    float3 c = pal*lum*(0.6 + 0.9*q1) + """ + NOCHE + """*(1.0 + 2.0*saturate(0.1/r));
    c += tex2D(sampler_main, uv).xyz*0.3;
""" + final(1.3) + "\n}"
    return p


def moire_nocturno():
    p = nuevo("Moire Nocturno")
    p.base.update(decay=0.85, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.004 + 0.03*q2)*dt*sent;
    {acota("orb", DOSPI)}
    q4 = orb;
    fb = fb + (0.03 + 0.25*q1)*dt;
    {acota("fb", DOSPI*20)}
    q5 = fb;
    q13 = 26 + 10*q1 + 4*q11;
    """
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float2 c1 = float2(cos(q4), sin(q4))*0.28;
    float2 c2 = float2(cos(q4 + 2.094 + q11), sin(q4*1.3 + 2.094))*0.25;
    float2 c3 = float2(cos(-q4*0.7 + 4.189), sin(q4 + 4.189))*0.22;
    float v1 = sin(length(d - c1)*q13 - q5);
    float v2 = sin(length(d - c2)*q13 + q5*0.7);
    float v3 = sin(length(d - c3)*(q13*0.8) - q5*1.2 + q12*1.5);
    float m = v1*v2 + v2*v3*0.6;
    float banda = pow(abs(m), 3.0);
    float chispa = pow(saturate(v1*v2*v3), 6.0)*q3;
    float3 c = lerp(""" + NOCHE + """*2.0, """ + COBRE + """, saturate(m*0.5 + 0.5))*0.6;
    c += """ + NARANJA + """*banda*(0.5 + 0.8*q1) + float3(1.0, 0.8, 0.6)*chispa;
    c += tex2D(sampler_main, uv).xyz*0.2;
""" + final(1.2) + "\n}"
    return p


def plasma_improvisado():
    p = nuevo("Plasma Improvisado")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.008 + 0.04*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    fb = fb + (0.01 + 0.08*q1)*dt;
    {acota("fb", DOSPI*20)}
    q5 = fb;
    zoom = 1.0; rot = 0;
    """
    p.warp = """shader_body
{
    float2 d = uv - 0.5;
    float3 c = tex2D(sampler_main, 0.5 + d*0.99 + float2(0.002*sin(uv.y*8.0 + q4), 0.0)).xyz;
    ret = c*float3(0.9, 0.85, 0.88) - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float2 w = d + 0.25*float2(sin(d.y*3.0 + q4 + q11), cos(d.x*2.5 - q4*0.8));
    w += 0.12*float2(sin(w.y*5.0 - q5), sin(w.x*4.0 + q5*0.7))*(0.6 + q2);
    float v = sin(w.x*4.0 + q4) + sin(w.y*5.0 - q4*0.7) + sin(length(w)*7.0 - q5*1.5 + q12);
    float suave = 0.5 + 0.5*sin(v*1.2);
    float iso = pow(abs(sin(v*5.0)), 24.0);
    float3 pal = lerp(""" + NOCHE + """*2.2, """ + NARANJA + """, suave*suave);
    float3 c = pal*(0.35 + 0.35*q1) + """ + COBRE + """*iso*(0.6 + 0.6*q1 + 0.6*q3);
    c += tex2D(sampler_main, uv).xyz*0.4;
""" + final(1.3) + "\n}"
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, smoothing=0.5, por_punto="""
    t = sample*6.2832;
    x = 0.5 + 0.4*sin(t*2 + q4)*q19*q18;
    y = 0.5 + (0.3*sin(t*3 - q4) + value1*0.06)*q19;
    r = 1; g = 0.75; b = 0.5; a = 0.15 + 0.5*q3;
    """))
    return p


def espiral_de_swing():
    p = nuevo("Espiral de Swing")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.01 + 0.04*q2)*dt*sent;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    zoom = 1.05 + 0.05*q1 + 0.012*sin(q10*6.2832);
    rot = (0.05 + 0.06*q2)*sent + 0.02*q11;
    """
    p.pixel = """
    zoom = zoom + 0.015*sin(ang*3 + q4)*rad;
    """
    p.figuras.append(Figura(lados=5, aditiva=True, borde_grueso=True, a=0.0, a2=0.0,
                            borde_a=1.0, por_cuadro="""
    sides = 3 + int(q6 % 4);
    rad = 0.2 + 0.06*q1 + 0.05*q7;
    ang = q4 + q12*0.4;
    x = 0.5 + 0.03*q11; y = 0.5;
    border_r = 1; border_g = 0.5 + 0.25*q3; border_b = 0.18;
    sello = bor(equal(int(frame) % 5, 0), above(q7, 0.9));
    border_a = sello*(0.6 + 0.4*min(q1 + q7, 1));
    """))
    p.figuras.append(Figura(lados=4, aditiva=True, instancias=5, rad=0.01, a=1.0, a2=0.0,
                            por_cuadro="""
    an = instance*1.2566 - q4*2;
    rr = 0.33 + 0.05*q1;
    x = 0.5 + rr*cos(an)*q8;
    y = 0.5 + rr*sin(an)*q9;
    rad = 0.005 + 0.012*q3;
    r = 0.5; g = 0.7; b = 1; a = 0.3 + 0.7*q3;
    r2 = 0.2; g2 = 0.3; b2 = 1; a2 = 0;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.975, 0.965, 0.995) - 0.004;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.15;
    c += """ + NOCHE + """*0.5;
""" + final(1.5) + "\n}"
    return p


def remolino_de_congas():
    p = nuevo("Remolino de Congas")
    p.base.update(decay=0.98, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.004 + 0.02*q2)*dt;
    {acota("orb", DOSPI)}
    q4 = orb;
    q13 = 0.5 + (0.22 + 0.05*q11)*cos(orb)*q8;    q14 = 0.5 + 0.18*sin(orb*1.3)*q9;
    q15 = 0.5 - (0.22 - 0.05*q11)*cos(orb)*q8;    q16 = 0.5 - 0.18*sin(orb*1.3)*q9;
    q17 = 0.006 + 0.006*q1 + 0.012*q2;
    q20 = sent;
    zoom = 1.0;
    """
    p.pixel = """
    ax = x - q13; ay = y - q14; d1 = ax*ax + ay*ay + 0.008;
    bx = x - q15; by = y - q16; d2 = bx*bx + by*by + 0.008;
    s = q17;
    dx = s*(-ay/d1 - by/d2*q20);
    dy = s*(ax/d1 + bx/d2*q20);
    zoom = 1.003 + 0.03*q1 - 0.012*rad;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=True, puntos=True, por_punto="""
    k = int(sample*2);
    u = sample*2 - k;
    an = u*6.2832*3 + q4*2 + q12;
    rr = 0.03 + 0.12*u + 0.04*q1 + value1*0.015;
    ox = if(k, q15, q13); oy = if(k, q16, q14);
    x = ox + rr*cos(an)*q19*1.3;
    y = oy + rr*sin(an)*q19*1.3;
    r = if(k, 0.35, 1); g = 0.45 + 0.2*q7; b = if(k, 1, 0.15);
    a = 0.3 + 0.7*min(q1 + q7*0.5, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.975, 0.93, 0.96) - 0.007;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.4, 0.25, 0.2);
    c *= 0.55 + 1.0*q1;
    c += """ + NOCHE + """*0.6;
""" + final(1.6, 0.3) + "\n}"
    return p


def espirografo_errante():
    p = nuevo("Espirografo Errante")
    p.base.update(decay=0.93, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.45, echo_orient=1)
    p.frame = ritmo() + f"""
    fa = fa + (0.01 + 0.05*q2)*dt*sent;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    va = va + (0.003 + 0.008*q2)*dt;
    {acota("va", DOSPI*10)}
    q5 = va;
    q13 = 2.37 + 0.6*q11 + 0.25*q12;
    zoom = 0.99 + 0.04*q1;
    rot = 0.006*sent;
    """
    p.pixel = """
    dy = 0.003 + 0.004*q1*sin(x*8 + q5);
    dx = 0.003*sin(y*6 - q5);
    """
    hipo = """
    t = sample*6.2832*3;
    kk = q13 + {dk};
    dd = 0.9 + 0.3*sin(q4*0.4) + 0.2*q3;
    px = (kk - 1)*cos(t) + dd*cos((kk - 1)*t*{s} + q4);
    py = (kk - 1)*sin(t) - dd*sin((kk - 1)*t*{s} + q4);
    sc = (0.36 + 0.06*q1 + 0.02*value1)/(kk - 1 + dd);
    ccx = 0.15*sin(q5*{fx});
    ccy = 0.05*cos(q5*1.7);
    x = 0.5 + (ccx + px*sc*1.5*q18)*q19;
    y = 0.5 + (ccy + py*sc)*q19;
    r = {r}; g = {g}; b = {b}; a = 0.55 + 0.25*q1;
    """
    p.olas.append(Ola(samples=500, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=hipo.format(dk="0", s="1", fx="1", r="1", g="0.55", b="0.2")))
    p.olas.append(Ola(samples=500, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=hipo.format(dk="0.8", s="-1", fx="-1.4", r="0.3", g="0.45", b="1")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.96, 0.9, 0.93) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.25 + GetBlur3(uv)*float3(0.1, 0.05, 0.03);
    c += """ + NOCHE + """*0.5;
""" + final(1.2) + "\n}"
    return p


PRESETS = [clave_desviada, montuno_caleidoscopico, tunel_de_cobre, moire_nocturno,
           plasma_improvisado, espiral_de_swing, remolino_de_congas, espirografo_errante]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
