"""Genera los presets projectK de Vaporwave (vaporwave, future funk lento, chillwave, synthwave lento).

Uso: python gen_vaporwave.py   -> regenera todo en presets_projectK/Vaporwave

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
plasma, moire, tuneles, recursion). Nada figurativo: ni objetos, ni paisajes, ni rejillas de
suelo, ni soles, ni texto. El genero se nota solo en:
- la paleta: rosa pastel, cian, lila y verde menta, saturada pero suave (nunca blanco quemado);
- el movimiento: lento, en camara lenta, con derivas largas;
- glitches suaves tipo cinta: canales de color desfasados, bandas horizontales que se corren un
  poco, y repeticiones de la misma forma retrasadas en el tiempo (eco desfasado).

Las ocho tecnicas:
  1. Eco Cromatico         - lissajous con feedback; el warp corre rojo y azul en sentidos
                             opuestos: la estela se abre en fantasmas de color (aberracion).
  2. Plasma de Cinta       - plasma de interferencia pastel cuyas bandas horizontales se
                             desplazan suavemente (glitch de cinta) con los agudos.
  3. Tunel Lila            - tunel procedural (1/r, angulo) en camara lenta con franjas en
                             espiral; los canales del tunel van desfasados en profundidad.
  4. Caleido Menta         - feedback liquido (remolino per_pixel) doblado en 6 pliegues cuyo
                             centro deambula.
  5. Moire Satinado        - dos rejillas de lineas finas casi paralelas que giran despacio:
                             franjas de moire anchas que respiran con el bajo.
  6. Recursion Rosa        - poligonos de contorno anidados al infinito por zoom+giro del
                             feedback con deriva de tono rosa -> lila -> cian.
  7. Espirografo Fantasma  - el mismo espirografo dibujado tres veces con retraso de fase
                             (repeticion desfasada) en rosa, cian y menta.
  8. Vortice de Saten      - dos vortices que enroscan chispas en espirales; la intensidad se
                             pinta con una rampa pastel (lila -> rosa -> menta).

Sincronia (ver ritmo(); caidas mas largas que en generos rapidos, pero con golpe visible):
- graves (q1)  -> pulso de escala/zoom y brillo;
- medios (q2)  -> giro y forma;
- agudos (q3)  -> destellos finos y el corrimiento del glitch;
- q6 cuenta golpes de bajo, q7 envolvente del ultimo golpe.

Aspecto: en shaders (uv - 0.5)/aspect.yx (coordenadas en alturas); en olas un circulo de radio R
va con R*q19 en ambos ejes; en figuras x se escala por q8 e y por q9; q18 estira a lo ancho.
Notas: frac() no existe en ecuaciones (usar v - int(v)); en HLSL si. En el comp uv.y = 0 es
arriba. Lo dibujado en el comp no deja estela.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Vaporwave")
GENERO = "Vaporwave"
DOSPI = 6.2832


def ritmo(kb=0.86, km=0.90, kt=0.82, refr=0.25, umbral=1.2):
    """Bloque per_frame comun (vaporwave: tempo lento, caidas largas).

    q1 graves, q2 medios, q3 agudos (lo que pasa por encima del nivel normal, con caida),
    q6 contador de golpes de bajo (0..239), q7 envolvente del ultimo golpe contado,
    q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de ancho.
    Variables: dt (60/fps), golpe, tg.
    """
    return f"""
    dt = 60/max(fps, 15);
    eb = max(bass - max(1.05, bass_att*0.9), 0);
    em = max(mid - max(1.0, mid_att*0.9), 0);
    et = max(treb - max(1.0, treb_att*0.9), 0);
    vb = max(vb*pow({kb}, dt), min(eb*2.4, 1.2));
    vm = max(vm*pow({km}, dt), min(em*2.2, 1.2));
    vt = max(vt*pow({kt}, dt), min(et*2.2, 1.2));
    golpe = above(bass, max(1.2, bass_att*{umbral}))*above(time, tg + {refr});
    tg = if(golpe, time, tg);
    cuenta = cuenta + golpe;
    cuenta = cuenta - int(cuenta/240)*240;
    vg = if(golpe, 1, vg*pow({kb}, dt));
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


def final(ganancia=1.4, pulso=0.3):
    """Cierre del comp: pulso de brillo con los graves y mapeo suave que no quema."""
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


