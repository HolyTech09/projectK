"""Genera los presets projectK de Indie (indie rock, indie pop, bedroom pop, jangle).

Uso: python gen_indie.py   -> regenera todo en presets_projectK/Indie

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
remolinos, espirografos, plasma, moire, recursion). Nada figurativo: ni objetos, ni paisajes,
ni texto. El genero se nota solo en:
- la paleta: mostaza, verde azulado, rosa viejo y crema (luminosa, calida, nunca neon);
- el caracter del movimiento: alegre e imperfecto, "hecho en casa". Todo lleva un tambaleo
  (suma de senos de periodos no multiplos, q16/q17) que descentra un poco centros, ejes y
  trazos, para que nada quede perfectamente simetrico ni mecanico;
- la respuesta al ritmo:
  - graves (q1)  -> pulso de escala/zoom y brillo (bateria sencilla, golpes redondos);
  - medios (q2)  -> giro y forma (voz, bajo melodico);
  - agudos (q3)  -> destellos finos y brillo de las crestas (guitarras brillantes, rasgueo);
  - q6 cuenta golpes de bajo; cada 4 golpes cambia el color dominante (acordes que rotan).

Las 8 tecnicas:
  1. Moire Casero          - interferencia de dos rejillas de lineas finas que giran desfasadas,
                             con centros que se tambalean.
  2. Caleidoscopio Torcido - feedback liquido doblado en 6 pliegues con el centro errante.
  3. Espirografo Imperfecto- epitrocoides no enteros con temblor de pulso a mano y estelas.
  4. Plasma Tibio          - plasma de senos suave por isolineas, mostaza/rosa/crema.
  5. Recursion Desigual    - poligonos de borde fino anidados al infinito (zoom + giro) con
                             cada capa un poco chueca.
  6. Remolino Mostaza      - campo de remolinos que arrastra chispas y realce contra desenfoque.
  7. Ecos Concentricos     - anillos de dos fuentes que se cruzan (interferencia) en el warp.
  8. Simetria Alegre       - lissajous en espejo de 4 cuadrantes con estela que respira.

Aspecto (medido en el probador): en shaders se usa (uv - 0.5)/aspect.yx (coordenadas en alturas);
en olas un circulo de radio R va con R*q19 en los dos ejes; en figuras x se escala por q8 e y por q9.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Indie")
GENERO = "Indie"
DOSPI = 6.2832

# Paleta: mostaza, verde azulado, rosa viejo, crema.
MOSTAZA = (0.88, 0.66, 0.16)
TEAL = (0.14, 0.58, 0.56)
ROSA = (0.82, 0.48, 0.54)
CREMA = (0.96, 0.90, 0.76)
PALETA = [MOSTAZA, TEAL, ROSA, CREMA]


def ritmo(kb=0.84, km=0.88, kt=0.76, refr=0.18, umbral=1.2):
    """Bloque per_frame comun (indie: tempo medio, caidas medianas).

    q1 graves, q2 medios, q3 agudos (lo que pasa por encima del nivel normal, con caida),
    q6 contador de golpes (0..239), q7 envolvente del ultimo golpe, q16/q17 tambaleo (-1..1),
    q20..q22 color dominante (cambia cada 4 golpes, con transicion suave),
    q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de ancho.
    Variables: dt (60/fps), golpe, tg.
    """
    tabla = []
    for k in range(3):
        partes = [f"equal(ac,{i})*{PALETA[i][k]}" for i in range(4)]
        tabla.append(" + ".join(partes))
    return f"""
    dt = 60/max(fps, 15);
    eb = max(bass - max(1.05, bass_att*0.9), 0);
    em = max(mid - max(1.0, mid_att*0.9), 0);
    et = max(treb - max(1.0, treb_att*0.9), 0);
    vb = max(vb*pow({kb}, dt), min(eb*2.2, 1.2));
    vm = max(vm*pow({km}, dt), min(em*2.2, 1.2));
    vt = max(vt*pow({kt}, dt), min(et*2.2, 1.2));
    golpe = above(bass, max(1.15, bass_att*{umbral}))*above(time, tg + {refr});
    tg = if(golpe, time, tg);
    cuenta = cuenta + golpe;
    cuenta = cuenta - int(cuenta/240)*240;
    vg = if(golpe, 1, vg*pow({kb}, dt));
    ac = int(cuenta/4) % 4;
    cr = cr + (({tabla[0]}) - cr)*min(0.06*dt, 1);
    cg = cg + (({tabla[1]}) - cg)*min(0.06*dt, 1);
    cb = cb + (({tabla[2]}) - cb)*min(0.06*dt, 1);
    q20 = cr; q21 = cg; q22 = cb;
    q16 = 0.55*sin(time*0.37) + 0.3*sin(time*0.91 + 1.3) + 0.15*sin(time*2.3 + q2);
    q17 = 0.55*cos(time*0.29 + 0.7) + 0.3*sin(time*0.83) + 0.15*cos(time*1.9 - q2);
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg;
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
def moire_casero():
    """Moire: dos rejillas de lineas finas, cada una con su centro tambaleante y su giro; donde
    se cruzan nacen franjas grandes que se mueven solas. El bajo aprieta las rejillas y los
    agudos encienden las crestas en crema."""
    p = nuevo("Moire Casero")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    ga = ga + (0.003 + 0.02*q2)*dt;
    {acota("ga", DOSPI*10)}
    gb = gb - (0.002 + 0.014*q2)*dt;
    {acota("gb", DOSPI*10)}
    q4 = ga; q5 = gb;
    q10 = 38.0 + 6.0*q1;
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=200, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.18 + 0.06*q1 + value1*0.06;
    x = 0.5 + (rr*cos(t + q4*2) + 0.08*q16)*q19*1.4*q18;
    y = 0.5 + (rr*sin(t*2 - q5) + 0.06*q17)*q19;
    r = 0.96; g = 0.9; b = 0.76; a = 0.2 + 0.6*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.93, 0.92, 0.9) - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float2 p1 = d - float2(0.12*q16, 0.08*q17);
    float2 p2 = d + float2(0.1*q17, 0.07*q16);
    float l1 = sin((p1.x*cos(q4) + p1.y*sin(q4))*q10);
    float l2 = sin(length(p2)*q10*0.9 - q5*3.0);
    float m = l1*l2;
    float franja = 0.5 + 0.5*sin(m*2.5 + q4);
    float fino = pow(abs(m), 6.0);
    float3 pal = lerp(float3(0.14, 0.58, 0.56), float3(0.88, 0.66, 0.16), franja);
    pal = lerp(pal, float3(0.82, 0.48, 0.54), saturate(0.5 + 0.5*sin(length(d)*3.0 - q4)));
    float3 c = pal*(0.16 + 0.45*franja*(0.6 + 0.6*q1)) + float3(0.96, 0.9, 0.76)*fino*(0.12 + 0.5*q3);
    c += tex2D(sampler_main, uv).xyz*0.6;
