"""Genera los presets projectK de Techno (techno de Detroit / Berlin, minimal, industrial).

Uso: python gen_techno.py   -> regenera todo en presets_projectK/Techno

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
moire, tuneles, recursion, plasma). Nada figurativo: ni objetos, ni paisajes, ni texto.
El genero se nota solo en:
- la paleta: negro, gris acero, blanco frio y UN acento rojo (nunca mas colores);
- el caracter del movimiento: mecanico, repetitivo, geometrico; los giros y avances van por
  pasos fijos (15 grados, una celda, un anillo), no fluyen;
- la respuesta al ritmo: cada bombo seco es un SALTO RIGIDO (el objetivo avanza un paso y la
  imagen lo alcanza en unos pocos cuadros) mas un estrobo suave (pulso corto de brillo, sin
  blancos de pantalla completa).

Capas: graves (q1) -> escala / brillo; medios (q2) -> giro y torsion; agudos (q3) -> destellos
finos; q6 cuenta golpes (0..239); q7 envolvente del ultimo golpe; q20 estrobo corto;
q21 nivel de graves suavizado (0..1) para el pulso de brillo.

Las 8 tecnicas (una distinta por preset):
  1. Rejilla de Acero      - moire de dos rejillas cuadradas en el comp; una gira 15 grados por
                             bombo, la otra deriva lenta; celdas con borde rojo que saltan.
  2. Tunel Cuadrado        - tunel procedural con distancia de Chebyshev (1/max|x|,|y|); avanza
                             un anillo por bombo; cada cuarto anillo es rojo.
  3. Recursion Cuadrada    - feedback con zoom < 1: cuadrados de contorno anidados al infinito;
                             el bombo gira TODA la recursion un paso rigido.
  4. Oscilador Triangular  - lissajous de ondas triangulares (trazo anguloso) en espejo de 4
                             cuadrantes, con estela que se expande; la razon cambia cada 4 golpes.
  5. Plasma Cuantizado     - plasma posterizado en niveles de gris acero con bordes blancos; el
                             bombo corre los niveles un escalon (las fronteras saltan).
  6. Anillos Opuestos      - per_pixel: anillos concentricos que giran en sentidos alternos
                             (engranaje abstracto) y cizallan rayos en zigzag escalonado.
  7. Damero Torcido        - damero plano retorcido por un remolino central; las casillas se
                             deslizan una celda por bombo alternando eje.
  8. Matriz Estroboscopica - reticula de puntos con estelas rectas: cada bombo empuja el feedback
                             en una direccion cardinal (gira N-E-S-O); columna roja que avanza.

Aspecto: en shaders (uv - 0.5)/aspect.yx (coordenadas en alturas); en olas un circulo de
radio R va con R*q19 en los dos ejes; q18 estira en x lo que deba llenar el formato ancho.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Techno")
GENERO = "Techno"
DOSPI = 6.2832

# Paleta techno (HLSL)
ACERO = "float3(0.55, 0.60, 0.66)"
BLANCO = "float3(0.82, 0.90, 1.0)"
ROJO = "float3(1.0, 0.06, 0.04)"


def ritmo(kb=0.78, km=0.85, kt=0.70, refr=0.16, umbral=1.2):
    """Bloque per_frame comun (techno: 120-140 BPM, bombo seco en negras).

    q1 graves, q2 medios, q3 agudos (lo que supera el nivel normal, con caida normalizada por
    fps), q6 contador de golpes (0..239), q7 envolvente del ultimo golpe, q20 estrobo (caida
    muy corta), q21 nivel de graves suavizado 0..1, q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de ancho.
    Variables: dt (60/fps), golpe, tg, cuenta.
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
    es = if(golpe, 1, es*pow(0.55, dt));
    q1 = vb; q2 = vm; q3 = vt;
    nb = nb + (min(max(bass - 0.6, 0), 1.4)/1.4 - nb)*min(0.5*dt, 1);
    q6 = cuenta; q7 = vg; q20 = es; q21 = nb;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


