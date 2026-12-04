"""Genera los presets projectK de Forro (forro pe-de-serra, baiao, xote, xaxado, forro universitario).

Uso: python gen_forro.py   -> regenera todo en presets_projectK/Forro

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
remolinos, espirografos, plasma, moire, tuneles, recursion). Nada figurativo: ni objetos, ni
instrumentos, ni paisajes, ni texto. El genero se nota solo en:
- la paleta: naranja tierra, azul anil (indigo) y amarillo;
- el caracter del movimiento: bailable y sacudido (rebotes cortos de lado a lado, saltitos);
- la respuesta al ritmo: la zabumba (graves) da el pulso de escala/zoom/brillo y alterna el lado
  de la sacudida en cada golpe; el triangulo (agudos constantes) da un destello metalico
  continuo de grano fino que nunca se apaga del todo; el fuelle (medios) gira y tuerce.

Sincronia comun (ver ritmo()):
  q1 graves (caida corta), q2 medios, q3 agudos (caida muy corta: destello),
  q20 brillo sostenido del triangulo (treb_att suavizado, siempre > 0),
  q21 sacudida: +-1 alternando en cada golpe de zabumba, por su envolvente (rebote de lado),
  q6 cuenta de golpes, q7 envolvente del ultimo golpe contado,
  q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de ancho.

Las ocho tecnicas (una distinta por preset):
  1. Polvo de Anil         - caleidoscopio de 6 pliegues en el comp sobre feedback que se abre;
                             polvo de puntos finos que titila con los agudos.
  2. Rebote de Tierra      - espirografo (dos lissajous abiertos) con estela; toda la imagen se
                             sacude de lado con cada golpe de zabumba.
  3. Moire Metalico        - interferencia de dos familias de anillos finos que se desplazan; el
                             triangulo enciende un grano metalico continuo en las crestas.
  4. Tunel de Baiao        - tunel procedural (1/r, angulo) en tablero torcido; la zabumba
                             empuja el viaje y el tablero brinca de fase.
  5. Remolino Ocre         - feedback liquido: campo de remolinos per_pixel arrastra chispas y
                             las convierte en vetas, con rampa tierra -> amarillo.
  6. Recursion Amarilla    - poligonos huecos anidados al infinito (zoom < 1 con giro): cada
                             golpe abre la recursion y cambia el numero de lados.
  7. Curvas de Anil        - curvas de nivel de un plasma dibujadas en el warp con estela que
                             se tuerce hacia afuera.
  8. Fractal Sacudido      - sistema de funciones iteradas de cuatro copias en el warp; las
                             copias brincan de lado con la sacudida.

Aspecto (medido en el probador): en shaders se usa (uv - 0.5)/aspect.yx (coordenadas en alturas);
en olas un circulo de radio R va con R*q19 en los dos ejes; en figuras x se escala por q8 e y por q9.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Forro")
GENERO = "Forro"
DOSPI = 6.2832


def ritmo(kb=0.80, km=0.86, kt=0.66, refr=0.14, umbral=1.2):
    """Bloque per_frame comun (forro: zabumba marcada, triangulo constante)."""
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
    lado = if(golpe, -lado + equal(lado, 0), lado);
    tri = tri + (min(treb_att, 1.6) - tri)*min(0.08*dt, 1);
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg;
    q20 = 0.35 + 0.5*min(tri, 1.4);
    q21 = lado*vg;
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


# grano metalico del triangulo: ruido fino que cambia cada cuadro, por el brillo sostenido q20
GRANO = """    float2 nz = uv*texsize.xy*texsize_noise_hq.zw + rand_frame.xy;
    float gr = tex2D(sampler_noise_hq, nz).x;
    float chis = pow(saturate(gr*1.25 - 0.25), 14.0)*(0.35*q20 + 1.2*q3);
