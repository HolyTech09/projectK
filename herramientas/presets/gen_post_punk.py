"""Genera los presets projectK de Post-Punk (post-punk, new wave oscura, coldwave, darkwave).

Uso: python gen_post_punk.py   -> regenera todo en presets_projectK/Post-Punk

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
moire, tuneles, recursion). Nada figurativo: ni objetos, ni paisajes, ni texto.
El genero se nota solo en la paleta (blanco frio y grises sobre negro, con UN solo acento rojo),
en el caracter del movimiento (frio, anguloso, giros a saltos de 45 grados, repetitivo y tenso)
y en como responde al ritmo:
- graves (q1)   -> el bajo melodico manda: traza las lineas, empuja escala/zoom y brillo;
- medios (q2)   -> giro y torsion (guitarras con chorus);
- agudos (q3)   -> destellos finos y acento rojo (charles, platillos);
- q6 cuenta golpes de bajo; q10 es un angulo que avanza a saltos de 45 grados en cada golpe y
  cambia de sentido cada 4 golpes (la repeticion obsesiva del post-punk).

Las 8 tecnicas:
  1. Trazo Angular        - zigzag de aristas vivas cuyo filo traza el bajo, en espejo de 4,
                            con feedback que se abre y gira a saltos.
  2. Rejilla Tensa        - moire de dos rejillas de franjas duras (blanco/negro) que se cruzan;
                            los medios giran una, el bajo cambia su paso; franja roja aparte.
  3. Pasillo Cuadrado     - tunel procedural con metrica cuadrada (max|x|,|y|), aristas en las
                            diagonales y un anillo rojo cada cuatro.
  4. Recursion Fria       - triangulos finos anidados al infinito por zoom > 1 y giro (feedback),
                            el triangulo gira a saltos con el bajo.
  5. Caleido de Hielo     - feedback liquido (remolino per_pixel) doblado en 6 pliegues en el comp.
  6. Venas de Grafito     - campo de flujo que arrastra chispas grises en filamentos; los agudos
                            sueltan un latigazo rojo.
  7. Estrella Tensa       - espirografo de aristas: hipotrocoide muestreado con pocos puntos
                            (poligono estrellado) blanco y rojo, con eco espejo.
  8. Osciloscopio Frio    - retrato de fase del audio (valor contra valor anterior) en 4 copias
                            giradas; el feedback lo enrosca hacia afuera.

Aspecto: en shaders se usa (uv - 0.5)/aspect.yx (coordenadas en alturas); en olas un circulo
de radio R va con R*q19 en los dos ejes; q18 estira en x lo que deba llenar el formato ancho.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Post-Punk")
GENERO = "Post-Punk"
DOSPI = 6.2832


def ritmo(kb=0.84, km=0.88, kt=0.74, refr=0.16, umbral=1.2):
    """Bloque per_frame comun.

    q1 graves, q2 medios, q3 agudos (envolventes con caida normalizada por fps),
    q6 contador de golpes (0..239), q7 envolvente del ultimo golpe,
    q10 angulo a saltos de 45 grados (sentido cambia cada 4 golpes),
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
    sen = if(below(cuenta % 8, 4), 1, -1);
    obj = obj + golpe*0.7854*sen;
    obj = obj - int(obj/{DOSPI*10})*{DOSPI*10};
    angp = if(above(abs(obj - angp), 3), obj, angp + (obj - angp)*min(0.35*dt, 1));
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg; q10 = angp; q11 = sen;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


def acota(var, periodo):
    """Corta un acumulador a un multiplo de su periodo visual."""
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def paleta(rojo=1.4):
    """HLSL: lleva c a gris frio y deja solo el exceso de rojo como acento rojo."""
    return f"""    float gris = max(c.g, c.b);
    float rj = saturate(c.r - gris);
    c = float3(gris, gris, gris)*float3(0.86, 0.92, 1.0) + float3(1.0, 0.03, 0.02)*rj*{rojo};
"""


