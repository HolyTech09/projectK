"""Genera los presets projectK de Salsa (salsa, son cubano, timba, mambo).

Uso: python gen_salsa.py   -> regenera todo en presets_projectK/Salsa

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
remolinos, espirografos, plasma, recursion). Nada figurativo: ni objetos, ni paisajes, ni texto.
El genero se nota solo en la paleta (rojos, naranjas, dorados, magenta), en el caracter del
movimiento (giros calientes, cambios de sentido sincopados) y en como responde al ritmo:
- graves (q1)   -> pulso de escala/zoom y brillo del trazo;
- medios (q2)   -> giro y torsion de las curvas (congas, piano);
- agudos (q3)   -> destellos y detalle fino (timbales, campana, metales);
- q6 cuenta golpes de bajo; con ella se arma la sincopa (patron 3+2 de la clave: el sentido de
  giro o la fase cambia en los golpes 1-2-3 y 4-5 de cada ciclo de cinco).

Aspecto (medido en el probador): en shaders se usa (uv - 0.5)/aspect.yx (coordenadas en alturas);
en olas un circulo de radio R va con R*q19 en los dos ejes; en figuras x se escala por q8 e y por q9.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Salsa")
GENERO = "Salsa"
DOSPI = 6.2832


def ritmo(kb=0.80, km=0.85, kt=0.74, refr=0.13, umbral=1.22):
    """Bloque per_frame comun (salsa: caidas rapidas, tempo alto).

    q1 graves, q2 medios, q3 agudos (lo que pasa por encima del nivel normal, con caida),
    q6 contador de golpes de bajo (0..239), q7 envolvente del ultimo golpe contado,
    q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de ancho (1 en 16:9, 2 en la
    ventana chica de AIMP ~350x95) para estirar en x lo que deba llenar el formato ancho. Variables: dt (60/fps), golpe, tg.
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
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


def clave():
    """Sentido sincopado 3+2: +1 en los golpes 0,1,2 del ciclo de cinco y -1 en los 3,4.
    Deja 'sent' (suavizado) en la variable sent."""
    return """
    fase5 = cuenta % 5;
    objetivo = if(below(fase5, 2.5), 1, -1);
    sent = sent + (objetivo - sent)*min(0.18*dt, 1);
    """


def acota(var, periodo):
    """Corta un acumulador a un multiplo de su periodo visual (evita perdida de precision)."""
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def final(ganancia=1.4, pulso=0.18):
    """Cierre del comp: pulso de brillo con los graves y mapeo suave que no quema."""
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def fiebre_de_clave():
    """Rorschach: dos curvas finas (magenta y blanco rosado) que se retuercen con los medios, se
    reflejan en espejo izquierda/derecha y dejan estelas que se abren hacia afuera."""
    p = nuevo("Fiebre de Clave")
    p.base.update(decay=0.80, wave_alpha=0.0)
    p.frame = ritmo() + clave() + f"""
    tor = tor + (0.006 + 0.05*q2)*dt*sent;
    {acota("tor", DOSPI*10)}
    ab = ab + (0.004 + 0.012*q3)*dt;
    {acota("ab", DOSPI*10)}
    q4 = tor; q5 = ab;
    zoom = 1.012 + 0.05*q1;
    rot = 0;
    """
    # deformacion simetrica (respeta el espejo): estelas que suben y se ondulan
    p.pixel = """
    sx2 = x - 0.5;
    dx = 0.02*sin(y*9 + q5*2)*sx2;
    dy = -0.004 - 0.006*q1*cos(sx2*7);
    """
    curva = """
    t = sample*6.2832;
    u = sin(t*{a} + q4) * cos(t*{b} - q5*0.7);
    w = sin(t*{c} - q4*0.6) + 0.3*sin(t*5 + q5);
    s = 0.85 + 0.35*q1 + 0.05*value1;
    x = 0.5 + u*{ex}*q18*s*q19;
    y = 0.5 + w*{ey}*s*q19;
    r = {r}; g = {g} + 0.3*q3; b = {bb};
    a = 0.9;
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto=curva.format(a="2", b="1", c="3", ex="0.75", ey="0.32",
                                             r="1", g="0.05", bb="0.55")))
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto=curva.format(a="3", b="2", c="1", ex="0.55", ey="0.38",
                                             r="1", g="0.62", bb="0.3")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.93, 0.76, 0.87) - 0.028;
}"""
    p.comp = """shader_body
{
    float2 m = float2(0.5 + abs(uv.x - 0.5), uv.y);
    float2 m2 = float2(0.5 - abs(uv.x - 0.5), uv.y);
    float3 c = max(tex2D(sampler_main, m).xyz, tex2D(sampler_main, m2).xyz);
    c += GetBlur1(m)*float3(0.4, 0.12, 0.3) + GetBlur2(m)*float3(0.125, 0.015, 0.06);
""" + final(1.25) + "\n}"
    return p


