"""Genera los presets projectK de Son Jarocho (son jarocho, fandango, musica del Sotavento).

Uso: python gen_son_jarocho.py   -> regenera todo en presets_projectK/Son Jarocho

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
espirales, espirografos, plasma, moire, recursion). Nada figurativo: ni objetos, ni paisajes,
ni texto. El genero se nota solo en:
- la paleta: blanco, rojo, verde selva y amarillo;
- el caracter del movimiento: el zapateado sobre la tarima da golpes SECOS y muy marcados
  (envolventes de caida muy corta, saltos de fase en escalon), el rasgueo continuo de la jarana
  es una textura fina que nunca se apaga, y las espirales giran rapido;
- la sesquialtera (6/8 contra 3/4): q6 cuenta golpes y cada seis cambia la agrupacion (6 <-> 4
  pliegues, 6 <-> 4 petalos, sentido de giro).

Las 8 tecnicas:
  1. Espiral de Tarima       - espiral logaritmica procedural (shader comp) de brazos rojos y
                               amarillos que gira rapido; cada golpe la hace saltar en escalon y
                               suelta un anillo que se abre.
  2. Rasgueo Infinito        - trazos finos paralelos que vibran con la onda, arrastrados por un
                               feedback de zoom y giro fuerte: hilos que se enroscan en espiral.
  3. Sesquialtera            - caleidoscopio de un feedback liquido; pasa de 6 a 4 pliegues cada
                               seis golpes (hemiola).
  4. Zapateo Fractal         - recursion por dos mapas girados en el warp (dragon doble en
                               espiral roja y verde); cada golpe gira el atractor de golpe.
  5. Golpe Seco              - ondas concentricas procedurales: los ultimos cuatro golpes son
                               anillos deformes que se abren y se apagan; chispas de jarana.
  6. Moire de Seis por Ocho  - interferencia de dos rejillas finas y anillos: rojo + verde se
                               cruzan en amarillo; giro rapido con los medios.
  7. Plasma de Fandango      - plasma posterizado en bandas de cuatro colores con bordes oscuros;
                               la fase avanza en escalones secos con cada golpe.
  8. Espirografo del Sotavento - dos epitrocoides con eco espejo; 6 o 4 lazos segun la hemiola.

Sincronia (ver ritmo()): q1 graves (caida corta), q2 medios, q3 agudos, q6 cuenta de golpes
(0..239), q7 golpe seco (vale 1 en el golpe y cae muy rapido), q10 sentido de la hemiola,
q11 agrupacion (6 o 4). Aspecto: en shaders (uv - 0.5)/aspect.yx; en olas el radio va por q19;
q18 estira en x lo que deba llenar el formato ancho.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Son Jarocho")
GENERO = "Son Jarocho"
DOSPI = 6.2832

# blanco, rojo, verde selva (aclarado para que se vea en pantalla), amarillo
PALETA = [(1.0, 0.95, 0.85), (1.0, 0.1, 0.07), (0.1, 0.75, 0.28), (1.0, 0.82, 0.08)]


def ritmo(kb=0.70, km=0.82, kt=0.68, ks=0.55, refr=0.09, umbral=1.2):
    """Bloque per_frame comun (zapateado: caidas cortas, golpes seguidos).

    q1 graves, q2 medios, q3 agudos (lo que pasa por encima del nivel normal, con caida),
    q6 contador de golpes (0..239), q7 golpe seco (caida muy rapida), q10 sentido (+1/-1) que
    cambia cada seis golpes, q11 agrupacion 6 o 4 (hemiola), q8/q9 aspecto de figuras, q19 de
    olas, q18 factor de ancho. Variables: dt (60/fps), golpe, tg, cuenta.
    """
    return f"""
    dt = 60/max(fps, 15);
    eb = max(bass - max(1.1, bass_att*0.9), 0);
    em = max(mid - max(1.0, mid_att*0.9), 0);
    et = max(treb - max(1.0, treb_att*0.9), 0);
    vb = max(vb*pow({kb}, dt), min(eb*2.4, 1.2));
    vm = max(vm*pow({km}, dt), min(em*2.2, 1.2));
    vt = max(vt*pow({kt}, dt), min(et*2.2, 1.2));
    golpe = above(bass, max(1.2, bass_att*{umbral}))*above(time, tg + {refr});
    tg = if(golpe, time, tg);
    cuenta = cuenta + golpe;
    cuenta = cuenta - int(cuenta/240)*240;
    vg = if(golpe, 1, vg*pow({ks}, dt));
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg;
    hem = below(cuenta % 12, 5.5);
    q10 = hem*2 - 1;
    q11 = if(hem, 6, 4);
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


