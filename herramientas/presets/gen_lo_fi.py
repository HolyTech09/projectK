"""Genera los presets projectK de Lo-Fi (lo-fi hip hop, chillhop, beats para estudiar).

Uso: python gen_lo_fi.py   -> regenera todo en presets_projectK/Lo-Fi

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
remolinos, espirografos, plasma, moire, tuneles, recursion). Nada figurativo: ni objetos, ni
paisajes, ni texto. El genero se nota solo en:
- la paleta: lavanda, durazno y verde menta desaturado sobre un fondo ciruela muy oscuro;
- el caracter: tranquilo, granulado (grano fino de pelicula en el comp), imagen suave y calida
  (desenfoque leve, vineta suave, nada de contraste duro);
- el ritmo: beat perezoso con swing. Las envolventes caen despacio y el contador de golpes
  alterna golpe fuerte / golpe debil (el contratiempo pesa 0.55): 'q7' late "tum... ta".
  'q10' es un vaiven lento (-1..1) que cambia de lado en cada golpe y se arrastra hacia el otro.

Capas de sincronia (ver ritmo()):
  q1 graves -> pulso de escala/zoom/brillo;  q2 medios -> giro y forma;  q3 agudos -> grano y
  chispas finas;  q6 cuenta de golpes (0..239);  q7 golpe con swing;  q10 vaiven;
  q8/q9 aspecto en figuras, q19 en olas, q18 factor de ancho (como en gen_salsa.py).

Las 8 tecnicas:
  1. Espirografo Perezoso - dos hipotrocoides no enteros (lavanda y durazno) con estela larga
                            que respira; los petalos cambian cada 8 golpes.
  2. Plasma Tibio         - plasma de senos en el comp con bandas suaves posterizadas y rampa
                            lavanda -> durazno -> menta.
  3. Moire Somnoliento    - interferencia de dos fuentes de anillos finos que orbitan despacio.
  4. Caleido Durazno      - feedback liquido de un trazo de onda doblado en 6 pliegues espejo.
  5. Tunel de Siesta      - tunel infinito (1/r, angulo) de franjas suaves que avanza a empujones
                            con swing.
  6. Humo Granulado       - campo de remolinos que arrastra semillas de luz; el grano se queda en
                            el feedback y forma vetas de humo.
  7. Recursion Menta      - cuadros de borde fino anidados al infinito (copia reducida y girada en el warp).
  8. Fractal de Algodon   - sistema de funciones iteradas (dos copias reducidas y giradas por
                            cuadro) en el warp; el bajo abre el atractor.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Lo-Fi")
GENERO = "Lo-Fi"
DOSPI = 6.2832


def ritmo(kb=0.88, km=0.91, kt=0.82, refr=0.28, umbral=1.2):
    """Bloque per_frame comun (lo-fi: 70-90 BPM, caidas largas, swing).

    q1 graves, q2 medios, q3 agudos con caida normalizada por fps; q6 contador de golpes;
    q7 golpe con swing (fuerte en los pares, 0.55 en los nones); q10 vaiven perezoso;
    q8/q9 aspecto de figuras, q19 de olas, q18 factor de ancho. Variables: dt, golpe, cuenta.
    """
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
    par = cuenta % 2;
    peso = if(par, 0.55, 1);
    vg = if(golpe, peso, vg*pow({kb}, dt));
    lado = if(golpe, if(par, -1, 1), lado);
    sw = sw + (lado - sw)*min(0.035*dt, 1);
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg; q10 = sw;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


def acota(var, periodo):
    """Corta un acumulador a un multiplo de su periodo visual (evita perdida de precision)."""
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def grano(fuerza=0.05):
    """Grano fino de pelicula (monocromo, cambia cada cuadro); se suma a 'c' en un shader."""
    return f"""
    float2 gn = uv*texsize.xy*texsize_noise_lq.zw + rand_frame.xy;
    c += (tex2D(sampler_noise_lq, gn).x - 0.5)*({fuerza} + 0.04*q3);"""


def final(ganancia=1.4, pulso=0.3):
    """Cierre del comp: fondo ciruela, vineta suave, pulso de brillo con graves y swing, y mapeo
    suave que no quema."""
    base = 1.0 - pulso*0.5
    return f"""
    float2 vv = uv - 0.5;
    c *= 1.0 - dot(vv, vv)*0.9;
    c += float3(0.035, 0.02, 0.04);
    c *= {base:.3f} + {pulso:.3f}*min(q1*0.7 + q7*0.5, 1.0);
    ret = 1.0 - exp(-max(c, 0.0)*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# Paleta
LAV = (0.72, 0.6, 1.0)
DUR = (1.0, 0.66, 0.5)
MEN = (0.55, 0.88, 0.72)


def f3(c):
    return f"float3({c[0]}, {c[1]}, {c[2]})"


# ---------------------------------------------------------------------------
def espirografo_perezoso():
    """Dos hipotrocoides abiertos (razon no entera) que se dibujan con estela larga; el bajo los
    infla, los medios los tuercen y cada 8 golpes cambian de numero de lazos con calma."""
    p = nuevo("Espirografo Perezoso")
    p.base.update(decay=0.96, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    k = int(cuenta/8) % 3;
    obj = if(equal(k, 0), 3.5, if(equal(k, 1), 4.25, 2.75));
    nk = if(below(nk, 1), obj, nk + (obj - nk)*min(0.03*dt, 1));
    q11 = nk;
    fa = fa + (0.004 + 0.02*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 1.006 + 0.035*q1 + 0.015*q7;
    rot = 0.004*q10 + 0.01*q2*q10;
    """
    p.pixel = "zoom = zoom - 0.012*rad;"
    curva = """
    t = sample*6.2832*4;
    kk = q11 + {dk};
    dd = 0.7 + 0.2*sin(q4*0.37);
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t) - dd*sin(t*kk - q4*{s});
    sc = (0.30 + 0.07*q1 + 0.03*q7 + 0.015*value1)/(1 + dd);
    x = 0.5 + px*sc*1.5*q18*q19;
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g}; b = {b}; a = 0.35 + 0.3*min(q1 + q7*0.5, 1);
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=curva.format(dk="0", s="1", r=LAV[0], g=LAV[1], b=LAV[2])))
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=curva.format(dk="0.5", s="-0.7", r=DUR[0], g=DUR[1], b=DUR[2])))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c = lerp(c, GetBlur1(uv), 0.15);
    ret = c*float3(0.975, 0.955, 0.97) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*0.9 + GetBlur1(uv)*0.35 + GetBlur2(uv)*float3(0.12, 0.08, 0.14);
