"""Genera los presets projectK de Italo Disco (italo, hi-NRG, euro disco de los 80).

Uso: python gen_italo_disco.py   -> regenera todo en presets_projectK/Italo Disco

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
espirografos, tuneles, interferencia, recursion). Nada figurativo: ni objetos, ni bolas de espejo,
ni pistas de baile, ni texto. El genero se nota solo en:
- la paleta: oro, rosa, azul cobalto y plateado (brillo de espejo abstracto: destellos finos que
  centellean sobre fondos oscuros);
- el caracter del movimiento: el bajo octavado del italo salta entre DOS escalas alternadas en
  cada corchea (q10 va y viene 0 <-> 1), y los arpegios de sintetizador recorren cuatro pasos
  (q11 = 0..3) que cambian color, numero de lobulos o posicion en cada corchea;
- la respuesta al ritmo: graves (q1) -> pulso de escala/zoom/brillo; medios (q2) -> giro y
  torsion; agudos (q3) -> centelleo fino.

Tecnicas (una distinta por preset):
  1. Espejo Octavado     - dos lissajous con estela, reflejados en 4 cuadrantes; el zoom del
                           feedback salta entre dos escalas en cada corchea.
  2. Centelleo de Facetas- reticula girada de destellos puntuales dibujada en el warp; el zoom
                           del feedback la estira en rayos finos (brillo de espejo abstracto).
  3. Arpegio en Espiral  - espirografo cuyo numero de lobulos sube por el arpegio (4 pasos) y
                           cuyo tamano salta con la octava; eco de video en espejo.
  4. Tunel Plateado      - tunel procedural (1/r, angulo) en el comp: la densidad de anillos
                           alterna con la octava, los rayos giran con los medios.
  5. Corriente Rosa      - dos cintas (rosa y oro) arrastradas por un campo de flujo que las
                           marmolea en estelas; el flujo alterna entre dos marchas por corchea.
  6. Recursion Dorada    - poligonos de contorno fino anidados por zoom+giro del feedback; los
                           lados y el color cambian con el arpegio.
  7. Ondas Cruzadas      - interferencia de tres fuentes de anillos; la longitud de onda
                           alterna entre dos valores (octava) y el bajo la empuja.
  8. Fractal Octavado    - sistema de funciones iteradas (3 copias giradas) en el warp; la
                           escala de contraccion salta con la octava.

Sincronia comun (ver ritmo()): q1/q2/q3 envolventes (caida normalizada por fps), q6 cuenta de
golpes, q7 envolvente del golpe, q10 octava suavizada (0/1, alterna en cada corchea estimada a
partir del intervalo entre golpes de bajo; sigue alternando en silencio con el ultimo tempo),
q11 paso del arpegio 0..3, q12 envolvente de cada corchea, q13..q15 color del paso del arpegio.

Aspecto (como en gen_salsa): en shaders (uv - 0.5)*float2(asp, 1) con asp = texsize.x/texsize.y;
en olas un circulo de radio R va con R*q19 en los dos ejes y q18 estira en x; en figuras x se
escala por q8 e y por q9.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Italo Disco")
GENERO = "Italo Disco"
DOSPI = 6.2832

# 0 oro, 1 rosa, 2 azul cobalto, 3 plateado
PALETA = [(1.0, 0.76, 0.2), (1.0, 0.3, 0.66), (0.12, 0.3, 1.0), (0.76, 0.82, 0.95)]


def color(var, idx):
    """Asigna {var}r, {var}g, {var}b = color de la paleta segun el indice 0..3 (expresion)."""
    c = f"({idx})"
    comps = []
    for k in range(3):
        partes = [f"equal({c},{i})*{PALETA[i][k]}" for i in range(4)]
        comps.append(" + ".join(partes))
    return f"{var}r = {comps[0]}; {var}g = {comps[1]}; {var}b = {comps[2]};"


def ritmo(kb=0.82, km=0.86, kt=0.74, refr=0.18, umbral=1.2):
    """Bloque per_frame comun (italo: tempo 115-130, bajo en corcheas). Variables: dt, golpe."""
    return f"""
    dt = 60/max(fps, 15);
    eb = max(bass - max(1.1, bass_att*0.9), 0);
    em = max(mid - max(1.0, mid_att*0.9), 0);
    et = max(treb - max(1.0, treb_att*0.9), 0);
    vb = max(vb*pow({kb}, dt), min(eb*2.2, 1.2));
    vm = max(vm*pow({km}, dt), min(em*2.2, 1.2));
    vt = max(vt*pow({kt}, dt), min(et*2.2, 1.2));
    golpe = above(bass, max(1.2, bass_att*{umbral}))*above(time, tg + {refr});
    ig = min(max(time - tg, 0.3), 0.9);
    per = if(below(per, 0.1), 0.5, per);
    per = if(golpe, per*0.7 + ig*0.3, per);
    tg = if(golpe, time, tg);
    cuenta = cuenta + golpe;
    cuenta = cuenta - int(cuenta/240)*240;
    vg = if(golpe, 1, vg*pow({kb}, dt));
    corch = int((time - tg)/(per*0.5));
    corch = corch - int(corch/240)*240;
    paso = cuenta*2 + corch;
    oct = paso % 2;
    q11 = paso % 4;
    cambio = 1 - equal(paso, pasoant);
    pasoant = paso;
    ec = if(cambio, 1, ec*pow(0.8, dt));
    so = so + (oct - so)*min(0.45*dt, 1);
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg;
    q10 = so; q12 = ec;
    {color("ac", "q11")}
    q13 = acr; q14 = acg; q15 = acb;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