# paleta pastel ciclica (t en 0..1): rosa -> lila -> cian -> menta
PASTEL = "(float3(0.66, 0.70, 0.84) + float3(0.34, 0.28, 0.16)*cos(6.2832*({t} + float3(0.0, 0.33, 0.62))))"


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def eco_cromatico():
    """Dos lissajous lentos (rosa y cian) con feedback; el warp corre el rojo y el azul en
    sentidos opuestos, asi la estela se separa en fantasmas de color como cinta gastada."""
    p = nuevo("Eco Cromatico")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.004 + 0.02*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    q5 = 0.0012 + 0.0025*q1 + 0.0015*q3;
    zoom = 1.006 + 0.035*q1;
    rot = 0.003*sin(time*0.11) + 0.01*q2;
    """
    p.pixel = "dy = 0.0015*sin(x*5 + q4);"
    curva = """
    t = sample*6.2832;
    s = 0.85 + 0.3*q1 + 0.04*value1;
    x = 0.5 + 0.36*sin(t*{a} + q4)*s*q19*q18;
    y = 0.5 + 0.30*sin(t*{b} - q4*0.7)*s*q19;
    r = {r}; g = {g}; b = {bb}; a = 0.55 + 0.3*q1;
    """
    p.olas.append(Ola(samples=400, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto=curva.format(a="3", b="2", r="1", g="0.45", bb="0.75")))
    p.olas.append(Ola(samples=400, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto=curva.format(a="2", b="5", r="0.3", g="0.9", bb="1")))
    p.warp = """shader_body
{
    float2 o = float2(q5, q5*0.3);
    float cr = tex2D(sampler_main, uv + o).x;
    float cg = tex2D(sampler_main, uv).y;
    float cb = tex2D(sampler_main, uv - o).z;
    ret = float3(cr, cg, cb)*float3(0.94, 0.92, 0.95) - 0.01;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.2, 0.12, 0.25);
    c += float3(0.03, 0.015, 0.045);
""" + final(1.0) + "\n}"
    return p


def plasma_de_cinta():
    """Plasma de interferencia en pastel; bandas horizontales se corren de lado con suavidad
    (glitch de cinta) cuando suben los agudos, y el bajo empuja los anillos hacia afuera."""
    p = nuevo("Plasma de Cinta")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.005 + 0.025*q2)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.008 + 0.08*q1)*dt;
    {acota("fb", DOSPI*20)}
    gl = gl + 0.01*dt;
    {acota("gl", 100)}
    q4 = fa; q5 = fb; q10 = gl;
    q11 = 0.006 + 0.05*q3 + 0.02*q7;
    zoom = 1.0; rot = 0;
    """
    p.comp = """shader_body
{
    float fila = floor(uv.y*18.0 + q10*3.0);
    float h = frac(sin(fila*12.9898 + floor(q10*4.0)*7.233)*43758.5453);
    float corr = (h - 0.5)*q11*step(0.55, h);
    float2 d = (uv + float2(corr, 0.0) - 0.5)/aspect.yx;
    float r = length(d);
    float v = sin(d.x*4.0 + q4) + sin(d.y*5.0 - q4*0.7) + sin(r*9.0 - q5*1.5)
            + sin((d.x - d.y)*3.5 + q4*1.2);
    float t = v*0.18 + q4*0.05;
    float3 pal = """ + PASTEL.format(t="t") + """;
    float fino = pow(abs(sin(v*2.0)), 6.0);
    float3 c = pal*(0.22 + 0.35*fino*(0.7 + 0.8*q3));
    c *= 0.85 + 0.15*sin(uv.y*texsize.y*0.5);
    c += tex2D(sampler_main, uv).xyz*0.2;
""" + final(1.4, 0.4) + "\n}"
    return p


def tunel_lila():
    """Tunel procedural en camara lenta: franjas en espiral lila y rosa; el canal cian va
    retrasado en profundidad (repeticion desfasada). El bajo acelera el viaje y abre el centro."""
    p = nuevo("Tunel Lila")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + """
    viaje = viaje + (0.15 + 1.2*q1)/max(fps, 15);
    viaje = viaje - int(viaje/40)*40;
    q4 = viaje;
    tw = tw + (0.05 + 0.4*q2)/max(fps, 15);
    tw = tw - int(tw/62.83)*62.83;
    q5 = tw;
    q10 = 0.08*sin(time*0.13); q11 = 0.05*cos(time*0.17);
    q12 = 0.04 + 0.06*q7;
    """
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx - float2(q10, q11);
    float r = length(d) + 0.0001;
    float a = atan2(d.y, d.x);
    float z = 0.22/r + q4;
    float aa = a + q5 + z*0.5;
    float f1 = pow(abs(sin(z*3.14159 + aa*2.0)), 6.0);
    float f2 = pow(abs(sin((z - q12)*3.14159 + aa*2.0)), 6.0);
    float an = pow(abs(sin(z*6.2832)), 14.0);
    float vela = saturate(r*3.0 - 0.08);
    float3 c = float3(0.75, 0.4, 1.0)*f1*0.55 + float3(1.0, 0.45, 0.75)*an*(0.4 + 0.6*q3);
    c += float3(0.2, 0.85, 0.95)*f2*0.4;
    c *= vela*(0.8 + 0.6*q1);
    c += float3(0.05, 0.03, 0.08);