def espiral_sincopada():
    """Tunel en espiral infinito: la imagen se va enroscando hacia afuera, y el sentido del giro
    se invierte con la sincopa de la clave (3 golpes a un lado, 2 al otro)."""
    p = nuevo("Espiral Sincopada")
    p.base.update(decay=0.94, wave_alpha=0.0)
    p.frame = ritmo() + clave() + f"""
    q10 = sent;
    fl = fl + (0.01 + 0.04*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    zoom = 1.0;
    """
    # tunel: zoom por pixel que late con el bajo; el giro crece hacia el centro y enrosca
    # los rayos en brazos (sin invertirse en las esquinas)
    p.pixel = """
    zoom = 1.035 + 0.07*q1 - 0.03*rad;
    rot = (0.1 + 0.1*q2)*q10*(1.2 - rad*1.2);
    """
    # seis rayos finos que salen del centro hasta los bordes del formato ancho
    p.olas.append(Ola(samples=600, aditiva=True, grueso=False, smoothing=0.0, por_punto="""
    k = int(sample*6);
    u = sample*6 - k;
    an = k*1.0472 + q4;
    rr = 0.02 + u*(0.45 + 0.1*q1)/q19 + value1*0.01;
    x = 0.5 + rr*cos(an)*q19;
    y = 0.5 + rr*sin(an)*q19;
    r = 1; g = if(k % 2, 0.08, 0.6); b = if(k % 2, 0.45, 0.05); a = (1 - u*0.6)*0.95*below(u, 0.98);
    """))
    p.olas.append(Ola(samples=256, aditiva=True, grueso=False, por_punto="""
    t = sample*6.2832;
    rr = 0.04 + 0.03*q3 + value2*0.03;
    x = 0.5 + rr*cos(t - q4)*q19;
    y = 0.5 + rr*sin(t - q4)*q19;
    r = 1; g = 0.85; b = 0.4; a = 0.4 + 0.6*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.98, 0.9, 0.94) - 0.01;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.15, 0.06, 0.09);
    c += float3(0.02, 0.0, 0.007);
""" + final(1.3) + "\n}"
    return p


def remolino_caliente():
    """Liquido que hierve: un campo de remolinos (sin/cos cruzados) arrastra la luz y un realce
    contra el desenfoque forma manchas y vetas que se reorganizan sin parar."""
    p = nuevo("Remolino Caliente")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + clave() + f"""
    fl = fl + (0.006 + 0.03*q2)*dt;
    {acota("fl", DOSPI*10)}
    hu = hu + (0.002 + 0.01*q3)*dt;
    {acota("hu", DOSPI)}
    q4 = fl; q5 = hu;
    q10 = sent;
    q11 = 1 + 2*min(q1, 1);
    zoom = 1.0 + 0.02*q1;
    """
    # el bajo acelera el flujo (q11) y la clave decide el sentido del remolino (q10)
    p.pixel = """
    dx = (0.005*sin(y*7.0 + q4*1.3) + 0.003*sin(rad*14 - q4*2))*q11;
    dy = (0.005*cos(x*6.0 - q4) + 0.003*cos(ang*3 + q4))*q11;
    rot = 0.02*sin(rad*6 - q4)*(0.5 + q2)*q10;
    """
    p.olas.append(Ola(samples=200, aditiva=True, grueso=True, puntos=True, por_punto="""
    t = sample*6.2832;
    rr = 0.2 + 0.15*sin(t*3 + q4) + value1*0.1;
    x = 0.5 + rr*cos(t*2 + q4)*q19*1.6*q18;
    y = 0.5 + rr*sin(t*3 - q4)*q19;
    r = 1; g = 0.4 + 0.4*q1; b = 0.2; a = 0.15 + 0.6*q1;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float3 b = GetBlur2(uv);
    c += (c - b)*0.04;
    c = saturate(c);
    float2 n = uv_orig*texsize.xy*texsize_noise_lq.zw*0.5 + rand_frame.xy;
    c += (tex2D(sampler_noise_lq, n).xyz - 0.5)*0.02;
    float calor = 0.5 + 0.5*sin(uv.x*13.0 + q4*2.0)*sin(uv.y*9.0 - q4);
    c += float3(0.03, 0.012, 0.004)*calor*(0.6 + q1);
    ret = c*0.965 - 0.006;
}"""
    # rampa de fuego por intensidad: negro -> rojo profundo -> naranja -> dorado -> blanco solo
    # en los picos; las bandas de isolinea van en magenta
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = saturate(dot(c, float3(0.4, 0.4, 0.2))*1.15);
    float3 fuego = float3(saturate(l*2.0), saturate(l*2.2 - 0.75)*0.8, saturate(l*3.0 - 2.4)*0.9);
    float banda = pow(abs(sin(l*9.0 + q5*2.0)), 8.0);
    c = fuego + float3(0.9, 0.05, 0.5)*banda*l*0.7;
""" + final(1.3) + "\n}"
    return p


def fractal_montuno():
    """Fractal por recursion (sistema de funciones iteradas en el warp): cada cuadro la pantalla
    se convierte en tres copias suyas giradas y a la mitad; el atractor que resulta se dobla con
    los medios, cambia de sentido con la clave y se abre con cada golpe de bajo."""
    p = nuevo("Fractal Montuno")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + clave() + f"""
    gi = gi + (0.004 + 0.03*q2)*dt*sent;
    {acota("gi", DOSPI)}
    orb = orb + (0.002 + 0.01*q3)*dt;
    {acota("orb", DOSPI)}
    q4 = gi + 0.3*sin(time*0.21);
    q5 = 1.9 - 0.25*q1;
    dd = 0.24 + 0.04*sin(time*0.17);
    q10 = dd*cos(orb);          q11 = dd*sin(orb);
    q12 = dd*cos(orb + 2.094);  q13 = dd*sin(orb + 2.094);
    q14 = dd*cos(orb + 4.189);  q15 = dd*sin(orb + 4.189);
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.10 + 0.05*q1 + value1*0.05;
    x = 0.5 + rr*cos(t*3)*cos(t)*q19*2;
    y = 0.5 + rr*cos(t*3)*sin(t)*q19*2;
    r = 1; g = 0.8; b = 0.3 + 0.4*q3; a = 1;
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
    float3 c = tex2D(sampler_main, u1).xyz*m1*float3(1.0, 0.85, 0.6);
    c = max(c, tex2D(sampler_main, u2).xyz*m2*float3(1.0, 0.55, 0.85));
    c = max(c, tex2D(sampler_main, u3).xyz*m3*float3(1.0, 0.95, 0.75));
    ret = c*0.995 - 0.002;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.3 + GetBlur1(uv)*1.0 + GetBlur2(uv)*float3(0.5, 0.1, 0.25);
    c = float3(c.r, c.g*0.8, c.b*0.85) + float3(0.08, 0.0, 0.03);
""" + final(1.8) + "\n}"
    return p


def espirografo_de_fuego():
    """Espirografo: un hipotrocoide dorado y otro magenta que cambian de numero de petalos cada
    cinco golpes, con eco de video invertido para una simetria doble y estelas que giran."""
    p = nuevo("Espirografo de Fuego")
    p.base.update(decay=0.94, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.4, echo_orient=3)
    p.frame = ritmo() + clave() + f"""
    k = int(cuenta/5) % 4;
    obj = if(equal(k,0), 4, if(equal(k,1), 6, if(equal(k,2), 8, 5)));
    nk = nk + (obj - nk)*min(0.08*dt, 1);
    q10 = nk;
    fa = fa + (0.01 + 0.06*q2)*dt*sent;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    va = va + (0.004 + 0.01*q2)*dt;
    {acota("va", DOSPI*10)}
    q12 = va;
    zoom = 1.0 + 0.04*q1;
    rot = 0.008*sent + 0.02*q2*sent;
    """
    p.pixel = "zoom = zoom - 0.02*rad;"
    # epitrocoides con d > 1: los lazos cruzan su propio centro (no se leen como flor); dos de
    # ellos a los lados que vagan en un lissajous lento para llenar el formato ancho
    # espirografo eliptico abierto: kk no entero deja la curva sin cerrar y en cambio
    # continuo; estirado a todo el ancho (q18) se lee como encaje de luz, no como flor
    epi = """
    t = sample*6.2832*2;
    kk = q10 + {dk};
    dd = 0.8 + 0.3*sin(q4*0.3) + 0.25*q3;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t*{fy}) - dd*sin(t*kk - q4*{s});
    sc = (0.40 + 0.05*q1 + 0.02*value1)/(1 + dd);
    ccx = 0.12*sin(q12*{fx});
    ccy = 0.06*cos(q12*1.3);
    x = 0.5 + (ccx + px*sc*1.9*q18)*q19;
    y = 0.5 + (ccy + py*sc)*q19;
    r = {r}; g = {g}; b = {b}; a = 0.5 + 0.2*q1;
    """
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="1", dk="0.5", fx="1", fy="1",
                                           r="1", g="0.72", b="0.15")))
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="-1", dk="1.25", fx="-1.3", fy="2",
                                           r="1", g="0.1", b="0.55")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.98, 0.88, 0.9) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.2 + GetBlur3(uv)*0.08;
    c += float3(0.02, 0.0, 0.007);
""" + final(1.1) + "\n}"
    return p


def plasma_de_timbal():
    """Plasma de interferencia: ondas senoidales cruzadas forman bandas finas que se doblan; el
    bajo empuja los anillos hacia afuera y los agudos encienden las crestas."""
    p = nuevo("Plasma de Timbal")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.012 + 0.05*q2)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.02 + 0.15*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    zoom = 1.0 + 0.02*q1; rot = 0;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    x = 0.5 + 0.42*sin(t*2 + q4)*q19*1.8;
    y = 0.5 + (0.35*sin(t*3 - q4) + value1*0.08)*q19;
    r = 1; g = 0.75; b = 0.25; a = 0.25 + 0.4*q3;
    """))
    p.warp = """shader_body
{
    float2 d = uv - 0.5;
    float3 c = tex2D(sampler_main, 0.5 + d*0.985).xyz;
    ret = c*float3(0.95, 0.85, 0.9) - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float v = sin(d.x*7.0 + q4) + sin(d.y*9.0 - q4*0.8) + sin(r*16.0 - q5*2.0)
            + sin((d.x + d.y)*6.0 + q4*1.3);
    float fino = pow(abs(sin(v*2.2)), 10.0);
    float suave = 0.5 + 0.5*sin(v*1.1 + q4*0.5);
    float3 pal = lerp(float3(0.6, 0.0, 0.2), float3(1.0, 0.5, 0.0), suave);
    float3 c = pal*(0.10 + 0.8*fino*(0.7 + 0.6*q3 + 0.4*q1));
    c += tex2D(sampler_main, uv).xyz*float3(1.0, 0.7, 0.4) + GetBlur1(uv)*float3(0.4, 0.15, 0.1);
""" + final(1.2) + "\n}"
    return p


def venas_de_mambo():
    """Venas de luz sobre negro: un campo de flujo con zonas que convergen (sin/cos cruzados,
    sin ruido) arrastra miles de chispas finas; donde el flujo se junta la luz se concentra en
    filamentos incandescentes que se ramifican. Los timbales (q3) dan un latigazo: el flujo se
    acelera, el campo se dobla y salta un trazo quebrado de luz blanca."""
    p = nuevo("Venas de Mambo")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + clave() + f"""
    fl = fl + (0.006 + 0.03*q2 + 0.05*q3)*dt*(0.6 + 0.4*sent);
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q5 = 0.005 + 0.007*q3 + 0.003*q1;
    q10 = sent;
    zoom = 1.0;
    """
    # flujo direccional fuerte; no es de divergencia nula a proposito: las lineas donde
    # converge acumulan la luz y forman las venas
    p.pixel = """
    a1 = x*6.0 + q4;
    b1 = y*4.5 - q4*0.7 + 0.9*sin(x*2.5 + q4*0.4);
    dx = q5*(sin(a1)*cos(b1) + 0.5*cos(y*11 + q4*1.7)*q10);
    dy = q5*(-cos(a1)*sin(b1) + 0.5*sin(x*9 - q4*1.3));
    """
    # semillas: puntos finos repartidos al azar en todo el cuadro
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 1; g = 0.45 + 0.4*q3; b = 0.12 + 0.3*q3;
    a = 0.4 + 0.4*min(q1, 1);
    """))
    # latigazo de los timbales: un trazo quebrado que cruza en angulo cambiante
    p.olas.append(Ola(samples=160, aditiva=True, grueso=False, smoothing=0.0, por_punto="""
    u = sample*2 - 1;
    an = q4*1.7;
    qx = u*0.9/q19;
    qy = value1*0.25;
    x = 0.5 + (qx*cos(an) - qy*sin(an))*q19;
    y = 0.5 + (qx*sin(an) + qy*cos(an))*q19;
    r = 1; g = 0.9; b = 0.7; a = min(q3*1.3, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.984, 0.97, 0.955) - 0.0045;
}"""
    # solo color: rampa rojo -> dorado -> nucleo blanco segun la intensidad acumulada
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = dot(c, float3(0.5, 0.35, 0.15));
    l = pow(saturate(l*1.5), 1.6)*1.6;
    float3 col = float3(saturate(l*3.5), saturate(l*3.0 - 0.6)*0.75, saturate(l*3.0 - 2.0));
    c = col + GetBlur1(uv)*float3(0.35, 0.06, 0.02);
""" + final(1.6) + "\n}"
    return p


def torbellino_triple():
    """Tres vortices que orbitan el centro y se tragan la luz en espirales enlazadas; el sentido
    de cada uno sigue la clave y el bajo los aprieta."""
    p = nuevo("Torbellino Triple")
    p.base.update(decay=0.98, wave_alpha=0.0)
    p.frame = ritmo() + clave() + f"""
    orb = orb + (0.004 + 0.02*q2)*dt;
    {acota("orb", DOSPI)}
    q4 = orb;
    q10 = 0.5 + 0.22*cos(orb)*q8;            q11 = 0.5 + 0.22*sin(orb)*q9;
    q12 = 0.5 + 0.22*cos(orb + 2.094)*q8;    q13 = 0.5 + 0.22*sin(orb + 2.094)*q9;
    q14 = 0.5 + 0.22*cos(orb + 4.189)*q8;    q15 = 0.5 + 0.22*sin(orb + 4.189)*q9;
    q16 = (0.004 + 0.005*q1 + 0.002*q2)*sent;
    zoom = 1.0;
    """
    p.pixel = """
    ax = x - q10; ay = y - q11; d1 = ax*ax + ay*ay + 0.006;
    bx = x - q12; by = y - q13; d2 = bx*bx + by*by + 0.006;
    ex = x - q14; ey = y - q15; d3 = ex*ex + ey*ey + 0.006;
    s = q16;
    dx = s*(-ay/d1 + by/d2 - ey/d3);
    dy = s*(ax/d1 - bx/d2 + ex/d3);
    zoom = 1.004 + 0.03*q1 - 0.015*rad;
    """
    # semillas: chispas repartidas en anillos que los vortices enroscan
    p.olas.append(Ola(samples=512, aditiva=True, grueso=True, puntos=True, por_punto="""
    k = int(sample*9);
    u = sample*9 - k;
    an = k*0.6981 + q4*2;
    rr = 0.04 + u*0.42 + value1*0.02;
    x = 0.5 + rr*cos(an)*q19*1.7;
    y = 0.5 + rr*sin(an)*q19;
    r = 1; g = if(k % 3, 0.15, 0.7) + 0.25*q7; b = if(k % 3, 0.4, 0.1); a = (0.45 + 0.55*min(q1 + q7*0.5, 1))*below(u, 0.97);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.975, 0.92, 0.95) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.4;
    c = float3(c.r, c.g*0.85, c.b) + float3(0.09, 0.01, 0.04);
""" + final(1.5) + "\n}"
    return p


PRESETS = [fiebre_de_clave, espiral_sincopada, remolino_caliente, fractal_montuno,
           espirografo_de_fuego, plasma_de_timbal, venas_de_mambo, torbellino_triple]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