def acota(var, periodo):
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def final(ganancia=1.4, pulso=0.18):
    """Cierre del comp: pulso de brillo con los graves y mapeo suave que no quema."""
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def espejo_octavado():
    p = nuevo("Espejo Octavado")
    p.base.update(decay=0.93, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    tor = tor + (0.008 + 0.05*q2)*dt;
    {acota("tor", DOSPI*10)}
    q4 = tor;
    zoom = 1.006 + 0.03*q1 + 0.035*q10;
    rot = 0.006*sin(time*0.17) + 0.025*q2;
    """
    curva = """
    t = sample*6.2832;
    u = sin(t*{a} + q4);
    w = sin(t*{b} - q4*0.7) + 0.25*sin(t*5 + q4*0.4);
    s = 0.55 + 0.3*q10 + 0.2*q1 + 0.04*value1;
    x = 0.5 + u*{ex}*q18*s*q19;
    y = 0.5 + w*{ey}*s*q19;
    r = {r}; g = {g} + 0.2*q3; b = {bb} + 0.2*q3;
    a = 0.8;
    """
    p.olas.append(Ola(samples=420, grueso=False, smoothing=0.2,
                      por_punto=curva.format(a="3", b="2", ex="0.7", ey="0.36",
                                             r="1", g="0.72", bb="0.18")))
    p.olas.append(Ola(samples=420, grueso=False, smoothing=0.2,
                      por_punto=curva.format(a="2", b="5", ex="0.5", ey="0.4",
                                             r="1", g="0.25", bb="0.62")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.9, 0.88, 0.97) - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = abs(uv - 0.5);
    float3 c = tex2D(sampler_main, 0.5 + d).xyz;
    c = max(c, tex2D(sampler_main, 0.5 - d).xyz);
    c = max(c, tex2D(sampler_main, float2(0.5 + d.x, 0.5 - d.y)).xyz);
    c = max(c, tex2D(sampler_main, float2(0.5 - d.x, 0.5 + d.y)).xyz);
    c += GetBlur1(uv)*float3(0.1, 0.18, 0.55) + GetBlur2(uv)*float3(0.05, 0.08, 0.3);
    c += float3(0.0, 0.01, 0.04);
""" + final(1.3) + "\n}"
    return p


def centelleo_de_facetas():
    p = nuevo("Centelleo de Facetas")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.003 + 0.02*q2)*dt;
    {acota("gi", DOSPI)}
    tw = tw + (0.05 + 0.2*q3)*dt;
    {acota("tw", DOSPI*20)}
    q4 = gi; q5 = tw;
    q16 = 9.0 + 5.0*q10;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.015 + 0.04*q1 + 0.015*rad;
    rot = 0.006 + 0.015*q2 + 0.01*sin(rad*8 - time);
    """
    p.warp = """shader_body
{
    float3 viejo = tex2D(sampler_main, uv).xyz*0.955 - 0.004;
    float asp = texsize.x/texsize.y;
    float2 d = (uv_orig - 0.5)*float2(asp, 1.0);
    float ca = cos(q4);
    float sa = sin(q4);
    float2 p = float2(d.x*ca - d.y*sa, d.x*sa + d.y*ca)*q16;
    float2 f = frac(p) - 0.5;
    float2 id = floor(p);
    float h = frac(sin(dot(id, float2(12.9898, 78.233)))*43758.5453);
    float tt = pow(0.5 + 0.5*sin(h*40.0 + q5), 10.0);
    float pt = saturate(1.0 - length(f)*4.5);
    float g = pt*pt*(0.12 + tt)*(0.6 + 0.8*q3 + 0.4*q12);
    float3 col = lerp(float3(1.0, 0.76, 0.2), float3(0.12, 0.3, 1.0), step(0.5, h));
    col = lerp(col, float3(0.8, 0.85, 1.0), step(0.75, h));
    col = lerp(col, float3(1.0, 0.3, 0.66), step(0.9, frac(h*7.0)));
    ret = max(viejo, col*g*1.6);
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.6 + GetBlur2(uv)*float3(0.15, 0.2, 0.5);
    c += float3(0.01, 0.01, 0.04);
""" + final(1.6) + "\n}"
    return p


def arpegio_en_espiral():
    p = nuevo("Arpegio en Espiral")
    p.base.update(decay=0.94, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.35, echo_orient=1)
    p.frame = ritmo() + f"""
    nk = nk + ((3 + q11) - nk)*min(0.35*dt, 1);
    q16 = nk + 0.35;
    fa = fa + (0.01 + 0.05*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 1.0 + 0.03*q1;
    rot = 0.01 + 0.02*q2;
    """
    p.pixel = "zoom = zoom - 0.02*rad;"
    epi = """
    t = sample*6.2832*2;
    kk = q16 + {dk};
    dd = 0.9 + 0.25*sin(q4*0.3) + 0.2*q3;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t) - dd*sin(t*kk - q4*{s});
    sc = (0.30 + 0.12*q10 + 0.05*q1 + 0.02*value1)/(1 + dd);
    x = 0.5 + px*sc*1.5*q18*q19;
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g}; b = {b}; a = 0.55 + 0.2*q1;
    """
    p.olas.append(Ola(samples=480, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="1", dk="0", r="q13", g="q14", b="q15")))
    p.olas.append(Ola(samples=480, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="-1", dk="1.5", r="0.78", g="0.84", b="0.95")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.9, 0.97) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.2, 0.15, 0.35) + GetBlur3(uv)*0.08;
    c += float3(0.01, 0.0, 0.03);
""" + final(1.2) + "\n}"
    return p