""" + final(1.3, 0.2) + "\n}"
    return p


def caleido_menta():
    """Feedback liquido: un remolino per_pixel arrastra puntos de luz y el comp lo dobla en seis
    pliegues de caleidoscopio cuyo centro deambula despacio."""
    p = nuevo("Caleido Menta")
    p.base.update(decay=0.98, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.004 + 0.02*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    gi = gi + (0.002 + 0.01*q2)*dt;
    {acota("gi", DOSPI)}
    q5 = gi;
    q10 = 0.06*sin(time*0.09); q11 = 0.04*cos(time*0.12);
    zoom = 1.004 + 0.03*q1;
    """
    p.pixel = """
    dx = 0.004*sin(y*6 + q4) + 0.002*sin(rad*10 - q4*1.5);
    dy = 0.004*cos(x*5 - q4*0.8);
    rot = 0.01*sin(rad*4 - q4)*(0.6 + q2);
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, puntos=True, por_punto="""
    t = sample*6.2832;
    rr = 0.08 + 0.18*sample + value1*0.05;
    x = 0.5 + rr*cos(t*5 + q4)*q19*1.4;
    y = 0.5 + rr*sin(t*5 + q4)*q19;
    r = 1 - 0.5*sample; g = 0.5 + 0.5*sample; b = 0.85 - 0.1*sample; a = 0.3 + 0.5*q1;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.975, 0.97, 0.975) - 0.006;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx - float2(q10, q11);
    float r = length(d);
    float a = atan2(d.y, d.x) + q5;
    float seg = 1.0472;
    float m = abs(frac(a/seg) - 0.5)*seg;
    float2 p = float2(cos(m), sin(m))*r;
    float2 u = 0.5 + p*aspect.yx*0.9;
    float3 c = tex2D(sampler_main, u).xyz + GetBlur1(u)*float3(0.3, 0.45, 0.4);
    c = float3(c.r, c.g*0.85, c.b*0.95) + float3(0.04, 0.025, 0.045);
""" + final(1.5) + "\n}"
    return p


def moire_satinado():
    """Dos rejillas de lineas finas casi paralelas que giran despacio una contra otra; donde se
    cruzan salen franjas anchas de moire que respiran con el bajo y cambian de tono."""
    p = nuevo("Moire Satinado")
    p.base.update(decay=0.85, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    ga = ga + (0.0008 + 0.006*q2)*dt;
    {acota("ga", DOSPI*10)}
    q4 = ga;
    q5 = 0.06 + 0.03*sin(time*0.07) + 0.02*q2;
    q10 = 38 - 6*q1;
    hu = hu + 0.0008*dt;
    {acota("hu", 10)}
    q11 = hu;
    """
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float a1 = q4;
    float a2 = q4 + q5;
    float l1 = dot(d, float2(cos(a1), sin(a1)));
    float l2 = dot(d, float2(cos(a2), sin(a2)));
    float g1 = 0.5 + 0.5*sin(l1*q10*6.2832);
    float g2 = 0.5 + 0.5*sin(l2*q10*6.2832*1.02);
    float m = g1*g2;
    float ancho = 0.5 + 0.5*sin((l1 - l2)*q10*3.14159);
    float t = frac(ancho*0.4 + q11 + length(d)*0.3);
    float3 pal = """ + PASTEL.format(t="t") + """;
    float3 c = pal*(0.12 + 0.55*m*ancho) + float3(0.9, 1.0, 1.0)*pow(m, 6.0)*0.25*q3;
    c += tex2D(sampler_main, uv).xyz*0.15;