def acota(var, periodo):
    """Corta un acumulador a un multiplo de su periodo visual (evita perdida de precision)."""
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def paleta(idx):
    """Texto eel que asigna r, g, b segun el indice 0..3 de PALETA (expresion idx)."""
    partes = []
    for k, canal in enumerate("rgb"):
        partes.append(f"{canal} = " + " + ".join(
            f"equal({idx},{i})*{PALETA[i][k]}" for i in range(4)) + ";")
    return " ".join(partes)


def final(ganancia=1.4, pulso=0.22):
    """Cierre del comp: pulso de brillo con los graves y mapeo suave que no quema."""
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def espiral_de_tarima():
    """Espiral logaritmica procedural: brazos rojos anchos y amarillos finos en sentido contrario,
    un tejido muy fino (jarana) que brilla con los agudos, y un anillo que se abre en cada golpe.
    El giro es rapido y cada golpe lo adelanta en escalon (golpe seco)."""
    p = nuevo("Espiral de Tarima")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    obj = obj + (0.05 + 0.14*q2)*dt*q10 + golpe*0.9*q10;
    gi = gi + (obj - gi)*min(0.55*dt, 1);
    {acota("gi", DOSPI*10)}
    {acota("obj", DOSPI*10)}
    q4 = gi;
    fi = fi + (0.03 + 0.06*q3)*dt;
    {acota("fi", DOSPI*10)}
    q5 = fi;
    q12 = 5.0 + 1.5*sin(time*0.13);
    zoom = 1.0; rot = 0;
    """
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d) + 0.0001;
    float a = atan2(d.y, d.x);
    float l = log(r);
    float b1 = pow(abs(sin(a*3.0 + l*q12 - q4)), 5.0);
    float b2 = pow(abs(sin(a*5.0 - l*7.0 + q4*0.6 + q5)), 26.0);
    float fi = pow(abs(sin(a*24.0 + l*30.0 - q5*3.0)), 30.0);
    float aro = exp(-abs(r - (1.0 - q7)*0.9)*35.0)*q7;
    float m = smoothstep(0.0, 0.14, r);
    float3 c = float3(1.0, 0.1, 0.07)*b1*(0.7 + 0.5*q1);
    c += float3(1.0, 0.82, 0.08)*b2*(0.8 + 0.6*q1);
    c += float3(0.9, 0.95, 0.85)*fi*(0.25 + 0.8*q3);
    c += float3(0.03, 0.3, 0.11)*(1.0 - b1)*(0.6 + 0.4*sin(l*4.0 + q4));
    c += float3(1.0, 0.95, 0.8)*aro*0.6;
    c *= m;
""" + final(1.3) + "\n}"
    return p


def rasgueo_infinito():
    """Ocho trazos finos y paralelos que vibran con la onda (el rasgueo) cerca del centro; el
    feedback los aleja con zoom y giro fuerte, enroscandolos en una espiral de hilos."""
    p = nuevo("Rasgueo Infinito")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.02 + 0.05*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    sent = sent + (q10 - sent)*min(0.3*dt, 1);
    zoom = 1.04 + 0.07*q1 + 0.05*q7;
    rot = (0.04 + 0.06*q2)*sent;
    """
    p.pixel = """
    rot = rot*(1.4 - rad);
    zoom = zoom + 0.015*rad;
    """
    trazo = """
    k = int(sample*8);
    u = sample*8 - k;
    an = q4*{s} + {off};
    px = (k - 3.5)*0.035 + value1*0.04*sin(u*3.1416);
    py = (u - 0.5)*0.34;
    x = 0.5 + (px*cos(an) - py*sin(an))*q19;
    y = 0.5 + (px*sin(an) + py*cos(an))*q19;
    {col}
    a = (0.25 + 0.45*min(q1 + q7*0.5, 1))*below(u, 0.97)*above(u, 0.03);
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=trazo.format(s="1", off="0",
                                             col=paleta("(k % 2)*3"))))
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=trazo.format(s="-1.3", off="1.5708",
                                             col=paleta("1 + (k % 2)"))))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.965, 0.95, 0.94) - 0.016;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.15 + GetBlur2(uv)*float3(0.02, 0.12, 0.05);
    c += float3(0.005, 0.03, 0.012);