def tunel_plateado():
    p = nuevo("Tunel Plateado")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    viaje = viaje + (0.4 + 1.8*q1)/max(fps, 15);
    {acota("viaje", 40)}
    tw = tw + (0.15 + 0.8*q2)/max(fps, 15);
    {acota("tw", DOSPI*10)}
    q4 = viaje; q5 = tw;
    q16 = 1.0 + 1.0*q10;
    q17 = 0.1*sin(time*0.23);
    q20 = 0.07*cos(time*0.19);
    """
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 d = (uv - 0.5 - float2(q17, q20))*float2(asp, 1.0);
    float r = length(d) + 0.0001;
    float a = atan2(d.y, d.x);
    float z = 0.25/r + q4;
    float aa = a + q5 + z*0.3;
    float an = pow(abs(sin(z*3.14159*q16)), 16.0);
    float ra = pow(abs(sin(aa*6.0)), 30.0);
    float cr = pow(abs(sin(z*1.5708 + aa*2.0)), 24.0);
    float fade = saturate(r*3.0 - 0.06);
    float3 plata = float3(0.78, 0.84, 0.95);
    float3 oro = float3(1.0, 0.76, 0.2);
    float3 cob = float3(0.12, 0.3, 1.0);
    float3 col = oro*an*(0.6 + 0.6*q1) + plata*ra*(0.4 + 0.8*q3) + float3(q13, q14, q15)*cr*(0.5 + 0.5*q12);
    col += cob*0.18*saturate(1.0 - r*1.2);
    float3 c = col*fade + tex2D(sampler_main, uv).xyz*0.3;
""" + final(1.5) + "\n}"
    return p


