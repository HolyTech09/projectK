"""Genera los presets projectK de Doom Metal (doom, sludge, funeral doom, drone pesado).

Uso: python gen_doom_metal.py   -> regenera todo en presets_projectK/Doom Metal

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
remolinos, espirografos, plasma, moire, recursion). Nada figurativo: ni objetos, ni paisajes,
ni texto. El genero se nota solo en:
- la paleta: morado oscuro, negro profundo y gris piedra (con algun lila palido en las crestas);
- el caracter del movimiento: lentisimo, denso, aplastante; nada gira rapido ni tiembla;
- la respuesta al ritmo: cada golpe de bajo cae como un peso enorme (ataque inmediato) y su
  efecto se va apagando con una caida MUY larga (envolventes de varios segundos), de modo que
  la imagen parece hundirse y tardar en recuperarse.

Sincronia comun (ver ritmo()):
- q1 graves: envolvente de ataque instantaneo y caida larga -> escala, zoom, brillo, hundimiento;
- q2 medios (caida larga) -> giro lento y torsion de las formas;
- q3 agudos (caida mas corta) -> destellos finos y detalle;
- q7 envolvente del ultimo golpe contado (caida muy larga) -> "peso" que aplasta;
- q20 inercia: velocidad acumulada que el golpe empuja y se frena despacio (avance de fases);
- q6 contador de golpes; q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de ancho.

Las 8 tecnicas (una distinta por preset):
  1. Pozo de Plomo        - tunel procedural en el comp (1/r, angulo) que se hunde con cada golpe.
  2. Marea Estancada      - feedback liquido lentisimo (campo de flujo sin/cos) con rampa de color
                            piedra -> morado por intensidad.
  3. Caleidoscopio Ceniza - feedback doblado en 6 pliegues en el comp, semillas de lissajous.
  4. Gravedad de Anillos  - moire de dos fuentes de anillos concentricos que el bajo arrastra.
  5. Espirografo Funebre  - hipotrocoides gruesos de giro lentisimo con estelas largas.
  6. Recursion Sin Fondo  - poligonos anidados al infinito por zoom < 1 y giro (eco hacia dentro).
  7. Niebla de Contornos  - curvas de nivel de un plasma lento dibujadas en el warp.
  8. Vortice Aplastante   - un unico vortice enorme que traga chispas y se aprieta con el bajo.

Aspecto: en shaders (uv - 0.5)/aspect.yx (coordenadas en alturas); en olas un circulo de radio R
va con R*q19 en los dos ejes; en figuras x se escala por q8 e y por q9.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Doom Metal")
GENERO = "Doom Metal"
DOSPI = 6.2832


def ritmo(kb=0.955, km=0.96, kt=0.90, kg=0.97, refr=0.30, umbral=1.20):
    """Bloque per_frame comun (doom: ataque inmediato, caidas muy largas, todo lento).

    q1 graves, q2 medios, q3 agudos, q6 contador de golpes, q7 peso del ultimo golpe,
    q20 inercia (velocidad que el golpe empuja y se frena despacio), q8/q9/q19/q18 aspecto.
    Variables: dt (60/fps), golpe, tg, iner.
    """
    return f"""
    dt = 60/max(fps, 15);
    eb = max(bass - max(1.05, bass_att*0.9), 0);
    em = max(mid - max(1.0, mid_att*0.9), 0);
    et = max(treb - max(1.0, treb_att*0.9), 0);
    vb = max(vb*pow({kb}, dt), min(eb*2.4, 1.2));
    vm = max(vm*pow({km}, dt), min(em*2.0, 1.2));
    vt = max(vt*pow({kt}, dt), min(et*2.2, 1.2));
    golpe = above(bass, max(1.15, bass_att*{umbral}))*above(time, tg + {refr});
    tg = if(golpe, time, tg);
    cuenta = cuenta + golpe;
    cuenta = cuenta - int(cuenta/240)*240;
    vg = if(golpe, 1, vg*pow({kg}, dt));
    iner = iner*pow(0.985, dt) + golpe*0.6;
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg; q20 = min(iner, 2);
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


