"""Genera los presets projectK de UK Garage (2-step, speed garage, garage vocal).

Uso: python gen_uk_garage.py   -> regenera todo en presets_projectK/UK Garage

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
remolinos, espirografos, plasma, moire, tuneles, recursion). Nada figurativo: ni objetos, ni
paisajes, ni texto. El genero se nota solo en:
- la paleta: plata, lila y azul hielo sobre fondos violeta-azulados muy oscuros;
- el movimiento: 2-step con swing. Los golpes de bombo no caen parejos: cada golpe hace SALTAR
  la imagen a una posicion/fase de un patron irregular de cuatro pasos (largo-corto, ida y
  vuelta desfasada), con llegada rapida y reposo, en vez de un pulso simetrico;
- las vocales cortadas (chops): los transitorios de medios conmutan la forma (numero de
  pliegues, de lados, que curva se ve) -> parpadeos de forma, no de brillo.

Las 8 tecnicas:
  1. Espejo Desfasado     - curvas de lissajous con feedback que respira, plegadas en espejo de
                            cuatro cuadrantes cuyo centro salta con el swing.
  2. Tunel Quebrado       - tunel procedural (1/r, angulo) en comp; el viaje avanza a saltos
                            largo-corto y los segmentos encendidos se alternan con los chops.
  3. Moire de Hielo       - dos rejillas de lineas finas casi paralelas + una radial: el moire
                            gira con los medios y la rejilla brinca con cada golpe.
  4. Caleido Cortado      - feedback liquido (remolino per_pixel) doblado en caleidoscopio; el
                            numero de pliegues parpadea 6 <-> 9 con los chops.
  5. Espirografo Sincopado- dos hipotrocoides no enteros cuya razon salta con el patron 2-step;
                            los chops alternan cual de las dos domina.
  6. Plasma Plateado      - plasma con relieve metalico (sombreado por gradiente) en plata y
                            lila; la fase del plasma avanza a saltos con swing.
  7. Recursion Escalonada - poligonos de contorno fino tragados por un zoom con giro a
                            escalones: tunel de poligonos anidados; los lados parpadean.
  8. Flujo de Mercurio    - chispas arrastradas por un campo de flujo que se dobla de golpe con
                            el swing; filamentos plateados con nucleo azul hielo.

Sincronia comun (ver ritmo()):
  q1 graves (caida rapida), q2 medios, q3 agudos, q6 cuenta de golpes, q7 envolvente del golpe,
  q10/q11 desplazamiento de swing (salta a un patron irregular de 4 pasos, -1..1),
  q12 estado del chop (0/1, conmuta con transitorios de medios), q13 destello del chop,
  q5 fase con saltos de swing (acumulada), q15 = q5 acotada para shaders,
  q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de ancho.
Aspecto: en shaders se usa texsize (asp = texsize.x/texsize.y).
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

GENERO = "UK Garage"
CARPETA = os.path.join(RAIZ, "presets_projectK", GENERO)
DOSPI = 6.2832


def ritmo(kb=0.80, km=0.84, kt=0.74, refr=0.14, umbral=1.22):
    """Bloque per_frame comun (garage ~130-138 BPM, golpes desfasados)."""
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
    pat = cuenta % 4;
    objx = if(equal(pat,0), -0.65, if(equal(pat,1), 0.3, if(equal(pat,2), 0.8, -0.2)));
    objy = if(equal(pat,0), 0.25, if(equal(pat,1), -0.6, if(equal(pat,2), 0.05, 0.7)));
    swx = swx + (objx - swx)*min(0.3*dt, 1);
    swy = swy + (objy - swy)*min(0.3*dt, 1);
    paso = if(equal(pat % 2, 0), 1.3, 0.55);
    fobj = fobj + golpe*paso + 0.004*dt;
    fobj = fobj - int(fobj/400)*400;
    fs = if(above(abs(fobj - fs), 50), fobj, fs + (fobj - fs)*min(0.25*dt, 1));
    corte = above(mid, max(1.12, mid_att*1.2))*above(time, tc + 0.09);
    tc = if(corte, time, tc);
    chop = if(corte, 1 - chop, chop);
    chop = if(above(time, tc + 3), if(above(sin(time*0.7), 0), 1, 0), chop);
    vc = if(corte, 1, vc*pow(0.72, dt));
    q1 = vb; q2 = vm; q3 = vt;
    q5 = fs; q15 = fs - int(fs/{DOSPI*8:.4f})*{DOSPI*8:.4f};
    q6 = cuenta; q7 = vg;
    q10 = swx; q11 = swy;
    q12 = chop; q13 = vc;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


def acota(var, periodo):
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def final(ganancia=1.4, pulso=0.2):
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


# plata, lila, azul hielo
PLATA = (0.82, 0.84, 0.92)
LILA = (0.72, 0.5, 1.0)
HIELO = (0.5, 0.85, 1.0)


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def espejo_desfasado():
    p = nuevo("Espejo Desfasado")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    tor = tor + (0.006 + 0.05*q2)*dt;
    {acota("tor", DOSPI*10)}
    q4 = tor;
    q16 = 2 + q12;
    zoom = 1.018 + 0.06*q1;
    rot = 0.01*sin(time*0.2);
    """
    p.pixel = "rot = rot + 0.02*sin(rad*8 - time)*(0.4 + q2);"
    curva = """
    t = sample*6.2832;
    u = sin(t*q16 + q4 + {f});
    w = sin(t*(q16 + 1) - q4*0.6 + {f}) + 0.25*sin(t*5 + q15);
    s = 0.9 + 0.3*q1 + 0.05*value1;
    x = 0.5 + u*{ex}*q18*s*q19;
    y = 0.5 + w*{ey}*s*q19;
    r = {r}; g = {g}; b = {b};
    a = 0.55 + 0.3*q1;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.2,
                      por_punto=curva.format(f="0", ex="0.5", ey="0.28", r=LILA[0], g=LILA[1], b=LILA[2])))
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.2,
                      por_punto=curva.format(f="1.7", ex="0.36", ey="0.34", r=HIELO[0], g=HIELO[1], b=HIELO[2])))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.93, 0.93, 0.96) - 0.012;
}"""
    p.comp = """shader_body
{
    float2 ce = float2(0.5 + q10*0.12, 0.5 + q11*0.1);
    float2 m = ce + abs(uv - ce);
    float3 c = tex2D(sampler_main, m).xyz;
    c += GetBlur1(m)*float3(0.3, 0.3, 0.45) + GetBlur2(m)*float3(0.1, 0.08, 0.18);
    c += float3(0.02, 0.015, 0.05);
""" + final(1.3) + "\n}"
    return p