""" + final(1.3, 0.3) + "\n}"
    return p


def caleidoscopio_torcido():
    """Caleidoscopio de 6 pliegues sobre un feedback liquido; el centro del espejo deambula con
    el tambaleo y el bajo hace crecer la imagen hacia afuera."""
    p = nuevo("Caleidoscopio Torcido")
    p.base.update(decay=0.97, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.004 + 0.03*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    q10 = 0.05*q16; q11 = 0.04*q17;
    zoom = 1.01 + 0.05*q1;
    rot = 0.01 + 0.03*q2;
    """
    p.pixel = """
    rot = rot + 0.04*sin(rad*8 - q4*2)*(0.4 + q2);
    dx = 0.004*sin(y*10 + q4*1.3);
    dy = 0.004*cos(x*8 - q4);
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, smoothing=0.2, por_punto="""
    t = sample*6.2832;
    rr = 0.12 + 0.05*q1 + 0.05*sin(t*5 + q4) + value1*0.05;
    x = 0.5 + rr*cos(t*2 + q4)*q19*1.5 + 0.05*q16*q19;
    y = 0.5 + rr*sin(t*3 - q4)*q19;
    r = q20; g = q21; b = q22; a = 0.6 + 0.4*q1;
    """))
    p.olas.append(Ola(samples=120, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = 0.5 + (rand(1000)*0.001 - 0.5)*0.5;
    y = 0.5 + (rand(1000)*0.001 - 0.5)*0.4;
    r = 0.96; g = 0.9; b = 0.76; a = min(q3*1.2, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.965, 0.95, 0.94) - 0.006;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx - float2(q10, q11);
    float r = length(d);
    float a = atan2(d.y, d.x) + q4*0.3;
    float s = 1.0472;
    a = abs(a - s*floor(a/s) - s*0.5);
    float2 u = float2(cos(a), sin(a))*r*aspect.yx + 0.5;
    float3 c = tex2D(sampler_main, u).xyz + GetBlur1(u)*float3(0.3, 0.25, 0.2);
    c += float3(0.03, 0.025, 0.018);
""" + final(1.4) + "\n}"
    return p


