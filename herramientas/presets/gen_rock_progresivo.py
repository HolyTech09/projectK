"""Genera los presets projectK de Rock Progresivo (prog clasico, prog moderno, art rock).

Uso: python gen_rock_progresivo.py   -> regenera todo en presets_projectK/Rock Progresivo

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
caleidoscopios, espirografos, plasma, moire, tuneles, recursion). Nada figurativo: ni objetos,
ni paisajes, ni texto. El genero se nota solo en la paleta (indigo profundo, oro, verde
esmeralda), en el caracter del movimiento (simetrias elaboradas, estructuras que cambian de
seccion como una suite) y en como responde al ritmo:
- graves (q1)   -> pulso de escala/zoom y brillo;
- medios (q2)   -> giro y torsion de la forma;
- agudos (q3)   -> destellos y detalle fino;
- compas irregular: q6 cuenta golpes de bajo y se agrupan en 7 (2+2+3, como un 7/8). En cada
  acento (golpes 1, 3 y 5 del grupo de siete) se invierte el sentido del giro (sent) y salta la
  envolvente de acento q16, asi el pulso visual cojea con duraciones 2-2-3;
- secciones: cada 28 golpes (cuatro compases de siete) cambia la seccion q17 (0, 1, 2), que
  cambia el numero de pliegues / petalos / lados entre 7, 5 y 9 (y se interpola suave).

Tecnicas (una por preset):
  1. Caleidoscopio Heptagonal - feedback en remolino doblado en espejo de 7/5/9 pliegues (comp).
  2. Espirografo Irregular   - dos hipotrocoides no enteros, oro y esmeralda, petalos por seccion.
  3. Tunel en Cinco          - tunel procedural (1/r, angulo) con cinco brazos que se tuercen.
  4. Moire de Rejillas       - interferencia de rejillas de lineas y de anillos que giran y orbitan.
  5. Recursion de Poligonos  - poligonos anidados al infinito en coordenadas log-polares (comp).
  6. Plasma en Movimientos   - plasma de bandas cuya formula cambia de forma en cada seccion.
  7. Atractor de Tres Brazos - sistema de funciones iteradas en el warp que gira por saltos.
  8. Corrientes Esmeralda    - campo de flujo que junta chispas en venas ramificadas.

Aspecto (como en los demas generos): en shaders se usa (uv - 0.5)/aspect.yx (coordenadas en
alturas); en olas un circulo de radio R va con R*q19 en los dos ejes; q18 estira en x lo que
deba llenar el formato ancho.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Rock Progresivo")
GENERO = "Rock Progresivo"
DOSPI = 6.2832


def ritmo(kb=0.84, km=0.88, kt=0.76, refr=0.16, umbral=1.22):
    """Bloque per_frame comun (prog: caidas algo mas largas, tempos medios).

    q1 graves, q2 medios, q3 agudos (lo que pasa por encima del nivel normal, con caida),
    q6 contador de golpes de bajo (0..419), q7 envolvente del ultimo golpe contado,
    q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de ancho. Variables: dt, golpe.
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
    cuenta = cuenta - int(cuenta/420)*420;
    vg = if(golpe, 1, vg*pow({kb}, dt));
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


def compas():
    """Compas de 7 (2+2+3): acento en los golpes 0, 2 y 4 del grupo. Cada acento invierte el
    sentido objetivo; 'sent' lo sigue suavizado. q16 = envolvente de acento, q17 = seccion 0..2
    (cambia cada 28 golpes). Deja 'nk' = numero de pliegues suavizado (7 -> 5 -> 9)."""
    return """
    f7 = cuenta % 7;
    acento = golpe*(equal(f7, 0) + equal(f7, 2) + equal(f7, 4));
    so = if(equal(so, 0), 1, so);
    so = if(acento, -so, so);
    sent = sent + (so - sent)*min(0.14*dt, 1);
    va = if(acento, 1, va*pow(0.88, dt));
    sec = int(cuenta/28) % 3;
    nobj = if(equal(sec, 0), 7, if(equal(sec, 1), 5, 9));
    nk = if(below(nk, 1), 7, nk + (nobj - nk)*min(0.05*dt, 1));
    q16 = va; q17 = sec;
    """


def acota(var, periodo):
    """Corta un acumulador a un multiplo de su periodo visual (evita perdida de precision)."""
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def final(ganancia=1.4, pulso=0.18):
    """Cierre del comp: pulso de brillo con los graves y mapeo suave que no quema."""
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


