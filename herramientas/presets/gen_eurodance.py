"""Genera los presets projectK de Eurodance (eurodance de los 90, euro house, happy hardcore suave).

Uso: python gen_eurodance.py   -> regenera todo en presets_projectK/Eurodance

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
tuneles, moire, plasma, recursion). Nada figurativo: ni objetos, ni paisajes, ni texto.
El genero se nota solo en:
- la paleta: colores primarios saturados que ALTERNAN en cada golpe de bombo (azul rey ->
  amarillo -> rosa -> verde -> ...), como luces de antro noventero;
- el movimiento: euforico a ~140 BPM, giros rapidos que cambian de sentido cada 16 golpes;
- el ritmo: pulso CUADRADO y repetitivo (q11 = 1 durante la primera parte de cada golpe y 0
  despues: el zoom y el brillo saltan en escalon, no en curva suave).

Sincronia comun (ver ritmo()):
- graves (q1)  -> pulso de escala/zoom y brillo;
- medios (q2)  -> velocidad de giro y forma;
- agudos (q3)  -> destellos y detalle fino;
- q6 cuenta golpes, q7 envolvente del ultimo golpe, q11 pulso cuadrado, q10 sentido de giro,
  q20..q22 color actual de la paleta, q23 indice 0..3 del color, q4 angulo de giro rapido.

Las 8 tecnicas:
  1. Cuadratura Euforica   - superelipses (curvas casi cuadradas) que giran rapido, con estela y
                             espejo de cuatro pliegues en el comp.
  2. Tunel de Compas       - tunel procedural de seccion cuadrada (norma max) que avanza con el
                             bajo; cada anillo es un color primario distinto.
  3. Moire de Rejillas     - dos rejillas de lineas finas que giran en sentidos opuestos y crean
                             franjas de interferencia.
  4. Espirografo Giratorio - dos hipotrocoides que giran a toda velocidad con eco de video en
                             espejo y estelas que cambian de color en cada golpe.
  5. Recursion Cuadrada    - un marco que se encoge y gira por feedback (zoom < 1): marcos
                             anidados al infinito, uno por golpe y de color alternado.
  6. Plasma Primario       - plasma de senos posterizado en cuatro bandas planas de color, con
                             filetes oscuros; las bandas saltan un color en cada golpe.
  7. Remolino de Chispas   - chispas que un campo de remolinos enrosca en vetas; cada golpe
                             siembra chispas del siguiente color.
  8. Fractal Cuadruple     - sistema de funciones iteradas en el warp: cuatro copias giradas de
                             la pantalla en las esquinas de un cuadrado, cada una de un color.

Aspecto: en shaders se usa (uv - 0.5)/aspect.yx (coordenadas en alturas); en olas un circulo de
radio R va con R*q19 en los dos ejes; q18 estira en x lo que deba llenar el formato ancho.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Eurodance")
GENERO = "Eurodance"
DOSPI = 6.2832

# azul rey, amarillo, rosa, verde
PALETA = [(0.10, 0.22, 1.0), (1.0, 0.85, 0.05), (1.0, 0.22, 0.65), (0.15, 1.0, 0.30)]


def ritmo(kb=0.78, km=0.84, kt=0.72, refr=0.2, umbral=1.2):
    """Bloque per_frame comun (140 BPM: caidas rapidas, pulso cuadrado).

    q1 graves, q2 medios, q3 agudos (con caida normalizada por fps), q6 contador de golpes,
    q7 envolvente del ultimo golpe, q11 pulso cuadrado, q10 sentido de giro (cambia cada 16
    golpes, suavizado), q20..q22 color actual, q23 indice de color, q8/q9/q19/q18 aspecto.
    """
    def col(i):
        return (f"if(equal(k4,0),{PALETA[0][i]},if(equal(k4,1),{PALETA[1][i]},"
                f"if(equal(k4,2),{PALETA[2][i]},{PALETA[3][i]})))")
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
    cuenta = cuenta - int(cuenta/256)*256;
    vg = if(golpe, 1, vg*pow({kb}, dt));
    k4 = cuenta % 4;
    objs = if(below(cuenta % 32, 16), 1, -1);
    sent = sent + (objs - sent)*min(0.1*dt, 1);
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg;
    q11 = above(vg, 0.45);
    q10 = sent;
    q20 = {col(0)}; q21 = {col(1)}; q22 = {col(2)};
    q23 = k4;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


def acota(var, periodo):
    """Corta un acumulador a un multiplo de su periodo visual (evita perdida de precision)."""
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def giro(vel=0.03, km=0.08):
    """Angulo de giro rapido en q4 (medios aceleran, q10 da el sentido)."""
    return f"""
    gi = gi + ({vel} + {km}*q2 + 0.02*q11)*dt*q10;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    """


def pal_hlsl(i, out="pal"):
    """Lineas HLSL: color de la paleta para un indice flotante i (0..3)."""
    a, b, c, d = PALETA
    return f"""    float3 {out} = float3({a[0]}, {a[1]}, {a[2]});
    {out} = lerp({out}, float3({b[0]}, {b[1]}, {b[2]}), step(0.5, {i}));
    {out} = lerp({out}, float3({c[0]}, {c[1]}, {c[2]}), step(1.5, {i}));
    {out} = lerp({out}, float3({d[0]}, {d[1]}, {d[2]}), step(2.5, {i}));
