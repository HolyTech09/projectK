"""Genera los presets projectK de Grunge (grunge, post-grunge, sludge, rock alternativo de los 90).

Uso: python gen_grunge.py   -> regenera todo en presets_projectK/Grunge

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
remolinos, espirografos, plasma, moire, recursion). Nada figurativo: ni objetos, ni paisajes,
ni texto. El genero se nota solo en:
- la paleta: verde oliva, cafe oxido, gris y mostaza apagado (nada de neon ni blanco puro);
- el caracter del movimiento: sucio y pesado, inercia lenta, texturas rugosas (grano de ruido,
  bordes rotos) que hacen de "distorsion";
- el contraste calma-explosion: q12 es la CARGA (nivel sostenido de graves+medios). En las
  estrofas tranquilas la imagen es lisa, lenta y casi gris; cuando entra el coro distorsionado
  sube q12 y todo se ensucia, se satura hacia mostaza/oxido y se vuelve rugoso.
Capas de sincronia (caidas normalizadas por fps):
- graves (q1)   -> pulso de escala/zoom y brillo;
- medios (q2)   -> giro y torsion (guitarras);
- agudos (q3)   -> grano fino y chispas (platillos);
- q6 cuenta golpes de bajo, q7 envolvente del ultimo golpe, q12 carga, q13 explosion (sube de
  golpe cuando la carga salta: entrada del coro).

Las 8 tecnicas:
  1. Estatica Espesa     - plasma de dominio deformado por textura de ruido, con grano rugoso.
  2. Espiral Oxidada     - tunel de feedback en espiral alimentado por un anillo dentado.
  3. Caleido de Ceniza   - feedback liquido doblado en caleidoscopio de 7 pliegues.
  4. Moire Turbio        - dos rejillas de lineas casi paralelas que baten en franjas de moire.
  5. Recursion Sucia     - sistema de funciones iteradas de dos mapas (espiral fractal) en el warp.
  6. Trazo Gastado       - espirografo de dos hipotrocoides con eco de video volteado.
  7. Remolino de Lodo    - dos vortices contrarios que enroscan tres hilos de chispas.
  8. Espejo Desgarrado   - curvas en espejo Rorschach que se desgarran en franjas con el golpe.

Aspecto (igual que en Salsa): en shaders (uv - 0.5)/aspect.yx (coordenadas en alturas); en olas
un circulo de radio R va con R*q19 en los dos ejes; q18 estira en x para el formato ancho.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Grunge")
GENERO = "Grunge"
DOSPI = 6.2832


def ritmo(kb=0.84, km=0.88, kt=0.72, refr=0.18, umbral=1.22):
    """Bloque per_frame comun (grunge: caidas algo largas, golpes pesados).

    q1 graves, q2 medios, q3 agudos (con caida), q6 cuenta de golpes (0..239), q7 envolvente del
    ultimo golpe, q12 carga sostenida 0..1 (calma -> explosion), q13 explosion (salto de carga),
    q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de ancho. Variables: dt, golpe, tg.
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
    objc = min(max(bass_att + mid_att - 1.7, 0)*1.4 + 0.6*vb, 1);
    carga = carga + (objc - carga)*min(if(above(objc, carga), 0.08, 0.012)*dt, 1);
    lenta = lenta + (carga - lenta)*min(0.01*dt, 1);
    vx = max(vx*pow(0.97, dt), min(max(carga - lenta - 0.12, 0)*4, 1));
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg;
    q12 = carga; q13 = vx;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


def acota(var, periodo):
    """Corta un acumulador a un multiplo de su periodo visual (evita perdida de precision)."""
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


# Grano rugoso comun (la "distorsion"): ruido que cambia cada cuadro, mas fuerte con la carga.
GRANO = """
    float2 gn = uv_orig*texsize.xy*texsize_noise_lq.zw*0.5 + rand_frame.xy;
    float grano = tex2D(sampler_noise_lq, gn).x - 0.5;
"""


def final(ganancia=1.4, pulso=0.2):
    """Cierre del comp: grano con la carga, pulso de brillo con los graves, mapeo suave."""
    base = 1.0 - pulso*0.5
    return f"""    c *= 1.0 + grano*(0.15 + 0.5*q12 + 0.4*q3);
    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0);
    ret = 1.0 - exp(-max(c, 0.0)*{ganancia});"""


def nuevo(titulo):
    p = Preset(nombre=f"projectK - {GENERO} - {titulo}")
    p.base.update(wave_alpha=0.0)
    return p