def final(ganancia=1.4, pulso=0.2):
    """Cierre del comp: pulso de brillo con los graves y mapeo suave que no quema."""
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def trazo_angular():
    """Zigzag de aristas vivas que cruza el ancho; la altura de los dientes la marca el bajo.
    Espejo de 4 en el comp; el feedback lo abre hacia afuera y gira a saltos."""
    p = nuevo("Trazo Angular")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.01 + 0.04*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    zoom = 1.025 + 0.06*q1;
    rot = 0;
    """
    p.pixel = "rot = 0.04*sin(q10)*(0.3 + rad);"
    zig = """
    i = int(sample*{n} + 0.5);
    s = (i % 2)*2 - 1;
    h = (0.03 + 0.16*q1 + 0.04*sin(q4 + i*0.7))*s + value1*0.06;
    x = 0.5 + (sample - 0.5)*1.1*q18*q19*1.78;
    y = {y0} + h*q19;
    r = 1; g = {g}; b = {b}; a = {a};
    """
    p.olas.append(Ola(samples=41, aditiva=True, grueso=True, smoothing=0.0,
                      por_punto=zig.format(n=40, y0="0.5", g="1", b="1", a="0.8")))
    p.olas.append(Ola(samples=17, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=zig.format(n=16, y0="0.5 + 0.05*sin(q4*0.5)", g="0.05", b="0.03",
                                           a="0.5 + 0.5*q3")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.94, 0.95) - 0.012;
}"""
    p.comp = """shader_body
{
    float2 m = float2(0.5 - abs(uv.x - 0.5), 0.5 - abs(uv.y - 0.5));
    float3 c = tex2D(sampler_main, m).xyz + GetBlur1(m)*0.35 + GetBlur2(m)*0.15;
    c += float3(0.02, 0.02, 0.025);
""" + paleta() + final(1.5) + "\n}"
    return p


def rejilla_tensa():
    """Moire de dos rejillas de franjas duras; una gira con los medios y a saltos con el bajo,
    la otra cambia de paso con cada golpe; una tercera rejilla fina enciende el rojo."""
    p = nuevo("Rejilla Tensa")
    p.base.update(decay=0.85, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.006 + 0.03*q2)*dt;
    {acota("fa", DOSPI*10)}
    fb = fb + (0.02 + 0.12*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = 0.18*sin(fa) + q10*0.1;
    q5 = fb;
    q12 = 38.0 + 6.0*q1;
    zoom = 1.0; rot = 0;
    """
    # linea de bajo: un trazo horizontal que sigue la onda y deja estela
    p.olas.append(Ola(samples=200, aditiva=True, grueso=True, smoothing=0.2, por_punto="""
    x = sample;
    y = 0.5 + value1*0.25*q19 + 0.15*sin(sample*6.2832 + q5*0.3)*q19;
    r = 1; g = 0.08; b = 0.05; a = 0.4 + 0.6*min(q1, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv + float2(0.0, 0.004)).xyz;
    ret = c*0.9 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float ca = cos(q4);
    float sa = sin(q4);
    float2 e = float2(d.x*ca - d.y*sa, d.x*sa + d.y*ca);
    float g1 = step(0.0, sin(d.x*36.0 + q5));
    float g2 = step(0.0, sin(e.x*q12 - q5*0.5));
    float moire = abs(g1 - g2);
    float lejos = 1.0 - 0.6*saturate(length(d));
    float3 c = float3(0.55, 0.55, 0.55)*moire*lejos*(0.55 + 0.5*q1);
    c += tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.5, 0.05, 0.05);
    c += float3(0.6, 0.6, 0.6)*pow(abs(sin(e.y*24.0 + q5*0.7)), 30.0)*q3;
""" + paleta(1.2) + final(1.3) + "\n}"
    return p


def pasillo_cuadrado():
    """Tunel procedural con metrica cuadrada: anillos cuadrados que avanzan con el bajo,
    aristas en las diagonales, un anillo rojo cada cuatro; gira a saltos de 45 grados."""
    p = nuevo("Pasillo Cuadrado")
    p.base.update(decay=0.8, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    av = av + (0.015 + 0.08*q1)*dt;
    {acota("av", 400)}
    q4 = av;
    q5 = q10*0.5 + 0.08*sin(time*0.3);
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=120, aditiva=True, grueso=False, smoothing=0.0, por_punto="""
    t = sample*4;
    k = int(t);
    u = t - k;
    s = 0.05 + 0.05*q1 + value1*0.02;
    px = if(equal(k,0), -1 + 2*u, if(equal(k,1), 1, if(equal(k,2), 1 - 2*u, -1)));
    py = if(equal(k,0), -1, if(equal(k,1), -1 + 2*u, if(equal(k,2), 1, 1 - 2*u)));
    x = 0.5 + px*s*q19;
    y = 0.5 + py*s*q19;
    r = 1; g = 1; b = 1; a = 0.6;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.8 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d0 = (uv - 0.5)/aspect.yx;
    float ca = cos(q5);
    float sa = sin(q5);
    float2 d = float2(d0.x*ca - d0.y*sa, d0.x*sa + d0.y*ca);
    float m = max(abs(d.x), abs(d.y)) + 0.0001;
    float z = 0.25/m + q4;
    float f = frac(z);
    float aro = 1.0 - smoothstep(0.0, 0.09, abs(f - 0.5));
    float diag = 1.0 - smoothstep(0.0, 0.012, abs(abs(d.x) - abs(d.y)));
    float rojo = step(0.75, frac(z*0.25));
    float prof = saturate(m*3.0);
    float3 c = float3(1.0, 1.0, 1.0)*aro*(1.0 - rojo)*0.7 + float3(1.0, 0.0, 0.0)*aro*rojo*(0.8 + 0.6*q1);
    c += float3(0.4, 0.4, 0.4)*diag;
    c *= prof*(0.5 + 0.9*q1);
    c += float3(0.05, 0.05, 0.06)*prof;
    c += tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.3;