"""


def final(ganancia=1.4, pulso=0.22):
    """Cierre del comp: pulso de brillo cuadrado + graves y mapeo suave que no quema."""
    base = 1.0 - pulso*0.6
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0) + {pulso*0.4:.3f}*q11;
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def cuadratura_euforica():
    p = nuevo("Cuadratura Euforica")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + giro(0.035, 0.1) + """
    zoom = 1.02 + 0.03*q11 + 0.04*q1;
    rot = 0.01*q10;
    """
    p.pixel = "zoom = zoom - 0.02*rad;"
    sup = """
    t = sample*6.2832;
    cs = cos(t); sn = sin(t);
    ux = sign(cs)*pow(abs(cs), 0.35);
    uy = sign(sn)*pow(abs(sn), 0.35);
    s = ({r0} + 0.07*q11 + 0.12*q1 + 0.02*value1)*q19;
    an = q4*{v} + {f};
    x = 0.5 + (ux*cos(an) - uy*sin(an))*s*q18*1.3;
    y = 0.5 + (ux*sin(an) + uy*cos(an))*s;
    r = {cr}; g = {cg}; b = {cb};
    a = 0.85;
    """
    p.olas.append(Ola(samples=400, aditiva=True, grueso=True, smoothing=0.0,
                      por_punto=sup.format(r0="0.22", v="1", f="0", cr="q20", cg="q21", cb="q22")))
    p.olas.append(Ola(samples=400, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=sup.format(r0="0.12", v="-1.6", f="0.785",
                                           cr="1", cg="0.9 + 0.1*q3", cb="0.6 + 0.4*q3")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.94, 0.97) - 0.012;
}"""
    p.comp = """shader_body
{
    float2 m = 0.5 + abs(uv - 0.5);
    float3 c = tex2D(sampler_main, m).xyz;
    c = max(c, tex2D(sampler_main, 1.0 - m).xyz);
    c += GetBlur1(m)*0.35 + GetBlur2(m)*float3(0.1, 0.06, 0.2);
""" + final(1.3, 0.4) + "\n}"
    return p


def tunel_de_compas():
    p = nuevo("Tunel de Compas")
    p.base.update(decay=0.85, wave_alpha=0.0)
    p.frame = ritmo() + giro(0.02, 0.06) + f"""
    av = av + (0.03 + 0.12*q1 + 0.05*q11)*dt;
    {acota("av", 400)}
    q5 = av;
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=128, aditiva=True, grueso=True, puntos=True, por_punto="""
    t = sample*6.2832;
    rr = (0.05 + 0.05*q3)*q19;
    x = 0.5 + rr*cos(t*3 + q4);
    y = 0.5 + rr*sin(t*2 - q4);
    r = 1; g = 1; b = 1; a = 0.3*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, 0.5 + (uv - 0.5)*0.97).xyz;
    ret = c*0.9 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float ca = cos(q4);
    float sa = sin(q4);
    float tw = length(d)*1.5*q10;
    float ct = cos(tw);
    float st = sin(tw);
    float2 e = float2(d.x*ca - d.y*sa, d.x*sa + d.y*ca);
    e = float2(e.x*ct - e.y*st, e.x*st + e.y*ct);
    float s = max(abs(e.x), abs(e.y));
    float z = 1.8/(s + 0.05) + q5;
    float f = frac(z);
    float k = floor(z);
    float i = floor(frac(k*0.25)*4.0 + 0.1);
""" + pal_hlsl("i") + """    float borde = smoothstep(0.0, 0.08, f)*(1.0 - smoothstep(0.88, 1.0, f));
    float brillo = (0.15 + 0.85*borde)*saturate(s*4.0);
    float3 c = pal*brillo*(0.3 + 0.35*q11 + 0.5*min(q1, 1.0));
    c += tex2D(sampler_main, uv).xyz*0.8;
