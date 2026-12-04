"""Genera los presets projectK de Punk (punk rock, hardcore, pop punk, post punk).

Uso: python gen_punk.py   -> regenera todo en presets_projectK/Punk

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
tuneles, moire, plasma, recursion). Nada figurativo: ni objetos, ni paisajes, ni texto.
El genero se nota solo en la paleta (rosa chillon, verde lima, amarillo sobre negro), en el
caracter del movimiento (rapido, crudo, cortes bruscos sin suavizar, trazos como garabatos) y en
como responde al ritmo: todo vibra en cada golpe (sacudida q7 que desplaza la imagen al azar).
- graves (q1)   -> pulso de escala/zoom y brillo;
- medios (q2)   -> giro y deformacion;
- agudos (q3)   -> chispa fina (crestas, puntos, detalle);
- q6 cuenta golpes de bajo; en cada golpe saltan fases/angulos SIN interpolar (corte seco);
- q7 envolvente del ultimo golpe (caida muy corta): sacudida y temblor.

Tecnicas (una por preset):
  1. Garabato Rabioso     - dos garabatos (lissajous con armonicos altos y onda) que saltan de
                            forma en cada golpe, con estela de feedback que tiembla.
  2. Corte en Seco        - caleidoscopio en el comp cuyo numero de pliegues y angulo cambian de
                            golpe; debajo un feedback en remolino alimentado por rayos.
  3. Pozo Chillon         - tunel procedural de distancia cuadrada (max |x|,|y|) con franjas
                            rosa/amarillo; cada golpe gira el tunel de un salto.
  4. Moire Estridente     - dos rejillas de lineas finas que se cruzan y generan moire; el bajo
                            las abre y cada golpe salta el angulo de una.
  5. Estatica Rasgada     - feedback desgarrado por franjas horizontales (ruido por banda) con
                            separacion de canales; semilla de oscilografo quebrado.
  6. Trazo Dentado        - espirografo de pocos puntos (poligono estrellado) cuyo salto de
                            vertices cambia en cada golpe; eco en espejo y giro que se invierte.
  7. Plasma Fosforo       - plasma posterizado en 4 tonos duros (negro, rosa, lima, amarillo) que
                            vibra con el bajo.
  8. Eco Frenetico        - recursion por zoom y giro de contornos poligonales finos; el sentido
                            del giro se invierte de golpe con cada bombo.

Aspecto (medido en el probador): en shaders se usa (uv - 0.5)/aspect.yx (coordenadas en alturas);
en olas un circulo de radio R va con R*q19 en los dos ejes; en figuras x se escala por q8 e y por q9.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Punk")
GENERO = "Punk"
DOSPI = 6.2832


def ritmo(kb=0.74, km=0.80, kt=0.68, refr=0.11, umbral=1.2):
    """Bloque per_frame comun (punk: caidas muy cortas, tempo alto).

    q1 graves, q2 medios, q3 agudos (lo que pasa por encima del nivel normal, con caida),
    q6 contador de golpes de bajo (0..239), q7 envolvente del ultimo golpe contado,
    q16/q17 sacudida (desplazamiento al azar que cae con q7),
    q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de ancho.
    Variables: dt (60/fps), golpe, tg, cuenta.
    """
    return f"""
    dt = 60/max(fps, 15);
    eb = max(bass - max(1.1, bass_att*0.9), 0);
    em = max(mid - max(1.0, mid_att*0.9), 0);
    et = max(treb - max(1.0, treb_att*0.9), 0);
    vb = max(vb*pow({kb}, dt), min(eb*2.3, 1.2));
    vm = max(vm*pow({km}, dt), min(em*2.2, 1.2));
    vt = max(vt*pow({kt}, dt), min(et*2.2, 1.2));
    golpe = above(bass, max(1.2, bass_att*{umbral}))*above(time, tg + {refr});
    tg = if(golpe, time, tg);
    cuenta = cuenta + golpe;
    cuenta = cuenta - int(cuenta/240)*240;
    vg = if(golpe, 1, vg*pow({kb}, dt));
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg;
    q16 = (rand(1000)*0.002 - 1)*q7;
    q17 = (rand(1000)*0.002 - 1)*q7;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