def espirografo_imperfecto():
    """Dos epitrocoides de razon no entera que nunca cierran; cada punto tiembla un poco como
    trazo a mano alzada. Estelas que se abren despacio y un eco de video espejado."""
    p = nuevo("Espirografo Imperfecto")
    p.base.update(decay=0.93, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.3, echo_orient=1)
    p.frame = ritmo() + f"""
    fa = fa + (0.008 + 0.05*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    k = int(cuenta/8) % 3;
    obj = if(equal(k,0), 3.5, if(equal(k,1), 4.25, 5.5));
    nk = if(below(nk, 1), obj, nk + (obj - nk)*min(0.05*dt, 1));
    q10 = nk;
    zoom = 1.0 + 0.035*q1;
    rot = 0.006*q16 + 0.015*q2;
    """
    p.pixel = "zoom = zoom - 0.015*rad;"
    epi = """
    t = sample*6.2832*2;
    kk = q10 + {dk};
    dd = 0.9 + 0.25*sin(q4*0.4) + 0.2*q3;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t) - dd*sin(t*kk - q4*{s});
    tb = 0.012*sin(t*37 + time*3) + 0.006*q3*sin(t*91);
    sc = (0.36 + 0.06*q1 + 0.02*value1)/(1 + dd);
    x = 0.5 + ((px + tb*8)*sc*1.7*q18 + 0.06*q16)*q19;
    y = 0.5 + ((py + tb*8)*sc + 0.04*q17)*q19;
    r = {r}; g = {g}; b = {b}; a = 0.5 + 0.3*q1;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="1", dk="0", r="0.88", g="0.66", b="0.16")))
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="-1", dk="1.5", r="0.2", g="0.7", b="0.66")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.93, 0.95) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.3, 0.2, 0.22) + GetBlur3(uv)*0.1;
    c += float3(0.025, 0.02, 0.015);
""" + final(1.2) + "\n}"
    return p