""" + final(1.2, 0.1) + "\n}"
    return p


def moire_de_rejillas():
    p = nuevo("Moire de Rejillas")
    p.base.update(decay=0.8, wave_alpha=0.0)
    p.frame = ritmo() + giro(0.012, 0.03) + """
    q5 = 26 + 5*q1 + 3*q11;
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 1; g = 1; b = 1; a = 0.6*q3;
    """))
    p.warp = """shader_body
{
    ret = tex2D(sampler_main, uv).xyz*0.8 - 0.02;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float a1 = q4;
    float a2 = -q4*1.3 + 0.2;
    float2 p1 = float2(d.x*cos(a1) - d.y*sin(a1), d.x*sin(a1) + d.y*cos(a1));
    float2 p2 = float2(d.x*cos(a2) - d.y*sin(a2), d.x*sin(a2) + d.y*cos(a2))*1.07;
    float l1 = pow(abs(cos(p1.x*q5)), 6.0) + pow(abs(cos(p1.y*q5)), 6.0);
    float l2 = pow(abs(cos(p2.x*q5)), 6.0) + pow(abs(cos(p2.y*q5)), 6.0);
    float i = q23;
""" + pal_hlsl("i") + pal_hlsl("frac((i + 2.0)*0.25)*4.0 - 0.1", "pal2") + """    float cruce = saturate(l1*l2);
    float3 c = pal*l1*0.28 + pal2*l2*0.28 + float3(1.0, 0.5, 0.85)*cruce*0.5;
    c *= 0.6 + 0.4*saturate(1.2 - length(d));
    c += tex2D(sampler_main, uv).xyz;
""" + final(1.3) + "\n}"
    return p


def espirografo_giratorio():
    p = nuevo("Espirografo Giratorio")
    p.base.update(decay=0.93, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.45, echo_orient=1)
    p.frame = ritmo() + giro(0.05, 0.12) + f"""
    va = va + (0.006 + 0.02*q2)*dt;
    {acota("va", DOSPI*10)}
    q5 = va;
    zoom = 0.99 + 0.04*q1 + 0.02*q11;
    rot = 0.02*q10;
    """
    epi = """
    t = sample*6.2832*{vueltas};
    kk = {kk};
    dd = 0.7 + 0.25*sin(q5) + 0.2*q3;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t) - dd*sin(t*kk + q4*{s});
    sc = (0.27 + 0.1*q1 + 0.05*q11 + 0.015*value1)/(1 + dd);
    x = 0.5 + px*sc*q19*{ex};
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g}; b = {b}; a = 0.7;
    """
    p.olas.append(Ola(samples=380, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(vueltas="2", kk="3.5", s="1", ex="2.0*q18",
                                           r="q20", g="q21", b="q22")))
    p.olas.append(Ola(samples=380, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(vueltas="1", kk="-4", s="-1.4", ex="1.5*q18",
                                           r="1", g="0.9", b="0.95")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.95, 0.98) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.3 + GetBlur3(uv)*float3(0.05, 0.05, 0.15);
""" + final(1.4, 0.45) + "\n}"
    return p


def recursion_cuadrada():
    p = nuevo("Recursion Cuadrada")
    p.base.update(decay=0.985, wave_alpha=0.0)
    p.frame = ritmo() + """
    zoom = 0.955 - 0.03*q1 - 0.02*q11;
    rot = (0.04 + 0.08*q2)*q10;
    """
    p.figuras.append(Figura(lados=4, aditiva=True, borde_grueso=True, rad=0.6, a=0.0, a2=0.0,
                            borde_a=1.0, por_cuadro="""
    x = 0.5; y = 0.5;
    rad = 0.95 + 0.08*q1;
    ang = q6*0.3927;
    border_r = q20; border_g = q21; border_b = q22;
    border_a = 0.6 + 0.4*q11;
    """))
    p.figuras.append(Figura(lados=4, aditiva=True, borde_grueso=False, rad=0.5, a=0.0, a2=0.0,
                            borde_a=1.0, por_cuadro="""
    x = 0.5; y = 0.5;
    rad = 0.8;
    ang = -q6*0.3927 + 0.785;
    border_r = 1; border_g = 1; border_b = 1;
    border_a = 0.8*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.975 - 0.004;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.3 + GetBlur1(uv)*0.6 + GetBlur2(uv)*float3(0.08, 0.08, 0.2);
""" + final(1.6) + "\n}"
    return p


def plasma_primario():
    p = nuevo("Plasma Primario")
    p.base.update(decay=0.8, wave_alpha=0.0)
    p.frame = ritmo() + giro(0.01, 0.03) + f"""
    fb = fb + (0.012 + 0.06*q1 + 0.02*q11)*dt;
    {acota("fb", DOSPI*20)}
    q5 = fb;
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 1; g = 1; b = 1; a = 0.7*q3;
    """))
    p.warp = """shader_body
{
    ret = tex2D(sampler_main, uv).xyz*0.75 - 0.02;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float v = sin(d.x*5.0 + q5) + sin(d.y*6.0 - q5*0.7) + sin(length(d)*11.0 - q5*1.6)
            + sin((d.x - d.y)*4.0 + q4);
    float w = v*1.1 + q23;
    float f = frac(w*0.25)*4.0;
    float i = floor(f);
    float fr = frac(f);
""" + pal_hlsl("i") + """    float filete = smoothstep(0.0, 0.1, fr)*(1.0 - smoothstep(0.9, 1.0, fr));
    float3 c = pal*(0.3 + 0.25*filete + 0.25*q11 + 0.2*min(q1, 1.0));
    c += tex2D(sampler_main, uv).xyz;
""" + final(1.2, 0.1) + "\n}"
    return p