def acota(var, periodo):
    """Corta un acumulador a un multiplo de su periodo visual (evita perdida de precision)."""
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def final(ganancia=1.4, pulso=0.45):
    """Cierre del comp: pulso de brillo con el peso del golpe y mapeo suave que no quema."""
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1*1.3, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def pozo_de_plomo():
    """Tunel procedural (1/r, angulo) en el comp: bandas de piedra y vetas moradas que bajan
    lentamente hacia el fondo; cada golpe da un empujon de profundidad que se frena despacio."""
    p = nuevo("Pozo de Plomo")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    pr = pr + (0.004 + 0.03*q20 + 0.01*q1)*dt;
    {acota("pr", DOSPI*20)}
    gi = gi + (0.0015 + 0.006*q2)*dt;
    {acota("gi", DOSPI)}
    q4 = pr; q5 = gi;
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.06 + 0.06*q1 + value1*0.02;
    x = 0.5 + rr*cos(t + q5*3)*q19;
    y = 0.5 + rr*sin(t + q5*3)*q19;
    r = 0.6; g = 0.4; b = 0.8; a = 0.3 + 0.5*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, 0.5 + (uv - 0.5)*0.97).xyz;
    ret = c*float3(0.9, 0.86, 0.94) - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d) + 0.001;
    float a = atan2(d.y, d.x);
    float z = 0.35/r + q4;
    float t = a*3.0/6.2832*2.0 + q5*2.0 + 0.4*sin(z*0.7);
    float bandas = 0.5 + 0.5*sin(z*3.0);
    float vetas = pow(abs(sin(t*3.1416 + z*0.5)), 12.0);
    float prof = saturate(r*2.2);
    float3 piedra = float3(0.42, 0.40, 0.40)*bandas;
    float3 mor = float3(0.55, 0.15, 0.85)*vetas*(0.4 + 1.3*q1 + 0.2*q7);
    float3 c = (piedra*(0.35 + 0.4*q1) + mor)*prof*(0.7 + 0.3*q7);
    c += tex2D(sampler_main, uv).xyz*0.6 + GetBlur1(uv)*float3(0.2, 0.1, 0.3);
