"""Genera los presets projectK de Cumbia (cumbia, vallenato, bachata, merengue).

Uso: python gen_cumbia.py   -> regenera todo en presets_projectK/Cumbia

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, moire, tuneles,
caleidoscopios, liquidos, particulas). Nada figurativo: ni objetos, ni paisajes, ni texto.
El genero se nota en la paleta neon de sonidero (verde, rosa, amarillo, azul electrico), en el
caracter del movimiento (vaiven, balanceo ondulante, rebote) y en como responde al ritmo:
- graves (q1)  -> rebote: un resorte (q20) recibe un empujon en cada golpe y oscila amortiguado;
- medios (q2)  -> amplitud del vaiven y de la ondulacion;
- agudos (q3)  -> la guacharaca: rayado fino, chispas, detalle de alta frecuencia;
- q21 vaiven de dos tiempos: cambia de lado en cada golpe de bajo (izquierda, derecha...),
  suavizado, para el balanceo de cadera de la cumbia.

Aspecto (medido en el probador): en shaders se usa (uv - 0.5)/aspect.yx (coordenadas en alturas);
en olas un circulo de radio R va con R*q19 en los dos ejes; en figuras x se escala por q8 e y por q9.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Cumbia")
GENERO = "Cumbia"
DOSPI = 6.2832

# paleta neon de sonidero
VERDE = (0.15, 1.0, 0.35)
ROSA = (1.0, 0.15, 0.65)
AMARILLO = (1.0, 0.92, 0.1)
AZUL = (0.1, 0.45, 1.0)


def ritmo(kb=0.86, km=0.88, kt=0.80, refr=0.2, umbral=1.2):
    """Bloque per_frame comun (cumbia: tempo medio, caida algo mas lenta que salsa).

    q1 graves, q2 medios, q3 agudos (lo que pasa por encima del nivel normal, con caida),
    q6 contador de golpes, q7 envolvente del ultimo golpe, q20 resorte del rebote,
    q21 vaiven de dos tiempos (-1..1), q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de ancho (1 en 16:9, 2 en la
    ventana chica de AIMP ~350x95) para estirar en x lo que deba llenar el formato ancho.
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
    rv = rv*pow(0.86, dt) - rp*0.09*dt + golpe*0.11;
    rp = rp + rv*dt;
    rp = min(max(rp, -0.6), 0.6);
    lado = if(cuenta % 2, 1, -1);
    vai = vai + (lado - vai)*min(0.09*dt, 1);
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg;
    q20 = rp; q21 = vai;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