""" + grano(0.05) + final(1.5) + "\n}"
    return p


def plasma_tibio():
    """Plasma de senos con bandas suaves posterizadas (como pintura de pocos tonos); la rampa
    pasa de lavanda a durazno a menta. El bajo empuja las ondas, el swing mece la escala."""
    p = nuevo("Plasma Tibio")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.004 + 0.02*q2)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.006 + 0.06*q1 + 0.03*q7)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    q11 = 1.0 + 0.12*q1 + 0.05*q10;
    zoom = 1.0;
    """
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    d *= 3.0/q11;
    float v = sin(d.x*1.7 + q4) + sin(d.y*2.1 - q4*0.8 + d.x*0.6)
            + sin(length(d + float2(sin(q4*0.3), cos(q4*0.4)))*2.4 - q5)
            + sin((d.x - d.y)*1.3 + q5*0.7);
    float s = 0.5 + 0.5*sin(v*1.4);
    float pz = floor(s*5.0)/5.0;
    s = lerp(s, pz, 0.6);
    float3 c = lerp(""" + f3(LAV) + """, """ + f3(DUR) + """, saturate(s*2.0));
    c = lerp(c, """ + f3(MEN) + """, saturate(s*2.0 - 1.0));
    float borde = pow(abs(sin(v*1.4*2.5 + 0.3)), 30.0);
    c *= 0.30 + 0.25*s;
    c += float3(1.0, 0.85, 0.8)*borde*(0.08 + 0.25*q3);