""" + paleta(1.3) + final(1.3) + "\n}"
    return p


def recursion_fria():
    """Triangulos finos anidados al infinito: el feedback agranda la imagen (zoom < 1) y la gira,
    cada copia sale un poco mas grande y torcida; el triangulo fuente gira a saltos con el bajo."""
    p = nuevo("Recursion Fria")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + """
    zoom = 1.045 + 0.06*q1;
    rot = (0.03 + 0.05*q2)*q11;
    """
    p.figuras.append(Figura(lados=3, aditiva=True, borde_grueso=True, a=0.0, a2=0.0, borde_a=1.0,
                            por_cuadro="""
    rad = 0.14 + 0.06*q1;
    ang = q10 + 0.7854;
    x = 0.5; y = 0.5;
    border_r = 1; border_g = 1; border_b = 1; border_a = above(time*5 - int(time*5), 0.6)*(0.6 + 0.4*min(q1, 1));
    """))
    p.figuras.append(Figura(lados=3, aditiva=True, borde_grueso=False, a=0.0, a2=0.0, borde_a=1.0,
                            por_cuadro="""
    rad = 0.2 + 0.05*q3;
    ang = -q10;
    x = 0.5; y = 0.5;
    border_r = 1; border_g = 0.05; border_b = 0.03; border_a = above(time*5 + 0.5 - int(time*5 + 0.5), 0.75)*(0.3 + 0.7*q3);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.975, 0.975, 0.978) - 0.004;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.2 + GetBlur1(uv)*0.2;
    c += float3(0.015, 0.015, 0.02);
