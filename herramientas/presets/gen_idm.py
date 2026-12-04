"""Genera los presets projectK de IDM (Aphex Twin, Autechre, Squarepusher, Boards of Canada glitch).

Uso: python gen_idm.py   -> regenera todo en presets_projectK/IDM

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
moire, recursion, flujos fractales). Nada figurativo: ni objetos, ni paisajes, ni texto.
El genero se nota en la paleta FRIA y CAMBIANTE (gris acero, cian, ambar: dos de los tres
colores activos que se reasignan en cada "glitch"), en el caracter del movimiento (estructuras
matematicas de detalle fino que se reorganizan de golpe, tartamudeos, cuantizacion) y en como
responde al ritmo irregular:
- graves (q1)   -> pulso de escala/zoom y brillo;
- medios (q2)   -> giro y torsion de la estructura;
- agudos (q3)   -> chispas y detalle fino;
- glitch (q7)   -> evento irregular: un golpe de bajo o un pico de agudos que, al azar, se
  convierte en reorganizacion (nueva semilla q10, nuevos parametros, nueva paleta). Asi la
  respuesta no es un metronomo: algunos golpes reacomodan todo y otros solo laten.

Tecnicas (una por preset):
  1. Reticula Fracturada - mosaico de bloques procedurales con rejillas finas de distinta
                           orientacion; en cada glitch los bloques se desplazan y se rebarajan.
  2. Nudo Cuantizado     - nudos de Lissajous en puntos finos cuyas frecuencias saltan; el glitch
                           los cuantiza a una reticula; estelas de feedback que giran.
  3. Moire de Rejillas   - interferencia de dos rejillas de lineas rectas que giran una contra
                           otra, con desplazamiento de renglones (scanlines) en el glitch.
  4. Alfombra Recursiva  - sistema de funciones iteradas en el warp: cuatro copias giradas de la
                           pantalla en cada cuadro; el glitch mueve los centros (fractal nuevo).
  5. Anillos de Datos    - espectro polar escalonado (32 pasos) que el feedback empuja hacia
                           afuera: tunel de anillos cuantizados, doblado en espejo de 4.
  6. Flujo Tartamudo     - campo de flujo per_pixel que arrastra chispas; el glitch invierte el
                           flujo y pixela el feedback por bloques.
  7. Filotaxis Desviada  - espiral aurea de puntos cuyo angulo se desvia unas milesimas en cada
                           glitch: los brazos espirales se reorganizan; separacion cian/ambar.
  8. Pliegue de Kali     - fractal de plegado (p = |p|/p.p - c) en el comp; c deriva con los
                           medios y salta en el glitch; detalle filigrana.

Aspecto: en shaders (uv - 0.5)/aspect.yx (coordenadas en alturas); en olas un circulo de
radio R va con R*q19 y q18 estira en x para llenar el formato ancho (ver gen_salsa.py).
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402,F401

CARPETA = os.path.join(RAIZ, "presets_projectK", "IDM")
GENERO = "IDM"
DOSPI = 6.2832

# gris acero, cian, ambar
COLORES = [(0.62, 0.68, 0.76), (0.05, 0.85, 1.0), (1.0, 0.58, 0.08)]


def _sel(var, idx):
    """Asigna {var}r/g/b = COLORES[idx] (idx es una expresion 0..2)."""
    salida = []
    for k, comp in enumerate("rgb"):
        partes = [f"equal({idx},{i})*{COLORES[i][k]}" for i in range(3)]
        salida.append(f"{var}{comp} = {' + '.join(partes)};")
    return " ".join(salida)


def ritmo(kb=0.80, km=0.86, kt=0.72, prob_b=45, prob_t=55):
    """Bloque per_frame comun (IDM: caidas cortas, eventos irregulares).

    q1 graves, q2 medios, q3 agudos (envolventes con caida normalizada por fps),
    q6 contador de golpes, q7 envolvente del glitch, q10 semilla del glitch (0..999),
    q4 fase que avanza con la energia, q8/q9 aspecto de figuras, q19 aspecto de olas,
    q18 factor de ancho, q20..q22 color A, q23..q25 color B (paleta cambiante).
    """
    return f"""
    dt = 60/max(fps, 15);
    eb = max(bass - max(1.1, bass_att*0.9), 0);
    em = max(mid - max(1.0, mid_att*0.9), 0);
    et = max(treb - max(1.0, treb_att*0.9), 0);
    vb = max(vb*pow({kb}, dt), min(eb*2.2, 1.2));
    vm = max(vm*pow({km}, dt), min(em*2.2, 1.2));
    vt = max(vt*pow({kt}, dt), min(et*2.2, 1.2));
    golpe = above(bass, max(1.2, bass_att*1.22))*above(time, tg + 0.11);
    tg = if(golpe, time, tg);
    cuenta = cuenta + golpe;
    cuenta = cuenta - int(cuenta/240)*240;
    pt = above(treb, max(1.25, treb_att*1.3))*above(time, tt + 0.09);
    tt = if(pt, time, tt);
    gl = bor(golpe*above(rand(100), {prob_b}), pt*above(rand(100), {prob_t}));
    gl = bor(gl, above(time, tgl + 6));
    tgl = if(gl, time, tgl);
    sem = if(gl, rand(1000), sem);
    vgl = if(gl, 1, vgl*pow(0.78, dt));
    fa = fa + (0.006 + 0.03*vb + 0.02*vm)*dt;
    fa = fa - int(fa/62.832)*62.832;
    q1 = vb; q2 = vm; q3 = vt;
    q4 = fa; q6 = cuenta; q7 = vgl; q10 = sem;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    ia = sem % 3;
    ib = (ia + 1 + int(sem/3) % 2) % 3;
    {_sel("ta", "ia")}
    {_sel("tb", "ib")}
    kc = min(0.25*dt, 1);
    car = car + (tar - car)*kc; cag = cag + (tag - cag)*kc; cab = cab + (tab - cab)*kc;
    cbr = cbr + (tbr - cbr)*kc; cbg = cbg + (tbg - cbg)*kc; cbb = cbb + (tbb - cbb)*kc;
    q20 = car; q21 = cag; q22 = cab;
    q23 = cbr; q24 = cbg; q25 = cbb;
    """


def acota(var, periodo):
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def final(ganancia=1.4, pulso=0.3):
    """Cierre del comp: pulso de brillo con los graves y mapeo suave que no quema."""
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.2);
    ret = 1.0 - exp(-c*{ganancia});"""