""" + final(1.4, 0.45) + "\n}"
    return p


def recursion_rosa():
    """Dos poligonos de contorno fino que giran; el feedback con zoom y giro los repite hacia
    afuera al infinito y el warp corre el tono de rosa a lila y cian en cada vuelta."""
    p = nuevo("Recursion Rosa")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.003 + 0.02*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    zoom = 1.035 + 0.05*q1;
    rot = 0.015 + 0.02*q2;
    ci = time*2.5 - int(time*2.5);
    q20 = min(below(ci, 0.18) + 0.6*q7*above(q7, 0.85), 1);
    """
    p.figuras.append(Figura(lados=5, rad=0.12, a=0.0, a2=0.0, borde_a=0.9, borde_grueso=True,
                            r=0, g=0, b=0, por_cuadro="""
    ang = q4;
    rad = 0.10 + 0.06*q1;
    border_r = 1; border_g = 0.5 + 0.2*q3; border_b = 0.8; border_a = (0.7 + 0.3*q1)*q20;
    """))
    p.figuras.append(Figura(lados=7, rad=0.06, a=0.0, a2=0.0, borde_a=0.8, borde_grueso=False,
                            r=0, g=0, b=0, por_cuadro="""
    ang = -q4*1.3;
    rad = 0.05 + 0.03*q1 + 0.02*q3;
    border_r = 0.4; border_g = 0.95; border_b = 1; border_a = (0.5 + 0.5*q3)*q20;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c = float3(c.r*0.93 + c.b*0.05, c.g*0.95 + c.r*0.03, c.b*0.94 + c.r*0.04);
    ret = c*0.975 - 0.003;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.6 + GetBlur2(uv)*float3(0.35, 0.2, 0.4);
    c += float3(0.035, 0.02, 0.05);
""" + final(1.8) + "\n}"
    return p


def espirografo_fantasma():
    """Un espirografo abierto dibujado tres veces con retraso de fase: rosa, cian y menta que se
    persiguen como copias desfasadas de la misma cinta; el bajo lo infla y los medios lo tuercen."""
    p = nuevo("Espirografo Fantasma")
    p.base.update(decay=0.93, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.005 + 0.03*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    q5 = 0.25 + 0.2*q2;
    zoom = 1.0 + 0.02*q1;
    rot = 0.002;
    """
    epi = """
    t = sample*6.2832*2;
    ph = q4 - {k}*q5;
    dd = 0.9 + 0.3*sin(ph*0.3);
    px = cos(t) + dd*cos(t*2.5 + ph);
    py = sin(t) - dd*sin(t*2.5 - ph);
    sc = (0.36 + 0.07*q1 + 0.01*value1)/(1 + dd);
    x = 0.5 + px*sc*1.6*q18*q19;
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g}; b = {b}; a = {al} + 0.25*q1;
    """
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(k="0", r="1", g="0.5", b="0.8", al="0.6")))
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(k="1", r="0.3", g="0.85", b="1", al="0.45")))
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(k="2", r="0.45", g="1", b="0.7", al="0.3")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.94, 0.97) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.3 + GetBlur3(uv)*float3(0.12, 0.08, 0.16);
    c += float3(0.025, 0.015, 0.04);
""" + final(1.2) + "\n}"
    return p


def vortice_de_saten():
    """Dos vortices que orbitan despacio y enroscan chispas en espirales; la luz acumulada se
    pinta con una rampa pastel (lila profundo -> rosa -> menta en los nucleos)."""
    p = nuevo("Vortice de Saten")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.002 + 0.01*q2)*dt;
    {acota("orb", DOSPI)}
    q4 = orb;
    q10 = 0.5 + 0.2*cos(orb)*q8;  q11 = 0.5 + 0.2*sin(orb)*q9;
    q12 = 0.5 - 0.2*cos(orb)*q8;  q13 = 0.5 - 0.2*sin(orb)*q9;
    q14 = 0.0035 + 0.006*q1 + 0.002*q2;
    zoom = 1.0;
    """
    p.pixel = """
    ax = x - q10; ay = y - q11; d1 = ax*ax + ay*ay + 0.008;
    bx = x - q12; by = y - q13; d2 = bx*bx + by*by + 0.008;
    dx = q14*(-ay/d1 - by/d2);
    dy = q14*(ax/d1 + bx/d2);
    zoom = 1.002 + 0.05*q1 - 0.01*rad;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, puntos=True, por_punto="""
    k = int(sample*7);
    u = sample*7 - k;
    an = k*0.8976 + q4*3;
    rr = 0.03 + u*0.45 + value1*0.02;
    x = 0.5 + rr*cos(an)*q19*1.7;
    y = 0.5 + rr*sin(an)*q19;
    r = 1; g = 0.8; b = 1;
    a = (0.2 + 0.8*min(q1 + q3*0.4, 1))*below(u, 0.97);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.972 - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.3;
    float l = saturate(dot(c, float3(0.33, 0.34, 0.33))*1.4);
    float3 col = lerp(float3(0.35, 0.2, 0.6), float3(1.0, 0.55, 0.8), saturate(l*2.0));
    col = lerp(col, float3(0.55, 1.0, 0.8), saturate(l*2.0 - 1.0));
    c = col*(0.12 + l*1.0) + float3(0.02, 0.01, 0.04);
""" + final(1.3, 0.6) + "\n}"
    return p


PRESETS = [eco_cromatico, plasma_de_cinta, tunel_lila, caleido_menta,
           moire_satinado, recursion_rosa, espirografo_fantasma, vortice_de_saten]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