def corriente_rosa():
    p = nuevo("Corriente Rosa")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.005 + 0.025*q2 + 0.01*q10)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q5 = 0.006 + 0.005*q10 + 0.005*q1;
    zoom = 1.0;
    """
    p.pixel = """
    dx = q5*(sin(x*7.0 + 2.0*sin(y*4.0 + q4)) + 0.3*cos(y*9 + q4*1.4));
    dy = q5*(sin(y*6.0 + 2.0*cos(x*3.0 - q4*0.8)) + 0.3*sin(x*8 - q4*1.2));
    """
    # dos cintas que cruzan el cuadro y el flujo marmolea (pink y oro)
    cinta = """
    u = sample*2 - 1;
    x = 0.5 + u*0.55*q18*q19*1.6;
    y = 0.5 + ({fy}*sin(u*{k} + q4*{s}) + 0.04*value1)*q19;
    r = {r}; g = {g} + 0.25*q3; b = {b};
    a = {a};
    """
    p.olas.append(Ola(samples=300, grueso=True, smoothing=0.3,
                      por_punto=cinta.format(fy="0.3", k="4", s="1.3", r="1", g="0.3", b="0.66",
                                             a="0.35 + 0.4*min(q1, 1)")))
    p.olas.append(Ola(samples=300, grueso=False, smoothing=0.3,
                      por_punto=cinta.format(fy="-0.25", k="6", s="-1", r="1", g="0.78", b="0.3",
                                             a="0.2 + 0.6*q12")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.985, 0.975, 0.982) - 0.004;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = saturate(pow(saturate(dot(c, float3(0.5, 0.3, 0.2))*1.8), 1.6)*1.8);
    float3 col = lerp(float3(0.12, 0.3, 1.0)*0.25, float3(1.0, 0.3, 0.66), saturate(l*2.5));
    col = lerp(col, float3(1.0, 0.8, 0.35), saturate(l*2.5 - 1.2));
    c = col*saturate(l*4.0) + GetBlur1(uv)*float3(0.6, 0.25, 0.6) + float3(0.02, 0.01, 0.05);
""" + final(1.5) + "\n}"
    return p