def acota(var, periodo):
    """Corta un acumulador a un multiplo de su periodo visual (evita perdida de precision)."""
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def final(ganancia=1.4, pulso=0.18):
    """Cierre del comp: pulso de brillo con los graves y mapeo suave que no quema."""
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def f3(c):
    return f"float3({c[0]}, {c[1]}, {c[2]})"


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def vaiven_neon():
    """Cintas de osciloscopio (verde, rosa, amarillo) que se mecen de lado a lado en dos tiempos,
    reflejadas arriba/abajo; el feedback se inclina con el vaiven y deja estelas ondulantes."""
    p = nuevo("Vaiven Neon")
    p.base.update(decay=0.88, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    ph = ph + (0.03 + 0.08*q2)*dt;
    {acota("ph", DOSPI*10)}
    q4 = ph;
    zoom = 1.0 + 0.03*q1;
    """
    p.pixel = """
    dx = 0.012*q21*(0.5 - abs(y - 0.5))*2;
    dy = (y - 0.5)*0.02*(0.4 + q1);
    """
    cinta = """
    t = sample;
    xx = (t - 0.5)*1.9;
    ola = sin(t*6.2832*{f} + q4*{v})*(0.07 + 0.08*q2) + value1*0.07;
    inc = q21*0.12*xx;
    x = 0.5 + xx*0.5 + q21*0.04;
    y = 0.5 + ({y0} + q20*0.25 + ola + inc)*q19*1.6;
    r = {r}; g = {g}; b = {b}; a = 0.95;
    """
    for (f, v, y0), col in zip((("1.5", "1", "0.10"), ("2.5", "-1.3", "0.18"), ("1", "0.7", "0.26")),
                               (VERDE, ROSA, AMARILLO)):
        p.olas.append(Ola(samples=320, aditiva=False, grueso=True, smoothing=0.5,
                          por_punto=cinta.format(f=f, v=v, y0=y0, r=col[0], g=col[1], b=col[2])))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.93, 0.95, 0.96) - 0.014;
}"""
    p.comp = """shader_body
{
    float2 m = float2(uv.x, 0.5 - abs(uv.y - 0.5));
    float2 m2 = float2(uv.x, 0.5 + abs(uv.y - 0.5));
    float3 c = max(tex2D(sampler_main, m).xyz, tex2D(sampler_main, m2).xyz);
    c += GetBlur1(m)*0.15 + GetBlur2(m)*0.05;
    c += float3(0.0, 0.02, 0.05);
""" + final(1.0) + "\n}"
    return p


def moire_de_guacharaca():
    """Moire: dos familias de anillos con centros que se mecen en contra, de lado a lado con el
    vaiven; donde se cruzan nacen lineas de interferencia que bailan. Familia A verde/rosa,
    familia B amarillo/azul. Los agudos (guacharaca) agregan un rayado suave."""
    p = nuevo("Moire de Guacharaca")
    p.base.update(decay=0.8, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.05 + 0.2*q1)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    li = li + (0.01 + 0.03*q2)*dt;
    {acota("li", DOSPI*10)}
    q5 = li;
    q10 = (0.5*q21 + 0.08*sin(q5*0.7))*q18;  q11 = 0.12*q20;
    q12 = (-0.5*q21 + 0.08*cos(q5*0.5))*q18; q13 = -0.12*q20;
    zoom = 1.0;
    """
    # lissajous fino que cruza en diagonal (nada de linea horizontal fija)
    p.olas.append(Ola(samples=320, aditiva=True, grueso=False, por_punto="""
    t = sample*6.2832;
    x = 0.5 + (0.75*sin(t*3 + q5) + 0.2*q21)*q19*q18;
    y = 0.5 + (0.38*sin(t*2 - q5*0.7) + value1*0.06)*q19;
    r = 1; g = 0.15; b = 0.65; a = 0.25 + 0.5*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.9 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r1 = length(d - float2(q10, q11));
    float r2 = length(d - float2(q12, q13));
    float fq = 26.0 + 4.0*min(q1, 1.0);
    float s1 = sin(r1*fq - q4);
    float s2 = sin(r2*fq - q4*0.8);
    float m = pow(saturate(s1*s2), 4.0);
    float n = pow(saturate(-s1*s2), 6.0);
    float raya = pow(abs(sin((d.x + d.y)*45.0 + q4*3.0)), 6.0)*q3*0.5;
    float ka = step(0.0, sin(r1*13.0 - q4*0.5));
    float kb = step(0.0, sin(r2*13.0 - q4*0.4));
    float3 colA = lerp(float3(0.1, 1.0, 0.3), float3(1.0, 0.1, 0.6), ka);
    float3 colB = lerp(float3(1.0, 0.9, 0.05), float3(0.1, 0.4, 1.0), kb);
    float3 c = (colA*m*1.8 + colB*n*1.3)*(0.6 + 0.6*min(q1, 1.0)) + float3(0.9, 0.9, 0.2)*raya*m;
    c += tex2D(sampler_main, uv).xyz*0.6;
""" + final(1.1) + "\n}"
    return p


def marea_electrica():
    """Marea liquida: un plasma de bandas horizontales neon (verde, rosa, amarillo) que ondulan
    y rebotan con el resorte del bajo (q20) se inyecta en el feedback, y una marea por pixel
    mece todo el campo de lado a lado con el vaiven (q21); las bandas se derriten en olas."""
    p = nuevo("Marea Electrica")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.02 + 0.06*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    zoom = 1.0;
    """
    p.pixel = """
    dy = 0.012*q21*sin(x*8 + q4) + 0.004*sin(x*5 - q4*0.6) + 0.004*q20;
    dx = 0.009*q21*cos(y*6 + q4*0.7) + 0.003*sin(y*10 - q4);
    """
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*0.94 - 0.004;
    float yb = uv.y + 0.07*sin(uv.x*6.0 + q4) + 0.03*sin(uv.x*13.0 - q4*1.3) + q20*0.18;
    float banda = pow(abs(sin(yb*14.0)), 24.0);
    float k = frac(floor(yb*4.4563)/3.0);
    float3 col = lerp(float3(0.1, 1.0, 0.3), float3(1.0, 0.1, 0.6), step(0.2, k));
    col = lerp(col, float3(1.0, 0.9, 0.05), step(0.5, k));
    c += col*banda*(0.07 + 0.12*q1);
    ret = c;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.1;
""" + final(1.3, 0.2) + "\n}"
    return p


def tunel_sonidero():
    """Tunel infinito de marcos neon: cada cuadro nace un marco en el borde y el feedback lo
    encoge hacia el centro; se tuerce con el vaiven y el color salta en cada golpe."""
    p = nuevo("Tunel Sonidero")
    p.base.update(decay=0.95, wave_alpha=0.0, ob_size=0.008, ib_size=0.004)
    p.frame = ritmo() + """
    k = cuenta % 4;
    ob_r = if(equal(k,0), 0.15, if(equal(k,1), 1.0, if(equal(k,2), 1.0, 0.1)));
    ob_g = if(equal(k,0), 1.0, if(equal(k,1), 0.15, if(equal(k,2), 0.92, 0.45)));
    ob_b = if(equal(k,0), 0.35, if(equal(k,1), 0.65, if(equal(k,2), 0.1, 1.0)));
    ob_a = 0.3 + 0.7*min(q1, 1);
    ob_size = 0.005 + 0.014*min(q1, 1);
    ib_r = 0; ib_g = 0; ib_b = 0; ib_a = 0.7;
    ib_size = 0.004 + 0.004*q3;
    zoom = 0.997 - 0.12*sqr(min(q1, 1));
    rot = 0.008*q21 + 0.05*q20;
    """
    p.pixel = """
    rot = rot*(0.4 + rad*2);
    dx = 0.004*q21*sin(y*6.2832) + 0.01*q20*sin(y*6.2832);
    dy = 0.006*q20*sin(x*6.2832);
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=False, por_punto="""
    t = sample*6.2832;
    rr = 0.06 + 0.06*q1;
    x = 0.5 + (rr*sin(t*3 + q20*3) + value1*0.03)*q19*q18;
    y = 0.5 + (rr*sin(t*2 + q21))*q19;
    r = 1; g = 0.15; b = 0.65; a = 0.4 + 0.6*q1;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.985 - 0.004;
}"""
    p.comp = """shader_body
{
    float2 d = uv - 0.5;
    float2 u = 0.5 + d*(1.0 - 0.07*min(q1, 1.0)*(1.0 - length(d)));
    float3 c = tex2D(sampler_main, u).xyz;
""" + final(1.1, 0.3) + "\n}"
    return p


def rebote_lisergico():
    """Nudo de Lissajous en 3D: una curva cerrada que gira en el espacio (proyectada con
    perspectiva) salta con el resorte del bajo y cambia de figura cada cuatro golpes; el giro
    del feedback alterna de lado con el vaiven y el eco la refleja izquierda/derecha."""
    p = nuevo("Rebote Lisergico")
    p.base.update(decay=0.9, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.35, echo_orient=1)
    p.frame = ritmo() + f"""
    ph = ph + (0.012 + 0.05*q2)*dt;
    {acota("ph", DOSPI*10)}
    q4 = ph;
    k = int(cuenta/4) % 3;
    obj = if(equal(k,0), 3, if(equal(k,1), 5, 4));
    nk = nk + (obj - nk)*min(0.1*dt, 1);
    q10 = nk;
    zoom = 1.0; rot = 0;
    """
    p.pixel = """
    zoom = 1.008 + 0.035*q1 - 0.02*rad;
    rot = 0.025*q21*(1 - rad);
    """
    nudo = """
    t = sample*6.2832;
    px = sin(t*q10 + q4*{s});
    py = sin(t*{b} + 0.7);
    pz = sin(t*{c} + q4*0.6);
    ca = cos(q4*{g}); sa = sin(q4*{g});
    rx = px*ca - pz*sa;
    rz = px*sa + pz*ca;
    per = 1.6/(2.6 - rz);
    x = 0.5 + (rx*0.55*per*q18 + q21*0.08)*q19;
    y = 0.5 + (py*0.36*per + q20*0.3 + value1*0.03)*q19;
    r = {r}; g = {gg}; b = {bb}; a = 0.55 + 0.45*per;
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=True, smoothing=0.2,
                      por_punto=nudo.format(s="1", b="2", c="3", g="0.7",
                                            r=VERDE[0], gg=VERDE[1], bb=VERDE[2])))
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.2,
                      por_punto=nudo.format(s="-1", b="3", c="2", g="-0.5",
                                            r=AMARILLO[0], gg=AMARILLO[1], bb=AMARILLO[2])))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.92, 0.95, 0.9) - 0.012;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.15 + GetBlur3(uv)*0.05;
""" + final(1.05) + "\n}"
    return p


def prisma_bailador():
    """Caleidoscopio-tunel: chispas neon y el feedback que gira se doblan en 6 u 8 gajos (cambia
    cada cuatro golpes) y el radio se repite en espejo hacia afuera, asi los gajos llenan todo
    el formato ancho como anillos que fluyen; el angulo se mece con el vaiven y salta con el
    resorte del bajo."""
    p = nuevo("Prisma Bailador")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.004 + 0.01*q2)*dt;
    {acota("gi", DOSPI)}
    q4 = gi + 0.25*q21 + 0.35*q20;
    nn = if(below(int(cuenta/4) % 2, 0.5), 6, 8);
    q11 = 6.2832/nn;
    fr = fr + (0.004 + 0.02*q1)*dt;
    {acota("fr", 10)}
    q12 = fr;
    ph = ph + (0.012 + 0.03*q2)*dt;
    {acota("ph", DOSPI*10)}
    q5 = ph;
    zoom = 1.02 + 0.04*q1;
    rot = 0.01*q21;
    """
    p.pixel = "rot = rot + 0.01*sin(rad*10 - q5);"
    p.olas.append(Ola(samples=200, aditiva=True, grueso=True, puntos=False, por_punto="""
    t = sample*6.2832;
    x = 0.5 + (0.25*sin(t*2 + q5*0.7) + 0.1*value1)*q19*1.4;
    y = 0.5 + (0.22*cos(t*3 - q5*0.5) + 0.1*q20)*q19;
    m = above(sample, 0.5);
    r = m + 0.1*(1 - m); g = 0.1*m + (1 - m); b = 0.6*m + 0.3*(1 - m); a = 0.6;
    """))
    p.olas.append(Ola(samples=128, aditiva=True, grueso=True, puntos=True, por_punto="""
    t = sample*6.2832*3;
    rr = 0.1 + 0.28*sample;
    x = 0.5 + rr*cos(t - q5)*q19;
    y = 0.5 + rr*sin(t - q5)*q19;
    r = 1; g = 0.9; b = 0.05; a = 0.35 + 0.65*q3;
    """))
    p.olas.append(Ola(samples=128, aditiva=True, grueso=True, puntos=True, por_punto="""
    t = sample*6.2832*2;
    rr = 0.38 - 0.25*sample;
    x = 0.5 + rr*cos(t + q5*1.3)*q19;
    y = 0.5 + rr*sin(t + q5*1.3)*q19;
    r = 0.1; g = 0.4; b = 1; a = 0.4 + 0.6*q1;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.9, 0.9, 0.91) - 0.02;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x) + q4;
    float seg = q11;
    float af = abs(frac(a/seg) - 0.5)*seg;
    float rr = 0.05 + abs(frac(r*1.25 - q12) - 0.5)*0.72;
    float2 k = float2(cos(af), sin(af))*rr;
    float2 u = 0.5 + k*aspect.yx;
    float3 c = tex2D(sampler_main, u).xyz + GetBlur1(u)*0.1;
    float lu = dot(c, float3(0.3, 0.4, 0.3));
    c = max(lerp(float3(lu, lu, lu), c, 1.8), 0.0);
