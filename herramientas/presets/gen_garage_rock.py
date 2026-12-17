"""Genera los presets projectK de Garage Rock (garage de los 60, garage revival, fuzz, lo-fi crudo).

Uso: python gen_garage_rock.py   -> regenera todo en presets_projectK/Garage Rock

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
tuneles, moire, plasma, recursion). Nada figurativo: ni objetos, ni paisajes, ni texto.
El genero se nota solo en la paleta (rojo, negro y crema), en el caracter del movimiento (crudo y
saturado: el color se recorta como un fuzz, energia directa sin adornos) y en como responde al
ritmo: todo tiene una vibracion de amplificador (tremolo q15, oscilacion rapida cuya amplitud
sube con los medios) y cada golpe empuja la imagen de frente.
- graves (q1)   -> pulso de escala/zoom y brillo;
- medios (q2)   -> giro, deformacion y amplitud del tremolo;
- agudos (q3)   -> chispa fina (crestas, puntos, detalle);
- q6 cuenta golpes de bajo; q7 envolvente del ultimo golpe (empujon);
- q15 tremolo (vibracion de amplificador), siempre presente aunque sea leve.

Tecnicas (una por preset):
  1. Fuzz Recortado       - oscilografos gruesos con feedback que se estira hacia afuera; el comp
                            satura y recorta el color (curva de fuzz) en rojo y crema.
  2. Ondas Encontradas    - interferencia de dos focos de anillos que se mueven; el bajo acerca
                            los anillos y el tremolo hace vibrar los focos.
  3. Espiral de Valvula   - espirografo (hipotrocoide) cuyo cociente de radios cambia con cada
                            golpe, sobre un feedback en remolino que gira con los medios.
  4. Espejo Crudo         - caleidoscopio de 8 pliegues en el comp sobre un feedback de trazos
                            quebrados; el angulo vibra con el tremolo.
  5. Tunel Saturado       - tunel polar procedural con franjas rojas y crema que corren hacia el
                            fondo; el bajo acelera y ensancha las franjas.
  6. Plasma Quemado       - plasma suave pasado por una curva de saturacion dura (rojo->crema),
                            con vetas negras; el bajo lo contrae.
  7. Flujo Distorsionado  - campo de flujo per_pixel fractal (sumas de senos a varias escalas)
                            que arrastra semillas de puntos en estelas largas.
  8. Lissajous Estereo    - lissajous X-Y deformado por los canales izq y der, con eco de video en espejo y
                            estela que se encoge girando.

Aspecto (medido en el probador): en shaders se usa (uv - 0.5)/aspect.yx (coordenadas en alturas);
en olas un circulo de radio R va con R*q19 en los dos ejes; en figuras x se escala por q8 e y por q9.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402,F401

CARPETA = os.path.join(RAIZ, "presets_projectK", "Garage Rock")
GENERO = "Garage Rock"
DOSPI = 6.2832


def ritmo(kb=0.78, km=0.84, kt=0.72, refr=0.13, umbral=1.22):
    """Bloque per_frame comun (garage: caidas cortas, golpe directo).

    q1 graves, q2 medios, q3 agudos (lo que pasa por encima del nivel normal, con caida),
    q6 contador de golpes de bajo (0..239), q7 envolvente del ultimo golpe contado,
    q15 tremolo de amplificador (-1..1 escalado por los medios, nunca cero),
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
    tr = tr + 0.62*dt;
    tr = tr - int(tr/62.832)*62.832;
    q15 = sin(tr)*(0.25 + 0.75*min(vm + 0.3*mid_att, 1));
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
def fuzz_recortado():
    """Oscilografos gruesos rojo y crema; el feedback se estira hacia afuera con el bajo y el comp
    pasa el color por una curva de recorte (fuzz) que lo satura sin quemar."""
    p = nuevo("Fuzz Recortado")
    p.base.update(decay=0.94, wave_alpha=0.0)
    p.frame = ritmo() + """
    zoom = 1.025 + 0.07*q1;
    rot = 0.01*q15;
    """
    p.pixel = "zoom = zoom + 0.02*sin(y*18 + q15*3)*q2; dy = 0.003*q15*sin(x*9);"
    osc = """
    x = sample;
    v = value1*({amp} + 0.35*q1);
    v = v*1.8/(1 + abs(v*1.8));
    y = {y0} + v + 0.015*q15*sin(sample*40);
    r = {r}; g = {g}; b = {b}; a = 0.9;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, smoothing=0.2,
                      por_punto=osc.format(amp="0.35", y0="0.42", r="1", g="0.08", b="0.04")))
    p.olas.append(Ola(samples=300, aditiva=True, grueso=False, smoothing=0.2,
                      por_punto=osc.format(amp="0.25", y0="0.58", r="1", g="0.9", b="0.7")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.9, 0.86) - 0.01;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.5, 0.15, 0.08);
    float l = dot(c, float3(0.5, 0.35, 0.15));
    float s = l*3.0/(1.0 + l*3.0);
    float3 col = lerp(float3(0.75, 0.04, 0.03), float3(1.0, 0.9, 0.72), saturate(s*s*1.4));
    c = col*s*1.3;
""" + final(1.4) + "\n}"
    return p