"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def polvo_de_anil():
    """Caleidoscopio de 6 pliegues en el comp: debajo, un feedback que se abre con cada golpe y
    dos curvas (naranja y anil); el polvo fino amarillo titila con el triangulo."""
    p = nuevo("Polvo de Anil")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.004 + 0.03*q2)*dt;
    {acota("gi", DOSPI*10)}
    fa = fa + (0.01 + 0.04*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = gi; q5 = fa;
    zoom = 1.02 + 0.07*q1;
    rot = 0.01 + 0.03*q21;
    """
    p.pixel = "zoom = zoom + 0.02*sin(rad*9 - q5*2)*q2;"
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, smoothing=0.2, por_punto="""
    t = sample*6.2832;
    rr = 0.16 + 0.06*q1 + value1*0.05;
    x = 0.5 + rr*cos(t*3 + q5*0.5)*q19;
    y = 0.5 + rr*sin(t*2 - q5*0.7)*q19;
    r = 1; g = 0.45; b = 0.1; a = 0.8;
    """))
    p.olas.append(Ola(samples=300, aditiva=True, grueso=False, smoothing=0.2, por_punto="""
    t = sample*6.2832;
    rr = 0.25 + 0.05*sin(t*7 - q5*1.3) + value2*0.05;
    x = 0.5 + rr*cos(t*2 - q5)*q19;
    y = 0.5 + rr*sin(t*3 - q5)*q19;
    r = 0.3; g = 0.3; b = 1; a = 0.9;
    """))
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, puntos=True, por_punto="""
    t = rand(1000)*0.006283;
    rr = rand(1000)*0.00045;
    x = 0.5 + rr*cos(t)*q19;
    y = 0.5 + rr*sin(t)*q19;
    r = 1; g = 0.85; b = 0.25; a = 0.25 + 0.75*min(q3 + 0.3*q20, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.93 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x) + q4;
    float seg = 1.0472;
    float t = abs(frac(a/(2.0*seg))*2.0 - 1.0)*seg;
    float2 k = 0.5 + float2(cos(t), sin(t))*r*aspect.yx;
    float3 c = tex2D(sampler_main, k).xyz + GetBlur1(k)*0.4;
    float l = saturate(dot(c, float3(0.45, 0.35, 0.2))*0.8);
    float3 col = lerp(float3(0.1, 0.08, 0.5), float3(0.9, 0.42, 0.1), saturate(l*2.0));
    col = lerp(col, float3(1.0, 0.88, 0.3), saturate(l*2.0 - 1.0));
    c = col*saturate(l*2.0 + 0.1) + float3(0.02, 0.015, 0.06);
""" + final(1.3) + "\n}"
    return p


def rebote_de_tierra():
    """Espirografo de dos lissajous abiertos (naranja y amarillo) con estela; cada golpe de la
    zabumba sacude la imagen hacia un lado y el siguiente hacia el otro (q21)."""
    p = nuevo("Rebote de Tierra")
    p.base.update(decay=0.93, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.012 + 0.05*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 1.008 + 0.04*q1;
    dx = 0.012*q21;
    dy = -0.004*q7;
    rot = 0.015*q21;
    """
    curva = """
    t = sample*6.2832*{v};
    px = sin(t*{a} + q4) + 0.35*sin(t*{c} - q4*1.7);
    py = cos(t*{b} - q4*0.6) + 0.35*cos(t*{c} + q4);
    s = (0.26 + 0.06*q1 + 0.02*value1)/1.35;
    x = 0.5 + (px*s*1.7*q18 + 0.06*q21)*q19;
    y = 0.5 + py*s*q19;
    r = {r}; g = {g}; b = {bb}; a = 0.55 + 0.3*q1;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=curva.format(v="1", a="3", b="2", c="7", r="1", g="0.45", bb="0.1")))
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=curva.format(v="1", a="2", b="5", c="9", r="1", g="0.85", bb="0.2")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.9, 0.78) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.3, 0.18, 0.05) + GetBlur3(uv)*float3(0.03, 0.03, 0.4);
""" + GRANO + """    c += float3(1.0, 0.9, 0.5)*chis*0.4*saturate(length(c)*3.0);
    c += float3(0.03, 0.02, 0.08);
""" + final(1.3) + "\n}"
    return p


def moire_metalico():
    """Interferencia: dos familias de anillos finos con centros que bailan de lado (q21); donde
    las crestas coinciden aparece anil/amarillo y el triangulo pone un grano metalico continuo."""
    p = nuevo("Moire Metalico")
    p.base.update(decay=0.85, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.006 + 0.03*q2)*dt;
    {acota("fa", DOSPI*10)}
    fb = fb + (0.02 + 0.12*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    q10 = 0.25*sin(fa*1.3) + 0.05*q21;  q11 = 0.08*cos(fa);
    q12 = -0.25*sin(fa*1.1) - 0.05*q21; q13 = -0.08*cos(fa*0.9);
    zoom = 1.0 + 0.02*q1;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    x = 0.5 + (0.6*sin(t + q4))*q19*q18;
    y = 0.5 + (0.3*sin(t*2 - q4) + value1*0.05)*q19;
    r = 1; g = 0.5; b = 0.15; a = 0.3 + 0.4*q1;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.92 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r1 = length(d - float2(q10, q11));
    float r2 = length(d - float2(q12, q13));
    float w1 = sin(r1*60.0 - q5*3.0);
    float w2 = sin(r2*60.0 - q5*3.0 + q4);
    float m = 0.5 + 0.5*w1*w2;
    float cr = pow(m, 6.0);
    float3 pal = lerp(float3(0.12, 0.1, 0.55), float3(0.9, 0.42, 0.1), 0.5 + 0.5*sin(r1*5.0 - q4));
    float3 c = pal*(0.15 + 0.75*m*m*(0.7 + 0.5*q1)) + float3(1.0, 0.85, 0.25)*cr*0.35;
""" + GRANO + """    c += float3(1.0, 0.92, 0.6)*chis*cr*1.5;
    c += tex2D(sampler_main, uv).xyz*0.6;
""" + final(1.2) + "\n}"
    return p


def tunel_de_baiao():
    """Tunel infinito procedural: tablero de anil y naranja tierra en (1/r, angulo) que se tuerce
    con los medios; la zabumba empuja el viaje y salta media casilla de fase de lado (q21)."""
    p = nuevo("Tunel de Baiao")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    vi = vi + (0.012 + 0.06*q1)*dt;
    {acota("vi", 40)}
    tw = tw + (0.003 + 0.02*q2)*dt;
    {acota("tw", DOSPI*10)}
    q4 = vi; q5 = tw;
    q10 = 0.08*sin(time*0.3) + 0.03*q21;
    q11 = 0.05*cos(time*0.23);
    """
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx - float2(q10, q11);
    float r = length(d) + 0.001;
    float a = atan2(d.y, d.x);
    float z = 0.25/r + q4;
    float aa = a*6.0/6.2832 + z*0.3*sin(q5) + q21*0.25;
    float ch = sin(z*6.2832)*sin(aa*6.2832);
    float lin = pow(1.0 - abs(ch), 10.0);
    float3 col = lerp(float3(0.14, 0.1, 0.6), float3(0.88, 0.42, 0.1), step(0.0, ch));
    float prof = saturate(r*2.2);
    float3 c = col*(0.25 + 0.35*abs(ch))*prof + float3(1.0, 0.85, 0.3)*lin*prof*(0.4 + 0.6*q3 + 0.2*q20);
    c *= 0.8 + 0.6*q1;
""" + final(1.3) + "\n}"
    return p


def remolino_ocre():
    """Feedback liquido: un campo de remolinos (sin/cos cruzados) arrastra chispas y las hace
    vetas; rampa de color por intensidad tierra -> naranja -> amarillo, con sombras anil."""
    p = nuevo("Remolino Ocre")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.006 + 0.03*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q11 = 1 + 2*min(q1, 1);
    zoom = 1.0 + 0.015*q1;
    dx = 0.006*q21;
    """
    p.pixel = """
    dx = dx + (0.005*sin(y*8.0 + q4*1.4) + 0.003*sin(rad*12 - q4*2))*q11;
    dy = (0.005*cos(x*7.0 - q4) + 0.003*cos(ang*3 + q4))*q11;
    rot = 0.02*sin(rad*5 - q4)*(0.5 + q2);
    """
    p.olas.append(Ola(samples=380, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 1; g = 0.6 + 0.3*q3; b = 0.2;
    a = 0.3 + 0.5*min(q1 + 0.3*q20, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float3 b = GetBlur2(uv);
    c += (c - b)*0.04;
    ret = saturate(c)*float3(0.985, 0.975, 0.965) - 0.005;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = saturate(dot(c, float3(0.4, 0.4, 0.2))*1.4);
    float3 tierra = float3(saturate(l*2.2), saturate(l*2.0 - 0.45)*0.85, saturate(l*3.0 - 2.2)*0.6);
    float3 anil = float3(0.1, 0.08, 0.45)*saturate(GetBlur3(uv).x*3.0);
    c = tierra + anil + GetBlur1(uv)*float3(0.3, 0.12, 0.05);
""" + GRANO + """    c += float3(1.0, 0.9, 0.5)*chis*0.5*l;
""" + final(1.4) + "\n}"
    return p


def recursion_amarilla():
    """Poligonos huecos anidados al infinito: zoom < 1 con giro hace caer copias hacia el centro;
    cada golpe agranda los marcos y cada cuatro golpes cambia el numero de lados."""
    p = nuevo("Recursion Amarilla")
    p.base.update(decay=0.98, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    k = int(cuenta/4) % 3;
    q10 = if(equal(k,0), 5, if(equal(k,1), 7, 9));
    gi = gi + (0.004 + 0.02*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    zoom = 0.975 - 0.02*q1;
    rot = 0.03 + 0.04*q2 + 0.03*q21;
    """
    p.pixel = "zoom = zoom + 0.015*rad;"
    for i, fase in enumerate((0.0, 1.05)):
        p.figuras.append(Figura(lados=5, instancias=5, aditiva=True, borde_grueso=True, a=0.0, a2=0.0,
                                borde_r=1.0, borde_g=0.8, borde_b=0.2, borde_a=1.0,
                                por_cuadro=f"""
    sides = q10;
    k = instance % 3;
    rad = 0.3 + 0.32*instance + 0.15*{i} + 0.1*q1;
    ang = q4*{1 if i == 0 else -1}*(1 + 0.3*instance) + {fase};
    x = 0.5 + 0.03*q21*q8*(instance + 1);
    y = 0.5;
    border_r = if(equal(k, 2), 0.25, 1);
    border_g = if(equal(k, 0), 0.82, if(equal(k, 1), 0.42, 0.22));
    border_b = if(equal(k, 2), 1, if(equal(k, 0), 0.2, 0.08));
    border_a = 0.2 + 0.3*min(q1*2, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.93, 0.9, 0.93) - 0.012;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*0.85 + GetBlur1(uv)*float3(0.2, 0.12, 0.25);
""" + GRANO + """    c += float3(1.0, 0.9, 0.5)*chis*0.5*saturate(length(c)*2.0);
    c += float3(0.02, 0.015, 0.06);
""" + final(1.2) + "\n}"
    return p


def curvas_de_anil():
    """Curvas de nivel de un plasma pintadas en el warp: la estela se tuerce hacia afuera, las
    lineas anil y naranja se cruzan y la zabumba salta la fase del plasma."""
    p = nuevo("Curvas de Anil")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.006 + 0.025*q2)*dt;
    {acota("fa", DOSPI*10)}
    sa = sa + 0.6*q7*dt*0.05;
    {acota("sa", DOSPI*10)}
    q4 = fa; q5 = sa;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.012 + 0.04*q1;
    rot = 0.01*q21 + 0.01*sin(rad*4 - q4);
    """
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float2 d = (uv - 0.5)/aspect.yx;
    float v = sin(d.x*6.0 + q4) + sin(d.y*7.0 - q4*1.2 + q5) + sin(length(d)*9.0 - q5*2.0);
    float l1 = pow(1.0 - abs(sin(v*3.0)), 18.0);
    float l2 = pow(1.0 - abs(sin(v*3.0 + 1.57)), 18.0);
    c = c*float3(0.965, 0.95, 0.97) - 0.006;
    c = max(c, float3(0.22, 0.18, 0.9)*l1*0.5);
    c = max(c, float3(0.95, 0.45, 0.08)*l2*0.45*(0.5 + q1));
    ret = c;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.2 + GetBlur1(uv)*0.3 + GetBlur3(uv)*float3(0.05, 0.04, 0.2);
""" + GRANO + """    c += float3(1.0, 0.85, 0.3)*chis*0.6*saturate(length(c)*2.0);
""" + final(1.3) + "\n}"
    return p


def fractal_sacudido():
    """Sistema de funciones iteradas: cada cuadro la pantalla se vuelve cuatro copias suyas
    giradas y reducidas en cruz; las copias brincan de lado con la sacudida (q21) y el bajo las
    abre. La semilla es un anillo que late."""
    p = nuevo("Fractal Sacudido")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.003 + 0.02*q2)*dt;
    {acota("gi", DOSPI)}
    q4 = gi + 0.4*sin(time*0.19);
    q5 = 2.05 - 0.2*q1;
    q10 = 0.22 + 0.03*sin(time*0.23);
    q11 = 0.06*q21;
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.08 + 0.05*q1 + value1*0.04;
    x = 0.5 + rr*cos(t)*q19*2;
    y = 0.5 + rr*sin(t)*q19*2;
    r = 1; g = 0.75 + 0.2*q3; b = 0.25; a = 1;
    """))
    p.warp = """shader_body
{
    float2 p = uv - 0.5;
    float ca = cos(q4);
    float sa = sin(q4);
    float2 d1 = (p - float2(q10 + q11, 0.0))*q5;
    float2 d2 = (p - float2(-q10 + q11, 0.0))*q5;
    float2 d3 = (p - float2(0.0, q10 - q11))*q5;
    float2 d4 = (p - float2(0.0, -q10 - q11))*q5;
    float2 u1 = 0.5 + float2(d1.x*ca - d1.y*sa, d1.x*sa + d1.y*ca);
    float2 u2 = 0.5 + float2(d2.x*ca + d2.y*sa, -d2.x*sa + d2.y*ca);
    float2 u3 = 0.5 + float2(d3.x*sa - d3.y*ca, d3.x*ca + d3.y*sa);
    float2 u4 = 0.5 + float2(-d4.x*sa + d4.y*ca, d4.x*ca + d4.y*sa);
    float m1 = step(abs(u1.x - 0.5), 0.49)*step(abs(u1.y - 0.5), 0.49);
    float m2 = step(abs(u2.x - 0.5), 0.49)*step(abs(u2.y - 0.5), 0.49);
    float m3 = step(abs(u3.x - 0.5), 0.49)*step(abs(u3.y - 0.5), 0.49);
    float m4 = step(abs(u4.x - 0.5), 0.49)*step(abs(u4.y - 0.5), 0.49);
    float3 c = tex2D(sampler_main, u1).xyz*m1*float3(1.0, 0.7, 0.45);
    c = max(c, tex2D(sampler_main, u2).xyz*m2*float3(0.45, 0.45, 1.0));
    c = max(c, tex2D(sampler_main, u3).xyz*m3*float3(1.0, 0.95, 0.6));
    c = max(c, tex2D(sampler_main, u4).xyz*m4*float3(0.9, 0.6, 0.9));
    ret = c*0.995 - 0.002;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.2 + GetBlur1(uv)*0.9 + GetBlur2(uv)*float3(0.15, 0.12, 0.5);
    c += float3(0.03, 0.02, 0.07);
""" + final(1.6) + "\n}"
    return p


PRESETS = [polvo_de_anil, rebote_de_tierra, moire_metalico, tunel_de_baiao,
           remolino_ocre, recursion_amarilla, curvas_de_anil, fractal_sacudido]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
