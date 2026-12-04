"""Genera los presets projectK de Psytrance (psytrance, goa, full on, darkpsy, progressive psy).

Uso: python gen_psytrance.py   -> regenera todo en presets_projectK/Psytrance

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
remolinos, espirografos, plasma, moire, recursion, fractales). Nada figurativo: ni objetos, ni
paisajes, ni texto, ni simbolos. El genero se nota solo en:
- la paleta: fluorescente bajo luz negra (verde acido, naranja, violeta ultravioleta) sobre negro;
- el movimiento: hipnotico, fractal, mandalas y espirales vertiginosas que no paran de girar;
- el ritmo: bombo en negras + bajo "galopante" en semicorcheas (las tres semicorcheas que siguen
  a cada bombo). ritmo() estima el periodo del bombo y genera q16 = galope: tres pulsos cortos
  entre bombo y bombo, que se usan para ondas finas, anillos y destellos encadenados.

Sincronia comun (ritmo()):
  q1 graves (escala/zoom/brillo), q2 medios (giro/forma), q3 agudos (destellos finos),
  q4 color 0..2 que cambia con cada bombo, q5 fase acotada que acelera con la energia,
  q6 cuenta de bombos, q7 envolvente del ultimo bombo, q16 galope en semicorcheas,
  q17 posicion dentro del tiempo (0..1), q8/q9 aspecto de figuras, q19 aspecto de olas,
  q18 factor de ancho. Todas las caidas se normalizan con dt = 60/fps.

Tecnicas (una por preset):
  1. Mandala Fluorescente  - feedback liquido (remolino per_pixel) de dos trazos, doblado en
                             8/12 pliegues en el comp; el galope ondula los anillos del mandala.
  2. Espiral Vertiginosa   - dos espirales logaritmicas procedurales enfrentadas (comp); el bajo
                             las acerca y el galope hace correr anillos hacia el centro.
  3. Fractal Plegado       - fractal de pliegues (abs + giro + escala, 5 niveles) dibujado en el
                             warp sobre su propia estela; los medios cambian el angulo del pliegue.
  4. Tunel Galopante       - anillos hexagonales emitidos en el centro con cada bombo y cada
                             semicorchea; el feedback con zoom los convierte en un tunel.
  5. Plasma Mutante        - plasma con dominio torcido en bandas acidas, mezclado sobre un
                             feedback que fluye en corte (estela que se derrite).
  6. Espirografo Ultravioleta - tres epitrocoides de lobulos que cambian, con feedback que se
                             traga la imagen girando (zoom < 1): espiral de estelas hacia dentro.
  7. Interferencia Rotante - moire de dos rejillas lineales que giran en sentidos opuestos y un
                             anillo radial; el bajo ensancha las franjas.
  8. Orbitas Recursivas    - anillo de poligonos (instancias) que giran; el galope los enciende en
                             secuencia y la rotacion diferencial per_pixel los estira en galaxia.

Aspecto (como en Salsa): en shaders (uv - 0.5)/aspect.yx (coordenadas en alturas); en olas se
escala por q19 y en x por q18 para llenar el ancho; en figuras x por q8 e y por q9.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Psytrance")
GENERO = "Psytrance"
DOSPI = 6.2832

# Fluorescentes UV: 0 verde acido, 1 naranja, 2 violeta.
TABLA = [(0.25, 1.0, 0.08), (1.0, 0.42, 0.0), (0.58, 0.08, 1.0)]


def ritmo(kb=0.72, km=0.82, kt=0.66, refr=0.2, umbral=1.2):
    """Bloque per_frame comun (psytrance: 138-148 BPM, caidas muy cortas, galope en semicorcheas)."""
    return f"""
    dt = 60/max(fps, 15);
    eb = max(bass - max(1.05, bass_att*0.9), 0);
    em = max(mid - max(1.0, mid_att*0.9), 0);
    et = max(treb - max(1.0, treb_att*0.9), 0);
    vb = max(vb*pow({kb}, dt), min(eb*2.4, 1.3));
    vm = max(vm*pow({km}, dt), min(em*2.2, 1.2));
    vt = max(vt*pow({kt}, dt), min(et*2.2, 1.2));
    desde = time - tg;
    golpe = above(bass, max(1.15, bass_att*{umbral}))*above(desde, {refr});
    per = if(below(per, 0.25), 0.45, per);
    per = if(golpe*above(desde, 0.3)*below(desde, 0.8), per*0.7 + desde*0.3, per);
    tg = if(golpe, time, tg);
    cuenta = cuenta + golpe;
    cuenta = cuenta - int(cuenta/240)*240;
    vg = if(golpe, 1, vg*pow({kb}, dt));
    fb = (time - tg)/per;
    semi = fb*4 - int(fb*4);
    gal = pow(1 - semi, 3)*above(fb, 0.25)*below(fb, 1.0)*min(bass_att, 1.3)*0.7;
    q1 = vb; q2 = vm; q3 = vt;
    q4 = cuenta % 3;
    fase = fase + (0.012 + 0.035*q1 + 0.015*q2 + 0.01*gal)*dt;
    fase = fase - int(fase/{DOSPI*10})*{DOSPI*10};
    q5 = fase;
    q6 = cuenta; q7 = vg;
    q16 = gal;
    q17 = min(fb, 1);
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