def salto(var, paso, k=0.45, periodo=DOSPI * 10):
    """Salto rigido: el objetivo {var}o avanza {paso} en cada golpe y {var} lo alcanza en unos
    cuadros (caida normalizada por fps). Ambos se acotan juntos para no perder precision."""
    return f"""
    {var}o = {var}o + golpe*{paso};
    {var} = {var} + ({var}o - {var})*min({k}*dt, 1);
    w{var} = above({var}o, {periodo})*{periodo};
    {var}o = {var}o - w{var}; {var} = {var} - w{var};
    """


def acota(var, periodo):
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def final(ganancia=1.4, pulso=0.0):
    """Cierre del comp: estrobo suave (sin blancos), pulso extra con el golpe (q7) y mapeo que
    no quema."""
    return f"""    c *= (0.82 + 0.22*q20 + 0.12*min(q1, 1.0))*({1.0 - pulso*0.6:.3f} + {pulso*1.2:.3f}*q21);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# --------------------------------------------------------------------------- 1
def rejilla_de_acero():
    """Dos rejillas cuadradas finas superpuestas (moire). La rejilla A gira 15 grados exactos en
    cada bombo y su escala da un tiron; la B deriva despacio con los medios. Algunas celdas de A
    llevan borde rojo y su seleccion salta con cada golpe. El feedback deja la huella del salto."""
    p = nuevo("Rejilla de Acero")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + salto("ga", 0.2618) + f"""
    gb = gb + (0.002 + 0.01*q2)*dt;
    {acota("gb", DOSPI*10)}
    q4 = ga; q5 = gb + 0.3;
    q11 = 6.5 + 1.4*q7;
    q12 = (cuenta % 8)*0.125;
    zoom = 1.0; rot = 0;
    """
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.86 - 0.01;
}"""
    p.comp = f"""shader_body
{{
    float2 p = (uv - 0.5)/aspect.yx;
    float ca = cos(q4);
    float sa = sin(q4);
    float2 a = float2(p.x*ca - p.y*sa, p.x*sa + p.y*ca)*q11;
    float cb = cos(q5);
    float sb = sin(q5);
    float2 b = float2(p.x*cb - p.y*sb, p.x*sb + p.y*cb)*q11*1.09;
    float2 fa = abs(frac(a) - 0.5);
    float2 fb = abs(frac(b) - 0.5);
    float la = smoothstep(0.40, 0.48, max(fa.x, fa.y));
    float lb = smoothstep(0.43, 0.49, max(fb.x, fb.y));
    float sel = step(0.8, frac(floor(a.x)*0.375 + floor(a.y)*0.625 + q12));
    float3 colA = lerp({ACERO}, {ROJO}, sel);
    float3 c = colA*la*(0.55 + 0.7*q7) + {BLANCO}*lb*(0.3 + 0.6*q3);
    c += {BLANCO}*la*lb*0.8;
    c += {ACERO}*0.06*(1.0 - length(p));
    c += tex2D(sampler_main, uv).xyz*0.5 + GetBlur1(uv)*0.35;
{final(1.5)}
}}"""
    return p


# --------------------------------------------------------------------------- 2
def tunel_cuadrado():
    """Tunel procedural con distancia de Chebyshev (anillos cuadrados). Cada bombo avanza
    exactamente un anillo (salto rigido); cada cuarto anillo es rojo. Las aristas diagonales del
    cuadrado brillan con los agudos y el tunel gira 90/4 grados por cada 4 golpes."""
    p = nuevo("Tunel Cuadrado")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + salto("vj", 1.0, k=0.4, periodo=40) + salto("gt", 0.3927 * 0.25) + """
    vjo = vjo + 0.25/max(fps, 15);
    q4 = gt; q5 = vj;
    q12 = 0.06*sin(time*0.23); q13 = 0.04*cos(time*0.19);
    zoom = 1.0; rot = 0;
    """
    p.comp = f"""shader_body
{{
    float2 d0 = (uv - 0.5)/aspect.yx - float2(q12, q13);
    float ca = cos(q4);
    float sa = sin(q4);
    float2 d = float2(d0.x*ca - d0.y*sa, d0.x*sa + d0.y*ca);
    float rr = max(abs(d.x), abs(d.y)) + 0.001;
    float z = 0.75/rr + q5;
    float anillo = pow(abs(sin(z*3.14159)), 14.0);
    float sel = step(0.7, frac(floor(z)*0.25));
    float diag = pow(saturate(1.0 - abs(abs(d.x) - abs(d.y))/rr*14.0), 4.0);
    float niebla = saturate(rr*7.0 - 0.15);
    float3 col = lerp({ACERO}, {ROJO}, sel);
    float3 c = col*anillo*niebla*(0.7 + 0.9*q7);
    c += {BLANCO}*diag*niebla*(0.15 + 0.5*q3)*(0.4 + anillo);
    c += {ACERO}*0.05*niebla;
    c += tex2D(sampler_main, uv).xyz*0.3;
{final(1.6, 1.0)}
}}"""
    return p