# rampa indigo -> esmeralda -> oro segun una intensidad l (0..1) en shader
RAMPA = """    float3 pal = lerp(float3(0.20, 0.06, 0.60), float3(0.04, 0.78, 0.42), saturate(l*2.0));
    pal = lerp(pal, float3(1.0, 0.76, 0.18), saturate(l*2.0 - 1.0));
"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def caleidoscopio_heptagonal():
    """Feedback en remolino (giro per_pixel que depende del radio) sembrado por dos trazos de
    espectro; el comp lo dobla en espejo de nk pliegues (7, 5 o 9 segun la seccion) y el
    angulo del caleidoscopio cojea con los acentos del 7/8."""
    p = nuevo("Caleidoscopio Heptagonal")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + compas() + f"""
    gi = gi + (0.003 + 0.025*q2)*dt*sent;
    {acota("gi", DOSPI*10)}
    fa = fa + (0.008 + 0.02*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = gi; q5 = fa; q10 = nk;
    zoom = 1.02 + 0.06*q1;
    """
    p.pixel = """
    rot = 0.05*sin(rad*8 - q5*1.5) + 0.04*q2*cos(ang*2 + q5);
    zoom = zoom + 0.03*sin(rad*12 - q5*2)*(0.4 + q1);
    """
    p.olas.append(Ola(samples=300, espectro=True, grueso=False, aditiva=True, smoothing=0.3,
                      por_punto="""
    t = sample*6.2832;
    rr = 0.12 + 0.1*sample + 0.07*value1*(0.5 + q1);
    x = 0.5 + rr*cos(t*2 + q5)*q19*1.3;
    y = 0.5 + rr*sin(t*3 - q5*0.7)*q19;
    r = 1; g = 0.75; b = 0.2; a = 0.75;
    """))
    p.olas.append(Ola(samples=200, grueso=False, aditiva=True, smoothing=0.4, por_punto="""
    t = sample*6.2832;
    rr = 0.3 + 0.05*value1;
    x = 0.5 + rr*cos(t + q5*0.4)*sin(t*2)*q19*1.4;
    y = 0.5 + rr*sin(t*2 - q5)*q19*0.7;
    r = 0.05; g = 0.9; b = 0.5; a = 0.35 + 0.5*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c += (c - GetBlur1(uv))*0.08;
    ret = saturate(c*float3(0.93, 0.96, 0.97) - 0.006);
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x) + q4*0.5;
    float seg = 6.2832/q10;
    float m = abs(frac(a/seg) - 0.5)*seg;
    float2 u = 0.5 + float2(cos(m), sin(m))*r*aspect.yx;
    float3 c = tex2D(sampler_main, u).xyz + GetBlur1(u)*float3(0.25, 0.2, 0.45);
    c += float3(0.035, 0.01, 0.08)*(1.0 - saturate(r*1.2));
""" + final(1.35) + "\n}"
    return p


def espirografo_irregular():
    """Dos hipotrocoides no enteros (oro y esmeralda) cuyo numero de lazos sigue la seccion
    (7, 5, 9): las curvas nunca cierran y su fase avanza a saltos 2-2-3 con los acentos.
    El feedback las arrastra hacia adentro con giro lento: estelas que se enroscan al centro."""
    p = nuevo("Espirografo Irregular")
    p.base.update(decay=0.93, wave_alpha=0.0)
    p.frame = ritmo() + compas() + f"""
    fa = fa + (0.008 + 0.05*q2 + 0.06*q16)*dt*sent;
    {acota("fa", DOSPI*20)}
    q4 = fa; q10 = nk;
    zoom = 0.985 - 0.03*q1;
    rot = 0.006*sent + 0.015*q2*sent;
    """
    p.pixel = "zoom = zoom + 0.015*rad;"
    epi = """
    t = sample*6.2832*2;
    kk = q10 + {dk};
    dd = 0.7 + 0.25*sin(q4*0.37) + 0.2*q3;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t) - dd*sin(t*kk - q4*{s});
    sc = (0.38 + 0.08*q1 + 0.02*value1)/(1 + dd);
    x = 0.5 + px*sc*q19*1.25*q18;
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g}; b = {b}; a = 0.3 + 0.25*q1;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="1", dk="0.35", r="1", g="0.74", b="0.16")))
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="-1.3", dk="-1.6", r="0.05", g="0.85", b="0.45")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.93, 0.985) - 0.005;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.12, 0.08, 0.3) + GetBlur3(uv)*float3(0.06, 0.02, 0.25);
    c += float3(0.02, 0.006, 0.05);