def tunel_quebrado():
    p = nuevo("Tunel Quebrado")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.004 + 0.03*q2)*dt*sign(sin(time*0.11) + 0.05);
    {acota("gi", DOSPI*10)}
    q4 = gi;
    q16 = q5*0.6 - int(q5*0.6/40)*40;
    """
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 d = uv - 0.5 - float2(q10*0.05, q11*0.04);
    d.x *= asp;
    float r = length(d) + 0.0001;
    float a = atan2(d.y, d.x) + q4;
    float z = (0.3 - 0.08*q1)/r + q16;
    float seg = floor(frac(a*0.95493 + 0.5*floor(z))*6.0);
    float on = abs(frac(seg*0.5 + q12*0.5) - 0.25)*2.0;
    float anillo = pow(abs(sin(z*6.28318)), 8.0);
    float borde = pow(abs(sin(a*3.0)), 60.0);
    float lum = (anillo*(0.3 + 1.0*on) + borde*0.25)*saturate(r*3.0 - 0.06);
    float t = frac(z*0.12);
    float3 pal = lerp(float3(0.72, 0.5, 1.0), float3(0.5, 0.85, 1.0), 0.5 + 0.5*sin(t*6.2832));
    pal = lerp(pal, float3(0.85, 0.87, 0.95), on*0.4);
    float3 c = pal*lum*(0.3 + 1.6*q1) + tex2D(sampler_main, uv).xyz*0.3;
    c += float3(0.4, 0.3, 0.8)*0.2*q13*saturate(r*2.0);
""" + final(1.4) + "\n}"
    return p