# ---------------------------------------------------------------------------
def estatica_espesa():
    """Plasma de dominio deformado: una textura de ruido suave tuerce el espacio y unas ondas
    senoidales lo cruzan; en calma son vetas lisas gris oliva, con la carga la deformacion se
    vuelve rugosa y las crestas se encienden en mostaza. El bajo hincha el campo."""
    p = nuevo("Estatica Espesa")
    p.base.update(decay=0.9)
    p.frame = ritmo() + f"""
    fa = fa + (0.004 + 0.02*q2 + 0.02*q1)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 1.0;
    """
    p.comp = """shader_body
{
    float2 p = (uv - 0.5)/aspect.yx;
    p *= 1.0 - 0.12*q1;
    float2 n1 = float2(sin(p.y*2.3 + q4*0.9) + sin(p.x*1.7 - q4*0.6), cos(p.x*2.1 - q4*0.7) + sin(p.y*1.3 + q4));
    float2 w0 = p*2.4 + n1*(0.5 + 0.5*q12);
    float2 n2 = float2(sin(w0.y*6.0 + q4*1.7), sin(w0.x*5.5 - q4*1.3));
    float2 w = w0 + n2*(0.08 + 0.25*q12 + 0.2*q3);
    float f = sin(w.x*3.1 + q4) + sin(w.y*3.7 - q4*0.8) + sin(length(w)*4.0 - q4*1.4);
    float vena = 0.5 + 0.5*cos(f*2.6);
    float cresta = pow(vena, 6.0);
    float3 oliva = float3(0.26, 0.29, 0.12);
    float3 oxido = float3(0.42, 0.18, 0.07);
    float3 mostaza = float3(0.78, 0.6, 0.16);
    float3 c = lerp(oxido*0.6, oliva, vena);
    float gris = dot(c, float3(0.33, 0.34, 0.33));
    c = lerp(float3(gris, gris, gris)*1.1, c, 0.45 + 0.55*q12);
    c += mostaza*cresta*(0.5 + 0.8*q1 + 0.4*q12);
""" + GRANO + final(1.6) + "\n}"
    return p


def espiral_oxidada():
    """Tunel de feedback en espiral: un anillo dentado (la onda exagerada como filo roto) se
    enrosca hacia afuera; el bajo acelera la salida del tunel, los medios aprietan la espiral."""
    p = nuevo("Espiral Oxidada")
    p.base.update(decay=0.95)
    p.frame = ritmo() + f"""
    fl = fl + (0.008 + 0.03*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.025 + 0.07*q1 + 0.02*q12 - 0.02*rad;
    rot = (0.05 + 0.12*q2)*(1.1 - rad);
    """
    p.olas.append(Ola(samples=320, aditiva=True, grueso=True, smoothing=0.0, por_punto="""
    t = sample*6.2832;
    rr = 0.07 + 0.03*q1 + value1*(0.03 + 0.08*q12);
    x = 0.5 + rr*cos(t + q4)*q19;
    y = 0.5 + rr*sin(t + q4)*q19;
    r = 0.78; g = 0.38 + 0.25*q12; b = 0.1; a = 0.8;
    """))
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, puntos=True, por_punto="""
    t = sample*6.2832*3;
    rr = 0.16 + 0.1*sample;
    x = 0.5 + rr*cos(t - q4*1.3)*q19*q18;
    y = 0.5 + rr*sin(t - q4*1.3)*q19;
    r = 0.6; g = 0.62; b = 0.5; a = 0.2 + 0.7*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = dot(c, float3(0.33, 0.34, 0.33));
    c = lerp(c, l*float3(0.95, 0.8, 0.55), 0.06);
    ret = c*float3(0.985, 0.95, 0.9) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.25, 0.16, 0.06);
    c += float3(0.03, 0.03, 0.015);
""" + GRANO + final(1.4) + "\n}"
    return p