CA = "float3(q20, q21, q22)"
CB = "float3(q23, q24, q25)"
GRIS = "float3(0.62, 0.68, 0.76)"


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def reticula_fracturada():
    """Mosaico de bloques: cada bloque tiene una rejilla de lineas finas con su propia
    orientacion y velocidad; en cada glitch la semilla cambia, los bloques se desplazan y la
    reticula cambia de tamano. Chispas de agudos en el feedback."""
    p = nuevo("Reticula Fracturada")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + """
    nb = 3 + sem % 5;
    nn = nn + (nb - nn)*min(0.3*dt, 1);
    q12 = nn;
    zoom = 1.0 + 0.03*q1; rot = 0;
    """
    p.olas.append(Ola(samples=180, aditiva=True, grueso=True, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = q23; g = q24; b = q25; a = 0.2 + 0.8*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.9 - 0.01;
}"""
    p.comp = f"""shader_body
{{
    float2 p = (uv - 0.5)/aspect.yx;
    float2 bq = p*q12 + 40.0;
    float2 b = bq - frac(bq);
    float h = frac(sin(dot(b, float2(12.9898, 78.233)) + q10*0.0137)*43758.5453);
    float h2 = frac(h*17.31 + 0.27);
    float2 pp = p + (float2(h, h2) - 0.5)*0.15*q7;
    float k = h2*4.0;
    float an = (k - frac(k))*0.7854 + q4*0.1*(h - 0.5);
    float2 dir = float2(cos(an), sin(an));
    float lin = pow(abs(sin(dot(pp, dir)*60.0 + q4*(h - 0.5)*12.0)), 12.0);
    float2 bf = frac(bq + (float2(h, h2) - 0.5)*q7);
    float e = min(min(bf.x, 1.0 - bf.x), min(bf.y, 1.0 - bf.y));
    float borde = 1.0 - smoothstep(0.0, 0.05, e);
    float on = step(0.22, h);
    float3 col = lerp({CA}, {CB}, step(0.6, h2));
    float3 c = col*(0.12 + 0.9*lin*on)*(0.7 + 0.8*q2*h);
    c += {GRIS}*borde*(0.25 + 0.5*q7);
    c += tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.3;
""" + final(1.3, 0.45) + "\n}"
    return p


def nudo_cuantizado():
    """Nudos de Lissajous dibujados en puntos finos; las frecuencias saltan con la semilla y se
    deslizan (curvas abiertas mientras cambian); el glitch los cuantiza a una reticula."""
    p = nuevo("Nudo Cuantizado")
    p.base.update(decay=0.93, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    na = 2 + sem % 5; nb2 = 3 + int(sem/5) % 4; nc = 1 + int(sem/20) % 5;
    fa1 = fa1 + (na - fa1)*min(0.06*dt, 1);
    fb1 = fb1 + (nb2 - fb1)*min(0.06*dt, 1);
    fc1 = fc1 + (nc - fc1)*min(0.06*dt, 1);
    q12 = fa1; q13 = fb1; q14 = fc1;
    q15 = 10 + int(sem/7) % 3 * 8;
    zoom = 1.006 + 0.05*q1;
    rot = 0.004*sin(time*0.2) + 0.03*q2*if(sem % 2, 1, -1);
    """
    p.pixel = "rot = rot + 0.02*sin(rad*8 - q4*2)*(0.3 + q2);"
    for i in range(2):
        p.olas.append(Ola(samples=512, aditiva=True, grueso=False, puntos=True, smoothing=0.0,
                          por_punto=f"""
    t = sample*6.2832*{1 + i};
    px = sin(q12*t + q4*{0.7 + i*0.4});
    py = sin(q13*t + {i*1.3});
    pz = sin(q14*t + q4*0.5);
    s = (0.36 + 0.06*q1)*{1.0 - i*0.25};
    xx = px*s*q18*1.3 + 0.01*value1;
    yy = py*s;
    qq = q15;
    xx = xx + (int(xx*qq)/qq - xx)*min(q7*1.5, 1);
    yy = yy + (int(yy*qq)/qq - yy)*min(q7*1.5, 1);
    x = 0.5 + xx*q19;
    y = 0.5 + yy*q19;
    w = 0.5 + 0.5*pz;
    r = q20*w + q23*(1 - w); g = q21*w + q24*(1 - w); b = q22*w + q25*(1 - w);
    a = 0.15 + 0.3*w + 0.25*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.9 - 0.012;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.1 + GetBlur1(uv)*0.25;
""" + final(1.5, 0.5) + "\n}"
    return p


def moire_rejillas():
    """Dos rejillas de lineas rectas que giran una contra otra (los medios aceleran el giro);
    sus batidos dibujan bandas de moire anchas. El glitch corre renglones de la imagen."""
    p = nuevo("Moire de Rejillas")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    ga = ga + (0.0015 + 0.012*q2)*dt*if(sem % 2, 1, -1);
    {acota("ga", DOSPI*10)}
    q12 = ga;
    q13 = 0.1*sin(time*0.07) + 0.15*sin(ga*0.37);
    q14 = 55 + 15*q1;
    zoom = 1.0; rot = 0;
    """
    p.comp = f"""shader_body
{{
    float2 u = uv;
    float fila = uv.y*28.0;
    fila = fila - frac(fila);
    float hh = frac(sin(fila*7.13 + q10*0.071)*43758.5453);
    u.x += (hh - 0.5)*0.12*q7*step(0.55, hh);
    float2 p = (u - 0.5)/aspect.yx;
    float a1 = q12;
    float a2 = -q12*0.7 + q13 + 0.45;
    float2 d1 = float2(cos(a1), sin(a1));
    float2 d2 = float2(cos(a2), sin(a2));
    float s1 = 0.5 + 0.5*sin(dot(p, d1)*q14 + q4*3.0);
    float s2 = 0.5 + 0.5*sin(dot(p, d2)*q14*1.04 - q4*2.0);
    float m = s1*s2;
    float ancho = 0.5 + 0.5*sin(dot(p, d1 - d2)*q14*0.5 + q4);
    float fino = pow(s1*s2, 6.0);
    float3 col = lerp({CA}, {CB}, ancho);
    float3 c = col*(m*0.5 + 0.08) + {GRIS}*fino*(0.4 + 0.9*q3);
    c *= 0.75 + 0.5*q1;
""" + final(1.6, 0.4) + "\n}"
    return p


def alfombra_recursiva():
    """Sistema de funciones iteradas en el warp: cada cuadro la imagen se vuelve cuatro copias
    suyas a escala ~1/2.2, giradas en sentidos alternos. El glitch reubica los cuatro centros
    (otro fractal); los medios tuercen el giro y el bajo abre la escala."""
    p = nuevo("Alfombra Recursiva")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.003 + 0.025*q2)*dt;
    {acota("gi", DOSPI)}
    q11 = gi + 0.25*sin(time*0.13);
    q5 = 2.15 - 0.3*q1;
    obj = 0.18 + 0.02*(sem % 6);
    dd = dd + (obj - dd)*min(0.2*dt, 1);
    oo = int(sem/6) % 4 * 0.3927;
    oa = oa + (oo - oa)*min(0.2*dt, 1);
    q12 = dd*cos(oa);  q13 = dd*sin(oa);
    q14 = -dd*sin(oa); q15 = dd*cos(oa);
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.08 + 0.04*q1 + value1*0.04;
    x = 0.5 + rr*cos(t*2)*cos(t)*q19*2;
    y = 0.5 + rr*sin(t*3)*q19*2;
    r = q23; g = q24; b = q25; a = 1;
    """))
    p.warp = """shader_body
{
    float2 p = uv - 0.5;
    float ca = cos(q11);
    float sa = sin(q11);
    float2 o1 = float2(q12, q13);
    float2 o2 = float2(q14, q15);
    float2 d1 = (p - o1)*q5;
    float2 d2 = (p + o1)*q5;
    float2 d3 = (p - o2)*q5;
    float2 d4 = (p + o2)*q5;
    float2 u1 = 0.5 + float2(d1.x*ca - d1.y*sa, d1.x*sa + d1.y*ca);
    float2 u2 = 0.5 + float2(d2.x*ca + d2.y*sa, -d2.x*sa + d2.y*ca);
    float2 u3 = 0.5 + float2(d3.x*sa - d3.y*ca, d3.x*ca + d3.y*sa);
    float2 u4 = 0.5 + float2(d4.x*ca - d4.y*sa, d4.x*sa + d4.y*ca)*float2(-1.0, 1.0);
    float m1 = step(abs(u1.x - 0.5), 0.49)*step(abs(u1.y - 0.5), 0.49);
    float m2 = step(abs(u2.x - 0.5), 0.49)*step(abs(u2.y - 0.5), 0.49);
    float m3 = step(abs(u3.x - 0.5), 0.49)*step(abs(u3.y - 0.5), 0.49);
    float m4 = step(abs(u4.x - 0.5), 0.49)*step(abs(u4.y - 0.5), 0.49);
    float3 c = tex2D(sampler_main, u1).xyz*m1;
    c = max(c, tex2D(sampler_main, u2).xyz.gbr*m2*0.95);
    c = max(c, tex2D(sampler_main, u3).xyz*m3*0.97);
    c = max(c, tex2D(sampler_main, u4).xyz.brg*m4*0.95);
    ret = c*0.99 - 0.002;
}"""
    p.comp = f"""shader_body
{{
    float3 t = tex2D(sampler_main, uv).xyz;
    float l = dot(t, float3(0.33, 0.34, 0.33));
    float3 c = lerp({GRIS}*0.6, {CA}, saturate(t.r*1.5))*l*1.6 + {CB}*t.g*0.8;
    c += GetBlur1(uv)*0.5*{CB};
""" + final(1.5, 0.5) + "\n}"
    return p


def anillos_datos():
    """Espectro polar escalonado (32 pasos): un anillo de datos que el feedback empuja hacia
    afuera (zoom > 1 que late con el bajo) formando un tunel de anillos cuantizados; el comp lo
    dobla en espejo de 4. El glitch invierte el giro y cambia el numero de pasos."""
    p = nuevo("Anillos de Datos")
    p.base.update(decay=0.96, wave_alpha=0.0)
    p.frame = ritmo() + """
    q12 = 16 + 16*(sem % 3);
    sg = if(sem % 2, 1, -1);
    zoom = 1.025 + 0.07*q1;
    rot = (0.01 + 0.04*q2)*sg;
    """
    p.pixel = "zoom = zoom + 0.01*sin(ang*4 + q4*2);"
    p.olas.append(Ola(samples=512, espectro=True, aditiva=True, grueso=True, smoothing=0.0,
                      por_punto="""
    n = q12;
    k = int(sample*n);
    u = sample*n - k;
    an = k/n*6.2832 + q4*0.5;
    rr = 0.13 + 0.05*q1 + min(abs(value1), 0.5)*0.1;
    rr = rr*if(below(u, 0.82), 1, 0.6);
    x = 0.5 + rr*cos(an + u*6.2832/n)*q19;
    y = 0.5 + rr*sin(an + u*6.2832/n)*q19;
    w = k % 2;
    r = q20*w + q23*(1 - w); g = q21*w + q24*(1 - w); b = q22*w + q25*(1 - w);
    a = 0.35 + 0.35*q1;
    """))
    p.olas.append(Ola(samples=64, aditiva=True, grueso=False, puntos=True, por_punto="""
    an = sample*6.2832*3 + rand(100)*0.0628;
    rr = 0.05 + rand(1000)*0.0004;
    x = 0.5 + rr*cos(an)*q19*q18;
    y = 0.5 + rr*sin(an)*q19;
    r = 0.7; g = 0.8; b = 0.9; a = q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.93, 0.94, 0.95) - 0.012;
}"""
    p.comp = f"""shader_body
{{
    float2 m = 0.5 + abs(uv - 0.5);
    float2 m2 = 0.5 - abs(uv - 0.5);
    float3 c = max(tex2D(sampler_main, m).xyz, tex2D(sampler_main, m2).xyz);
    c += GetBlur1(uv)*0.15;
""" + final(1.4, 0.5) + "\n}"
    return p


def flujo_tartamudo():
    """Campo de flujo per_pixel (senos cruzados) que arrastra chispas en filamentos; en cada
    glitch el flujo se invierte unos instantes y el warp pixela el feedback por bloques
    (tartamudeo digital). Rampa de color gris -> cian -> ambar por intensidad."""
    p = nuevo("Flujo Tartamudo")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.006 + 0.03*q2)*dt*(1 - 2*above(q7, 0.6));
    {acota("fl", DOSPI*10)}
    q11 = fl;
    q12 = (0.007 + 0.008*q1 + 0.004*q2)*(1 - 2.5*above(q7, 0.6));
    q13 = 6 + int(sem/3) % 4 * 3;
    zoom = 1.0;
    """
    p.pixel = """
    a1 = x*q13 + q11;
    b1 = y*q13*0.7 - q11*0.7 + sin(x*3 + q11*0.4);
    dx = q12*(sin(a1)*cos(b1) + 0.4*cos(y*13 + q11*1.7));
    dy = q12*(-cos(a1)*sin(b1) + 0.4*sin(x*11 - q11*1.3));
    """
    p.olas.append(Ola(samples=400, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 1; g = 1; b = 1;
    a = 0.3 + 0.4*min(q1, 1) + 0.3*q3;
    """))
    p.warp = """shader_body
{
    float n = 64.0 - 48.0*step(0.6, q7);
    float2 g = uv*texsize.xy/n*4.0;
    float2 uq = (g - frac(g))*n*0.25*texsize.zw;
    float2 u = lerp(uv, uq, step(0.75, q7)*0.85);
    float3 c = tex2D(sampler_main, u).xyz;
    ret = c*0.985 - 0.0035;
}"""
    p.comp = f"""shader_body
{{
    float3 t = tex2D(sampler_main, uv).xyz;
    float l = pow(saturate(dot(t, float3(0.33, 0.34, 0.33))*1.5), 1.3)*1.5;
    float3 c = lerp({GRIS}*0.5, {CA}, saturate(l*2.0));
    c = lerp(c, {CB}, saturate(l*2.0 - 1.2))*l*1.5;
    c += GetBlur1(uv)*{CA}*0.3;
""" + final(1.5, 0.5) + "\n}"
    return p


def filotaxis():
    """Espiral aurea de puntos (filotaxis): el angulo entre puntos se desvia unas milesimas del
    angulo de oro en cada glitch y los brazos espirales se reorganizan por completo. El bajo
    abre el disco, los medios lo giran; el warp separa canales (estela cian contra ambar)."""
    p = nuevo("Filotaxis Desviada")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    de = (sem % 9 - 4)*0.0016;
    dv = dv + (de - dv)*min(0.12*dt, 1);
    q12 = 2.39996 + dv + 0.0003*sin(time*0.11);
    gi = gi + (0.004 + 0.03*q2)*dt;
    {acota("gi", DOSPI*10)}
    q11 = gi;
    zoom = 1.0 - 0.02*q1;
    rot = 0;
    """
    for i in range(2):
        p.olas.append(Ola(samples=512, aditiva=True, grueso=i == 0, puntos=True, smoothing=0.0,
                          por_punto=f"""
    n = sample*512 + {i*512};
    an = n*q12 + q11*{1 if i == 0 else -1};
    rr = sqrt(n/1024)*(0.44 + 0.08*q1);
    x = 0.5 + rr*cos(an)*q19*q18*1.2;
    y = 0.5 + rr*sin(an)*q19;
    w = 0.5 + 0.5*sin(n*0.05 - q4*3);
    r = q20*w + q23*(1 - w); g = q21*w + q24*(1 - w); b = q22*w + q25*(1 - w);
    a = 0.4 + 0.4*q1*(1 - rr) + 0.4*q3*rr;
    """))
    p.warp = """shader_body
{
    float2 d = uv - 0.5;
    float r = tex2D(sampler_main, 0.5 + d*0.985).x;
    float g = tex2D(sampler_main, 0.5 + d*0.99).y;
    float b = tex2D(sampler_main, 0.5 + d*0.995).z;
    ret = float3(r, g, b)*0.93 - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.1 + GetBlur1(uv)*0.5;
""" + final(1.4, 0.5) + "\n}"
    return p


def pliegue_kali():
    """Fractal de plegado (p = |p|/dot(p,p) - c, seis iteraciones) en el comp; la trampa de
    orbita da filigrana fina. c deriva con los medios y salta en cada glitch; el bajo acerca la
    escala. Se mezcla con su propia estela para que el cambio deje rastro."""
    p = nuevo("Pliegue de Kali")
    p.base.update(decay=0.6, wave_alpha=0.0)
    p.frame = ritmo() + """
    ox = 0.45 + (sem % 10)*0.03;
    oy = 0.3 + int(sem/10) % 10*0.04;
    cx1 = cx1 + (ox - cx1)*min(0.15*dt, 1);
    cy1 = cy1 + (oy - cy1)*min(0.15*dt, 1);
    q12 = cx1 + 0.05*sin(q4*0.7);
    q13 = cy1 + 0.05*cos(q4*0.5);
    q14 = 1.6 - 0.35*min(q1, 1.2);
    q15 = q4*0.2;
    zoom = 1.0; rot = 0;
    """
    p.warp = """shader_body
{
    ret = tex2D(sampler_main, uv).xyz*0.0;
}"""
    pasos = ""
    for _ in range(6):
        pasos += """    p = abs(p)/dot(p, p) - cc;
    tr = min(tr, abs(p.x*p.y)*4.0 + abs(length(p) - 1.0)*0.5);
"""
    p.comp = f"""shader_body
{{
    float2 p = (uv - 0.5)/aspect.yx*q14;
    float ca = cos(q15);
    float sa = sin(q15);
    p = float2(p.x*ca - p.y*sa, p.x*sa + p.y*ca);
    float2 cc = float2(q12, q13);
    float tr = 10.0;
{pasos}    float lin = exp(-tr*12.0);
    float suave = exp(-tr*3.0);
    float3 col = lerp({CB}, {CA}, saturate(suave*1.2));
    float3 c = col*(suave*0.5 + lin*1.2) + {GRIS}*lin*q3*0.8;
    c *= 0.6 + 0.7*q1;
""" + final(1.4, 0.4) + "\n}"
    return p


PRESETS = [reticula_fracturada, nudo_cuantizado, moire_rejillas, alfombra_recursiva,
           anillos_datos, flujo_tartamudo, filotaxis, pliegue_kali]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