""" + final(1.3) + "\n}"
    return p


def tunel_en_cinco():
    """Tunel procedural en el comp: coordenadas (1/r, angulo) con cinco brazos en espiral oro y
    anillos esmeralda sobre fondo indigo. El viaje avanza con el bajo; la torsion de los brazos
    cambia de sentido con cada acento del compas irregular."""
    p = nuevo("Tunel en Cinco")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + compas() + f"""
    vi = vi + (0.4 + 2.0*q1)*dt/60;
    {acota("vi", 40)}
    tw = tw + (0.15 + 0.9*q2)*dt/60*sent;
    {acota("tw", DOSPI*10)}
    q4 = vi; q5 = tw;
    q10 = 0.08*sin(time*0.23); q11 = 0.05*cos(time*0.31);
    """
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx - float2(q10, q11);
    float r = length(d) + 0.0001;
    float a = atan2(d.y, d.x);
    float z = 0.22/r + q4;
    float aa = a + q5 + z*0.4;
    float brazos = pow(abs(sin(aa*2.5)), 24.0);
    float anillos = pow(abs(sin(z*6.2832)), 16.0);
    float lejos = saturate(r*4.0 - 0.1);
    float3 c = float3(1.0, 0.72, 0.15)*brazos*(0.7 + 0.8*q1);
    c += float3(0.04, 0.8, 0.45)*anillos*(0.5 + 0.6*q16 + 0.5*q3);
    c *= lejos;
    c += float3(0.16, 0.05, 0.42)*(0.35 + 0.25*sin(z*1.3 + aa));
    c += tex2D(sampler_main, uv).xyz*0.3;
""" + final(1.25) + "\n}"
    return p


def moire_de_rejillas():
    """Moire: tres rejillas de lineas finas (indigo, esmeralda, oro) giran a velocidades
    distintas y su producto forma franjas de interferencia que se reorganizan; la separacion
    angular entre rejillas cambia con la seccion y el bajo aprieta la frecuencia."""
    p = nuevo("Moire de Rejillas")
    p.base.update(decay=0.6, wave_alpha=0.0)
    p.frame = ritmo() + compas() + f"""
    g1 = g1 + (0.002 + 0.012*q2)*dt*sent;
    {acota("g1", DOSPI*10)}
    g2 = g2 - (0.0015 + 0.008*q2)*dt;
    {acota("g2", DOSPI*10)}
    q4 = g1; q5 = g2; q10 = 0.06 + 0.5/nk + 0.04*sin(time*0.11);
    q11 = 48 + 14*q1;
    """
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float2 e1 = float2(cos(q4), sin(q4));
    float2 e2 = float2(cos(q4 + q10), sin(q4 + q10));
    float2 e3 = float2(cos(q5), sin(q5));
    float l1 = 0.5 + 0.5*sin(dot(d, e1)*q11);
    float l2b = 0.5 + 0.5*sin(length(d - 0.25*e2)*q11*1.02 - q4*3.0);
    float l2 = 0.5 + 0.5*sin(dot(d, e2)*q11*1.07);
    float l3 = 0.5 + 0.5*sin(length(d - 0.15*e3)*q11*1.3 - q5*4.0);
    float mo = l1*lerp(l2b, l2, 0.3 + 0.3*sin(time*0.07 + q5));
    float3 c = float3(0.22, 0.06, 0.62)*(l1 + l2b)*0.25 + float3(0.04, 0.75, 0.42)*mo*(0.6 + 0.5*q1);
    c += float3(1.0, 0.75, 0.2)*pow(mo*l3, 3.0)*(0.6 + 0.8*q3 + 0.4*q16);
    c = lerp(c, tex2D(sampler_main, uv).xyz, 0.25);