def ondas_encontradas():
    """Interferencia de dos focos de anillos concentricos que orbitan; el producto de los dos
    patrones forma un moire que el bajo aprieta y el tremolo hace vibrar."""
    p = nuevo("Ondas Encontradas")
    p.base.update(decay=0.8, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.006 + 0.03*q2)*dt;
    {acota("gi", DOSPI*10)}
    fa = fa + (0.04 + 0.18*q1)*dt;
    {acota("fa", DOSPI*20)}
    q4 = gi; q5 = fa;
    q12 = 38 + 12*q1;
    zoom = 1.0;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=True, smoothing=0.3, por_punto="""
    t = sample*6.2832;
    rr = 0.08 + value1*0.06 + 0.05*q1;
    x = 0.5 + rr*cos(t)*q19;
    y = 0.5 + rr*sin(t)*q19;
    r = 1; g = 0.88; b = 0.7; a = 0.5 + 0.5*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.85 - 0.02;
}"""
    p.comp = """shader_body
{
    float2 p = (uv - 0.5)/aspect.yx;
    float2 f1 = float2(cos(q4), sin(q4*1.3))*0.35 + float2(q15*0.01, 0.0);
    float2 f2 = float2(cos(q4 + 3.1416), sin(q4*0.7 + 2.0))*0.35 - float2(0.0, q15*0.01);
    float a1 = sin(length(p - f1)*q12 - q5);
    float a2 = sin(length(p - f2)*q12 - q5*1.1);
    float m = a1*a2;
    float roj = smoothstep(0.1, 0.6, m);
    float cre = smoothstep(0.55, 0.95, a1 + a2 - 0.6);
    float3 c = float3(0.9, 0.06, 0.04)*roj*(0.6 + 0.4*q1) + float3(1.0, 0.88, 0.68)*cre*(0.35 + 0.5*q3);
    c += tex2D(sampler_main, uv).xyz*0.8;
""" + final(1.3) + "\n}"
    return p


def espiral_de_valvula():
    """Espirografo (hipotrocoide): el cociente de radios cambia en cada golpe y la curva se
    dibuja girando; el feedback la arrastra en un remolino que giran los medios."""
    p = nuevo("Espiral de Valvula")
    p.base.update(decay=0.97, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    k = cuenta % 4;
    q10 = if(equal(k,0), 3.0, if(equal(k,1), 5.0, if(equal(k,2), 7.0, 4.0)));
    nn = if(equal(nn, 0), 3, nn);
    nn = nn + (q10 - nn)*min(0.15*dt, 1);
    q11 = nn;
    gi = gi + (0.01 + 0.05*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    zoom = 0.99 + 0.04*q1;
    """
    p.pixel = """
    rot = (0.02 + 0.05*q2)*(1 - rad) + 0.004*q15;
    zoom = zoom + 0.01*sin(ang*3 + q4);
    """
    spi = """
    t = sample*6.2832*{vueltas};
    n = q11;
    u = (n - 1)*cos(t) + {h}*cos((n - 1)*t);
    w = (n - 1)*sin(t) - {h}*sin((n - 1)*t);
    s = ({s} + 0.05*q1)/(n - 1 + {h});
    ca = cos(q4*{w}); sa = sin(q4*{w});
    xx = u*ca - w*sa; yy = u*sa + w*ca;
    x = 0.5 + xx*s*q19;
    y = 0.5 + yy*s*q19;
    r = {r}; g = {g}; b = {b}; a = 1;
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=True, smoothing=0.0,
                      por_punto=spi.format(vueltas="1", h="1.6", s="0.36", w="1",
                                           r="1", g="0.1", b="0.05")))
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=spi.format(vueltas="1", h="0.7", s="0.22", w="-1.5",
                                           r="1", g="0.9", b="0.72")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.975, 0.93, 0.9) - 0.005;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.4 + GetBlur2(uv)*float3(0.8, 0.2, 0.1);