def moire_hielo():
    p = nuevo("Moire de Hielo")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    ga = ga + (0.002 + 0.012*q2)*dt;
    {acota("ga", DOSPI)}
    q4 = ga;
    q16 = 0.03 + 0.05*q2 + 0.03*q12;
    q17 = 60 + 18*q1;
    """
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float esc = clamp(texsize.y/600.0, 0.5, 1.0);
    float2 p = (uv - 0.5)*float2(asp, 1.0) + float2(q10, q11)*0.05;
    float a1 = q4;
    float a2 = q4 + q16;
    float l1 = dot(p, float2(cos(a1), sin(a1)));
    float l2 = dot(p, float2(cos(a2), sin(a2)));
    float f = q17*esc;
    float g1 = sin(l1*f + q15);
    float g2 = sin(l2*f - q15*0.7);
    float rr = length(p - float2(q10, q11)*0.15);
    float g3 = sin(rr*f*0.5 - q15*1.3);
    float v = g1*g2 + 0.6*g3*g1;
    float m = saturate(v*0.5 + 0.5);
    float banda = pow(m, 3.0);
    float fino = pow(abs(g3), 40.0)*(0.3 + 0.8*q3);
    float3 col = lerp(float3(0.5, 0.85, 1.0), float3(0.72, 0.5, 1.0), 0.5 + 0.5*sin(rr*4.0 - q15*0.3));
    float3 c = col*banda*(0.45 + 0.7*q1) + float3(0.85, 0.87, 0.95)*fino*0.5;
    c += tex2D(sampler_main, uv).xyz*0.3;
""" + final(1.2) + "\n}"
    return p