# --------------------------------------------------------------------------- 3
def recursion_cuadrada():
    """Feedback con zoom < 1: dos cuadrados de contorno (uno a 45 grados) se copian hacia adentro
    cada cuadro y forman un pasillo de cuadrados anidados. Cada bombo gira la recursion entera un
    paso rigido (rot = diferencia del salto) y agranda los contornos; cada cuarto golpe en rojo."""
    p = nuevo("Recursion Cuadrada")
    p.base.update(decay=0.97, wave_alpha=0.0)
    p.frame = ritmo() + """
    ant = gr;
    """ + salto("gr", 0.2618) + """
    rot = (gr - ant)*0.6 + 0.004*sign(sin(time*0.1) + 0.01);
    zoom = 0.975 - 0.02*q7;
    q4 = gr;
    q5 = equal(cuenta % 4, 0);
    """
    p.pixel = "zoom = zoom + 0.01*rad;"
    p.figuras.append(Figura(lados=4, rad=0.4, a=0.0, a2=0.0, borde_a=1.0, borde_grueso=True,
                            por_cuadro="""
    rad = 0.95 + 0.15*q7;
    ang = q4 + 0.7854;
    border_r = 0.6 + 0.4*q5; border_g = 0.65*(1 - q5) + 0.05; border_b = 0.72*(1 - q5) + 0.04;
    border_a = 0.55 + 0.45*q7;
    """))
    p.figuras.append(Figura(lados=4, rad=0.3, a=0.0, a2=0.0, borde_a=0.7, borde_grueso=False,
                            por_cuadro="""
    rad = 0.7 + 0.08*q3 + 0.1*q7;
    ang = -q4;
    border_r = 0.82; border_g = 0.9; border_b = 1.0;
    border_a = 0.25 + 0.6*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.95 - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.3 + GetBlur1(uv)*0.5;
""" + final(1.8, 0.9) + "\n}"
    return p


# --------------------------------------------------------------------------- 4
def oscilador_triangular():
    """Lissajous de ondas triangulares (asin(sin)) -> trazo anguloso en zigzag. El comp lo
    refleja en los 4 cuadrantes; el feedback lo expande hacia afuera con un tiron en cada bombo.
    La razon de frecuencias cambia por escalones cada 4 golpes (mecanico, repetitivo)."""
    p = nuevo("Oscilador Triangular")
    p.base.update(decay=0.93, wave_alpha=0.0)
    p.frame = ritmo() + salto("fz", 0.5236) + """
    q10 = 2 + int(cuenta/4) % 3;
    q11 = q10 + 1 + int(cuenta/12) % 2;
    q4 = fz;
    fa = fa + (0.004 + 0.02*q2)*dt;
    """ + acota("fa", DOSPI * 10) + """
    q5 = fa;
    zoom = 1.012 + 0.06*q7;
    rot = 0;
    """
    curva = """
    t = sample*6.2832;
    tx = asin(sin(q10*t + q4))*0.6366;
    ty = asin(sin(q11*t + q5))*0.6366;
    s = 0.27 + 0.05*q1 + 0.03*value1;
    x = 0.5 + tx*s*q19*{ex}*q18;
    y = 0.5 + ty*s*q19;
    r = {r}; g = {g}; b = {b}; a = {a};
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=curva.format(ex="1.6", r="0.82", g="0.9", b="1", a="0.55 + 0.3*q3")))
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=curva.replace("q4)", "q4 + 1.5708)").format(
                          ex="1.2", r="1", g="0.06", b="0.04", a="0.25 + 0.5*q7")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = dot(c, float3(0.33, 0.33, 0.34));
    c = lerp(float3(l, l, l)*float3(0.9, 0.95, 1.0), c, 0.85);
    ret = c*0.93 - 0.008;
}"""
    p.comp = """shader_body
{
    float2 m = 0.5 + abs(uv - 0.5);
    float2 n = 0.5 - abs(uv - 0.5);
    float3 c = max(tex2D(sampler_main, m).xyz, tex2D(sampler_main, n).xyz);
    c = max(c, tex2D(sampler_main, float2(m.x, n.y)).xyz);
    c += GetBlur1(m)*0.35;
""" + final(1.6, 1.0) + "\n}"
    return p


# --------------------------------------------------------------------------- 5
def plasma_cuantizado():
    """Plasma de senos posterizado en escalones de gris acero; las fronteras entre niveles son
    lineas de blanco frio y un nivel de cada ciclo va en rojo. El bombo corre la posterizacion
    un escalon entero (todas las fronteras saltan a la vez); los medios hacen hervir el plasma."""
    p = nuevo("Plasma Cuantizado")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + salto("pz", 1.0, k=0.5, periodo=50) + """
    fa = fa + (0.006 + 0.03*q2)*dt;
    """ + acota("fa", DOSPI * 10) + """
    q4 = fa; q5 = pz;
    zoom = 1.0; rot = 0;
    """
    p.comp = f"""shader_body
{{
    float2 p = (uv - 0.5)/aspect.yx*3.0;
    float v = sin(p.x*1.9 + q4) + sin(p.y*2.3 - q4*0.8)
            + sin(length(p - float2(sin(q4*0.3), cos(q4*0.4)))*2.6 - q4*1.2)
            + sin((p.x - p.y)*1.4 + q4*0.6);
    float w = v*1.3 + q5*0.2;
    float lv = floor(w*2.0);
    float fr = frac(w*2.0);
    float tono = 0.2 + 0.5*frac(lv*0.618);
    float borde = smoothstep(0.88, 1.0, fr) + smoothstep(0.12, 0.0, fr);
    float sel = step(0.86, frac(lv*0.2857));
    float3 col = lerp({ACERO}*tono, {ROJO}*0.8, sel);
    float3 c = col*(0.45 + 0.55*q7) + {BLANCO}*borde*(0.25 + 0.6*q3 + 0.3*q7);
{final(1.3)}
}}"""
    return p


# --------------------------------------------------------------------------- 6
def anillos_opuestos():
    """Engranaje abstracto: per_pixel divide la pantalla en anillos concentricos que giran en
    sentidos alternos. Doce rayos finos (uno rojo) se siembran desde el centro y el feedback los
    cizalla en un zigzag escalonado. Cada bombo da un tiron rigido de giro a todos los anillos."""
    p = nuevo("Anillos Opuestos")
    p.base.update(decay=0.97, wave_alpha=0.0)
    p.frame = ritmo() + """
    ra = ra + (0.003 + 0.01*q2)*dt;
    """ + acota("ra", DOSPI * 10) + """
    q4 = ra;
    q5 = 0.006 + 0.05*q7*q7 + 0.012*q2;
    zoom = 1.0;
    """
    p.pixel = """
    k = int(rad*9);
    s = 1 - 2*(k % 2);
    rot = s*q5*(0.6 + 0.08*k);
    zoom = 1.0 + 0.004*q1;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0, por_punto="""
    k = int(sample*12);
    u = sample*12 - k;
    an = k*0.5236 + q4;
    rr = 0.03 + u*0.62;
    x = 0.5 + rr*cos(an)*q19*q18;
    y = 0.5 + rr*sin(an)*q19;
    rojo = equal(k, 0);
    r = 0.82 + 0.18*rojo; g = 0.9 - 0.84*rojo; b = 1 - 0.96*rojo;
    a = (0.35 + 0.5*q7 + 0.3*q3)*below(u, 0.98);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.975 - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.3;
    float l = dot(c, float3(0.3, 0.4, 0.3));
    float rj = saturate(c.r - c.b);
    c = lerp(float3(0.62, 0.68, 0.75)*l*1.3, float3(1.0, 0.06, 0.04)*c.r, saturate(rj*2.0));
""" + final(1.7, 0.9) + "\n}"
    return p


# --------------------------------------------------------------------------- 7
def damero_torcido():
    """Damero plano en gris acero y negro retorcido por un remolino central (giro que decae con
    la distancia, mas fuerte con los medios). Cada bombo desliza las casillas exactamente una
    celda, alternando eje x / eje y; unas pocas casillas en rojo saltan de lugar."""
    p = nuevo("Damero Torcido")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + """
    ejex = equal(cuenta % 2, 0);
    """ + salto("mx", 0.0, periodo=40) + salto("my", 0.0, periodo=40) + """
    mxo = mxo + golpe*ejex; myo = myo + golpe*(1 - ejex);
    tw = tw + (0.004 + 0.03*q2)*dt*sign(sin(time*0.07) + 0.01);
    """ + acota("tw", DOSPI * 10) + """
    q4 = mx; q5 = my;
    q10 = 1.6*sin(tw) + 0.5*q2;
    q11 = 5.0 + 0.8*q7;
    q12 = (cuenta % 16)*0.0625;
    zoom = 1.0; rot = 0;
    """
    p.comp = f"""shader_body
{{
    float2 p = (uv - 0.5)/aspect.yx;
    float r = length(p);
    float g = q10*exp(-r*3.0);
    float cg = cos(g);
    float sg = sin(g);
    float2 t = float2(p.x*cg - p.y*sg, p.x*sg + p.y*cg)*q11 + float2(q4, q5);
    float s = sin(t.x*3.14159)*sin(t.y*3.14159);
    float chk = smoothstep(-0.12, 0.12, s);
    float linea = pow(saturate(1.0 - abs(s)*4.0), 2.0);
    float2 ic = floor(t);
    float sel = step(0.93, frac(ic.x*0.37 + ic.y*0.71 + q12));
    float3 casilla = lerp({ACERO}*0.06, {ACERO}*0.55, chk);
    casilla = lerp(casilla, {ROJO}*0.85, sel*chk);
    float3 c = casilla*(0.55 + 0.6*q7) + {BLANCO}*linea*(0.12 + 0.5*q3);
    c *= 0.7 + 0.3*saturate(1.2 - r);
{final(1.3)}
}}"""
    return p


# --------------------------------------------------------------------------- 8
def matriz_estroboscopica():
    """Reticula regular de puntos (21 x 12) que titilan con los agudos; cada bombo empuja el
    feedback en una direccion cardinal (gira norte, este, sur, oeste) y los puntos dejan estelas
    rectas. Una columna roja avanza un lugar por golpe. Estrobo suave en el comp."""
    p = nuevo("Matriz Estroboscopica")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + """
    dir = cuenta % 4;
    em2 = 0.004 + 0.05*q7;
    dx = em2*(equal(dir, 1) - equal(dir, 3))*q8;
    dy = em2*(equal(dir, 0) - equal(dir, 2))*q9;
    zoom = 1.0 + 0.01*q1; rot = 0;
    q4 = cuenta % 21;
    """
    p.olas.append(Ola(samples=252, aditiva=True, grueso=True, puntos=True, smoothing=0.0,
                      por_punto="""
    i = int(sample*251.9);
    cxx = i % 21;
    cyy = int(i/21);
    x = (cxx + 0.5)/21;
    y = (cyy + 0.5)/12;
    ch = above(sin(i*12.99 + time*7.3), 0.6 - 0.8*q3);
    rojo = equal(cxx, q4);
    r = 0.8 + 0.2*rojo; g = 0.88*(1 - rojo) + 0.06; b = 1 - 0.96*rojo;
    a = 0.45 + 0.4*q7 + 0.3*ch;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.965 - 0.003;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.8 + GetBlur1(uv)*1.2 + GetBlur2(uv)*0.5;
""" + final(1.8, 1.0) + "\n}"
    return p


PRESETS = [rejilla_de_acero, tunel_cuadrado, recursion_cuadrada, oscilador_triangular,
           plasma_cuantizado, anillos_opuestos, damero_torcido, matriz_estroboscopica]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