def remolino_de_chispas():
    p = nuevo("Remolino de Chispas")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.01 + 0.04*q2 + 0.02*q11)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q5 = 0.009 + 0.01*q1 + 0.005*q11;
    zoom = 1.0;
    """
    p.pixel = """
    a1 = x*5.0 + q4;
    b1 = y*4.0 - q4*0.8;
    dx = q5*(sin(a1)*cos(b1) + 0.4*cos(y*9 + q4*1.5));
    dy = q5*(-cos(a1)*sin(b1) + 0.4*sin(x*8 - q4*1.2));
    rot = 0.03*q10*(1 - rad);
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=True, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = q20; g = q21; b = q22;
    a = 0.5 + 0.5*min(q1 + 0.5*q11, 1);
    """))
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 1; g = 1; b = 1;
    a = 0.8*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.985 - 0.003;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.5 + GetBlur1(uv)*0.8;
""" + final(1.8) + "\n}"
    return p


def fractal_cuadruple():
    p = nuevo("Fractal Cuadruple")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + giro(0.015, 0.05) + f"""
    orb = orb + (0.004 + 0.015*q3)*dt;
    {acota("orb", DOSPI)}
    q5 = 2.05 - 0.2*q1 - 0.1*q11;
    dd = 0.25;
    q12 = dd*cos(orb);  q13 = dd*sin(orb);
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.1 + 0.05*q1 + 0.04*value1;
    x = 0.5 + rr*cos(t)*q19*2;
    y = 0.5 + rr*sin(t)*q19*2;
    r = 1; g = 1; b = 1; a = 1;
    """))
    p.warp = """shader_body
{
    float2 p = uv - 0.5;
    float ca = cos(q4);
    float sa = sin(q4);
    float2 o1 = float2(q12, q13);
    float2 o2 = float2(-q13, q12);
    float2 d1 = (p - o1)*q5;
    float2 d2 = (p - o2)*q5;
    float2 d3 = (p + o1)*q5;
    float2 d4 = (p + o2)*q5;
    float2 u1 = 0.5 + float2(d1.x*ca - d1.y*sa, d1.x*sa + d1.y*ca);
    float2 u2 = 0.5 + float2(d2.x*ca + d2.y*sa, -d2.x*sa + d2.y*ca);
    float2 u3 = 0.5 + float2(d3.x*ca - d3.y*sa, d3.x*sa + d3.y*ca);
    float2 u4 = 0.5 + float2(d4.x*ca + d4.y*sa, -d4.x*sa + d4.y*ca);
    float m1 = step(abs(u1.x - 0.5), 0.49)*step(abs(u1.y - 0.5), 0.49);
    float m2 = step(abs(u2.x - 0.5), 0.49)*step(abs(u2.y - 0.5), 0.49);
    float m3 = step(abs(u3.x - 0.5), 0.49)*step(abs(u3.y - 0.5), 0.49);
    float m4 = step(abs(u4.x - 0.5), 0.49)*step(abs(u4.y - 0.5), 0.49);
    float3 c = tex2D(sampler_main, u1).xyz*m1*float3(0.55, 0.65, 1.0);
    c = max(c, tex2D(sampler_main, u2).xyz*m2*float3(1.0, 0.95, 0.5));
    c = max(c, tex2D(sampler_main, u3).xyz*m3*float3(1.0, 0.6, 0.85));
    c = max(c, tex2D(sampler_main, u4).xyz*m4*float3(0.6, 1.0, 0.65));
    ret = c*0.99 - 0.003;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = dot(c, float3(0.33, 0.34, 0.33));
    float i = q23;
""" + pal_hlsl("i") + """    c = lerp(c, pal*l*1.6, 0.35)*1.4 + GetBlur1(uv)*0.9 + GetBlur2(uv)*pal*0.5;
""" + final(2.0) + "\n}"
    return p


PRESETS = [cuadratura_euforica, tunel_de_compas, moire_de_rejillas, espirografo_giratorio,
           recursion_cuadrada, plasma_primario, remolino_de_chispas, fractal_cuadruple]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