def salto(var, rango=628):
    """En cada golpe la variable toma un valor al azar 0..2pi sin interpolar (corte seco)."""
    return f"{var} = if(golpe, rand({rango})*0.01, {var});"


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
def garabato_rabioso():
    """Dos garabatos (curvas de lissajous con armonicos altos y la onda metida) que cambian de
    forma de golpe en cada bombo; la estela tiembla con la sacudida y se abre hacia afuera."""
    p = nuevo("Garabato Rabioso")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    {salto("fa")}
    {salto("fb")}
    gi = gi + (0.02 + 0.08*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = fa; q5 = fb; q10 = gi;
    zoom = 1.02 + 0.06*q1;
    rot = 0.01*sin(time*0.7) + 0.03*q2;
    dx = q16*0.012; dy = q17*0.012;
    """
    p.pixel = "zoom = zoom + 0.015*sin(ang*5 + q10)*rad;"
    gar = """
    t = sample*6.2832;
    u = sin(t*{a} + q4) + 0.45*sin(t*{c} + q10*1.3) + 0.25*sin(t*17 - q10*2);
    w = cos(t*{b} + q5) + 0.45*cos(t*{d} - q10) + 0.25*cos(t*13 + q10*1.7);
    s = 0.24 + 0.08*q1;
    x = 0.5 + (u*s*q18 + value1*0.06)*q19;
    y = 0.5 + (w*s*0.9 + value2*0.06)*q19;
    r = {r}; g = {g}; b = {bb}; a = 0.85;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=True, smoothing=0.0,
                      por_punto=gar.format(a="3", b="2", c="7", d="9", r="1", g="0.08", bb="0.55")))
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=gar.format(a="2", b="5", c="11", d="6", r="0.55", g="1", bb="0.05")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.94, 0.92, 0.88) - 0.012;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.3, 0.3, 0.12);
""" + final(1.3) + "\n}"
    return p


def corte_en_seco():
    """Caleidoscopio con cortes bruscos: el numero de pliegues (3..7) y el angulo saltan en cada
    golpe sin transicion. Debajo, un feedback en remolino alimentado por rayos rosa y lima."""
    p = nuevo("Corte en Seco")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    k = cuenta % 5;
    q10 = if(equal(k,0), 3, if(equal(k,1), 5, if(equal(k,2), 4, if(equal(k,3), 7, 6))));
    {salto("fa")}
    q11 = fa;
    gi = gi + (0.015 + 0.06*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.02 + 0.05*q1 - 0.02*rad;
    rot = (0.03 + 0.08*q2)*sin(rad*9 - q4*2);
    dx = 0.006*sin(y*23 + q4*3);
    dy = 0.006*cos(x*19 - q4*2);
    """
    p.olas.append(Ola(samples=360, aditiva=True, grueso=True, smoothing=0.0, por_punto="""
    t = sample*6.2832;
    u = sin(t*5 + q4) + 0.5*sin(t*13 - q4*2);
    w = cos(t*4 - q4*1.3) + 0.5*cos(t*11 + q4);
    s = 0.16 + 0.06*q1;
    x = 0.5 + (u*s + value1*0.05)*q19;
    y = 0.5 + (w*s + value2*0.05)*q19;
    r = 1; g = 0.06; b = 0.5; a = 0.9;
    """))
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, smoothing=0.0, por_punto="""
    t = sample*6.2832;
    rr = 0.3 + value1*0.12;
    x = 0.5 + rr*cos(t*3 + q4)*q19;
    y = 0.5 + rr*sin(t*2 - q4)*q19;
    r = 0.45; g = 1; b = 0.05; a = 0.7;
    """))
    p.olas.append(Ola(samples=128, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = 0.5 + (rand(1000)*0.001 - 0.5)*0.5*q19;
    y = 0.5 + (rand(1000)*0.001 - 0.5)*0.5*q19;
    r = 1; g = 0.95; b = 0.2; a = min(q3*1.5, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.96, 0.95, 0.9) - 0.01;
}"""
    p.comp = """shader_body
{
    float2 p = (uv - 0.5)/aspect.yx;
    float r = length(p);
    float a = atan2(p.y, p.x) + q11;
    float seg = 6.2832/q10;
    a = a - seg*floor(a/seg);
    a = abs(a - seg*0.5);
    float2 m = 0.5 + float2(cos(a), sin(a))*r*aspect.yx;
    float3 c = tex2D(sampler_main, m).xyz + GetBlur1(m)*float3(0.25, 0.2, 0.1);
""" + final(1.35) + "\n}"
    return p


def pozo_chillon():
    """Tunel procedural de distancia cuadrada: franjas rosa y amarillo que corren hacia el fondo;
    el bajo acelera la caida, cada golpe gira el tunel de un salto y lo sacude."""
    p = nuevo("Pozo Chillon")
    p.base.update(decay=0.85, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    av = av + (0.02 + 0.09*q1)*dt;
    {acota("av", 40)}
    q4 = av;
    {salto("fa")}
    q11 = fa*0.25;
    tw = tw + (0.004 + 0.02*q2)*dt;
    {acota("tw", DOSPI*10)}
    q12 = tw;
    zoom = 1.0;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=True, smoothing=0.0, por_punto="""
    t = sample*6.2832;
    rr = 0.06 + value1*0.08 + 0.03*q1;
    x = 0.5 + rr*cos(t)*q19;
    y = 0.5 + rr*sin(t)*q19;
    r = 0.6; g = 1; b = 0.1; a = 0.8;
    """))
    p.warp = """shader_body
{
    float2 d = uv - 0.5;
    float3 c = tex2D(sampler_main, 0.5 + d*0.96).xyz;
    ret = c*0.9 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 p = (uv - 0.5)/aspect.yx + float2(q16, q17)*0.02;
    float ca = cos(q11 + q12*0.2);
    float sa = sin(q11 + q12*0.2);
    p = float2(p.x*ca - p.y*sa, p.x*sa + p.y*ca);
    float m = max(abs(p.x), abs(p.y)) + 0.02*sin(p.x*20.0 + q12*3.0)*q2;
    float z = 0.55/(m + 0.01) + q4*2.0;
    float fr = frac(z);
    float banda = step(0.5, fr);
    float par = step(0.5, frac(z*0.5));
    float borde = pow(abs(sin(fr*3.1416)), 12.0);
    float3 col = lerp(float3(1.0, 0.08, 0.5), float3(1.0, 0.9, 0.1), par)*banda;
    col += float3(0.4, 1.0, 0.1)*(1.0 - banda)*borde*(0.3 + q3);
    float fondo = saturate(m*7.0);
    float3 c = col*fondo*(0.55 + 0.35*q1) + tex2D(sampler_main, uv).xyz*0.6;
""" + final(1.3) + "\n}"
    return p


def moire_estridente():
    """Moire de dos rejillas de lineas finas que se cruzan: los medios giran una, cada golpe
    hace saltar el angulo de la otra y el bajo cambia el paso, que hace correr las franjas."""
    p = nuevo("Moire Estridente")
    p.base.update(decay=0.8, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.003 + 0.02*q2)*dt;
    {acota("gi", DOSPI*10)}
    {salto("fa", 157)}
    q4 = gi; q11 = fa;
    q12 = 70 + 14*q1;
    de = de + (0.01 + 0.05*q1)*dt;
    {acota("de", DOSPI*10)}
    q13 = de;
    zoom = 1.0;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=False, smoothing=0.0, por_punto="""
    x = sample;
    y = 0.5 + value1*0.2;
    r = 1; g = 0.95; b = 0.2; a = 0.3 + 0.6*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.85 - 0.02;
}"""
    p.comp = """shader_body
{
    float2 p = (uv - 0.5)/aspect.yx + float2(q16, q17)*0.01;
    float2 d1 = float2(cos(q4), sin(q4));
    float2 d2 = float2(cos(q4 + 0.35 + q11), sin(q4 + 0.35 + q11));
    float l1 = step(0.55, sin(dot(p, d1)*q12 + q13));
    float l2 = step(0.55, sin(dot(p, d2)*q12*1.08 - q13*0.7));
    float r = length(p);
    float l3 = step(0.7, sin(r*q12*0.9 - q13*1.5));
    float3 c = float3(1.0, 0.06, 0.5)*l1*0.6 + float3(0.45, 1.0, 0.05)*l2*0.5;
    c += float3(1.0, 0.85, 0.1)*l1*l2*l3*(0.3 + 0.6*q3);
    c += tex2D(sampler_main, uv).xyz;
""" + final(1.2) + "\n}"
    return p


def estatica_rasgada():
    """Feedback desgarrado: la imagen previa se corta en franjas horizontales que se desplazan a
    lo loco con cada golpe (ruido por banda) y los canales se separan; la semilla es un
    oscilografo quebrado rosa y lima que cruza la pantalla."""
    p = nuevo("Estatica Rasgada")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    q12 = 12 + int(rand(30));
    q12 = if(golpe, q12, q12b);
    q12b = q12;
    {salto("fa")}
    q13 = fa*0.1;
    q14 = 0.004 + 0.07*q7 + 0.01*q2;
    gi = gi + (0.01 + 0.05*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    zoom = 1.0;
    """
    p.olas.append(Ola(samples=200, aditiva=True, grueso=True, smoothing=0.0, por_punto="""
    x = sample;
    y = 0.5 + value1*(0.25 + 0.2*q1) + 0.15*sin(sample*9 + q4);
    r = 1; g = 0.1; b = 0.55; a = 0.95;
    """))
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, smoothing=0.0, por_punto="""
    x = 0.5 + value2*(0.15 + 0.15*q1)*q19 + 0.3*sin(sample*7 - q4)*q19;
    y = sample;
    r = 0.5; g = 1; b = 0.05; a = 0.85;
    """))
    p.warp = """shader_body
{
    float banda = floor(uv.y*q12);
    float n = tex2D(sampler_noise_lq, float2(banda*0.037 + q13, q13*0.5)).x - 0.5;
    float2 u = uv + float2(n*q14, 0.0);
    float3 c = tex2D(sampler_main, u).xyz;
    ret = c*float3(0.93, 0.95, 0.9) - 0.012;
}"""
    p.comp = """shader_body
{
    float off = 0.004 + 0.012*q7;
    float3 c;
    c.r = tex2D(sampler_main, uv + float2(off, 0.0)).x;
    c.g = tex2D(sampler_main, uv).y;
    c.b = tex2D(sampler_main, uv - float2(off, 0.0)).z;
    c += GetBlur1(uv)*float3(0.3, 0.25, 0.15);
""" + final(1.35) + "\n}"
    return p


def trazo_dentado():
    """Espirografo crudo: un poligono estrellado de pocos puntos (lineas rectas, sin suavizado)
    cuyo salto de vertices cambia de golpe en cada bombo; eco de video en espejo y giro de la
    estela que se invierte en cada golpe."""
    p = nuevo("Trazo Dentado")
    p.base.update(decay=0.93, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.35, echo_orient=1)
    p.frame = ritmo() + f"""
    k = cuenta % 4;
    q10 = if(equal(k,0), 2.37, if(equal(k,1), 3.29, if(equal(k,2), 1.73, 2.83)));
    sg = if(golpe, if(above(sg, 0), -1, 1), if(equal(sg, 0), 1, sg));
    q11 = sg;
    fa = fa + (0.02 + 0.08*q2)*dt*sg;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    zoom = 1.01 + 0.05*q1;
    rot = 0.03*sg + 0.04*q2*sg;
    dx = q16*0.008; dy = q17*0.008;
    """
    p.pixel = "zoom = zoom - 0.02*rad;"
    est = """
    n = {n};
    t = int(sample*n*4)*6.2832*q10/n;
    rr = ({rad} + 0.08*q1 + value1*0.03)*(0.55 + 0.45*sin(t*0.37 + q4*0.5));
    x = 0.5 + rr*cos(t + q4*{s})*q19*q18;
    y = 0.5 + rr*sin(t + q4*{s})*q19;
    r = {r}; g = {g}; b = {b}; a = 0.8;
    """
    p.olas.append(Ola(samples=144, aditiva=True, grueso=True, smoothing=0.0,
                      por_punto=est.format(n="9", rad="0.25", s="1", r="1", g="0.9", b="0.1")))
    p.olas.append(Ola(samples=208, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=est.format(n="13", rad="0.36", s="-1.4", r="1", g="0.06", b="0.5")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.9, 0.92) - 0.01;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.2, 0.25, 0.1);
""" + final(1.2) + "\n}"
    return p


def plasma_fosforo():
    """Plasma posterizado: cuatro tonos duros (negro, rosa, lima, amarillo) sin degradado; el
    bajo comprime las bandas y sacude el campo, los medios lo tuercen, los agudos chispean en
    los bordes entre tonos."""
    p = nuevo("Plasma Fosforo")
    p.base.update(decay=0.8, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.015 + 0.05*q2)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.02 + 0.12*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    zoom = 1.0;
    """
    p.olas.append(Ola(samples=200, aditiva=True, grueso=True, smoothing=0.0, por_punto="""
    x = sample;
    y = 0.5 + value1*0.3;
    r = 1; g = 1; b = 1; a = 0.25*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.8 - 0.02;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx + float2(q16, q17)*0.015;
    float k = 1.0 + 0.4*q1;
    float v = sin(d.x*5.0*k + q4) + sin(d.y*7.0*k - q4*0.8 + d.x*3.0*q2)
            + sin(length(d)*11.0*k - q5) + sin((d.x - d.y)*4.0 + q5*0.6);
    float t = frac(v*0.35 + q4*0.1);
    float n = floor(t*4.0);
    float3 col = float3(0.0, 0.0, 0.0);
    col += float3(0.95, 0.05, 0.45)*step(0.5, n)*step(n, 1.5);
    col += float3(0.4, 0.9, 0.05)*step(1.5, n)*step(n, 2.5);
    col += float3(0.9, 0.8, 0.08)*step(2.5, n);
    float e = frac(t*4.0);
    float borde = step(0.94, e);
    col = col*0.55 + float3(1.0, 0.9, 0.5)*borde*(0.15 + 0.6*q3);
    float3 c = col*(0.75 + 0.35*q1) + tex2D(sampler_main, uv).xyz;
""" + final(1.2, 0.1) + "\n}"
    return p


def eco_frenetico():
    """Recursion por feedback: tres contornos poligonales finos que orbitan el centro se copian
    hacia afuera con zoom y giro, formando brazos de ecos anidados; el sentido del giro se
    invierte de golpe con cada bombo y el color salta entre rosa, lima y amarillo."""
    p = nuevo("Eco Frenetico")
    p.base.update(decay=0.96, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    sg = if(golpe, if(above(sg, 0), -1, 1), if(equal(sg, 0), 1, sg));
    q11 = sg;
    q12 = cuenta % 3;
    orb = orb + (0.02 + 0.06*q2)*dt*sg;
    {acota("orb", DOSPI*10)}
    q4 = orb;
    zoom = 1.045 + 0.06*q1;
    rot = (0.04 + 0.05*q2)*sg;
    dx = q16*0.006; dy = q17*0.006;
    """
    p.pixel = "zoom = zoom + 0.03*sin(ang*3 + q4)*rad;"
    poli = """
    k = (q12 + instance) % 3;
    r = if(equal(k,0), 1, if(equal(k,1), 0.45, 1));
    g = if(equal(k,0), 0.06, if(equal(k,1), 1, 0.9));
    b = if(equal(k,0), 0.5, if(equal(k,1), 0.05, 0.1));
    a = 0; a2 = 0;
    border_r = r; border_g = g; border_b = b;
    border_a = 0.7 + 0.3*q7;
    an = q4*{w} + instance*2.094;
    rad = {rad} + 0.05*q1;
    ang = -an*1.5 + q6*0.5;
    x = 0.5 + {d}*cos(an)*q8; y = 0.5 + {d}*sin(an)*q9;
    """
    p.figuras.append(Figura(lados=3, instancias=3, rad=0.08, a=0.0, a2=0.0, borde_a=1.0,
                            borde_grueso=True, por_cuadro=poli.format(rad="0.07", w="1", d="0.12")))
    p.figuras.append(Figura(lados=5, instancias=3, rad=0.05, a=0.0, a2=0.0, borde_a=1.0,
                            borde_grueso=False, por_cuadro=poli.format(rad="0.05", w="-1.6", d="0.22")))
    p.olas.append(Ola(samples=160, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = 0.5 + (rand(1000)*0.001 - 0.5)*0.3*q19;
    y = 0.5 + (rand(1000)*0.001 - 0.5)*0.3*q19;
    r = 1; g = 0.95; b = 0.3; a = min(q3*1.4, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.94, 0.92) - 0.01;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.3, 0.3, 0.15);
""" + final(1.4) + "\n}"
    return p


PRESETS = [garabato_rabioso, corte_en_seco, pozo_chillon, moire_estridente,
           estatica_rasgada, trazo_dentado, plasma_fosforo, eco_frenetico]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