""" + final(1.3) + "\n}"
    return p


def recursion_de_poligonos():
    """Poligonos anidados al infinito, calculados en el comp con coordenadas log-polares: cada
    nivel es una copia del anterior mas chica y girada (recursion autosemejante), y los niveles
    fluyen hacia adentro. El numero de lados sigue la seccion (7, 5, 9), la torsion entre
    niveles se invierte con los acentos y el bajo empuja el flujo y engrosa los contornos."""
    p = nuevo("Recursion de Poligonos")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + compas() + f"""
    q10 = int(nk + 0.5);
    fl = fl + (0.25 + 1.5*q1)*dt/60;
    {acota("fl", 60)}
    tw = tw + (0.1 + 0.5*q2)*dt/60*sent;
    {acota("tw", DOSPI*10)}
    q4 = fl; q5 = tw;
    q11 = 0.35*sent;
    """
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d) + 0.0001;
    float lr = log(r);
    float a = atan2(d.y, d.x) + q5 + lr*q11;
    float seg = 6.2832/q10;
    float m = (frac(a/seg) - 0.5)*seg;
    float dp = r*cos(m)/cos(3.1416/q10);
    float k = log(dp)*2.2 + q4;
    float nivel = frac(k);
    float lin = pow(1.0 - abs(nivel - 0.5)*2.0, 14.0);
    float idx = k - nivel;
    float alt = frac(idx*0.5);
    float3 col = lerp(float3(1.0, 0.75, 0.18), float3(0.05, 0.85, 0.45), step(0.25, alt));
    float3 c = col*lin*(0.6 + 0.6*q1 + 0.4*q16)*saturate(r*6.0);
    float rad2 = pow(abs(sin(m*q10*0.5 + k*3.1416)), 20.0);
    c += float3(0.5, 0.3, 1.0)*rad2*0.25*(0.4 + q3);
    c += float3(0.12, 0.04, 0.32)*(0.5 + 0.5*sin(k*3.1416));
    c += tex2D(sampler_main, uv).xyz*0.25;
""" + final(1.3) + "\n}"
    return p


def plasma_en_movimientos():
    """Plasma de bandas con mapeo de color indigo -> esmeralda -> oro; la mezcla de terminos
    de la formula cambia en cada seccion (como los movimientos de una suite) y la fase da un
    tiron en cada acento. El feedback con remolino suave le deja vetas."""
    p = nuevo("Plasma en Movimientos")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + compas() + f"""
    fa = fa + (0.008 + 0.04*q2 + 0.08*q16)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    m0 = m0 + (equal(sec, 0) - m0)*min(0.03*dt, 1);
    m1 = m1 + (equal(sec, 1) - m1)*min(0.03*dt, 1);
    m2 = m2 + (equal(sec, 2) - m2)*min(0.03*dt, 1);
    q10 = m0; q11 = m1; q12 = m2;
    zoom = 1.0 + 0.02*q1;
    """
    p.pixel = "rot = 0.01*sin(rad*5 - time*0.4);"
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x);
    float v = sin(d.x*5.0 + q4) + sin(d.y*6.0 - q4*0.7);
    v += q10*sin(r*14.0 - q4*2.0) + q11*sin(a*5.0 + r*6.0 - q4) + q12*sin(d.x*d.y*30.0 + q4);
    float l = 0.5 + 0.5*sin(v*1.6 + q4*0.3);
""" + RAMPA + """    float cresta = pow(abs(sin(v*3.0)), 12.0);
    float3 c = pal*(0.25 + 0.45*l) + float3(1.0, 0.85, 0.4)*cresta*(0.15 + 0.5*q3 + 0.3*q1);
    c = lerp(c, tex2D(sampler_main, uv).xyz, 0.3);