def caleido_cortado():
    p = nuevo("Caleido Cortado")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + """
    q4 = q15*0.12;
    q16 = 6 + 3*q12;
    zoom = 1.03 + 0.05*q1;
    """
    p.pixel = """
    rot = 0.08*sin(rad*9 - time*1.5) + 0.07*q2*cos(ang*3 + time);
    zoom = zoom + 0.05*sin(rad*12 - time*2.5)*(0.4 + q1);
    dx = 0.006*sin(y*11 + time*1.2);
    dy = 0.006*cos(x*9 - time);
    """
    p.olas.append(Ola(samples=300, espectro=True, grueso=False, aditiva=True, smoothing=0.3,
                      por_punto=f"""
    t = sample*6.2832;
    rr = 0.2 + 0.08*value1*(0.5 + q1) + 0.06*sin(t*3 + q15);
    x = 0.5 + rr*cos(t + q15)*1.2*q19*1.7;
    y = 0.5 + rr*sin(t*2 + q15)*q19*1.7;
    k = 0.5 + 0.5*sin(t*3 + q15);
    r = {LILA[0]}*k + {HIELO[0]}*(1-k); g = {LILA[1]}*k + {HIELO[1]}*(1-k); b = 1;
    a = 0.8;
    """))
    p.olas.append(Ola(samples=200, grueso=False, aditiva=True, smoothing=0.5, por_punto=f"""
    t = sample*6.2832;
    x = 0.5 + (0.26 + 0.05*value1)*cos(t*3 - q15)*sin(t + q15*0.2)*q19*1.7;
    y = 0.5 + (0.2 + 0.05*value1)*sin(t*2 + q15*0.7)*q19*1.7;
    r = {PLATA[0]}; g = {PLATA[1]}; b = {PLATA[2]};
    a = 0.25 + 0.6*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c += (c - GetBlur1(uv))*0.1;
    ret = saturate(c*0.96 - 0.005);
}"""
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 o = float2(q10*0.1, q11*0.07);
    float2 d = uv - 0.5 - o;
    d.x *= asp;
    float r = length(d);
    float a = atan2(d.y, d.x) + q4;
    float seg = 6.28318/q16;
    float m = abs(frac(a/seg) - 0.5)*seg;
    float2 p = float2(cos(m), sin(m))*r;
    p.x /= asp;
    float2 u = 0.5 + p + o*0.5;
    float3 c = tex2D(sampler_main, u).xyz*(1.0 + 0.4*q1) + GetBlur1(u)*(0.2 + 0.5*q1);
    c += float3(0.015, 0.01, 0.04);
""" + final(1.3) + "\n}"
    return p


def espirografo_sincopado():
    p = nuevo("Espirografo Sincopado")
    p.base.update(decay=0.93, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.35, echo_orient=1)
    p.frame = ritmo() + """
    obj = if(equal(pat,0), 3.4, if(equal(pat,1), 4.7, if(equal(pat,2), 2.6, 5.3)));
    nk = nk + (obj - nk)*min(0.3*dt, 1);
    q16 = nk;
    q17 = 0.25 + 0.75*q12;
    q20 = 1.0 - 0.75*q12;
    zoom = 1.0 + 0.05*q1;
    rot = 0.02*q10 + 0.03*q2;
    """
    p.pixel = """
    rot = rot + 0.03*sin(rad*7 - time*1.3)*(0.5 + q2);
    zoom = zoom + 0.012*rad;
    """
    for i, (col, alfa) in enumerate(((LILA, "q17"), (HIELO, "q20"))):
        ox, oy = ((0.04, -0.02), (-0.04, 0.03))[i]
        p.olas.append(Ola(samples=512, grueso=False, aditiva=True, smoothing=0.0, por_punto=f"""
    t = sample*6.2832*{7 + i*4} + q15*{0.3 + i*0.2};
    k = q16 + {i*0.7};
    d = (k - 1)*(1.15 + 0.2*sin(time*0.07));
    s = (0.42 + 0.08*q1)*{1.0 - i*0.12}*k/(k - 1 + d);
    px = s*((k-1)/k*cos(t) + d/k*cos((k-1)*t));
    py = s*((k-1)/k*sin(t) - d/k*sin((k-1)*t));
    x = 0.5 + ({ox} + px*(1 + 0.12*value1)*1.3*q18)*q19;
    y = 0.5 + ({oy} + py*(1 + 0.12*value1))*q19;
    r = {col[0]}; g = {col[1]}; b = {col[2]};
    a = (0.2 + 0.3*q1)*{alfa};
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.9, 0.9, 0.93) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.25;
    c += float3(0.4, 0.4, 0.5)*GetBlur2(uv)*q13*0.4;
    c += float3(0.015, 0.012, 0.035);
""" + final(1.3) + "\n}"
    return p


def plasma_plateado():
    p = nuevo("Plasma Plateado")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    lz = lz + (0.003 + 0.01*q2)*dt;
    {acota("lz", DOSPI)}
    q4 = lz;
    q16 = 2.6 + 0.6*q12;
    """
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 p = (uv - 0.5)*float2(asp, 1.0)*q16 + float2(q10, q11)*0.25;
    float2 e = float2(0.03, 0.0);
    float f = q15*0.8;
    float v0 = sin(p.x*1.9 + f) + sin(p.y*2.3 - f*0.7) + sin(length(p + float2(sin(f*0.3), 0.0))*3.0 - f);
    float2 px = p + e.xy;
    float vx = sin(px.x*1.9 + f) + sin(px.y*2.3 - f*0.7) + sin(length(px + float2(sin(f*0.3), 0.0))*3.0 - f);
    float2 py = p + e.yx;
    float vy = sin(py.x*1.9 + f) + sin(py.y*2.3 - f*0.7) + sin(length(py + float2(sin(f*0.3), 0.0))*3.0 - f);
    float3 n = normalize(float3((v0 - vx)*12.0, (v0 - vy)*12.0, 1.0));
    float3 l = normalize(float3(cos(q4), sin(q4), 0.8));
    float dif = saturate(dot(n, l));
    float esp = pow(saturate(dot(n, normalize(l + float3(0.0, 0.0, 1.0)))), 24.0);
    float t = 0.5 + 0.5*sin(v0*1.4 + q4);
    float3 base = lerp(float3(0.28, 0.18, 0.5), float3(0.2, 0.4, 0.6), t);
    float3 c = base*dif*(0.6 + 0.6*q1) + float3(0.85, 0.88, 0.98)*esp*(0.35 + 0.6*q1 + 0.4*q3);
    float banda = pow(abs(sin(v0*4.0)), 30.0);
    c += float3(0.72, 0.5, 1.0)*banda*(0.15 + 0.5*q13);
    c += tex2D(sampler_main, uv).xyz*0.25;
""" + final(1.2) + "\n}"
    return p


def recursion_escalonada():
    p = nuevo("Recursion Escalonada")
    p.base.update(decay=0.98, wave_alpha=0.0, tex_wrap=0)
    p.frame = ritmo() + """
    robj = q10*0.06;
    rr = rr + (robj - rr)*min(0.3*dt, 1);
    rot = rr + 0.01;
    zoom = 0.955 - 0.04*q1;
    cx = 0.5 + 0.04*q10; cy = 0.5 + 0.04*q11;
    q16 = 4 + 2*q12;
    """
    p.pixel = "zoom = zoom + 0.02*sin(ang*3 + time*0.5)*rad;"
    p.figuras.append(Figura(lados=4, rad=0.4, a=0.0, a2=0.0, borde_a=1.0, borde_grueso=True,
                            por_cuadro=f"""
    sides = q16;
    rad = 0.95 + 0.12*q1;
    ang = q15*0.3;
    x = 0.5; y = 0.5;
    border_r = {LILA[0]}; border_g = {LILA[1]}; border_b = {LILA[2]};
    border_a = 0.6 + 0.4*q1;
    """))
    p.figuras.append(Figura(lados=3, rad=0.3, a=0.0, a2=0.0, borde_a=0.7, borde_grueso=False,
                            por_cuadro=f"""
    sides = 3 + 2*(1 - q12);
    rad = 0.75 + 0.08*q3;
    ang = -q15*0.5;
    border_r = {HIELO[0]}; border_g = {HIELO[1]}; border_b = {HIELO[2]};
    border_a = 0.4 + 0.6*q13;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.95, 0.975) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.3, 0.3, 0.4);
    c += float3(0.015, 0.012, 0.04);