""" + final(0.95, 0.2) + "\n}"
    return p


def mecedora_cromatica():
    """Mecedora de color: una hilera de lazos de Lissajous repartidos a lo ancho que se balancean en
    contrafase (una a la izquierda, la siguiente a la derecha) como pendulos; el balanceo viene
    del vaiven (q21) y del resorte del bajo (q20), y solo en calma queda un vaiven lento de
    relleno. El tono cicla y un solarizado leve invierte las crestas."""
    p = nuevo("Mecedora Cromatica")
    p.base.update(decay=0.86, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    hu = hu + (0.004 + 0.01*q2)*dt;
    {acota("hu", DOSPI)}
    q5 = hu;
    lento = lento + 0.02*dt;
    {acota("lento", DOSPI)}
    calma = 1 - min(q1 + q2, 1);
    q4 = q21*0.7 + q20*1.2 + 0.4*sin(lento)*calma;
    zoom = 1.012 + 0.03*q1;
    rot = 0;
    """
    p.pixel = "zoom = zoom - 0.02*rad*q20; dx = 0.003*q21;"
    # cada elemento es un lazo de Lissajous 1:{fy} grande, girado por su pendulo; los lazos se
    # enciman unos con otros y forman un encaje continuo a lo ancho
    lazo = """
    n = {cuantas};
    k = int(sample*n);
    u = sample*n - k;
    t = u*6.2832;
    sg = 1 - 2*((k + {par}) % 2);
    sw = q4*sg;
    lx = {ax}*sin(t + {fase}) + value1*0.015;
    ly = {ay}*sin(t*{fy} + sw*1.5)*(1 + 0.15*q1);
    cs = cos(sw*0.6); sn = sin(sw*0.6);
    cx0 = (k - (n - 1)*0.5)*0.42*q18;
    x = 0.5 + (cx0 + lx*cs - ly*sn)*q19;
    y = 0.5 + (lx*sn + ly*cs + 0.08*q20*sg)*q19;
    r = {r}; g = {g}; b = {b}; a = {al}*above(u, 0.004)*below(u, 0.996);
    """
    p.olas.append(Ola(samples=640, aditiva=False, grueso=True, smoothing=0.1,
                      por_punto=lazo.format(cuantas="5", par="0", ax="0.3", ay="0.38", fy="2", fase="0",
                                            al="0.7", r=VERDE[0], g=VERDE[1], b=VERDE[2])))
    p.olas.append(Ola(samples=512, aditiva=False, grueso=False, smoothing=0.1,
                      por_punto=lazo.format(cuantas="4", par="1", ax="0.26", ay="0.3", fy="3", fase="0.8",
                                            al="0.7", r=ROSA[0], g=ROSA[1], b=ROSA[2])))
    p.olas.append(Ola(samples=512, aditiva=False, grueso=False, smoothing=0.1,
                      por_punto=lazo.format(cuantas="5", par="1", ax="0.18", ay="0.2", fy="1.5", fase="1.6",
                                            al="0.6", r=AMARILLO[0], g=AMARILLO[1], b=AMARILLO[2])))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.88 - 0.02;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.1;
    float ca = cos(q5);
    float sa = sin(q5);
    float3 k = float3(0.57735, 0.57735, 0.57735);
    c = c*ca + cross(k, c)*sa + k*dot(k, c)*(1.0 - ca);
    float l = dot(c, float3(0.33, 0.34, 0.33));
    c = lerp(c, saturate(1.0 - c)*float3(0.1, 0.5, 1.0), smoothstep(0.85, 1.3, l)*0.35);
    c = max(c, 0.0);