""" + final(1.3) + "\n}"
    return p


def marea_estancada():
    """Liquido espeso: un campo de remolinos lentisimos arrastra la luz; el golpe acelera el
    flujo un instante (inercia) y se va frenando. Rampa por intensidad: negro -> gris piedra ->
    morado -> lila palido solo en los picos."""
    p = nuevo("Marea Estancada")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.003 + 0.012*q20 + 0.008*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q11 = 0.6 + 1.6*min(q20, 1);
    zoom = 1.0 - 0.012*q1;
    """
    p.pixel = """
    dx = (0.004*sin(y*5.0 + q4*1.1) + 0.002*sin(rad*9 - q4*1.5))*q11;
    dy = (0.004*cos(x*4.0 - q4*0.9) + 0.002*cos(ang*2 + q4))*q11;
    """
    p.olas.append(Ola(samples=220, aditiva=True, grueso=True, puntos=True, por_punto="""
    t = sample*6.2832;
    rr = 0.22 + 0.12*sin(t*2 + q4) + value1*0.08;
    x = 0.5 + rr*cos(t + q4*0.5)*q19*1.7*q18;
    y = 0.5 + rr*sin(t*2 - q4*0.4)*q19;
    r = 0.7; g = 0.6; b = 0.8; a = 0.25 + 0.6*min(q1 + q7*0.3, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float3 b = GetBlur2(uv);
    c += (c - b)*0.03;
    c = saturate(c);
    float v = 0.5 + 0.5*sin(uv.x*7.0 + q4)*sin(uv.y*5.0 - q4*0.7);
    c += float3(0.012, 0.008, 0.018)*v*(0.5 + q1);
    ret = c*0.975 - 0.004;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = saturate(dot(c, float3(0.35, 0.35, 0.3))*1.3);
    float3 gris = float3(0.36, 0.34, 0.35);
    float3 mor = float3(0.45, 0.12, 0.7);
    float3 lila = float3(0.85, 0.7, 1.0);
    float3 col = lerp(gris*l*2.0, mor, saturate(l*2.0 - 0.6));
    col = lerp(col, lila, saturate(l*3.0 - 2.3));
    c = col + GetBlur1(uv)*float3(0.12, 0.05, 0.18);
""" + final(1.4) + "\n}"
    return p


def caleidoscopio_ceniza():
    """Caleidoscopio de 6 pliegues sobre el feedback: un lissajous gris y otro morado se doblan
    en espejo radial; el golpe abre el caleidoscopio (zoom) y la imagen tarda en cerrarse."""
    p = nuevo("Caleidoscopio Ceniza")
    p.base.update(decay=0.96, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.001 + 0.006*q2 + 0.004*q20)*dt;
    {acota("gi", DOSPI)}
    fa = fa + (0.004 + 0.01*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = gi; q5 = fa;
    zoom = 1.006 + 0.04*q1;
    rot = 0.002;
    """
    p.pixel = "rot = rot + 0.01*sin(rad*5 - q5);"
    curva = """
    t = sample*6.2832;
    s = 0.7 + 0.45*q1 + 0.05*value1;
    x = 0.5 + 0.30*sin(t*{a} + q5)*s*q19;
    y = 0.5 + 0.30*cos(t*{b} - q5*0.6)*s*q19;
    r = {r}; g = {g}; b = {bb}; a = 0.6 + 0.3*q3;
    """
    p.olas.append(Ola(samples=400, aditiva=True, grueso=False, smoothing=0.2,
                      por_punto=curva.format(a="3", b="2", r="0.6", g="0.58", bb="0.6")))
    p.olas.append(Ola(samples=400, aditiva=True, grueso=False, smoothing=0.2,
                      por_punto=curva.format(a="2", b="5", r="0.6", g="0.15", bb="0.9")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.94, 0.9, 0.96) - 0.012;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x) + q4;
    float sec = 1.0472;
    float k = a/sec;
    float f = frac(k);
    float aa = abs(f - 0.5)*sec;
    float2 m = float2(cos(aa), sin(aa))*r*(0.92 - 0.22*min(q1, 1.0));
    float2 u = 0.5 + m*aspect.yx;
    float3 c = tex2D(sampler_main, u).xyz*(1.0 + 0.8*min(q1, 1.0)) + GetBlur1(u)*float3(0.35, 0.2, 0.5);
    c += GetBlur3(uv)*float3(0.1, 0.05, 0.15) + float3(0.02, 0.012, 0.03);
""" + final(1.4) + "\n}"
    return p


def gravedad_de_anillos():
    """Moire de interferencia: dos fuentes de anillos concentricos que orbitan despacio; el
    bajo arrastra los anillos hacia el centro (como si cayeran) y se va soltando lento."""
    p = nuevo("Gravedad de Anillos")
    p.base.update(decay=0.88, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.002 + 0.006*q2)*dt;
    {acota("orb", DOSPI)}
    ca = ca + (0.01 + 0.08*q20 + 0.03*q1)*dt;
    {acota("ca", DOSPI*20)}
    q4 = orb; q5 = ca;
    zoom = 1.0 - 0.01*q1; rot = 0;
    """
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.88, 0.85, 0.92) - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float2 f1 = float2(0.35*cos(q4), 0.18*sin(q4*1.3));
    float2 f2 = -f1;
    float r1 = length(d - f1);
    float r2 = length(d - f2);
    float w1 = sin(r1*40.0 + q5*2.0);
    float w2 = sin(r2*40.0 + q5*2.0);
    float m = w1*w2;
    float fino = pow(abs(m), 3.0);
    float env = saturate(1.3 - length(d)*0.9);
    float3 pal = lerp(float3(0.38, 0.36, 0.37), float3(0.55, 0.12, 0.85), 0.5 + 0.5*m);
    float3 c = pal*fino*env*(0.8 + 0.9*q1 + 0.3*q7);
    c += float3(0.8, 0.7, 1.0)*pow(abs(m), 30.0)*q3*0.6;
    c += tex2D(sampler_main, uv).xyz*0.5;
""" + final(1.3) + "\n}"
    return p


def espirografo_funebre():
    """Espirografo: dos hipotrocoides gruesos no enteros que giran lentisimo y dejan estelas
    largas que se encogen hacia el centro; con cada golpe el trazo se agranda y pesa."""
    p = nuevo("Espirografo Funebre")
    p.base.update(decay=0.975, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.002 + 0.01*q2 + 0.006*q20)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 0.992 - 0.01*q1;
    rot = 0.003 + 0.004*q2;
    """
    epi = """
    t = sample*6.2832*3;
    kk = {k} + 0.2*sin(q4*0.2);
    dd = 0.9 + 0.2*sin(q4*0.5) + 0.2*q3;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t) - dd*sin(t*kk + q4*{s});
    sc = (0.30 + 0.10*q1 + 0.05*q7 + 0.01*value1)/(1 + dd);
    x = 0.5 + px*sc*q19*1.4*q18;
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g}; b = {b}; a = 0.45 + 0.3*q1;
    """
    p.olas.append(Ola(samples=500, aditiva=True, grueso=True, smoothing=0.0,
                      por_punto=epi.format(k="2.5", s="1", r="0.55", g="0.15", b="0.9")))
    p.olas.append(Ola(samples=500, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(k="3.75", s="-1", r="0.6", g="0.58", b="0.58")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.96, 0.93, 0.98) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.3 + GetBlur3(uv)*float3(0.12, 0.05, 0.2);
    c += float3(0.015, 0.01, 0.025);
""" + final(1.2) + "\n}"
    return p


def recursion_sin_fondo():
    """Recursion hacia dentro: un cuadrado y un triangulo finos se copian a si mismos en cada
    cuadro mas chicos y girados (zoom < 1), formando una escalera infinita que cae al centro;
    el golpe hace caer la escalera mas rapido y luego se detiene pesadamente."""
    p = nuevo("Recursion Sin Fondo")
    p.base.update(decay=0.985, wave_alpha=0.0, tex_wrap=0)
    p.frame = ritmo() + f"""
    zoom = 0.965 - 0.03*q1 - 0.02*q20;
    rot = 0.012 + 0.02*q2;
    tono = tono + (0.002 + 0.004*q3)*dt;
    {acota("tono", DOSPI)}
    q4 = tono;
    """
    p.figuras.append(Figura(lados=4, rad=0.42, aditiva=True, a=0.0, a2=0.0, borde_a=0.9,
                            borde_grueso=True, por_cuadro="""
    x = 0.5; y = 0.5;
    rad = 0.95 + 0.08*q1;
    ang = q4*0.5;
    border_r = 0.6 + 0.2*sin(q4); border_g = 0.55; border_b = 0.65 + 0.3*cos(q4);
    border_a = 0.5 + 0.4*min(q1 + q7*0.4, 1);
    """))
    p.figuras.append(Figura(lados=3, rad=0.3, aditiva=True, a=0.0, a2=0.0, borde_a=0.9,
                            por_cuadro="""
    x = 0.5; y = 0.5;
    rad = 0.70 + 0.12*q1;
    ang = -q4;
    border_r = 0.55; border_g = 0.12; border_b = 0.9;
    border_a = 0.5 + 0.5*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.985, 0.96, 0.99) - 0.003;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.2, 0.1, 0.3);
    float2 d = (uv - 0.5)/aspect.yx;
    c *= 0.4 + saturate(length(d)*2.5);
    c += float3(0.015, 0.01, 0.025);
""" + final(1.3) + "\n}"
    return p


def niebla_de_contornos():
    """Curvas de nivel de un plasma lento dibujadas en el warp: las isolineas se arrastran por el
    feedback con un giro torcido y forman una niebla de lineas finas; el golpe hunde el plasma."""
    p = nuevo("Niebla de Contornos")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.003 + 0.01*q2 + 0.008*q20)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    q5 = q1*0.8 + q7*0.6;
    zoom = 1.004 + 0.02*q1;
    rot = 0;
    """
    p.pixel = "rot = 0.006*sin(rad*4 - q4) + 0.004*q2;"
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*0.955 - 0.004;
    float2 d = (uv - 0.5)/aspect.yx;
    float v = sin(d.x*5.0 + q4) + sin(d.y*6.0 - q4*0.7) + sin(length(d)*9.0 - q4*1.2 - q5*2.0);
    float iso = pow(abs(sin(v*3.0)), 40.0);
    float3 col = lerp(float3(0.5, 0.48, 0.5), float3(0.55, 0.1, 0.9), 0.5 + 0.5*sin(v));
    ret = c + col*iso*(0.05 + 0.08*q5 + 0.05*q3);
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.2 + GetBlur1(uv)*float3(0.3, 0.15, 0.4);
    c += float3(0.02, 0.012, 0.03);
""" + final(1.3) + "\n}"
    return p


def vortice_aplastante():
    """Un unico vortice enorme en el centro: chispas grises y moradas sembradas en anillos se
    enroscan hacia dentro; el golpe aprieta el remolino (mas giro y mas caida) y luego afloja."""
    p = nuevo("Vortice Aplastante")
    p.base.update(decay=0.985, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.002 + 0.01*q2)*dt;
    {acota("orb", DOSPI)}
    q4 = orb;
    q16 = 0.0025 + 0.006*q1 + 0.004*q20;
    zoom = 1.0;
    """
    p.pixel = """
    ax = (x - 0.5)*1.6; ay = y - 0.5; d1 = ax*ax + ay*ay + 0.01;
    dx = -q16*ay/d1*0.25;
    dy = q16*ax/d1*0.25;
    zoom = 0.996 - 0.02*q1*(1 - rad);
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=True, puntos=True, por_punto="""
    k = int(sample*7);
    u = sample*7 - k;
    an = k*0.8976 + q4*2;
    rr = 0.1 + u*0.45 + value1*0.02;
    x = 0.5 + rr*cos(an + u*2)*q19*1.7;
    y = 0.5 + rr*sin(an + u*2)*q19;
    r = if(k % 2, 0.55, 0.62); g = if(k % 2, 0.12, 0.6); b = if(k % 2, 0.9, 0.62);
    a = (0.35 + 0.6*min(q1 + q7*0.4, 1))*below(u, 0.97);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.975, 0.95, 0.985) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.35 + GetBlur2(uv)*float3(0.1, 0.04, 0.16);
    c += float3(0.02, 0.012, 0.03);
""" + final(1.4) + "\n}"
    return p


PRESETS = [pozo_de_plomo, marea_estancada, caleidoscopio_ceniza, gravedad_de_anillos,
           espirografo_funebre, recursion_sin_fondo, niebla_de_contornos, vortice_aplastante]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
