"""Genera los presets projectK de Bachata (bachata tradicional, bachata urbana, bachata sensual).

Uso: python gen_bachata.py   -> regenera todo en presets_projectK/Bachata

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
remolinos, espirografos, plasma, moire, tuneles, recursion). Nada figurativo: ni objetos, ni
paisajes, ni texto. El genero se nota solo en:
- la paleta: rosa coral, rojo vino y dorado suave (nada de neon frio);
- el movimiento: un vaiven romantico, ondulante, de ida y vuelta (q10), con curvas que se enlazan
  y caidas mas lentas que en la salsa;
- el ritmo: el requinto (agudos, q3) dispara arpegios de chispas y brillos finos; el golpe del
  cuarto tiempo (cada cuatro golpes de bajo) da un pequeno salto (q7) de escala/fase.

Sincronia comun (ver ritmo()):
  q1 graves (pulso de escala/zoom/brillo), q2 medios (giro/forma), q3 agudos (destellos),
  q6 cuenta de golpes (0..239), q7 envolvente del salto del 4o tiempo, q10 vaiven (-1..1, avanza
  con los medios y se empuja en cada golpe), q11 fase del vaiven.

Tecnicas (una distinta por preset):
  1. Marea de Terciopelo  - campo de flujo liquido que arrastra una cinta ondulante; rampa de
                            color vino -> coral -> dorado segun la luz acumulada.
  2. Tunel de Coral       - tunel procedural (1/r, angulo) en el comp con anillos que se tuercen
                            de un lado a otro; el salto del 4o tiempo adelanta la profundidad.
  3. Caleido Vino         - feedback con remolino per_pixel doblado en 6 pliegues en el comp; el
                            espejo entero se mece con el vaiven.
  4. Plasma Ondulante     - plasma de dominio deformado (senos sobre senos) en bandas suaves con
                            isolineas doradas; feedback que se abre con el bajo.
  5. Arpegio de Chispas   - ocho chispas en brazos de espiral que se encienden en secuencia con el
                            requinto; el feedback en vortice las convierte en galaxia de estelas.
  6. Moire Enlazado       - interferencia de dos fuentes de anillos que se mecen en sentidos
                            opuestos y se cruzan.
  7. Recursion Dorada     - un poligono fino de borde se replica al infinito por zoom+giro de
                            feedback; el giro sigue el vaiven y el salto lo agranda.
  8. Lazos Enlazados      - dos nudos de lissajous (3:2 y 2:3) que se entrelazan con eco de video
                            en espejo vertical y brillo difuso.

Aspecto: en shaders se usa (uv - 0.5)/aspect.yx (coordenadas en alturas); en olas un circulo de
radio R va con R*q19 en los dos ejes; q18 estira en x para llenar el formato ancho; en figuras x
se escala por q8 e y por q9.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Bachata")
GENERO = "Bachata"
DOSPI = 6.2832


def ritmo(kb=0.86, km=0.90, kt=0.80, refr=0.20, umbral=1.20):
    """Bloque per_frame comun (bachata: caidas mas lentas, tempo medio).

    q1 graves, q2 medios, q3 agudos (lo que pasa por encima del nivel normal, con caida
    normalizada por fps), q6 contador de golpes (0..239), q7 salto del 4o tiempo,
    q10 vaiven (-1..1), q11 fase del vaiven, q8/q9 aspecto de figuras, q19 aspecto de olas,
    q18 factor de ancho. Variables: dt (60/fps), golpe, tg.
    """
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
    cuarto = golpe*equal(cuenta % 4, 0);
    vs = if(cuarto, 1, vs*pow(0.88, dt));
    fv = fv + (0.03 + 0.05*vm)*dt + golpe*0.25;
    fv = fv - int(fv/{DOSPI*10})*{DOSPI*10};
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vs;
    q10 = sin(fv); q11 = fv;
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
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1 + 0.5*q7, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def marea_de_terciopelo():
    """Campo de flujo liquido: una cinta ondulante se deja arrastrar por remolinos suaves que se
    mecen de un lado a otro; la luz acumulada se pinta vino -> coral -> dorado."""
    p = nuevo("Marea de Terciopelo")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.005 + 0.02*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q5 = 0.004 + 0.006*q1 + 0.003*q7;
    zoom = 1.0;
    """
    p.pixel = """
    a1 = x*5.0 + q4 + q10*0.8;
    b1 = y*4.0 - q4*0.6 + 0.8*sin(x*2.2 + q11*0.5);
    dx = q5*(sin(a1)*cos(b1) + 0.6*q10*cos(y*6 + q4));
    dy = q5*(-cos(a1)*sin(b1) + 0.4*sin(x*7 - q4*1.2));
    """
    p.olas.append(Ola(samples=320, aditiva=True, grueso=True, smoothing=0.4, por_punto="""
    u = sample*2 - 1;
    x = 0.5 + u*0.48*q18*q19*1.8;
    y = 0.5 + (0.18*sin(u*5 + q11*1.3)*(0.6 + 0.4*q10) + value1*0.06)*q19;
    r = 1; g = 0.45 + 0.3*q1; b = 0.35; a = 0.35 + 0.5*min(q1 + q7, 1);
    """))
    # requinto: puntos finos al azar
    p.olas.append(Ola(samples=160, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 1; g = 0.85; b = 0.55; a = min(q3*1.2, 1)*0.8;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.985, 0.972, 0.968) - 0.004;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = saturate(dot(c, float3(0.45, 0.35, 0.2))*1.3);
    float3 vino = float3(0.45, 0.03, 0.12);
    float3 coral = float3(1.0, 0.42, 0.38);
    float3 oro = float3(1.0, 0.82, 0.45);
    float3 col = lerp(vino, coral, saturate(l*2.0));
    col = lerp(col, oro, saturate(l*2.0 - 1.0));
    c = col*saturate(l*3.0) + GetBlur1(uv)*float3(0.3, 0.08, 0.08) + float3(0.03, 0.0, 0.01);
""" + final(1.4) + "\n}"
    return p


def tunel_de_coral():
    """Tunel procedural: anillos coral y vino que corren hacia el fondo y se tuercen con el vaiven;
    en el cuarto tiempo la profundidad da un pequeno salto adelante."""
    p = nuevo("Tunel de Coral")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    pr = pr + (0.012 + 0.03*q1 + 0.03*q2)*dt + golpe*equal(cuenta % 4, 0)*0.6;
    {acota("pr", DOSPI*10)}
    q4 = pr;
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.06 + 0.04*q1 + value1*0.03;
    x = 0.5 + rr*cos(t + q11)*q19;
    y = 0.5 + rr*sin(t + q11)*q19;
    r = 1; g = 0.8; b = 0.5; a = 0.3 + 0.5*q3;
    """))
    p.warp = """shader_body
{
    float2 d = uv - 0.5;
    float3 c = tex2D(sampler_main, 0.5 + d*0.96).xyz;
    ret = c*float3(0.92, 0.85, 0.85) - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d) + 0.04;
    float a = atan2(d.y, d.x);
    float z = 0.35/r + q4;
    float tw = a*2.0 + sin(z*1.5 + q11)*q10*1.2;
    float anillo = pow(abs(sin(z*4.0)), 6.0);
    float veta = 0.5 + 0.5*sin(tw*3.0 + z*2.0);
    float brillo = pow(abs(sin(tw*6.0 - z*3.0)), 20.0)*q3;
    float prof = saturate(r*2.2);
    float3 col = lerp(float3(0.5, 0.03, 0.14), float3(1.0, 0.45, 0.4), veta);
    float3 c = col*(0.12 + 0.75*anillo)*prof + float3(1.0, 0.85, 0.5)*brillo*prof*0.8;
    c += tex2D(sampler_main, uv).xyz*0.7;
""" + final(1.3) + "\n}"
    return p