""" + grano(0.06) + final(1.4) + "\n}"
    return p


def moire_somnoliento():
    """Dos fuentes de anillos muy finos que orbitan despacio: donde se cruzan aparece el moire
    (franjas gruesas que se mueven). El bajo empuja los anillos hacia afuera."""
    p = nuevo("Moire Somnoliento")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.002 + 0.01*q2)*dt;
    {acota("orb", DOSPI*10)}
    em1 = em1 + (0.02 + 0.25*q1 + 0.1*q7)*dt;
    {acota("em1", DOSPI*10)}
    q4 = orb; q5 = em1;
    zoom = 1.0;
    """
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float2 a1 = float2(0.28*cos(q4), 0.12*sin(q4*1.3));
    float2 a2 = float2(-0.28*cos(q4*0.8 + 1.0), -0.12*sin(q4 + 0.5));
    float r1 = length(d - a1);
    float r2 = length(d - a2);
    float w1 = 0.5 + 0.5*sin(r1*90.0 - q5*3.0);
    float w2 = 0.5 + 0.5*sin(r2*90.0 - q5*3.0 + q10);
    float m = w1*w2;
    float gr = 0.5 + 0.5*sin((r1 - r2)*90.0*0.5);
    float3 c = lerp(""" + f3(LAV) + """, """ + f3(MEN) + """, gr)*m*0.45;
    c += """ + f3(DUR) + """*pow(m, 6.0)*(0.1 + 0.4*q3);
""" + grano(0.05) + final(1.4) + "\n}"
    return p


def caleido_durazno():
    """Un trazo de onda que se retuerce en un feedback liquido (remolino suave por pixel) y en el
    comp se dobla en 7 pliegues espejo; el centro del caleidoscopio deambula despacio."""
    p = nuevo("Caleido Durazno")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.004 + 0.015*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    q11 = 0.08*sin(q4*0.41);
    q12 = 0.05*cos(q4*0.33);
    q13 = q4*0.2 + 0.15*q10;
    zoom = 1.012 + 0.04*q1 + 0.02*q7;
    """
    p.pixel = """
    rot = 0.06*sin(rad*7 - q4*2) + 0.04*q2*cos(ang*3 + q4);
    zoom = zoom + 0.03*sin(rad*11 - q4*3);
    dx = 0.003*sin(y*9 + q4*1.3);
    dy = 0.003*cos(x*8 - q4);
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, smoothing=0.5, por_punto=f"""
    t = sample*6.2832;
    rr = 0.10 + 0.05*q1 + 0.06*value1 + 0.05*sin(t*5 + q4*2);
    x = 0.5 + 0.12*sin(q4*0.7) + rr*cos(t*2 + q4)*q19*1.4;
    y = 0.5 + 0.08*cos(q4*0.5) + rr*sin(t*3 - q4)*q19;
    k = 0.5 + 0.5*sin(t*2 + q4);
    r = {DUR[0]}; g = {DUR[1]} - 0.15*k; b = {DUR[2]} + 0.4*k; a = 0.6 + 0.3*q1;
    """))
    p.olas.append(Ola(samples=160, aditiva=True, grueso=False, puntos=True, por_punto=f"""
    t = sample*6.2832;
    rr = 0.06 + sample*0.3;
    x = 0.5 + rr*cos(t*5 - q4*1.5)*q19;
    y = 0.5 + rr*sin(t*5 - q4*1.5)*q19;
    r = {MEN[0]}; g = {MEN[1]}; b = {MEN[2]}; a = 0.15 + 0.7*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c = lerp(c, GetBlur1(uv), 0.2);
    ret = c*float3(0.98, 0.96, 0.97) - 0.004;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx - float2(q11, q12);
    float r = length(d);
    float a = atan2(d.y, d.x) + q13;
    float seg = 6.2832/7.0;
    float m = abs(frac(a/seg) - 0.5)*seg;
    float2 k = float2(cos(m), sin(m))*r;
    float2 u2 = 0.5 + k*aspect.yx*(0.85 + 0.25*sin(r*9.0 - q4*2.0));
    float3 c = tex2D(sampler_main, u2).xyz + GetBlur1(u2)*float3(0.3, 0.22, 0.3);
    c *= float3(1.0, 0.9, 0.95);