def caleido_de_ceniza():
    """Caleidoscopio de 7 pliegues sobre un feedback liquido: un lissajous gris y otro oliva
    se arremolinan y el comp los dobla; el centro del pliegue gira con los medios y el bajo
    abre el caleidoscopio."""
    p = nuevo("Caleido de Ceniza")
    p.base.update(decay=0.96)
    p.frame = ritmo() + f"""
    gi = gi + (0.002 + 0.015*q2)*dt;
    {acota("gi", DOSPI*10)}
    fa = fa + (0.006 + 0.02*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = gi; q5 = fa;
    zoom = 1.0;
    """
    p.pixel = """
    dx = 0.012*sin(y*8 + q5*1.3)*(0.7 + q12);
    dy = 0.012*cos(x*7 - q5)*(0.7 + q12);
    zoom = 1.006 + 0.03*q1;
    rot = 0.01 + 0.03*q2;
    """
    liss = """
    t = sample*6.2832;
    x = 0.5 + ({ax}*sin(t*{fx} + q5) + value1*0.04)*q19*q18;
    y = 0.5 + ({ay}*sin(t*{fy} - q5*0.7))*q19;
    r = {r}; g = {g}; b = {b}; a = 0.55 + 0.3*q1;
    """
    p.olas.append(Ola(samples=400, aditiva=True, grueso=True, smoothing=0.3,
                      por_punto=liss.format(ax="0.35", fx="3", ay="0.3", fy="2", r="0.6", g="0.6", b="0.55")))
    p.olas.append(Ola(samples=400, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto=liss.format(ax="0.22", fx="5", ay="0.38", fy="4", r="0.55", g="0.6", b="0.2")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.96, 0.93) - 0.007;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d)*(1.0 - 0.15*q1);
    float a = atan2(d.y, d.x) + q4;
    float seg = 0.8976;
    float a2 = frac(a/seg)*seg;
    a2 = abs(a2 - seg*0.5);
    float2 m = 0.5 + float2(cos(a2), sin(a2))*r*aspect.yx;
    float3 c = tex2D(sampler_main, m).xyz*1.2 + GetBlur1(m)*float3(0.4, 0.3, 0.12);
    float l = dot(c, float3(0.33, 0.34, 0.33));
    float3 tinte = lerp(float3(0.55, 0.56, 0.5), float3(0.85, 0.62, 0.22), saturate(q12*0.8 + q1*0.3));
    c = lerp(l*tinte*1.3, c, 0.35);
    c += float3(0.035, 0.035, 0.02);