def caleido_vino():
    """Feedback con remolino liquido doblado en 6 pliegues; el espejo entero se mece."""
    p = nuevo("Caleido Vino")
    p.base.update(decay=0.985, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.004 + 0.02*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    q5 = q10*0.5 + gi*0.3;
    zoom = 1.0;
    """
    p.pixel = """
    rot = 0.03*sin(rad*8 - q4*2)*(0.6 + q2) + 0.01*q10;
    zoom = 1.01 + 0.04*q1 + 0.02*q7 - 0.02*rad;
    dx = 0.003*sin(y*10 + q4);
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, smoothing=0.3, por_punto="""
    t = sample*6.2832;
    rr = 0.18 + 0.06*sin(t*3 + q4*2) + value1*0.05 + 0.05*q1;
    x = 0.5 + rr*cos(t*2 + q4)*q19;
    y = 0.5 + rr*sin(t*3 - q4)*q19;
    r = 1; g = 0.35 + 0.4*q3; b = 0.4; a = 1;
    """))
    p.olas.append(Ola(samples=120, aditiva=True, grueso=False, puntos=True, por_punto="""
    t = sample*6.2832;
    rr = 0.05 + sample*0.25;
    x = 0.5 + rr*cos(t*5 + q11)*q19;
    y = 0.5 + rr*sin(t*5 + q11)*q19;
    r = 1; g = 0.85; b = 0.5; a = min(q3*1.3, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.985, 0.93, 0.95) - 0.004;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x) + q5;
    float seg = 1.0472;
    float f = frac(a/seg + 100.0)*seg;
    a = abs(f - seg*0.5);
    float2 m = 0.5 + float2(cos(a), sin(a))*r*aspect.yx;
    float3 c = tex2D(sampler_main, m).xyz + GetBlur1(m)*float3(0.35, 0.08, 0.12);
    c = float3(c.r, c.g*0.75, c.b*0.8) + float3(0.03, 0.0, 0.012);
""" + final(1.1) + "\n}"
    return p


def plasma_ondulante():
    """Plasma de dominio deformado: grandes manchas suaves que ondulan y se enlazan, con isolineas
    doradas que brillan con el requinto; el bajo las dilata."""
    p = nuevo("Plasma Ondulante")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.008 + 0.03*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    q5 = 1.0 - 0.18*q1 - 0.1*q7;
    zoom = 1.0; rot = 0;
    """
    p.warp = """shader_body
{
    float2 d = uv - 0.5;
    float3 c = tex2D(sampler_main, 0.5 + d*0.99).xyz;
    ret = c*0.85 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx*q5*3.0;
    d.x += q10*0.4;
    float2 w = d + 0.6*sin(d.yx*1.7 + float2(q4, -q4*0.8));
    w += 0.4*sin(w.yx*2.3 - float2(q4*0.6, q11*0.5));
    float v = sin(w.x*1.4 + q4) + sin(w.y*1.6 - q4*0.7) + sin((w.x - w.y)*1.1 + q11*0.3);
    float s = 0.5 + 0.5*sin(v*1.3);
    float3 col = lerp(float3(0.35, 0.02, 0.1), float3(1.0, 0.4, 0.38), s);
    col = lerp(col, float3(1.0, 0.8, 0.5), saturate(s*2.0 - 1.3));
    float iso = pow(abs(sin(v*4.0)), 30.0);
    float3 c = col*0.55 + float3(1.0, 0.8, 0.45)*iso*(0.25 + 0.6*q3);
    c += tex2D(sampler_main, uv).xyz*0.3;
""" + final(1.3) + "\n}"
    return p


def arpegio_de_chispas():
    """Arpegio: ocho chispas en brazos de espiral que se encienden una tras otra con el requinto;
    el vortice de feedback las estira en una galaxia de estelas rosas y doradas."""
    p = nuevo("Arpegio de Chispas")
    p.base.update(decay=0.975, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    ar = ar + (0.08 + 0.5*q3)*dt;
    ar = ar - int(ar/8)*8;
    q4 = ar;
    gi = gi + (0.01 + 0.03*q2)*dt;
    {acota("gi", DOSPI*10)}
    q5 = gi;
    zoom = 1.0;
    """
    p.pixel = """
    rot = (0.03 + 0.04*q2)*(1.1 - rad)*(0.7 + 0.3*q10);
    zoom = 1.006 + 0.03*q1 + 0.02*q7 - 0.02*rad;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=True, puntos=False, smoothing=0.0, por_punto="""
    k = int(sample*8);
    u = sample*8 - k;
    an = k*0.7854 + q5 + u*1.6;
    rr = (0.03 + u*(0.3 + 0.12*on) + 0.04*q1)*q18;
    dist = abs(k - q4);
    on = max(0, 1 - min(dist, 8 - dist)*0.7);
    x = 0.5 + rr*cos(an)*q19;
    y = 0.5 + rr*sin(an)*q19*0.9;
    r = 1; g = 0.4 + 0.45*on; b = 0.35 + 0.15*on;
    a = (0.35 + 0.65*on*(0.5 + 0.5*min(q3 + q1*0.5, 1)))*(1 - u*0.6)*below(u, 0.97);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.985, 0.94, 0.94) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.5, 0.2, 0.18) + GetBlur2(uv)*float3(0.25, 0.04, 0.08);
    c += float3(0.03, 0.0, 0.012);
""" + final(1.5) + "\n}"
    return p


def moire_enlazado():
    """Moire: dos fuentes de anillos que se mecen en sentidos opuestos; donde se cruzan aparecen
    franjas que se enlazan y se deshacen. El bajo cambia la densidad de los anillos."""
    p = nuevo("Moire Enlazado")
    p.base.update(decay=0.85, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.02 + 0.08*q1 + 0.04*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    q5 = 0.35*q10;
    q12 = 0.12*cos(q11*0.7);
    q13 = 34.0 + 6.0*q1 + 4.0*q7;
    zoom = 1.0; rot = 0;
    """
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.8 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float2 c1 = float2(q5, q12);
    float2 c2 = float2(-q5, -q12);
    float r1 = length(d - c1);
    float r2 = length(d - c2);
    float a1 = sin(r1*q13 - q4);
    float a2 = sin(r2*q13 + q4*0.7);
    float m = a1*a2;
    float fr = 0.5 + 0.5*m;
    float lin = pow(abs(m), 6.0);
    float3 col = lerp(float3(0.4, 0.02, 0.12), float3(1.0, 0.42, 0.36), fr);
    float chispa = pow(saturate(1.0 - abs(a1 + a2)), 12.0)*q3;
    float3 c = col*(0.2 + 0.6*lin) + float3(1.0, 0.82, 0.5)*chispa*0.7;
    c *= 1.0 - saturate(length(d)*0.5);
    c += tex2D(sampler_main, uv).xyz*0.25;
""" + final(1.3) + "\n}"
    return p


def recursion_dorada():
    """Recursion: un poligono fino grande se replica hacia el centro al infinito por zoom (<1) y giro
    del feedback; el giro se mece con el vaiven (la espiral se enrosca y desenrosca) y el cuarto
    tiempo lo agranda y hunde mas rapido."""
    p = nuevo("Recursion Dorada")
    p.base.update(decay=0.985, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.01 + 0.04*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    zoom = 0.93 - 0.03*q1 - 0.04*q7;
    rot = 0.06*q10 + 0.02*q2;
    """
    p.figuras.append(Figura(lados=5, aditiva=True, borde_grueso=True, a=0.0, a2=0.0,
                            borde_a=1.0, por_cuadro="""
    sides = 5 + int(q6/8) % 3;
    rad = 1.05 + 0.12*q1 + 0.12*q7;
    ang = q4;
    x = 0.5; y = 0.5;
    border_r = 1; border_g = 0.7 + 0.2*q3; border_b = 0.4;
    border_a = 0.6 + 0.4*min(q1 + q7, 1);
    """))
    p.figuras.append(Figura(lados=4, aditiva=True, instancias=6, rad=0.012, a=1.0, a2=0.0, por_cuadro="""
    an = instance*1.0472 + q11;
    rr = 0.36 + 0.05*q1;
    x = 0.5 + rr*cos(an)*q8;
    y = 0.5 + rr*sin(an)*q9;
    rad = 0.006 + 0.012*q3;
    r = 1; g = 0.5; b = 0.45; a = 0.3 + 0.7*q3;
    r2 = 1; g2 = 0.2; b2 = 0.3; a2 = 0;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.975, 0.9, 0.91) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.15, 0.05, 0.05);
    c += float3(0.03, 0.0, 0.01);
""" + final(1.4) + "\n}"
    return p


def lazos_enlazados():
    """Dos nudos de lissajous (3:2 y 2:3) que se entrelazan; eco de video en espejo vertical y
    brillo difuso. Los medios tuercen la fase de los nudos; el bajo los infla."""
    p = nuevo("Lazos Enlazados")
    p.base.update(decay=0.93, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.35, echo_orient=2)
    p.frame = ritmo() + f"""
    fa = fa + (0.008 + 0.04*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 1.008 + 0.03*q1 + 0.02*q7;
    rot = 0.006*q10;
    """
    p.pixel = "dx = 0.003*q10*cos(y*6.2832);"
    lazo = """
    t = sample*6.2832;
    s = (0.36 + 0.06*q1 + 0.04*q7 + 0.02*value1);
    x = 0.5 + sin(t*{a} + q4{fa})*s*q19*q18*1.3;
    y = 0.5 + sin(t*{b} + q4*{fb} + q11*0.3)*s*q19;
    r = {r}; g = {g} + 0.25*q3; b = {bb}; a = 0.75;
    """
    p.olas.append(Ola(samples=500, aditiva=True, grueso=True, smoothing=0.2,
                      por_punto=lazo.format(a="3", b="2", fa="", fb="0.5", r="1", g="0.38", bb="0.36")))
    p.olas.append(Ola(samples=500, aditiva=True, grueso=False, smoothing=0.2,
                      por_punto=lazo.format(a="2", b="3", fa="*-0.8", fb="-0.6", r="1", g="0.78", bb="0.45")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.96, 0.88, 0.9) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.35, 0.12, 0.12) + GetBlur3(uv)*float3(0.2, 0.03, 0.07);
    c += float3(0.035, 0.0, 0.012);
""" + final(1.3) + "\n}"
    return p


PRESETS = [marea_de_terciopelo, tunel_de_coral, caleido_vino, plasma_ondulante,
           arpegio_de_chispas, moire_enlazado, recursion_dorada, lazos_enlazados]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