def plasma_tibio():
    """Plasma de senos suave: bandas anchas de mostaza, rosa viejo y verde azulado separadas por
    isolineas crema; el bajo ensancha y aviva, los agudos afinan y encienden las isolineas."""
    p = nuevo("Plasma Tibio")
    p.base.update(decay=0.85, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.006 + 0.03*q2 + 0.02*q1)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 1.0 + 0.02*q1; rot = 0;
    """
    p.warp = """shader_body
{
    float2 d = uv - 0.5;
    float3 c = tex2D(sampler_main, 0.5 + d*0.99 + float2(0.002*q16, 0.002*q17)).xyz;
    ret = c*0.9 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float v = sin(d.x*3.0 + q4) + sin(d.y*4.0 - q4*0.7 + q16)
            + sin(length(d + float2(0.2*q16, 0.15*q17))*7.0 - q4*1.5)
            + sin((d.x - d.y)*5.0 + q4*0.6)*(0.6 + 0.6*q2);
    float s = 0.5 + 0.5*sin(v*1.3);
    float t = 0.5 + 0.5*cos(v*0.9 + q4*0.4);
    float3 pal = lerp(float3(0.88, 0.66, 0.16), float3(0.82, 0.48, 0.54), s);
    pal = lerp(pal, float3(0.14, 0.58, 0.56), t*t);
    float iso = pow(abs(sin(v*3.0)), 14.0 - 6.0*min(q3, 1.0));
    float3 c = pal*(0.32 + 0.35*min(q1, 1.0)) + float3(0.96, 0.9, 0.76)*iso*(0.15 + 0.45*q3);
    c += tex2D(sampler_main, uv).xyz*0.3;
""" + final(1.3, 0.25) + "\n}"
    p.olas.append(Ola(samples=240, aditiva=True, grueso=False, por_punto="""
    x = sample;
    y = 0.5 + value1*0.12 + 0.05*q17;
    r = 0.96; g = 0.9; b = 0.76; a = 0.15 + 0.5*q3;
    """))
    return p


def recursion_desigual():
    """Recursion: tres poligonos de borde fino (cuadrado, pentagono, triangulo) dibujados cada
    cuadro y llevados al infinito por un zoom con giro; cada capa queda un poco chueca porque el
    centro y el angulo se tambalean. El bajo acelera la caida hacia adentro."""
    p = nuevo("Recursion Desigual")
    p.base.update(decay=0.96, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    zoom = 1.035 + 0.06*q1;
    rot = 0.02 + 0.03*q2 + 0.01*q16;
    cx = 0.5 + 0.03*q16; cy = 0.5 + 0.03*q17;
    gi = gi + (0.006 + 0.03*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    """
    datos = [(4, "q20", "q21", "q22", "0.16", "0"), (5, "0.82", "0.48", "0.54", "0.12", "1.3"),
             (3, "0.14", "0.6", "0.58", "0.09", "2.6")]
    for lados, r, g, b, rad, off in datos:
        p.figuras.append(Figura(lados=lados, rad=float(rad), a=0.0, a2=0.0, borde_a=0.9,
                                borde_grueso=False, por_cuadro=f"""
    x = 0.5 + 0.02*q16*q8; y = 0.5 + 0.02*q17*q9;
    rad = {rad} + 0.04*q1 + 0.01*sin(time*1.7 + {off});
    ang = q4*{1 if lados != 5 else -1} + {off} + 0.08*q17;
    border_r = {r}; border_g = {g}; border_b = {b};
    border_a = 0.5 + 0.5*min(q1 + 0.3, 1);
    """))
    p.olas.append(Ola(samples=160, aditiva=True, grueso=False, puntos=True, por_punto="""
    t = sample*6.2832;
    rr = 0.2 + 0.05*value1;
    x = 0.5 + rr*cos(t*3 + q4)*q19*1.3;
    y = 0.5 + rr*sin(t*3 + q4)*q19;
    r = 0.96; g = 0.9; b = 0.76; a = min(q3*0.6, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.968, 0.958, 0.952) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.12, 0.1, 0.1);
    c += float3(0.02, 0.016, 0.012);
""" + final(1.4) + "\n}"
    return p


def remolino_mostaza():
    """Liquido: un campo de remolinos (sin/cos cruzados) arrastra chispas mostaza y rosas; un
    realce contra el desenfoque deja vetas que se reorganizan. El color pasa por la paleta con
    una rampa por intensidad (verde azulado en lo oscuro, mostaza y crema en lo claro)."""
    p = nuevo("Remolino Mostaza")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.006 + 0.03*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q11 = 1 + 2*min(q1, 1);
    zoom = 1.0 + 0.025*q1;
    """
    p.pixel = """
    dx = (0.005*sin(y*6.0 + q4*1.3) + 0.003*sin(rad*12 - q4*2))*q11;
    dy = (0.005*cos(x*7.0 - q4) + 0.003*cos(ang*3 + q4))*q11;
    rot = 0.02*sin(rad*5 - q4)*(0.5 + q2) + 0.01*q16;
    """
    p.olas.append(Ola(samples=220, aditiva=True, grueso=True, puntos=True, por_punto="""
    t = sample*6.2832;
    rr = 0.2 + 0.15*sin(t*3 + q4) + value1*0.1;
    x = 0.5 + (rr*cos(t*2 + q4) + 0.05*q16)*q19*1.6*q18;
    y = 0.5 + rr*sin(t*3 - q4)*q19;
    r = 1; g = 0.75; b = 0.3 + 0.4*q3; a = 0.2 + 0.6*q1;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float3 b = GetBlur2(uv);
    c += (c - b)*0.04;
    c = saturate(c);
    float2 n = uv_orig*texsize.xy*texsize_noise_lq.zw*0.5 + rand_frame.xy;
    c += (tex2D(sampler_noise_lq, n).xyz - 0.5)*0.02;
    float ola = 0.5 + 0.5*sin(uv.x*11.0 + q4*2.0)*sin(uv.y*8.0 - q4);
    c += float3(0.02, 0.016, 0.008)*ola*(0.6 + q1);
    ret = c*0.965 - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = saturate(dot(c, float3(0.4, 0.4, 0.2))*1.2);
    float3 col = lerp(float3(0.06, 0.24, 0.24), float3(0.14, 0.58, 0.56), saturate(l*3.0));
    col = lerp(col, float3(0.88, 0.66, 0.16), saturate(l*2.5 - 0.5));
    col = lerp(col, float3(0.96, 0.9, 0.76), saturate(l*3.0 - 2.1));
    float banda = pow(abs(sin(l*8.0 + q4)), 8.0);
    c = col + float3(0.82, 0.48, 0.54)*banda*l*0.6;
""" + final(1.3) + "\n}"
    return p


def ecos_concentricos():
    """Interferencia de dos fuentes de anillos que se tambalean; los anillos salen con el bajo,
    se cruzan y forman franjas tipo moire. Feedback con zoom leve que deja halos."""
    p = nuevo("Ecos Concentricos")
    p.base.update(decay=0.92, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fb = fb + (0.03 + 0.2*q1)*dt;
    {acota("fb", DOSPI*20)}
    fa = fa + (0.004 + 0.02*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa; q5 = fb;
    q10 = 0.35*cos(fa) + 0.06*q16; q11 = 0.12*sin(fa*1.3) + 0.05*q17;
    zoom = 1.0; rot = 0;
    """
    p.warp = """shader_body
{
    float2 d = uv - 0.5;
    float3 c = tex2D(sampler_main, 0.5 + d*0.98).xyz;
    ret = c*float3(0.9, 0.88, 0.88) - 0.012;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r1 = length(d - float2(q10, q11));
    float r2 = length(d + float2(q10, q11));
    float w1 = sin(r1*30.0 - q5*2.0);
    float w2 = sin(r2*30.0 - q5*2.0 + 1.0);
    float i = w1 + w2;
    float suma = 0.5 + 0.25*i;
    float fino = pow(saturate(abs(i)*0.5), 8.0);
    float3 pal = lerp(float3(0.14, 0.58, 0.56), float3(0.82, 0.48, 0.54), saturate(suma));
    pal = lerp(pal, float3(0.88, 0.66, 0.16), saturate(0.5 + 0.5*sin(q4 + r1*2.0)));
    float3 c = pal*(0.15 + 0.4*suma*(0.6 + 0.7*q1)) + float3(0.96, 0.9, 0.76)*fino*(0.1 + 0.5*q3);
    c += tex2D(sampler_main, uv).xyz*0.5;
""" + final(1.2, 0.3) + "\n}"
    p.olas.append(Ola(samples=200, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.05 + 0.1*q1 + value1*0.03;
    x = 0.5 + rr*cos(t)*q19;
    y = 0.5 + rr*sin(t)*q19;
    r = 0.96; g = 0.85; b = 0.5; a = 0.3 + 0.5*q1;
    """))
    return p


def simetria_alegre():
    """Lissajous 2:3 que se tuerce, dibujado en 4 copias espejo; el feedback hace zoom hacia
    afuera con giro que cabecea (tambaleo), y las estelas respiran con el bombo."""
    p = nuevo("Simetria Alegre")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.01 + 0.04*q2 + 0.02*q1)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 1.015 + 0.06*q1;
    rot = 0.015*q16 + 0.02*q2*sign(q17);
    """
    for i, (sx, sy) in enumerate(((1, 1), (-1, 1), (1, -1), (-1, -1))):
        c = PALETA[i]
        p.olas.append(Ola(samples=300, grueso=False, aditiva=True, smoothing=0.0, por_punto=f"""
    t = sample*6.28318;
    tor = 0.6*sin(q4*0.7) + 0.5*q2;
    px = sin(2*t + q4*0.5)*(0.3 + 0.08*q1) + 0.03*q16;
    py = sin(3*t + tor)*(0.2 + 0.06*q1) + 0.03*value1*q3 + 0.02*q17;
    x = 0.5 + {sx}*px*q19*q18*1.2;
    y = 0.5 + {sy}*py*q19*1.6;
    r = {c[0]}; g = {c[1]}; b = {c[2]};
    a = 0.4 + 0.4*q1;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.94, 0.93) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c += GetBlur1(uv)*(0.25 + 0.5*q1) + GetBlur2(uv)*float3(0.1, 0.12, 0.1);
    c += float3(0.025, 0.022, 0.016);
""" + final(1.4) + "\n}"
    return p


PRESETS = [moire_casero, caleidoscopio_torcido, espirografo_imperfecto, plasma_tibio,
           recursion_desigual, remolino_mostaza, ecos_concentricos, simetria_alegre]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