""" + grano(0.05) + final(1.5) + "\n}"
    return p


def tunel_de_siesta():
    """Tunel infinito en coordenadas (1/r, angulo) con franjas anchas y suaves; avanza a
    empujones con el swing (golpe fuerte empuja mas que el debil) y gira con los medios."""
    p = nuevo("Tunel de Siesta")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    vi = vi + (0.003 + 0.03*q1 + 0.025*q7)*dt;
    {acota("vi", 40)}
    gi = gi + (0.001 + 0.006*q2)*dt*(0.5 + 0.5*q10);
    {acota("gi", DOSPI*10)}
    q4 = vi; q5 = gi;
    q11 = 0.06*sin(time*0.11); q12 = 0.04*cos(time*0.09);
    """
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx - float2(q11, q12);
    float r = length(d) + 0.0001;
    float a = atan2(d.y, d.x) + q5;
    float z = 0.22/r + q4;
    float fr = 0.5 + 0.5*sin(z*6.2832);
    float br = 0.5 + 0.5*sin(a*3.0 + z*1.2);
    float3 c = lerp(""" + f3(LAV) + """, """ + f3(DUR) + """, fr);
    c = lerp(c, """ + f3(MEN) + """, br*0.4);
    float fino = pow(abs(sin(z*6.2832*2.0)), 20.0);
    c *= (0.18 + 0.28*fr*br) ;
    c += float3(1.0, 0.9, 0.85)*fino*(0.05 + 0.25*q3);
    c *= saturate(r*3.5);