def color(pref, idx):
    """{pref}r/g/b = fluorescente segun el indice 0..2 (expresion)."""
    c = f"({idx})"
    out = []
    for k, n in enumerate("rgb"):
        partes = [f"equal({c},{i})*{TABLA[i][k]}" for i in range(3)]
        out.append(f"{pref}{n} = " + " + ".join(partes) + ";")
    return " ".join(out)


def pal(var, t):
    """Shader: float3 {var} = rampa ciclica verde -> naranja -> violeta segun t."""
    v, n, u = TABLA
    return f"""    float f_{var} = frac({t})*3.0;
    float3 {var} = float3({v[0]}, {v[1]}, {v[2]})*(saturate(1.0 - f_{var}) + saturate(f_{var} - 2.0))
        + float3({n[0]}, {n[1]}, {n[2]})*saturate(1.0 - abs(f_{var} - 1.0))
        + float3({u[0]}, {u[1]}, {u[2]})*saturate(1.0 - abs(f_{var} - 2.0));
"""


def final(ganancia=1.4, pulso=0.2):
    """Cierre del comp: pulso de brillo con los graves y mapeo suave que no quema."""
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# --------------------------------------------------------------------------- 1
def mandala():
    """Feedback liquido de dos trazos (espectro en anillo + lazo) que el comp dobla en 12 u 8
    pliegues espejo; el galope ondula radialmente el mandala en cada semicorchea."""
    p = nuevo("Mandala Fluorescente")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + """
    zoom = 1.02 + 0.05*q1 + 0.015*q16;
    rot = 0;
    q11 = q5*0.12;
    q12 = 12 - 4*(int(q6/16) % 2);
    q13 = 0.03*sin(time*0.23); q14 = 0.025*cos(time*0.19);
    """
    p.pixel = """
    rot = 0.06*sin(rad*10 - time*2.1) + 0.05*q2*cos(ang*4 + time) + 0.015*sin(ang*2 - time*0.5);
    zoom = zoom + 0.05*sin(rad*16 - time*4)*(0.3 + q1 + 0.5*q16);
    """
    p.olas.append(Ola(samples=300, espectro=True, grueso=False, aditiva=True, smoothing=0.3,
                      por_punto="""
    t = sample*6.2832;
    rr = 0.28 + 0.1*value1*(0.5 + q1) + 0.06*sin(t*3 + q5*2);
    x = 0.5 + rr*cos(t + q5)*q19*q18;
    y = 0.5 + rr*sin(t*2 + q5)*q19;
    """ + color("", "(q4 + int(sample*3)) % 3") + """
    a = 0.85;
    """))
    p.olas.append(Ola(samples=200, grueso=False, aditiva=True, smoothing=0.5, por_punto="""
    t = sample*6.2832;
    x = 0.5 + (0.3 + 0.05*value1)*cos(t*3 - q5)*sin(t + q5*0.2)*q19*q18;
    y = 0.5 + (0.22 + 0.05*value1)*sin(t*2 + q5*0.7)*q19;
    """ + color("", "(q4 + 1) % 3") + """
    a = 0.3 + 0.6*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = saturate(c*0.955 - 0.005);
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx - float2(q13, q14);
    float r = length(d);
    float a = atan2(d.y, d.x) + q11;
    float seg = 6.28318/q12;
    float m = abs(frac(a/seg) - 0.5)*seg;
    r = r*(1.0 + 0.06*q16*sin(r*60.0 - q5*5.0));
    float2 u = 0.5 + float2(cos(m), sin(m))*r*aspect.yx;
    float3 c = tex2D(sampler_main, u).xyz;
    c = c*(0.9 + 0.5*q1) + GetBlur1(u)*(0.3 + 0.6*q1);
""" + final(1.5) + "\n}"
    return p


# --------------------------------------------------------------------------- 2
def espiral():
    """Dos espirales logaritmicas procedurales de brazos enfrentados (5 y 3) que giran en sentidos
    opuestos; el bajo comprime la escala (vertigo) y el galope lanza anillos que corren al centro."""
    p = nuevo("Espiral Vertiginosa")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gir = gir + (0.7 + 2.5*q1 + 1.2*q2 + 0.8*q16)/max(fps, 15)*sign(sin(time*0.05) + 0.3);
    gir = gir - int(gir/{DOSPI*10})*{DOSPI*10};
    q11 = gir;
    q12 = 0.25*q1 + 0.1*q16;
    q13 = 0.04*sin(time*0.3); q14 = 0.03*cos(time*0.37);
    q15 = time*0.02 - int(time*0.02);
    """
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx - float2(q13, q14);
    float r = length(d) + 0.0005;
    float a = atan2(d.y, d.x);
    float lr = log(r)*(1.0 + q12);
    float s1 = lr*6.0 + a*5.0 - q11*2.0;
    float s2 = lr*4.0 - a*3.0 + q11*1.3;
    float b1 = pow(abs(sin(s1)), 10.0);
    float b2 = pow(abs(sin(s2)), 16.0);
    float an = pow(abs(sin(lr*12.0 + q11*5.0)), 30.0)*(0.15 + q16);
""" + pal("p1", "lr*0.08 + q15 + q4*0.333") + pal("p2", "lr*0.08 + q15 + q4*0.333 + 0.333") + """
    float3 c = p1*b1*(0.45 + 0.7*q1) + p2*b2*(0.35 + 0.5*q2) + p2*an*0.8;
    c += float3(1.0, 0.9, 1.0)*b1*b2*(0.3 + 0.8*q3);
    c *= saturate(r*7.0)*saturate(1.6 - r);
""" + final(1.5) + "\n}"
    return p


# --------------------------------------------------------------------------- 3
def fractal():
    """Fractal de pliegues: abs + giro + escala repetido 5 veces sobre uv_orig; cada nivel traza
    su eje con un fluorescente distinto. Se dibuja en el warp con max() sobre su estela, que el
    per_pixel arrastra en remolino. Medios -> angulo del pliegue; bajo -> escala; agudos -> nivel fino."""
    p = nuevo("Fractal Plegado")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + """
    q11 = 0.45 + 0.3*sin(q5*0.17) + 0.25*q2;
    q12 = cos(q11); q13 = sin(q11);
    q14 = 1.42 + 0.1*q1 + 0.03*q16;
    q20 = 0.33 + 0.06*sin(time*0.21);
    q21 = q5*0.08;
    q22 = cos(q21); q23 = sin(q21);
    zoom = 1.0;
    """
    p.pixel = """
    rot = 0.02*sin(rad*8 - time*1.3) + 0.01*q2;
    zoom = 0.985 + 0.02*q1;
    """
    niveles = []
    for i in range(5):
        col = TABLA[i % 3]
        peso = "(0.35 + 0.8*q3)" if i == 4 else "(0.6 + 0.6*q1)"
        niveles.append(f"""    p = abs(p) - q20;
    p = float2(p.x*q12 - p.y*q13, p.x*q13 + p.y*q12)*q14;
    s = s*q14;
    acc += float3({col[0]}, {col[1]}, {col[2]})*saturate(1.0 - abs(p.y)/s*45.0)*{peso};""")
    p.warp = """shader_body
{
    float3 viejo = tex2D(sampler_main, uv).xyz*0.9 - 0.008;
    float2 p = (uv_orig - 0.5)/aspect.yx;
    p = float2(p.x*q22 - p.y*q23, p.x*q23 + p.y*q22)*1.5;
    float s = 1.5;
    float3 acc = float3(0.0, 0.0, 0.0);
""" + "\n".join(niveles) + """
    ret = max(viejo, acc*0.5);
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c = c*(0.9 + 0.4*q1) + GetBlur1(uv)*(0.25 + 0.5*q1);
""" + final(1.4) + "\n}"
    return p


# --------------------------------------------------------------------------- 4
def tunel():
    """Anillos hexagonales emitidos en el centro: uno fuerte en cada bombo y tres mas suaves en
    las semicorcheas del galope (cambian de color). El feedback con zoom > 1 y perspectiva los
    empuja hacia afuera: un tunel cuya separacion entre anillos ES el ritmo."""
    p = nuevo("Tunel Galopante")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + """
    cx = 0.5 + 0.05*sin(time*0.21);
    cy = 0.5 + 0.04*cos(time*0.17);
    q11 = int(q17*4) % 3;
    q12 = max(max(q7, q16), 0.6*pow(0.5 + 0.5*sin(time*9.4), 12));
    tw = tw + (0.004 + 0.02*q2)*dt*sign(sin(time*0.07) + 0.2);
    tw = tw - int(tw/62.832)*62.832;
    q13 = tw;
    """
    p.pixel = """
    zoom = 1.05 + 0.05*q1 + 0.04*rad;
    rot = 0.012*sin(time*0.3) + 0.03*q2*sin(time*0.1) + 0.025*rad*sin(time*0.2);
    """
    p.figuras.append(Figura(lados=6, rad=0.08, a=0.0, a2=0.0, borde_a=1.0, borde_grueso=True,
                            por_cuadro="""
    x = 0.5 + 0.05*sin(time*0.21)*q8; y = 0.5 + 0.04*cos(time*0.17)*q9;
    rad = 0.1 + 0.03*q12;
    ang = q13;
    """ + color("border_", "(q4 + q11) % 3") + """
    border_a = pow(min(q12, 1), 2);
    """))
    p.figuras.append(Figura(lados=3, rad=0.05, a=0.0, a2=0.0, borde_a=0.6, borde_grueso=False,
                            por_cuadro="""
    x = 0.5 + 0.05*sin(time*0.21)*q8; y = 0.5 + 0.04*cos(time*0.17)*q9;
    rad = 0.035 + 0.03*q3;
    ang = -q13*2;
    """ + color("border_", "(q4 + 2) % 3") + """
    border_a = 0.25 + 0.6*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = saturate(c*0.975 - 0.007);
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c = c*(1.3 + 0.4*q1) + GetBlur1(uv)*(0.1 + 0.3*q1);
""" + final(1.8) + "\n}"
    return p


# --------------------------------------------------------------------------- 5
def plasma():
    """Plasma de dominio torcido en bandas acidas con huecos negros, mezclado en el warp sobre
    un feedback que fluye en corte (dx/dy senoidales): la estela se derrite. Bajo -> fuerza de la
    mezcla y empuje; galope -> salto de fase de las bandas."""
    p = nuevo("Plasma Mutante")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    f = f + (0.3 + 1.2*q1 + 0.5*q2 + 0.6*q16)/max(fps, 15);
    f = f - int(f/{DOSPI*10})*{DOSPI*10};
    q11 = f;
    q12 = 0.1 + 0.25*q1 + 0.1*q16;
    q15 = time*0.03 - int(time*0.03);
    """
    p.pixel = """
    dx = 0.007*sin(y*9 + time*1.1)*(0.6 + q2);
    dy = 0.007*cos(x*7 - time*0.9)*(0.6 + q2);
    zoom = 1.005 + 0.025*q1;
    rot = 0.01*sin(time*0.17);
    """
    p.warp = """shader_body
{
    float3 viejo = tex2D(sampler_main, uv).xyz*0.975 - 0.003;
    float2 p = (uv_orig - 0.5)/aspect.yx*3.0;
    float2 w = p + 0.6*float2(sin(p.y*1.3 + q11), cos(p.x*1.1 - q11*0.8));
    float v = sin(w.x*2.0 + q11*0.7) + sin(w.y*2.3 - q11*0.5) + sin(length(w)*2.6 - q11);
    float banda = pow(0.5 + 0.5*sin(v*3.0 + q11), 9.0);
""" + pal("col", "v*0.12 + q15 + q4*0.333") + """
    ret = saturate(lerp(viejo, col*banda, q12));
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c = c*(1.0 + 0.4*q1) + GetBlur1(uv)*(0.15 + 0.4*q1);
""" + final(1.5) + "\n}"
    return p


# --------------------------------------------------------------------------- 6
def espirografo():
    """Tres epitrocoides finas (lobulos 5..8, cambian cada 16 bombos) en verde, naranja y violeta;
    el feedback se traga la imagen girando (zoom < 1): espiral de estelas hacia adentro. El bajo
    infla las curvas y el galope las hace vibrar."""
    p = nuevo("Espirografo Ultravioleta")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + """
    zoom = 0.985 - 0.012*q1;
    rot = 0.03 + 0.04*q2;
    q11 = 5 + int(q6/16) % 4;
    """
    for i in range(3):
        p.olas.append(Ola(samples=360, grueso=False, aditiva=True, smoothing=0.0, por_punto=f"""
    t = sample*6.2832 + q5*{0.3 + i*0.15};
    k = q11 + {i};
    rr = (0.27 + 0.07*q1 + 0.02*q16*sin(t*40))*{1.0 - i*0.15};
    h = rr*(0.55 + 0.1*sin(q5*{0.5 + i*0.2}));
    px = rr*cos(t) + h*cos(k*t + q5*{1 + i});
    py = rr*sin(t) + h*sin(k*t + q5*{1 + i});
    x = 0.5 + px*q19*q18;
    y = 0.5 + py*q19;
    {color("", f"({i} + q4) % 3")}
    a = 0.5 + 0.5*q1 + 0.2*q3;
        """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = saturate(c*0.975 - 0.003);
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c = c*(1.1 + 0.4*q1) + GetBlur1(uv)*(0.3 + 0.5*q1);
""" + final(1.5) + "\n}"
    return p


# --------------------------------------------------------------------------- 7
def interferencia():
    """Moire: dos rejillas lineales finas que giran en sentidos opuestos; su producto deja
    franjas gruesas que se mueven mucho mas rapido que las rejillas. Un anillo radial modula
    todo. Bajo -> ensancha las franjas; galope -> desplaza la fase radial; agudos -> chispa fina."""
    p = nuevo("Interferencia Rotante")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    ga = ga + (0.05 + 0.15*q2)/max(fps, 15);
    ga = ga - int(ga/{DOSPI*10})*{DOSPI*10};
    q11 = cos(ga); q12 = sin(ga);
    q20 = cos(-ga*1.3 + 0.2); q21 = sin(-ga*1.3 + 0.2);
    ph = ph + (1.0 + 4*q1 + 3*q16)/max(fps, 15);
    ph = ph - int(ph/{DOSPI*10})*{DOSPI*10};
    q13 = ph;
    q15 = time*0.025 - int(time*0.025);
    """
    p.comp = """shader_body
{
    float2 p = (uv - 0.5)/aspect.yx;
    float fq = 55.0*(1.0 - 0.15*min(q1, 1.0));
    float g1 = sin(dot(p, float2(q11, q12))*fq + q13);
    float g2 = sin(dot(p, float2(q20, q21))*fq - q13*0.7);
    float r = length(p);
    float g3 = 0.5 + 0.5*sin(r*14.0 - q13*1.5);
    float m = saturate(g1*g2*2.0);
    float fino = pow(abs(g1*g2), 8.0);
""" + pal("col", "r*0.6 + dot(p, float2(q11, q12))*0.3 + q15 + q4*0.333") \
        + pal("col2", "r*0.6 + q15 + q4*0.333 + 0.5") + """
    float3 c = col*m*(0.25 + 0.6*g3)*(0.7 + 0.6*q1) + col2*fino*(0.3 + 0.9*q3);
    c *= saturate(1.5 - r*1.2);
""" + final(1.6) + "\n}"
    return p


# --------------------------------------------------------------------------- 8
def orbitas():
    """Anillo de 8 poligonos (instancias) que orbita y respira con el bajo; el galope los enciende
    en secuencia (persecucion en semicorcheas). La rotacion diferencial per_pixel (mas rapida
    cerca del centro) estira las estelas en brazos de galaxia."""
    p = nuevo("Orbitas Recursivas")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + """
    q11 = int(q17*4);
    q12 = 0.33 + 0.06*q1 + 0.05*sin(time*0.4);
    zoom = 1.0;
    """
    p.pixel = """
    rot = (0.09 - 0.12*rad)*(0.7 + 0.6*q2);
    zoom = 0.99 + 0.035*q1 - 0.008*rad;
    """
    p.figuras.append(Figura(lados=5, instancias=8, rad=0.05, a=0.0, a2=0.0, borde_a=1.0,
                            borde_grueso=True, por_cuadro="""
    an = instance/num_inst*6.2832 + q5*0.6;
    x = 0.5 + q12*cos(an)*q8;
    y = 0.5 + q12*sin(an)*q9;
    sides = 3 + (instance % 3);
    rad = 0.06 + 0.03*q1;
    ang = -q5*2 + instance;
    luz = equal(instance % 4, q11)*q16;
    """ + color("border_", "(instance + q4) % 3") + color("", "(instance + q4) % 3") + """
    border_a = 0.35 + 0.4*q7 + 0.6*luz;
    a = 0.6*luz; a2 = 0;
    """))
    p.figuras.append(Figura(lados=40, rad=0.02, a=0.0, a2=0.0, borde_a=0.5, por_cuadro="""
    rad = 0.4 + 0.08*q1;
    """ + color("border_", "(q4 + 1) % 3") + """
    border_a = 0.08 + 0.25*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = saturate(c*0.985 - 0.002);
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c = c*(0.95 + 0.4*q1) + GetBlur1(uv)*(0.35 + 0.5*q1);
""" + final(1.5) + "\n}"
    return p


PRESETS = [mandala, espiral, fractal, tunel, plasma, espirografo, interferencia, orbitas]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    pref = f"projectK - {GENERO} - "
    for f in os.listdir(CARPETA):
        if f.startswith(pref) and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for hacer in PRESETS:
        print(hacer().guardar(CARPETA))


if __name__ == "__main__":
    main()