""" + GRANO + final(1.5) + "\n}"
    return p


def moire_turbio():
    """Moire: dos rejillas de lineas finas casi paralelas cuyo angulo relativo se tuerce con los
    medios; donde baten aparecen franjas anchas oliva/oxido. Las lineas se rompen con ruido
    segun la carga y engrosan con el bajo; los agudos encienden puntos mostaza en los cruces."""
    p = nuevo("Moire Turbio")
    p.base.update(decay=0.85)
    p.frame = ritmo() + f"""
    fa = fa + (0.003 + 0.012*q2)*dt;
    {acota("fa", DOSPI*10)}
    fb = fb + (0.01 + 0.03*q1)*dt;
    {acota("fb", DOSPI*10)}
    q4 = fa; q5 = fb;
    q10 = 0.06 + 0.05*sin(fa*0.7) + 0.04*q2;
    zoom = 1.0;
    """
    p.comp = """shader_body
{
    float2 p = (uv - 0.5)/aspect.yx;
    p *= 1.0 - 0.1*q1;
    float2 n = tex2D(sampler_noise_lq, p*0.7 + float2(q5*0.05, 0.0)).xy - 0.5;
    float2 pr = p + n*(0.004 + 0.02*q12);
    float a1 = q4;
    float a2 = q4 + q10;
    float g1 = sin((pr.x*cos(a1) + pr.y*sin(a1))*90.0 + q5*3.0);
    float g2 = sin((pr.x*cos(a2) + pr.y*sin(a2))*96.0 - q5*2.0);
    float k = 3.0 - 1.5*min(q1, 1.0);
    float l1 = pow(abs(g1), k);
    float l2 = pow(abs(g2), k);
    float bate = l1*l2;
    float3 oliva = float3(0.42, 0.45, 0.17);
    float3 oxido = float3(0.55, 0.24, 0.09);
    float3 c = oliva*l1*0.5 + oxido*l2*0.5 + float3(0.8, 0.62, 0.2)*bate*(0.6 + 0.6*q3 + 0.4*q12);
    c += tex2D(sampler_main, uv).xyz*0.2;
""" + GRANO + final(1.5) + "\n}"
    return p


def recursion_sucia():
    """Recursion (sistema de funciones iteradas de dos mapas en el warp): cada cuadro la pantalla
    se copia girada y reducida en dos lugares, asi una cuerda dentada se vuelve una espiral
    fractal. La copia profunda se agrisa (ceniza) y la nueva es oxido; el bajo abre la escala
    y los medios cambian el angulo."""
    p = nuevo("Recursion Sucia")
    p.base.update(decay=1.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.002 + 0.012*q2)*dt;
    {acota("gi", DOSPI)}
    q4 = 0.55 + 0.25*sin(gi) + 0.1*q2;
    q5 = 1.35 - 0.15*q1;
    q10 = 0.16 + 0.05*sin(gi*1.7);
    zoom = 1.0;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, smoothing=0.1, por_punto="""
    u = sample*2 - 1;
    x = 0.5 + u*0.4*q19*q18;
    y = 0.5 + (value1*(0.05 + 0.08*q12) + 0.02*sin(u*9 + time))*q19;
    r = 0.8; g = 0.42 + 0.2*q1; b = 0.12; a = 0.9;
    """))
    p.warp = """shader_body
{
    float2 p = uv - 0.5;
    float ca = cos(q4);
    float sa = sin(q4);
    float2 d1 = (p - float2(q10, 0.0))*q5;
    float2 d2 = (p + float2(q10, 0.0))*q5;
    float2 u1 = 0.5 + float2(d1.x*ca - d1.y*sa, d1.x*sa + d1.y*ca);
    float2 u2 = 0.5 + float2(-d2.x*ca + d2.y*sa, -d2.x*sa - d2.y*ca);
    float m1 = step(abs(u1.x - 0.5), 0.49)*step(abs(u1.y - 0.5), 0.49);
    float m2 = step(abs(u2.x - 0.5), 0.49)*step(abs(u2.y - 0.5), 0.49);
    float3 c1 = tex2D(sampler_main, u1).xyz*m1;
    float3 c2 = tex2D(sampler_main, u2).xyz*m2;
    float3 c = max(c1, c2);
    float l = dot(c, float3(0.33, 0.34, 0.33));
    c = lerp(c, l*float3(0.75, 0.8, 0.55), 0.25);
    ret = c*0.995 - 0.002;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.8 + GetBlur1(uv)*1.2 + GetBlur2(uv)*float3(0.6, 0.45, 0.15);
    c += float3(0.03, 0.03, 0.015);
""" + GRANO + final(1.9) + "\n}"
    return p


def trazo_gastado():
    """Espirografo: dos hipotrocoides de numero de lazos no entero (mostaza y gris verdoso) que
    nunca cierran; el eco de video volteado los duplica en espejo vertical y el feedback corto
    los deja como trazos gastados. Cada ocho golpes cambian los lazos."""
    p = nuevo("Trazo Gastado")
    p.base.update(decay=0.85, echo_zoom=1.0, echo_alpha=0.35, echo_orient=2)
    p.frame = ritmo() + f"""
    k = int(cuenta/8) % 3;
    obj = if(equal(k,0), 3.3, if(equal(k,1), 4.6, 5.4));
    nk = nk + (obj - nk)*min(0.05*dt, 1);
    q10 = nk;
    fa = fa + (0.008 + 0.04*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 1.0 + 0.03*q1;
    rot = 0.004 + 0.01*q2;
    """
    hipo = """
    t = sample*6.2832*3;
    kk = q10 + {dk};
    dd = 0.9 + 0.25*sin(q4*0.4) + 0.2*q12;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t) - dd*sin(t*kk + q4*{s});
    sc = (0.36 + 0.07*q1 + 0.015*value1)/(1 + dd);
    x = 0.5 + px*sc*q19*q18*1.4;
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g}; b = {b}; a = 0.32 + 0.2*q1;
    """
    p.olas.append(Ola(samples=500, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=hipo.format(dk="0", s="1", r="0.85", g="0.66", b="0.2")))
    p.olas.append(Ola(samples=500, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=hipo.format(dk="1.5", s="-1.3", r="0.5", g="0.56", b="0.45")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.93, 0.9, 0.84) - 0.012;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*0.9 + GetBlur1(uv)*0.2 + GetBlur3(uv)*float3(0.15, 0.1, 0.03);
    c += float3(0.035, 0.03, 0.015);
""" + GRANO + final(1.3) + "\n}"
    return p


def remolino_de_lodo():
    """Dos vortices que giran en sentidos contrarios y deambulan lento; arrastran tres hilos de
    chispas (sembrados a lo ancho) en espirales espesas que se mezclan como barro. El bajo aprieta los
    vortices, la carga los acelera y los agudos encienden mas los hilos."""
    p = nuevo("Remolino de Lodo")
    p.base.update(decay=1.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.002 + 0.01*q2)*dt;
    {acota("orb", DOSPI)}
    q10 = 0.5 + 0.2*cos(orb)*q8;   q11 = 0.5 + 0.12*sin(orb*1.3)*q9;
    q14 = 0.5 - 0.2*cos(orb)*q8;   q15 = 0.5 - 0.12*sin(orb*1.3)*q9;
    q16 = 0.003 + 0.004*q1 + 0.003*q12;
    zoom = 1.0;
    """
    p.pixel = """
    ax = x - q10; ay = y - q11; d1 = ax*ax + ay*ay + 0.008;
    bx = x - q14; by = y - q15; d2 = bx*bx + by*by + 0.008;
    dx = q16*(-ay/d1 + by/d2);
    dy = q16*(ax/d1 - bx/d2);
    zoom = 1.002 + 0.02*q1;
    """
    p.olas.append(Ola(samples=600, aditiva=True, grueso=True, puntos=True, por_punto="""
    k = int(sample*3);
    u = sample*3 - k;
    x = 0.04 + u*0.92;
    y = 0.5 + (k - 1)*0.17*q9 + (0.05*sin(u*11 + q10*20) + value1*0.04)*q9;
    r = if(equal(k,0), 0.85, if(equal(k,1), 0.6, 0.62));
    g = if(equal(k,0), 0.66, if(equal(k,1), 0.62, 0.3));
    b = if(equal(k,0), 0.2, if(equal(k,1), 0.5, 0.1));
    a = 0.55 + 0.45*min(q1 + q3, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float3 b = GetBlur1(uv);
    c = lerp(c, b, 0.08);
    ret = c*float3(0.995, 0.99, 0.98) - 0.0015;
}"""
    p.comp = """shader_body
{
    float3 c0 = tex2D(sampler_main, uv).xyz*1.4 + GetBlur1(uv)*0.5;
    float l = dot(c0, float3(0.33, 0.34, 0.33));
    float v = 0.5 + 0.5*sin(l*9.0 + q12*2.0);
    float3 c = c0*0.6 + lerp(float3(0.3, 0.32, 0.14), float3(0.5, 0.24, 0.1), v)*l*1.2;
    c += float3(0.8, 0.62, 0.2)*pow(saturate(l - 0.35), 2.0)*(1.0 + q1);
    c += float3(0.03, 0.03, 0.015);
""" + GRANO + final(1.5) + "\n}"
    return p


def espejo_desgarrado():
    """Rorschach desgarrado: curvas finas que se retuercen y se reflejan izquierda/derecha;
    cada golpe parte la imagen en franjas horizontales que se corren de lado (desgarro) y
    quedan en el feedback como bordes rotos. En calma el espejo es liso y gris."""
    p = nuevo("Espejo Desgarrado")
    p.base.update(decay=0.92)
    p.frame = ritmo() + f"""
    tor = tor + (0.005 + 0.04*q2)*dt;
    {acota("tor", DOSPI*10)}
    q4 = tor;
    q5 = q6*0.37;
    q10 = q7*(0.3 + 0.7*q12);
    zoom = 1.01 + 0.04*q1;
    """
    p.pixel = """
    dy = -0.003 - 0.004*q1;
    dx = 0.01*sin(y*7 + q4)*(x - 0.5);
    """
    curva = """
    t = sample*6.2832;
    u = sin(t*{a} + q4)*cos(t*{b} - q4*0.6);
    w = sin(t*{c} - q4*0.5) + 0.3*value1;
    s = 0.85 + 0.3*q1;
    x = 0.5 + u*0.6*q18*s*q19;
    y = 0.5 + w*0.33*s*q19;
    r = {r}; g = {g}; b = {bb}; a = 0.85;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=True, smoothing=0.3,
                      por_punto=curva.format(a="2", b="3", c="1", r="0.62", g="0.6", bb="0.5")))
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto=curva.format(a="3", b="1", c="2", r="0.8", g="0.45", bb="0.12")))
    p.warp = """shader_body
{
    float fr = floor(uv.y*14.0 + q5*3.0);
    float h = frac(sin(fr*12.9898 + q5*7.13)*43758.55) - 0.5;
    float2 u2 = uv + float2(h*0.05*q10, 0.0);
    float3 c = tex2D(sampler_main, u2).xyz;
    ret = c*float3(0.95, 0.93, 0.88) - 0.01;
}"""
    p.comp = """shader_body
{
    float2 m = float2(0.5 + abs(uv.x - 0.5), uv.y);
    float2 m2 = float2(0.5 - abs(uv.x - 0.5), uv.y);
    float3 c = max(tex2D(sampler_main, m).xyz, tex2D(sampler_main, m2).xyz);
    c += GetBlur1(m)*float3(0.3, 0.25, 0.1);
    float l = dot(c, float3(0.33, 0.34, 0.33));
    c = lerp(l*float3(0.85, 0.85, 0.78), c, 0.4 + 0.6*q12);
    c += float3(0.03, 0.03, 0.015);
""" + GRANO + final(1.4) + "\n}"
    return p


PRESETS = [estatica_espesa, espiral_oxidada, caleido_de_ceniza, moire_turbio,
           recursion_sucia, trazo_gastado, remolino_de_lodo, espejo_desgarrado]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