""" + final(1.2) + "\n}"
    p.warp = """shader_body
{
    ret = tex2D(sampler_main, uv).xyz*0.9;
}"""
    return p


def atractor_de_tres_brazos():
    """Fractal por recursion (sistema de funciones iteradas en el warp): la pantalla se copia en
    tres versiones giradas y a la mitad. El angulo de las copias avanza a saltos con los
    acentos del 7/8 (no continuo), y el bajo abre el atractor."""
    p = nuevo("Atractor de Tres Brazos")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + compas() + f"""
    obj = obj + acento*0.3*so;
    gi = gi + (obj - gi)*min(0.1*dt, 1) + 0.002*dt*sent;
    orb = orb + (0.002 + 0.008*q3)*dt;
    {acota("orb", DOSPI)}
    q20 = orb;
    q4 = gi + 0.25*sin(time*0.13);
    q5 = 1.9 - 0.25*q1;
    dd = 0.25 + 0.03*sin(time*0.19);
    q10 = dd*cos(orb);          q11 = dd*sin(orb);
    q12 = dd*cos(orb + 2.094);  q13 = dd*sin(orb + 2.094);
    q14 = dd*cos(orb + 4.189);  q15 = dd*sin(orb + 4.189);
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.16 + 0.06*q1 + value1*0.04;
    x = 0.5 + rr*sin(t*3 + q20*2)*q19*2;
    y = 0.5 + rr*sin(t*4 - q20)*q19*1.4;
    r = 0.9; g = 0.8 + 0.2*q3; b = 0.4; a = 0.8;
    """))
    p.warp = """shader_body
{
    float2 p = uv - 0.5;
    float ca = cos(q4);
    float sa = sin(q4);
    float2 d1 = (p - float2(q10, q11))*q5;
    float2 d2 = (p - float2(q12, q13))*q5;
    float2 d3 = (p - float2(q14, q15))*q5;
    float2 u1 = 0.5 + float2(d1.x*ca - d1.y*sa, d1.x*sa + d1.y*ca);
    float2 u2 = 0.5 + float2(d2.x*ca + d2.y*sa, -d2.x*sa + d2.y*ca);
    float2 u3 = 0.5 + float2(d3.x*sa - d3.y*ca, d3.x*ca + d3.y*sa);
    float m1 = step(abs(u1.x - 0.5), 0.49)*step(abs(u1.y - 0.5), 0.49);
    float m2 = step(abs(u2.x - 0.5), 0.49)*step(abs(u2.y - 0.5), 0.49);
    float m3 = step(abs(u3.x - 0.5), 0.49)*step(abs(u3.y - 0.5), 0.49);
    float3 c = tex2D(sampler_main, u1).xyz*m1*float3(0.5, 0.95, 0.7);
    c = max(c, tex2D(sampler_main, u2).xyz*m2*float3(1.0, 0.85, 0.5));
    c = max(c, tex2D(sampler_main, u3).xyz*m3*float3(0.7, 0.6, 1.0));
    ret = c*0.995 - 0.002;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.2 + GetBlur1(uv)*0.9 + GetBlur2(uv)*float3(0.2, 0.1, 0.6);
    float l = saturate(dot(c, float3(0.3, 0.4, 0.3))*0.8);
""" + RAMPA + """    c = lerp(c, pal*l*2.0, 0.5) + float3(0.04, 0.01, 0.1);
""" + final(1.6) + "\n}"
    return p


def corrientes_esmeralda():
    """Campo de flujo (senos cruzados que convergen) que arrastra chispas finas repartidas al
    azar; donde el flujo se junta la luz forma venas esmeralda con nucleo dorado sobre indigo.
    El flujo cambia de sentido con los acentos y los agudos lo aceleran."""
    p = nuevo("Corrientes Esmeralda")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + compas() + f"""
    fl = fl + (0.006 + 0.03*q2 + 0.04*q3)*dt*(0.5 + 0.5*sent);
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q5 = 0.009 + 0.008*q3 + 0.005*q1;
    q10 = sent;
    zoom = 1.0;
    """
    p.pixel = """
    a1 = x*5.0 + q4;
    b1 = y*4.0 - q4*0.6 + 0.8*sin(x*3.0 - q4*0.3);
    dx = q5*(sin(a1)*cos(b1) + 0.5*cos(y*9 + q4*1.4)*q10 + 0.7*sin(x*16 + 2*sin(y*5 + q4)));
    dy = q5*(-cos(a1)*sin(b1) + 0.5*sin(x*7 - q4*1.1) + 0.7*sin(y*13 - q4*0.8));
    """
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 0.3 + 0.4*q3; g = 1; b = 0.6;
    a = 0.25 + 0.3*min(q1, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.985, 0.993, 0.99) - 0.003;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = pow(saturate(dot(c, float3(0.3, 0.5, 0.2))*1.5), 1.4);
    float3 col = float3(0.04, 0.85, 0.45)*saturate(l*3.0) + float3(0.9, 0.5, -0.2)*saturate(l*3.0 - 1.5);
    c = max(col, 0.0) + GetBlur1(uv)*float3(0.15, 0.25, 0.4) + float3(0.05, 0.015, 0.12);
""" + final(1.5) + "\n}"
    return p


PRESETS = [caleidoscopio_heptagonal, espirografo_irregular, tunel_en_cinco, moire_de_rejillas,
           recursion_de_poligonos, plasma_en_movimientos, atractor_de_tres_brazos,
           corrientes_esmeralda]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