""" + final(1.4) + "\n}"
    return p


def sesquialtera():
    """Caleidoscopio: un feedback liquido (remolino por pixel) con una curva de cuatro colores se
    dobla en 6 pliegues y cada seis golpes en 4 (la hemiola de 6/8 contra 3/4)."""
    p = nuevo("Sesquialtera")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.02 + 0.09*q2)*dt*q10 + golpe*0.35;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    fl = fl + (0.02 + 0.05*q2)*dt;
    {acota("fl", DOSPI*10)}
    q5 = fl;
    zoom = 1.0;
    """
    p.pixel = """
    rot = 0.035*sin(rad*9 - q5*2)*(1 + q2);
    zoom = 1.012 + 0.05*q1 - 0.03*rad;
    dx = 0.004*sin(y*12 + q5);
    """
    p.olas.append(Ola(samples=400, aditiva=True, grueso=True, smoothing=0.2, por_punto="""
    t = sample*6.2832;
    rr = 0.2 + 0.08*sin(t*3 + q5) + value1*0.06;
    x = 0.5 + rr*cos(t*2 + q5)*q19*1.2 + 0.05;
    y = 0.5 + rr*sin(t*3 - q5)*q19;
    k = int(sample*4);
    """ + paleta("k") + """
    a = 0.3 + 0.6*min(q1 + q7, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.955 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x) + q4;
    float sec = 6.2832/q11;
    float a2 = abs(frac(a/sec) - 0.5)*sec;
    float2 u2 = 0.5 + r*float2(cos(a2), sin(a2))*aspect.yx;
    float3 c = tex2D(sampler_main, u2).xyz + GetBlur1(u2)*0.45;
    c += float3(0.01, 0.035, 0.015);
""" + final(1.5) + "\n}"
    return p


def zapateo_fractal():
    """Recursion de dos mapas en el warp: la pantalla se copia dos veces, girada y reducida,
    alrededor de dos centros opuestos; el atractor es un dragon doble en espiral (rojo y verde).
    Cada golpe gira el giro de los mapas de un jalon, los medios lo tuercen."""
    p = nuevo("Zapateo Fractal")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    obj = obj + (0.006 + 0.03*q2)*dt*q10 + golpe*0.4*q10;
    gi = gi + (obj - gi)*min(0.5*dt, 1);
    {acota("gi", DOSPI*10)}
    {acota("obj", DOSPI*10)}
    q4 = 0.9 + 0.5*sin(gi);
    q5 = 1.5 - 0.15*q1;
    orb = orb + (0.003 + 0.01*q3)*dt;
    {acota("orb", DOSPI)}
    dd = 0.2 + 0.03*sin(time*0.19);
    q12 = dd*cos(orb); q13 = dd*sin(orb);
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.06 + 0.04*q1 + value1*0.04;
    x = 0.5 + rr*cos(t)*q19*1.5;
    y = 0.5 + rr*sin(t)*q19*1.5;
    r = 1; g = 0.85; b = 0.2 + 0.6*q3; a = 1;
    """))
    p.warp = """shader_body
{
    float2 p = uv - 0.5;
    float ca = cos(q4);
    float sa = sin(q4);
    float2 d1 = (p - float2(q12, q13))*q5;
    float2 d2 = (p + float2(q12, q13))*q5;
    float2 u1 = 0.5 + float2(d1.x*ca - d1.y*sa, d1.x*sa + d1.y*ca);
    float2 u2 = 0.5 + float2(d2.x*ca - d2.y*sa, d2.x*sa + d2.y*ca);
    float m1 = step(abs(u1.x - 0.5), 0.49)*step(abs(u1.y - 0.5), 0.49);
    float m2 = step(abs(u2.x - 0.5), 0.49)*step(abs(u2.y - 0.5), 0.49);
    float3 c = tex2D(sampler_main, u1).xyz*m1*float3(1.0, 0.55, 0.5);
    c = max(c, tex2D(sampler_main, u2).xyz*m2*float3(0.6, 1.0, 0.65));
    ret = c*0.995 - 0.002;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.3 + GetBlur1(uv)*0.9 + GetBlur2(uv)*float3(0.15, 0.4, 0.15);
    c += float3(0.02, 0.05, 0.02);
""" + final(2.3) + "\n}"
    return p


def golpe_seco():
    """Ondas concentricas: el per_frame guarda el instante de los ultimos cuatro golpes y el comp
    dibuja un anillo fino y deforme por cada uno que se abre rapido y se apaga (color segun la
    cuenta: blanco, rojo, verde, amarillo). Debajo, un feedback con chispas finas de jarana que
    se alejan del centro con los agudos; entre golpes respira un anillo tenue."""
    p = nuevo("Golpe Seco")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.02 + 0.08*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    t4 = if(golpe, t3, t4); t3 = if(golpe, t2, t3); t2 = if(golpe, t1, t2);
    t1 = if(golpe, time, t1);
    q12 = min(time - t1, 3); q13 = min(time - t2, 3);
    q14 = min(time - t3, 3); q15 = min(time - t4, 3);
    q16 = cuenta % 4;
    q17 = 3 + (cuenta % 3);
    zoom = 1.03 + 0.04*q1;
    """
    p.pixel = """
    rot = 0.01*sin(ang*3 + q4)*(0.4 + q2);
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=False, puntos=True, por_punto="""
    an = rand(6283)*0.001;
    rr = 0.05 + rand(1000)*0.0004;
    x = 0.5 + rr*cos(an)*q19*1.8*q18;
    y = 0.5 + rr*sin(an)*q19*1.8;
    r = 0.8; g = 1; b = 0.8;
    a = 0.15 + 0.6*min(q3, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.93, 0.95, 0.93) - 0.01;
}"""
    anillo = """
    float e{i} = 0.06 + q{q}*0.75;
    float w{i} = (exp(-abs(rr - e{i})*45.0) + 0.5*exp(-abs(rr - e{i}*0.8)*70.0))*exp(-q{q}*1.4)*1.5;"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float a = atan2(d.y, d.x);
    float rr = length(d)*(1.0 + 0.12*sin(a*q17 + q4*2.0));""" + "".join(
        anillo.format(i=i, q=q) for i, q in ((1, 12), (2, 13), (3, 14), (4, 15))) + """
    float k1 = q16;
    float k2 = q16 + 3.0 - step(0.5, q16)*4.0;
    float3 pa = float3(1.0, 0.95, 0.85);
    float3 pb = float3(1.0, 0.1, 0.07);
    float3 pc = float3(0.1, 0.75, 0.28);
    float3 pd = float3(1.0, 0.82, 0.08);
    float3 c1 = lerp(lerp(pa, pb, step(0.5, k1)), lerp(pc, pd, step(2.5, k1)), step(1.5, k1));
    float3 c2 = lerp(lerp(pa, pb, step(0.5, k2)), lerp(pc, pd, step(2.5, k2)), step(1.5, k2));
    float base = exp(-abs(rr - 0.12 - 0.03*sin(q4*3.0))*40.0)*0.25;
    float onda = pow(0.5 + 0.5*sin(rr*38.0 - q4*6.0), 6.0)*0.12;
    float3 c = c1*(w1 + w3) + c2*(w2 + w4) + float3(0.1, 0.75, 0.28)*(base + onda);
    c += tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.1, 0.3, 0.12);
    c += float3(0.004, 0.02, 0.008);
""" + final(1.6) + "\n}"
    return p


def moire_seis_por_ocho():
    """Interferencia: dos rejillas finas casi paralelas (roja y verde) y anillos finos; donde se
    cruzan aparecen franjas amarillas grandes que se mueven rapido. El bajo acerca la vista y
    cada golpe desplaza la fase de una rejilla; los agudos prenden los cruces en blanco."""
    p = nuevo("Moire de Seis por Ocho")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    ga = ga + (0.008 + 0.05*q2)*dt*q10;
    {acota("ga", DOSPI)}
    ofs = ofs + golpe*1.2;
    ofv = ofv + (ofs - ofv)*min(0.6*dt, 1);
    {acota("ofv", DOSPI*10)}
    {acota("ofs", DOSPI*10)}
    q4 = ga;
    q5 = ga + 0.07 + 0.05*sin(time*0.23);
    q12 = ofv;
    an = an + (0.03 + 0.06*q1)*dt;
    {acota("an", DOSPI*10)}
    q13 = an;
    zoom = 1.0; rot = 0;
    """
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx*(1.0 - 0.15*q1);
    float2 e1 = float2(cos(q4), sin(q4));
    float2 e2 = float2(cos(q5), sin(q5));
    float g1 = 0.5 + 0.5*sin(dot(d, e1)*70.0);
    float g2 = 0.5 + 0.5*sin(dot(d, e2)*70.0 + q12);
    float g3 = 0.5 + 0.5*sin(length(d - float2(0.15*sin(q13), 0.0))*80.0 - q13*3.0);
    float3 c = float3(1.0, 0.08, 0.05)*g1*g3 + float3(0.1, 0.8, 0.25)*g2*(0.4 + 0.6*g3);
    c *= 0.55;
    c += float3(1.0, 0.95, 0.85)*pow(g1*g2*g3, 6.0)*(0.15 + 0.9*q3);
""" + final(1.3) + "\n}"
    return p


def plasma_de_fandango():
    """Plasma posterizado: un campo de senos se corta en bandas de cuatro colores (rojo, amarillo,
    verde, blanco tenue) con bordes oscuros; la fase no corre lisa sino que salta en escalones
    secos con cada golpe, y los agudos dejan un grano fino."""
    p = nuevo("Plasma de Fandango")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.01 + 0.04*q2)*dt;
    {acota("fa", DOSPI*10)}
    ps = ps + golpe*0.7 + 0.004*dt;
    pv = pv + (ps - pv)*min(0.6*dt, 1);
    {acota("pv", DOSPI*50)}
    {acota("ps", DOSPI*50)}
    q4 = fa; q5 = pv;
    zoom = 1.0; rot = 0;
    """
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx*(1.0 - 0.1*q1);
    float v = sin(d.x*5.0 + q4) + sin(d.y*6.0 - q4*0.7) + sin(length(d)*9.0 - q5)
            + sin((d.x - d.y)*4.0 + q5*0.6);
    float f = frac(v*0.6 + q5*0.1);
    float k = floor(f*4.0);
    float w = frac(f*4.0);
    float borde = smoothstep(0.0, 0.08, w)*smoothstep(1.0, 0.92, w);
    float3 col = float3(1.0, 0.1, 0.07)*(1.0 - step(0.5, k));
    col += float3(1.0, 0.82, 0.08)*step(0.5, k)*(1.0 - step(1.5, k));
    col += float3(0.08, 0.6, 0.22)*step(1.5, k)*(1.0 - step(2.5, k));
    col += float3(1.0, 0.96, 0.85)*step(2.5, k);
    float2 n = uv*texsize.xy*texsize_noise_hq.zw + rand_frame.xy;
    float gr = pow(tex2D(sampler_noise_hq, n).x, 12.0)*(0.3 + 2.0*q3);
    float3 c = col*borde*0.45 + float3(1.0, 0.95, 0.85)*gr;
""" + final(1.4, 0.3) + "\n}"
    return p


def espirografo_del_sotavento():
    """Espirografo: dos epitrocoides (blanco-amarillo y rojo) con 6 o 4 lazos segun la hemiola,
    reflejados por el eco de video en espejo; estelas que giran rapido y se aprietan con el bajo."""
    p = nuevo("Espirografo del Sotavento")
    p.base.update(decay=0.93, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.45, echo_orient=1)
    p.frame = ritmo() + f"""
    nk = nk + (q11 - nk)*min(0.25*dt, 1);
    q12 = nk;
    fa = fa + (0.02 + 0.08*q2)*dt*q10 + golpe*0.3*q10;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 1.0 + 0.05*q1 + 0.03*q7;
    rot = (0.03 + 0.05*q2)*q10;
    """
    p.pixel = "zoom = zoom - 0.025*rad;"
    epi = """
    t = sample*6.2832;
    kk = q12 + {dk};
    dd = 1.6 + 0.3*sin(q4*0.4) + 0.3*q3;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t*{fy}) - dd*sin(t*kk + q4*{s});
    sc = (0.36 + 0.06*q1 + 0.02*value1)/(1 + dd);
    x = 0.5 + px*sc*q19*1.3*q18;
    y = 0.5 + py*sc*q19*1.3;
    r = {r}; g = {g}; b = {b}; a = 0.55 + 0.35*q7;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="1", dk="1", fy="1", r="1", g="0.9", b="0.45")))
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="-1.5", dk="-1", fy="2", r="1", g="0.12", b="0.08")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.94, 0.92) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.25 + GetBlur3(uv)*float3(0.03, 0.14, 0.05);
    c += float3(0.004, 0.02, 0.008);
""" + final(1.2) + "\n}"
    return p


PRESETS = [espiral_de_tarima, rasgueo_infinito, sesquialtera, zapateo_fractal,
           golpe_seco, moire_seis_por_ocho, plasma_de_fandango, espirografo_del_sotavento]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