""" + final(1.6) + "\n}"
    return p


def espejo_crudo():
    """Caleidoscopio de ocho pliegues en el comp: abajo, un feedback de trazos quebrados (onda
    sin suavizar) que se abre con el bajo; el angulo del espejo vibra con el tremolo."""
    p = nuevo("Espejo Crudo")
    p.base.update(decay=0.93, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.008 + 0.04*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    q11 = gi*0.5 + 0.06*q15;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.03 + 0.06*q1 - 0.03*rad;
    rot = 0.03*sin(rad*7 - q4*2) + 0.02*q2;
    """
    p.olas.append(Ola(samples=180, aditiva=True, grueso=True, smoothing=0.0, por_punto="""
    t = sample;
    x = 0.5 + (t - 0.5)*0.6*q19*q18;
    y = 0.5 + value1*(0.2 + 0.2*q1) + 0.1*sin(t*11 + q4*3)*q19;
    r = 1; g = 0.08; b = 0.04; a = 0.9;
    """))
    p.olas.append(Ola(samples=140, aditiva=True, grueso=False, smoothing=0.0, por_punto="""
    t = sample*6.2832;
    rr = 0.12 + 0.12*sin(t*7 + q4*2) + value2*0.1;
    x = 0.5 + 0.08*q19 + rr*cos(t*5 + q4)*q19;
    y = 0.5 + 0.05*q19 + rr*sin(t*4 - q4)*q19;
    r = 1; g = 0.9; b = 0.7; a = 0.5 + 0.5*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.9, 0.85) - 0.012;
}"""
    p.comp = """shader_body
{
    float2 p = (uv - 0.5)/aspect.yx;
    float r = length(p);
    float a = atan2(p.y, p.x) + q11;
    float seg = 0.7854;
    a = a - seg*floor(a/seg);
    a = abs(a - seg*0.5);
    float2 m = 0.5 + float2(cos(a), sin(a))*r*aspect.yx;
    float3 c = tex2D(sampler_main, m).xyz + GetBlur1(m)*float3(0.3, 0.1, 0.06);
""" + final(1.35) + "\n}"
    return p


def tunel_saturado():
    """Tunel polar procedural: franjas rojas y crema en profundidad que corren hacia el fondo,
    torcidas en espiral por los medios; el bajo acelera la caida y el tremolo hace vibrar las
    paredes."""
    p = nuevo("Tunel Saturado")
    p.base.update(decay=0.85, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    av = av + (0.015 + 0.08*q1)*dt;
    {acota("av", 40)}
    gi = gi + (0.005 + 0.025*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = av; q5 = gi;
    zoom = 1.0;
    """
    p.olas.append(Ola(samples=200, aditiva=True, grueso=True, smoothing=0.3, por_punto="""
    t = sample*6.2832;
    rr = 0.05 + value1*0.05 + 0.03*q1;
    x = 0.5 + rr*cos(t)*q19;
    y = 0.5 + rr*sin(t)*q19;
    r = 1; g = 0.85; b = 0.65; a = 0.7;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, 0.5 + (uv - 0.5)*0.97).xyz;
    ret = c*0.88 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 p = (uv - 0.5)/aspect.yx;
    float r = length(p) + 0.01*q15*sin(atan2(p.y, p.x)*8.0);
    float a = atan2(p.y, p.x);
    float z = 0.22/(r + 0.02) + q4;
    float sp = frac(z + a*0.4775 + q5 + q2*r*1.5);
    float ancho = 0.35 + 0.25*q1;
    float roj = smoothstep(ancho, ancho - 0.08, abs(sp - 0.5)*2.0);
    float cre = pow(abs(sin(z*3.1416*2.0)), 18.0);
    float3 col = float3(0.85, 0.05, 0.03)*roj + float3(1.0, 0.88, 0.68)*cre*(0.3 + 0.5*q3);
    float fondo = saturate(r*3.5);
    float3 c = col*fondo*(0.6 + 0.35*q1) + tex2D(sampler_main, uv).xyz*0.5;
""" + final(1.3) + "\n}"
    return p


def plasma_quemado():
    """Plasma suave pasado por una curva de saturacion dura: lo bajo se queda negro con vetas,
    lo medio rojo y las crestas crema. El bajo contrae el campo, los medios lo tuercen."""
    p = nuevo("Plasma Quemado")
    p.base.update(decay=0.8, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.012 + 0.04*q2)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.02 + 0.1*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    zoom = 1.0;
    """
    p.olas.append(Ola(samples=160, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 1; g = 0.92; b = 0.75; a = min(q3*1.2, 0.9);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.8 - 0.02;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float k = 2.2 + 0.6*q1;
    float v = sin(d.x*4.0*k + q4) + sin(d.y*5.0*k - q4*0.7 + d.x*2.5*q2)
            + sin(length(d)*9.0*k - q5) + sin((d.x + d.y)*3.0 + q5*0.5 + q15*0.3);
    v = v*0.25;
    float s = saturate(v*2.2 + 0.25);
    float veta = smoothstep(0.06, 0.0, abs(v + 0.15));
    float3 col = lerp(float3(0.0, 0.0, 0.0), float3(0.85, 0.05, 0.03), saturate(s*2.0));
    col = lerp(col, float3(1.0, 0.88, 0.68), saturate(s*3.0 - 2.0));
    col *= 1.0 - veta*0.9;
    float3 c = col*(0.7 + 0.35*q1) + tex2D(sampler_main, uv).xyz;
""" + final(1.2, 0.12) + "\n}"
    return p


def flujo_distorsionado():
    """Campo de flujo fractal en per_pixel (senos a tres escalas) que arrastra semillas de puntos
    rojos y crema en estelas largas; el bajo empuja el flujo hacia afuera, los medios lo
    tuercen, los agudos sueltan chispas crema."""
    p = nuevo("Flujo Distorsionado")
    p.base.update(decay=0.97, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.01 + 0.04*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    zoom = 1.0;
    """
    p.pixel = """
    u = x*6 + q4; w = y*6 - q4*0.7;
    fx = sin(w) + 0.5*sin(w*2.3 + q4*1.3) + 0.25*sin(w*5.1 - q4);
    fy = cos(u) + 0.5*cos(u*2.1 - q4) + 0.25*cos(u*4.7 + q4*1.6);
    dx = fx*(0.004 + 0.006*q2) + 0.001*q15;
    dy = fy*(0.004 + 0.006*q2);
    zoom = 1.005 + 0.03*q1;
    """
    p.olas.append(Ola(samples=220, aditiva=True, grueso=True, puntos=True, por_punto="""
    t = sample*6.2832;
    rr = 0.15 + 0.2*sin(t*5 + q4) + value1*0.08;
    x = 0.5 + rr*cos(t*3)*q19*q18;
    y = 0.5 + rr*sin(t*2)*q19;
    r = 1; g = 0.1; b = 0.05; a = 0.9;
    """))
    p.olas.append(Ola(samples=100, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 1; g = 0.9; b = 0.72; a = min(0.15 + q3*1.2, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.985, 0.95, 0.92) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.2 + GetBlur1(uv)*float3(0.6, 0.15, 0.1);
""" + final(1.6) + "\n}"
    return p


def lissajous_estereo():
    """Lissajous X-Y (3:2 y 5:4) deformado por los canales izquierdo y derecho de la
    mezcla; la estela se encoge girando y el eco de video en espejo la duplica."""
    p = nuevo("Lissajous Estereo")
    p.base.update(decay=0.95, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.4, echo_orient=3)
    p.frame = ritmo() + """
    zoom = 0.985 - 0.03*q1;
    rot = 0.02 + 0.05*q2 + 0.01*q15;
    """
    p.pixel = "zoom = zoom + 0.015*sin(rad*14 - time*2)*q2;"
    xy = """
    t = sample*6.2832;
    s = {s}*1.35 + 0.1*q1;
    ca = cos({g} + time*0.2); sa = sin({g} + time*0.2);
    u = sin(t*{fx} + time*0.7)*s + value1*0.25;
    w = sin(t*{fy})*s + value2*0.25;
    x = 0.5 + (u*ca - w*sa)*q19*q18;
    y = 0.5 + (u*sa + w*ca)*q19;
    r = {r}; g = {gg}; b = {b}; a = 0.85;
    """
    p.olas.append(Ola(samples=400, aditiva=True, grueso=True, smoothing=0.4,
                      por_punto=xy.format(s="0.32", g="0.0", fx="3", fy="2", r="1", gg="0.08", b="0.04")))
    p.olas.append(Ola(samples=400, aditiva=True, grueso=False, smoothing=0.4,
                      por_punto=xy.format(s="0.2", g="1.57", fx="5", fy="4", r="1", gg="0.9", b="0.7")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.975, 0.93, 0.9) - 0.005;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.7, 0.2, 0.12) + GetBlur2(uv)*float3(0.4, 0.1, 0.06);
""" + final(2.0) + "\n}"
    return p


PRESETS = [fuzz_recortado, ondas_encontradas, espiral_de_valvula, espejo_crudo,
           tunel_saturado, plasma_quemado, flujo_distorsionado, lissajous_estereo]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