""" + final(1.1) + "\n}"
    return p


def chispas_saltarinas():
    """Explosion de particulas: con cada golpe brotan dos anillos de chispas neon pequenas que
    salen en espiral; el feedback con zoom hacia afuera les deja estelas largas y el resorte
    del bajo sube y baja los anillos (rebote vertical) mientras el vaiven los inclina."""
    p = nuevo("Chispas Saltarinas")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    q10 = min(time - tg, 3);
    q11 = cuenta % 4;
    gi = gi + (0.01 + 0.03*q2)*dt;
    {acota("gi", DOSPI)}
    q4 = gi;
    zoom = 1.0;
    rot = 0;
    """
    p.pixel = """
    zoom = 1.012 + 0.04*rad + 0.07*sqr(min(q1, 1));
    rot = 0.012*q21*(1 - rad);
    dy = -0.006*q20;
    """
    chispa = """
    an = instance*{paso} + q4*{giro} + q10*{espiral};
    dd = 0.04 + q10*({vel} + 0.15*sin(instance*1.7));
    x = 0.5 + dd*cos(an)*q8*1.5*q18;
    y = 0.5 + dd*sin(an)*q9 + 0.25*q20*q9 + 0.06*q21*cos(an)*q9;
    rad = (0.01 + 0.008*q3 + 0.025*q7)*max(1 - q10*0.25, 0.4);
    k = (instance + q11) % 4;
    r = if(equal(k,0), 0.1, if(equal(k,1), 1, if(equal(k,2), 1, 0.1)));
    g = if(equal(k,0), 1, if(equal(k,1), 0.1, if(equal(k,2), 0.9, 0.4)));
    b = if(equal(k,0), 0.3, if(equal(k,1), 0.6, if(equal(k,2), 0.05, 1)));
    a = (0.35 + 0.65*q7)*min(0.3 + q10*3, 1); r2 = r; g2 = g; b2 = b; a2 = (0.2 + 0.6*q7)*min(0.3 + q10*3, 1);
    border_a = 0;
    """
    p.figuras.append(Figura(lados=6, instancias=36, aditiva=True,
                            por_cuadro=chispa.format(paso="0.1745", giro="1", espiral="0.8", vel="2.0")))
    p.figuras.append(Figura(lados=6, instancias=48, aditiva=True,
                            por_cuadro=chispa.format(paso="0.1309", giro="-1.5", espiral="-1.4", vel="1.2")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.955, 0.955, 0.965) - 0.004;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.25;
""" + final(1.7, 0.2) + "\n}"
    return p


PRESETS = [vaiven_neon, moire_de_guacharaca, marea_electrica, tunel_sonidero, rebote_lisergico,
           prisma_bailador, mecedora_cromatica, chispas_saltarinas]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