""" + paleta() + final(1.4) + "\n}"
    return p


def caleido_de_hielo():
    """Feedback liquido: un remolino por pixel arrastra la luz de una curva que traza el bajo;
    el comp lo dobla en 6 pliegues de espejo (caleidoscopio) que giran a saltos."""
    p = nuevo("Caleido de Hielo")
    p.base.update(decay=0.98, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.008 + 0.04*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q5 = q10*0.5;
    zoom = 1.01 + 0.08*q1;
    """
    p.pixel = """
    rot = 0.03*sin(rad*9 - q4*1.5)*(0.5 + q2)*q11;
    dx = 0.004*sin(y*8 + q4);
    dy = 0.004*cos(x*7 - q4);
    """
    p.olas.append(Ola(samples=180, aditiva=True, grueso=True, smoothing=0.0, por_punto="""
    t = sample*6.2832;
    rr = 0.08 + 0.3*sample + value1*0.08 + 0.05*q1;
    x = 0.5 + rr*cos(t*1.5 + q4)*q19;
    y = 0.5 + rr*sin(t*1.5 + q4)*q19;
    r = 1; g = if(below(sample, 0.8), 1, 0.05); b = if(below(sample, 0.8), 1, 0.04);
    a = 0.4 + 0.5*min(q1, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.965, 0.955, 0.96) - 0.008;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x) + q5;
    float s = a/1.0472;
    float f = abs(frac(s*0.5)*2.0 - 1.0)*1.0472;
    float2 m = 0.5 + float2(cos(f), sin(f))*r*aspect.yx;
    float3 c = tex2D(sampler_main, m).xyz + GetBlur1(m)*0.4 + GetBlur2(m)*0.15;
    c += float3(0.02, 0.02, 0.025);
""" + paleta() + final(1.5, 0.7) + "\n}"
    return p


def venas_de_grafito():
    """Campo de flujo direccional que arrastra chispas grises: donde converge la luz forma
    filamentos de grafito; los agudos sueltan un trazo quebrado rojo."""
    p = nuevo("Venas de Grafito")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.005 + 0.03*q2 + 0.03*q1)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q5 = 0.009 + 0.008*q1 + 0.004*q3;
    zoom = 1.0;
    """
    p.pixel = """
    a1 = x*5.0 + q4;
    b1 = y*4.0 - q4*0.6 + 0.8*sin(x*3.0 + q4*0.3);
    dx = q5*(sin(a1)*cos(b1) + 0.4*cos(y*10 + q4*1.5)*q11);
    dy = q5*(-cos(a1)*sin(b1) + 0.4*sin(x*9 - q4*1.2));
    """
    p.olas.append(Ola(samples=450, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 1; g = 1; b = 1;
    a = 0.35 + 0.5*min(q1, 1);
    """))
    p.olas.append(Ola(samples=24, aditiva=True, grueso=True, smoothing=0.0, por_punto="""
    u = sample*2 - 1;
    an = q10;
    i = int(sample*23 + 0.5);
    qx = u*0.9/q19;
    qy = ((i % 2)*2 - 1)*0.06 + value1*0.15;
    x = 0.5 + (qx*cos(an) - qy*sin(an))*q19;
    y = 0.5 + (qx*sin(an) + qy*cos(an))*q19;
    r = 1; g = 0.05; b = 0.03; a = min(q3*0.5 + q1*0.1, 0.4);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.955, 0.98, 0.98) - 0.005;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.3 + GetBlur1(uv)*0.35;
    c += float3(0.015, 0.015, 0.02);
""" + paleta() + final(1.5) + "\n}"
    return p


def estrella_tensa():
    """Espirografo de aristas: un hipotrocoide muestreado con pocos puntos se vuelve un poligono
    estrellado; el numero de puntas cambia cada 8 golpes. Blanco y rojo, eco espejo."""
    p = nuevo("Estrella Tensa")
    p.base.update(decay=0.9, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.35, echo_orient=1)
    p.frame = ritmo() + f"""
    k = int(cuenta/8) % 3;
    q12 = if(equal(k,0), 5, if(equal(k,1), 7, 9));
    fa = fa + (0.008 + 0.05*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    zoom = 1.0 + 0.05*q1;
    rot = 0.01*q11;
    """
    p.pixel = "zoom = zoom - 0.015*rad;"
    est = """
    i = int(sample*{n} + 0.5);
    t = i*6.2832*{paso}/q12;
    dd = 0.55 + 0.25*sin(q4*0.4) + 0.2*q3;
    px = cos(t + q10) + dd*cos(t*{kk} - q4);
    py = sin(t + q10) - dd*sin(t*{kk} - q4);
    sc = (0.24 + 0.08*q1 + 0.02*value1)/(1 + dd);
    x = 0.5 + px*sc*{ex}*q19;
    y = 0.5 + py*sc*q19;
    r = 1; g = {g}; b = {b}; a = {a};
    """
    p.olas.append(Ola(samples=60, aditiva=True, grueso=True, smoothing=0.0,
                      por_punto=est.format(n=59, paso="2", kk="3", ex="1.6", g="1", b="1", a="0.75")))
    p.olas.append(Ola(samples=46, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=est.format(n=45, paso="3", kk="2", ex="2.2", g="0.05", b="0.03",
                                           a="0.5 + 0.5*min(q1 + q3, 1)")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.93, 0.94) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.3 + GetBlur3(uv)*0.1;
    c += float3(0.015, 0.015, 0.02);
""" + paleta() + final(1.3) + "\n}"
    return p


def osciloscopio_frio():
    """Retrato de fase: cada punto de la onda se grafica contra el anterior (valor contra valor
    retrasado); el bajo dibuja lazos que se repiten en 4 copias giradas y el feedback los
    enrosca hacia afuera."""
    p = nuevo("Osciloscopio Frio")
    p.base.update(decay=0.92, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.006 + 0.03*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    zoom = 1.02 + 0.05*q1;
    """
    p.pixel = "rot = (0.02 + 0.04*q2)*q11*(1 - rad*0.8);"
    fase = """
    t = sample*6.2832;
    v = value1 + 0.25*sin(t*3 + q4);
    w = vp*0.9 + 0.25*sin(t*2 - q4*1.3);
    vp = value1;
    s = 0.36 + 0.2*q1;
    an = {an} + q10;
    x = 0.5 + (v*cos(an) - w*sin(an))*s*q19;
    y = 0.5 + (v*sin(an) + w*cos(an))*s*q19;
    r = 1; g = {g}; b = {b}; a = {a};
    """
    for i in range(4):
        rojo = i == 3
        p.olas.append(Ola(samples=160, aditiva=True, grueso=not rojo, smoothing=0.2,
                          por_punto=fase.format(an=f"{i*1.5708:.4f}",
                                                g="0.05" if rojo else "1",
                                                b="0.03" if rojo else "1",
                                                a="0.4 + 0.6*min(q1 + q3, 1)" if rojo else "0.55")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.94, 0.945) - 0.01;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.4 + GetBlur2(uv)*0.15;
    c += float3(0.015, 0.015, 0.02);
""" + paleta() + final(1.5) + "\n}"
    return p


PRESETS = [trazo_angular, rejilla_tensa, pasillo_cuadrado, recursion_fria,
           caleido_de_hielo, venas_de_grafito, estrella_tensa, osciloscopio_frio]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