""" + final(1.3) + "\n}"
    return p


def flujo_mercurio():
    p = nuevo("Flujo de Mercurio")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.006 + 0.03*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl + q5*0.5;
    q16 = 0.005 + 0.007*q1 + 0.004*q3;
    zoom = 1.0;
    """
    p.pixel = """
    a1 = x*6.0 + q4 + q10;
    b1 = y*4.5 - q4*0.7 + 0.9*sin(x*2.5 + q4*0.4) + q11;
    dx = q16*(sin(a1)*cos(b1) + 0.5*cos(y*11 + q4*1.7));
    dy = q16*(-cos(a1)*sin(b1) + 0.5*sin(x*9 - q4*1.3));
    """
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 1; g = 1; b = 1;
    a = 0.45 + 0.4*min(q1, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.982 - 0.0045;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = pow(saturate(dot(c, float3(0.33, 0.33, 0.34))*1.5), 1.4)*1.6;
    float h = 0.5 + 0.5*sin(uv.x*3.0 + uv.y*2.0 + q4*0.3);
    float3 tinte = lerp(float3(0.72, 0.5, 1.0), float3(0.5, 0.85, 1.0), h);
    float3 col = tinte*saturate(l*2.5) + float3(0.85, 0.87, 0.95)*saturate(l*2.5 - 1.5);
    c = col + GetBlur1(uv)*float3(0.15, 0.12, 0.3)*(1.0 + q13);
    c += float3(0.012, 0.01, 0.03);
""" + final(1.5) + "\n}"
    return p


PRESETS = [espejo_desfasado, tunel_quebrado, moire_hielo, caleido_cortado,
           espirografo_sincopado, plasma_plateado, recursion_escalonada, flujo_mercurio]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