def recursion_dorada():
    p = nuevo("Recursion Dorada")
    p.base.update(decay=0.97, wave_alpha=0.0, tex_wrap=0)
    p.frame = ritmo() + f"""
    gi = gi + (0.01 + 0.04*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    zoom = 1.045 + 0.03*q10 + 0.04*q1;
    rot = 0.02 + 0.04*q2;
    """
    p.pixel = "zoom = zoom + 0.02*rad;"
    p.figuras.append(Figura(lados=4, rad=0.2, a=0.0, a2=0.0, borde_a=1.0, borde_grueso=False,
                            por_cuadro="""
    sides = 3 + q11;
    rad = 0.2 + 0.07*q1 + 0.05*q10;
    ang = q4;
    border_r = q13; border_g = q14; border_b = q15;
    border_a = 0.12 + 0.88*q12*q12;
    """))
    p.figuras.append(Figura(lados=6, rad=0.3, a=0.0, a2=0.0, borde_a=0.6, borde_grueso=False,
                            por_cuadro="""
    sides = 6 - q11;
    rad = 0.13 + 0.05*q3 + 0.04*q1;
    ang = -q4*1.3;
    border_r = 0.78; border_g = 0.84; border_b = 0.95;
    border_a = 0.3 + 0.6*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.965, 0.94, 0.955) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.4 + GetBlur1(uv)*float3(0.1, 0.1, 0.25);
    c += float3(0.01, 0.0, 0.03);
""" + final(1.5, 0.35) + "\n}"
    return p


def ondas_cruzadas():
    p = nuevo("Ondas Cruzadas")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    q4 = 0.28*sin(time*0.21); q5 = 0.16*cos(time*0.29);
    q16 = 0.26*sin(time*0.17 + 2); q17 = 0.17*cos(time*0.23 + 1);
    q20 = 0.2*sin(time*0.13 + 4); q21 = 0.15*cos(time*0.31 + 3);
    ph = ph + (1.2 + 5*q1)/max(fps, 15);
    {acota("ph", DOSPI*10)}
    q22 = ph;
    q23 = 22 + 14*q10 + 4*q2;
    """
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 p = (uv - 0.5)*float2(asp, 1.0);
    float d1 = length(p - float2(q4, q5));
    float d2 = length(p - float2(q16, q17));
    float d3 = length(p - float2(q20, q21));
    float v = sin(d1*q23 - q22) + sin(d2*q23 - q22*1.1) + sin(d3*q23*0.7 + q22*0.8);
    float m = pow(saturate(abs(v)/3.0), 2.0)*2.0;
    float fino = pow(abs(sin(v*1.5708)), 20.0);
    float s = 0.5 + 0.5*sin(v*0.7 + d1*2.0);
    float3 col = lerp(float3(0.12, 0.3, 1.0), float3(1.0, 0.3, 0.66), s);
    float3 c = col*m*0.4*(0.7 + 0.6*q1) + float3(1.0, 0.8, 0.35)*fino*(0.3 + 0.5*q3 + 0.3*q12);
    c += tex2D(sampler_main, uv).xyz*0.3;
""" + final(1.4) + "\n}"
    return p


def fractal_octavado():
    p = nuevo("Fractal Octavado")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.004 + 0.025*q2)*dt;
    {acota("gi", DOSPI)}
    orb = orb + (0.002 + 0.01*q3)*dt;
    {acota("orb", DOSPI)}
    q4 = gi + 0.3*sin(time*0.19);
    q5 = 2.0 - 0.18*q10 - 0.15*q1;
    dd = 0.25 + 0.03*sin(time*0.13);
    q16 = dd*cos(orb);          q17 = dd*sin(orb);
    q20 = dd*cos(orb + 2.094);  q21 = dd*sin(orb + 2.094);
    q22 = dd*cos(orb + 4.189);  q23 = dd*sin(orb + 4.189);
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=300, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.12 + 0.05*q1 + value1*0.04;
    x = 0.5 + rr*sin(t*3 + q4)*q19*2;
    y = 0.5 + rr*sin(t*2 - q4*0.7)*q19*1.6;
    r = q13; g = q14; b = q15; a = 1;
    """))
    p.warp = """shader_body
{
    float2 p = uv - 0.5;
    float ca = cos(q4);
    float sa = sin(q4);
    float2 d1 = (p - float2(q16, q17))*q5;
    float2 d2 = (p - float2(q20, q21))*q5;
    float2 d3 = (p - float2(q22, q23))*q5;
    float2 u1 = 0.5 + float2(d1.x*ca - d1.y*sa, d1.x*sa + d1.y*ca);
    float2 u2 = 0.5 + float2(d2.x*ca + d2.y*sa, -d2.x*sa + d2.y*ca);
    float2 u3 = 0.5 + float2(d3.x*sa - d3.y*ca, d3.x*ca + d3.y*sa);
    float m1 = step(abs(u1.x - 0.5), 0.49)*step(abs(u1.y - 0.5), 0.49);
    float m2 = step(abs(u2.x - 0.5), 0.49)*step(abs(u2.y - 0.5), 0.49);
    float m3 = step(abs(u3.x - 0.5), 0.49)*step(abs(u3.y - 0.5), 0.49);
    float3 c = tex2D(sampler_main, u1).xyz*m1*float3(1.0, 0.8, 0.45);
    c = max(c, tex2D(sampler_main, u2).xyz*m2*float3(1.0, 0.5, 0.85));
    c = max(c, tex2D(sampler_main, u3).xyz*m3*float3(0.5, 0.7, 1.0));
    ret = c*0.995 - 0.002;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.5 + GetBlur1(uv)*1.2 + GetBlur2(uv)*float3(0.3, 0.35, 0.8);
    c += float3(0.03, 0.015, 0.07);
""" + final(2.0) + "\n}"
    return p


PRESETS = [espejo_octavado, centelleo_de_facetas, arpegio_en_espiral, tunel_plateado,
           corriente_rosa, recursion_dorada, ondas_cruzadas, fractal_octavado]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