""" + grano(0.06) + final(1.5) + "\n}"
    return p


def humo_granulado():
    """Un campo de remolinos lentos arrastra semillas de luz; el grano se inyecta en el feedback
    y queda como vetas de humo que se enroscan. El bajo acelera el flujo y el vaiven decide el
    sentido del remolino."""
    p = nuevo("Humo Granulado")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.004 + 0.02*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q11 = 0.6 + 1.6*min(q1 + q7*0.4, 1);
    zoom = 1.0 + 0.012*q1;
    """
    p.pixel = """
    dx = (0.004*sin(y*6.0 + q4*1.2) + 0.002*sin(rad*12 - q4*2))*q11;
    dy = (0.004*cos(x*5.0 - q4) + 0.002*cos(ang*2 + q4))*q11;
    rot = 0.015*sin(rad*5 - q4)*q10;
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=True, puntos=True, por_punto=f"""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    k = rand(3);
    r = if(k, {LAV[0]}, {DUR[0]}); g = if(k, {LAV[1]}, {DUR[1]}); b = if(k, {LAV[2]}, {DUR[2]});
    a = 0.3 + 0.5*min(q1 + q7*0.5, 1);
    """))
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, smoothing=0.5, por_punto=f"""
    t = sample*6.2832;
    rr = 0.15 + 0.05*sin(t*2 + q4) + value1*0.05;
    x = 0.5 + rr*cos(t + q4*0.5)*q19*1.8;
    y = 0.5 + rr*sin(t + q4*0.5)*q19;
    r = {MEN[0]}; g = {MEN[1]}; b = {MEN[2]}; a = 0.15 + 0.3*q2;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c = lerp(c, GetBlur1(uv), 0.25);
    float2 n = uv_orig*texsize.xy*texsize_noise_lq.zw*0.5 + rand_frame.xy;
    c += (tex2D(sampler_noise_lq, n).x - 0.5)*0.025;
    ret = saturate(c*float3(0.99, 0.985, 0.992) - 0.003);
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.4 + GetBlur1(uv)*0.5 + GetBlur2(uv)*float3(0.5, 0.38, 0.5);
""" + grano(0.04) + final(1.6) + "\n}"
    return p


def recursion_menta():
    """Cuadros de borde fino que se repiten hacia adentro al infinito: el warp copia la pantalla reducida y girada dentro de si misma: cada
    copia gira un poco mas y cambia de tono entre menta, lavanda y durazno."""
    p = nuevo("Recursion Menta")
    p.base.update(decay=0.985, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    hu = hu + (0.002 + 0.008*q3)*dt;
    {acota("hu", DOSPI*10)}
    q4 = hu;
    q5 = 1.16 + 0.05*q1 + 0.03*q7;
    gi = gi + (0.002 + 0.01*q2)*dt*q10;
    {acota("gi", DOSPI)}
    q11 = 0.12 + 0.1*sin(gi*3);
    zoom = 1.0; rot = 0;
    """
    tono = f"""
    k = 0.5 + 0.5*sin(q4 + {{ph}});
    j = 0.5 + 0.5*sin(q4*0.7 + {{ph}} + 2);
    r = {MEN[0]} + ({LAV[0]} - {MEN[0]})*k + ({DUR[0]} - {MEN[0]})*j*0.5;
    g = {MEN[1]} + ({LAV[1]} - {MEN[1]})*k + ({DUR[1]} - {MEN[1]})*j*0.5;
    b = {MEN[2]} + ({LAV[2]} - {MEN[2]})*k + ({DUR[2]} - {MEN[2]})*j*0.5;
    border_r = r; border_g = g; border_b = b;
    """
    p.figuras.append(Figura(lados=4, aditiva=True, borde_grueso=True, a=0.0, a2=0.0, borde_a=0.9,
                            por_cuadro=f"""
    rad = 1.0 + 0.08*q1 + 0.04*q7;
    ang = 0.785 + q4*0.3;
    x = 0.5; y = 0.5;
    a = 0; a2 = 0;
    border_a = 0.5 + 0.4*min(q1 + q7*0.5, 1);
    """ + tono.format(ph=0)))
    p.figuras.append(Figura(lados=4, aditiva=True, borde_grueso=False, a=0.0, a2=0.0, borde_a=0.6,
                            por_cuadro=f"""
    rad = 0.72 + 0.06*q2;
    ang = q4*-0.5;
    x = 0.5; y = 0.5;
    a = 0; a2 = 0;
    border_a = 0.15 + 0.45*q3;
    """ + tono.format(ph=3)))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float2 d = (uv - 0.5)/aspect.yx*q5;
    float ca = cos(q11);
    float sa = sin(q11);
    float2 u2 = 0.5 + float2(d.x*ca - d.y*sa, d.x*sa + d.y*ca)*aspect.yx;
    float m = step(abs(u2.x - 0.5), 0.495)*step(abs(u2.y - 0.5), 0.495);
    float3 r = tex2D(sampler_main, u2).xyz*m*float3(0.86, 0.95, 0.92);
    ret = max(c*0.6 - 0.02, r);
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*0.8 + GetBlur1(uv)*0.25 + GetBlur3(uv)*float3(0.06, 0.08, 0.08);
""" + grano(0.05) + final(1.4) + "\n}"
    return p


def fractal_de_algodon():
    """Fractal por recursion: cada cuadro la pantalla se reemplaza por dos copias suyas reducidas
    y giradas en sentidos opuestos (mas un pequeno brote central); el atractor que resulta es una
    espiral algodonosa que el bajo abre y los medios hacen girar."""
    p = nuevo("Fractal de Algodon")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.002 + 0.012*q2)*dt;
    {acota("gi", DOSPI)}
    q4 = 0.6 + 0.35*sin(gi) + 0.1*q10;
    q5 = 1.38 - 0.1*q1 - 0.04*q7;
    q11 = 0.2 + 0.04*sin(gi*2);
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=240, aditiva=True, grueso=True, por_punto=f"""
    t = sample*6.2832;
    rr = 0.1 + 0.04*q1 + value1*0.04;
    x = 0.5 + rr*cos(t)*q19*1.3;
    y = 0.5 + rr*sin(t*3 + 0.7)*q19;
    r = {DUR[0]}; g = {DUR[1]}; b = {DUR[2]}; a = 0.6 + 0.4*q3;
    """))
    p.warp = """shader_body
{
    float2 p = uv - 0.5;
    float ca = cos(q4);
    float sa = sin(q4);
    float2 d1 = (p - float2(q11, 0.0))*q5;
    float2 d2 = (p + float2(q11, 0.0))*q5;
    float2 u1 = 0.5 + float2(d1.x*ca - d1.y*sa, d1.x*sa + d1.y*ca);
    float2 u2 = 0.5 + float2(d2.x*ca - d2.y*sa, d2.x*sa + d2.y*ca);
    float m1 = step(abs(u1.x - 0.5), 0.49)*step(abs(u1.y - 0.5), 0.49);
    float m2 = step(abs(u2.x - 0.5), 0.49)*step(abs(u2.y - 0.5), 0.49);
    float3 c = tex2D(sampler_main, u1).xyz*m1*float3(0.8, 0.75, 1.0);
    c = max(c, tex2D(sampler_main, u2).xyz*m2*float3(0.7, 1.0, 0.85));
    ret = c*0.995 - 0.001;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.5 + GetBlur1(uv)*1.2 + GetBlur2(uv)*float3(0.3, 0.2, 0.35);
""" + grano(0.05) + final(1.6) + "\n}"
    return p


PRESETS = [espirografo_perezoso, plasma_tibio, moire_somnoliento, caleido_durazno,
           tunel_de_siesta, humo_granulado, recursion_menta, fractal_de_algodon]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
