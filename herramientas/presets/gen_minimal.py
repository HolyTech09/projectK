"""Genera los presets projectK de Minimal (minimal techno, microhouse, click).

Uso: python gen_minimal.py   -> regenera todo en presets_projectK/Minimal

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, moire, tuneles,
caleidoscopio, plasma, flujos). Nada figurativo: ni objetos, ni paisajes, ni texto.
El genero se nota solo en la paleta y en la contencion:
- paleta: blanco hueso y grises sobre un fondo grafito casi negro, con UN unico acento cian
  (reservado para los clics de agudos o para un solo elemento de cada preset);
- movimiento: muy pocos elementos, microvariaciones lentas (fases que derivan, angulos que se
  corren unas decimas), nada de giros bruscos; mucha negrura elegante;
- ritmo: el bombo en negras da un pulso corto y seco de escala/brillo (caida rapida), los medios
  tuercen apenas un angulo o una forma, y los agudos (hi-hats, clics) encienden puntos finos cian.

Las 8 tecnicas:
  1. Rejilla Respirante  - moire de dos rejillas de lineas finas casi paralelas; el bombo cambia el
                           paso y los medios el angulo entre ellas (las franjas de batido viajan).
  2. Onda Expansiva      - ondas concentricas: cada bombo emite un anillo fino desde el centro que
                           se expande y se apaga (edades de los ultimos 4 golpes en q10..q13);
                           uno de cada cuatro es cian.
  3. Hilo Constante      - un solo hilo lissajous 3:2 cuya fase deriva muy lento, con estela; un
                           cursor cian lo recorre a la velocidad de los medios.
  4. Tunel Ortogonal     - tunel infinito de marcos cuadrados finos (distancia de Chebyshev 1/d);
                           el bombo empuja el viaje, un marco de cada ocho es cian.
  5. Reticula en Deriva  - reticula de puntos que un campo de flujo lento desplaza; el bombo crece
                           los puntos y los agudos encienden puntos sueltos en cian.
  6. Humo de Grafito     - advecion: un trazo de onda fino arrastrado por un campo de flujo por
                           pixel deja filamentos de humo gris que se ramifican.
  7. Isolinea Fria       - plasma grafito de muy bajo contraste con curvas de nivel finas hueso y
                           una sola isolinea cian que respira con el bombo.
  8. Simetria Seis       - caleidoscopio de 6 pliegues sobre el feedback de tres rectas finas que
                           giran despacio: red cristalina de 6 ejes con estelas hacia afuera.

Sincronia comun (ver ritmo()): q1 = graves (caida corta normalizada por fps), q2 = medios,
q3 = agudos, q6 = cuenta de golpes (0..63), q7 = envolvente del ultimo golpe contado.
Aspecto: en shaders (uv - 0.5)/aspect.yx (coordenadas en alturas); en olas un circulo de radio R
va con R*q19 en los dos ejes y q18 estira en x lo que deba llenar el formato ancho.
Fondo: final() suma un grafito tenue para que la negrura no sea vacio.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402,F401

CARPETA = os.path.join(RAIZ, "presets_projectK", "Minimal")
GENERO = "Minimal"
DOSPI = 6.2832

HUESO = "float3(0.93, 0.90, 0.82)"
CIAN = "float3(0.0, 0.80, 0.95)"


def ritmo(kb=0.76, km=0.86, kt=0.70, refr=0.18, umbral=1.2):
    """Bloque per_frame comun (minimal: bombo seco en negras, caida corta).

    q1 graves, q2 medios, q3 agudos (lo que pasa del nivel normal, con caida por fps),
    q6 contador de golpes (0..63), q7 envolvente del ultimo golpe contado,
    q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de ancho. Variables: dt, golpe.
    """
    return f"""
    dt = 60/max(fps, 15);
    eb = max(bass - max(1.05, bass_att*0.9), 0);
    em = max(mid - max(1.0, mid_att*0.9), 0);
    et = max(treb - max(1.0, treb_att*0.9), 0);
    vb = max(vb*pow({kb}, dt), min(eb*2.4, 1.2));
    vm = max(vm*pow({km}, dt), min(em*2.2, 1.2));
    vt = max(vt*pow({kt}, dt), min(et*2.4, 1.2));
    golpe = above(bass, max(1.15, bass_att*{umbral}))*above(time, tg + {refr});
    tg = if(golpe, time, tg);
    cuenta = cuenta + golpe;
    cuenta = cuenta - int(cuenta/64)*64;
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


def final(ganancia=1.4, pulso=0.4):
    """Cierre del comp: fondo grafito tenue, pulso de brillo con el bombo y mapeo que no quema."""
    base = 1.0 - pulso*0.5
    return f"""    c += float3(0.062, 0.062, 0.068)*(1.0 - 0.3*length(uv - 0.5));
    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# --------------------------------------------------------------------------- 1
def rejilla_respirante():
    """Moire: dos rejillas de lineas finas casi paralelas. El angulo entre ellas (medios) y el
    paso (bombo) cambian unas decimas y las franjas de batido gigantes viajan por la pantalla.
    Donde se cruzan las lineas hay puntos hueso; los agudos encienden en cian las crestas."""
    p = nuevo("Rejilla Respirante")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    ga = ga + (0.0015 + 0.004*q2)*dt;
    {acota("ga", DOSPI)}
    db = db + (0.002 + 0.006*q2)*dt;
    {acota("db", DOSPI)}
    q4 = ga + 0.3*sin(time*0.05);
    q5 = 0.05 + 0.025*sin(db) + 0.02*q2;
    q10 = 44.0*(1.0 + 0.05*q1);
    ph = ph + (0.05 + 0.4*q1)*dt;
    {acota("ph", DOSPI*10)}
    q11 = ph;
    """
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float a1 = q4;
    float a2 = q4 + q5;
    float s1 = dot(d, float2(cos(a1), sin(a1)));
    float s2 = dot(d, float2(cos(a2), sin(a2)));
    float l1 = pow(abs(cos(s1*q10)), 40.0);
    float l2 = pow(abs(cos(s2*q10 + q11*0.2)), 40.0);
    float bat = 0.5 + 0.5*cos((s1 - s2)*q10*2.0 - q11*0.2);
    float vin = saturate(1.2 - length(d)*1.1);
    float3 c = """ + HUESO + """*((l1 + l2)*0.18 + l1*l2*1.1)*vin*(0.6 + 0.7*q1);
    c += """ + CIAN + """*l1*l2*pow(bat, 6.0)*(0.15 + 1.2*q3)*vin;
""" + final(1.4) + "\n}"
    return p


# --------------------------------------------------------------------------- 2
def onda_expansiva():
    """Ondas concentricas emitidas por el bombo: el per_frame guarda la edad de los ultimos cuatro
    golpes y el comp dibuja un anillo fino por golpe que se expande y se apaga (sin feedback, asi
    que siempre es nitido). Uno de cada cuatro anillos es cian; los medios achatan apenas los
    anillos (eje que gira) y los agudos los hacen chispear."""
    p = nuevo("Onda Expansiva")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    t4 = if(golpe, t3, t4); t3 = if(golpe, t2, t3); t2 = if(golpe, t1, t2); t1 = if(golpe, time, t1);
    f4 = if(golpe, f3, f4); f3 = if(golpe, f2, f3); f2 = if(golpe, f1, f2);
    f1 = if(golpe, equal(cuenta % 4, 0), f1);
    q10 = min(time - t1, 9); q11 = min(time - t2, 9); q12 = min(time - t3, 9); q13 = min(time - t4, 9);
    q14 = f1; q15 = f2; q16 = f3; q17 = f4;
    eje = eje + (0.002 + 0.01*q2)*dt;
    {acota("eje", DOSPI)}
    q4 = eje;
    q5 = 1 + 0.1*q2;
    q20 = 0.02*sin(time*0.07); q21 = 0.015*cos(time*0.09);
    """
    anillo = """
    float e{n} = 0.03 + q1{m}*0.55;
    float w{n} = pow(saturate(1.0 - abs(r - e{n})*70.0), 2.0)*exp(-q1{m}*0.9)*1.4;
    c += lerp(""" + HUESO + """, """ + CIAN + """, q1{k})*w{n};"""
    cuerpo = "".join(anillo.format(n=n, m=n, k=n + 4) for n in range(4))
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx - float2(q20, q21);
    float ca = cos(q4);
    float sa = sin(q4);
    d = float2(d.x*ca - d.y*sa, d.x*sa + d.y*ca);
    d = float2(d.x/q5, d.y*q5);
    float r = length(d);
    float3 c = float3(0.0, 0.0, 0.0);""" + cuerpo + """
    float an = atan2(d.y, d.x);
    float chis = pow(saturate(sin(an*37.0 + time*3.0)*sin(an*23.0 - time*2.0)), 12.0);
    c += """ + CIAN + """*chis*pow(saturate(1.0 - abs(r - 0.03 - q10*0.55)*60.0), 2.0)*q3*1.5;
    c += """ + HUESO + """*0.25*pow(saturate(1.0 - abs(r - 0.03)*120.0), 2.0)*(0.4 + q1);
""" + final(1.5) + "\n}"
    return p


# --------------------------------------------------------------------------- 3
def hilo_constante():
    """Un solo hilo: lissajous 3:2 cuya fase deriva lentisimo (microvariacion), con estela que se
    va torciendo. Un cursor cian lo recorre a la velocidad de los medios; el bombo abre la curva."""
    p = nuevo("Hilo Constante")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.0015 + 0.004*q2)*dt;
    {acota("fa", DOSPI*10)}
    cu = cu + (0.003 + 0.02*q2)*dt;
    cu = cu - int(cu);
    q4 = fa; q5 = cu;
    zoom = 1.004 + 0.02*q1;
    rot = 0.002*sin(time*0.11);
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.0, por_punto="""
    t = sample*6.2832;
    s = 1 + 0.12*q1;
    x = 0.5 + 0.40*sin(t*3 + q4)*q19*q18*s;
    y = 0.5 + 0.36*sin(t*2 + q4*0.37)*q19*s;
    r = 0.93; g = 0.9; b = 0.82; a = 0.45 + 0.35*q1;
    """))
    p.olas.append(Ola(samples=40, aditiva=True, grueso=True, smoothing=0.0, por_punto="""
    t = (q5 + sample*0.035)*6.2832;
    s = 1 + 0.12*q1;
    x = 0.5 + 0.40*sin(t*3 + q4)*q19*q18*s;
    y = 0.5 + 0.36*sin(t*2 + q4*0.37)*q19*s;
    r = 0.05; g = 0.82; b = 1; a = (0.5 + 0.5*min(q3 + q2, 1))*sample;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.93 - 0.003;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.3;
""" + final(1.5) + "\n}"
    return p


# --------------------------------------------------------------------------- 4
def tunel_ortogonal():
    """Tunel infinito de marcos cuadrados finos (distancia de Chebyshev invertida). El bombo
    empuja el viaje con un tiron corto, los medios tuercen el tunel unas decimas y uno de cada
    ocho marcos es cian; los agudos hacen chispear los marcos cercanos."""
    p = nuevo("Tunel Ortogonal")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    vi = vi + (0.008 + 0.06*q1)*dt;
    {acota("vi", 80)}
    q4 = vi;
    tw = tw + (0.001 + 0.004*q2)*dt*sign(sin(time*0.04) + 0.01);
    {acota("tw", DOSPI*10)}
    q5 = 0.12*sin(tw) + 0.03*q2;
    q10 = 0.03*sin(time*0.07); q11 = 0.02*cos(time*0.05);
    """
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx - float2(q10, q11);
    float ca = cos(q5);
    float sa = sin(q5);
    d = float2(d.x*ca - d.y*sa, d.x*sa + d.y*ca);
    float ch = max(abs(d.x), abs(d.y)) + 0.0001;
    float z = 0.5/ch + q4;
    float lin = pow(abs(cos(z*3.14159)), 30.0);
    float prof = saturate(ch*5.0 - 0.15);
    float sel = step(0.875, frac(z*0.125 + 0.0625));
    float chis = 0.5 + 0.5*sin((d.x + d.y)*60.0 + z*9.0);
    float3 c = lerp(""" + HUESO + """*0.75, """ + CIAN + """, sel)*lin*prof*(0.7 + 0.6*q1);
    c += """ + HUESO + """*lin*prof*prof*pow(chis, 8.0)*q3*0.8;
""" + final(1.5) + "\n}"
    return p


# --------------------------------------------------------------------------- 5
def reticula_en_deriva():
    """Reticula de puntos desplazada por un campo de flujo lento: la cuadricula se ondula como
    una tela respirando. El bombo crece los puntos; los agudos encienden puntos sueltos en cian
    (los clics finos del hi-hat)."""
    p = nuevo("Reticula en Deriva")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.002 + 0.012*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    ck = ck + (0.05 + 0.4*q3)*dt;
    {acota("ck", 1000)}
    q5 = int(ck)*0.618;
    q10 = 0.11 + 0.08*q1;
    """
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float2 p = d*16.0;
    p += 0.45*float2(sin(p.y*0.35 + q4), cos(p.x*0.3 - q4*0.8));
    p += 0.2*float2(sin(length(d)*9.0 - q4*1.7), 0.0);
    float2 f = frac(p) - 0.5;
    float2 id = p - frac(p);
    float pt = smoothstep(q10, q10*0.4, length(f));
    float h = frac(sin(dot(id, float2(12.9898, 78.233)))*43758.5);
    float clic = step(0.94 - 0.1*min(q3, 1.0), frac(h + q5));
    float vin = saturate(1.25 - length(d)*1.2);
    float3 c = """ + HUESO + """*pt*vin*(0.55 + 0.5*h)*(1.0 - clic*0.6);
    c += """ + CIAN + """*pt*clic*vin*(0.3 + 1.1*q3);
""" + final(1.6) + "\n}"
    return p


# --------------------------------------------------------------------------- 6
def humo_de_grafito():
    """Advecion: un trazo fino de onda (horizontal, que cruza todo el ancho) es arrastrado por un
    campo de flujo per_pixel; el feedback lo convierte en filamentos de humo gris que se
    ramifican. El bombo acelera el flujo; los agudos tinen de cian el trazo nuevo."""
    p = nuevo("Humo de Grafito")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.004 + 0.012*q2 + 0.01*q1)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q5 = 0.003 + 0.005*q1;
    zoom = 1.0;
    """
    p.pixel = """
    a1 = x*5.0 + q4;
    b1 = y*4.0 - q4*0.6 + 0.8*sin(x*2.0 + q4*0.3);
    dx = q5*(sin(a1)*cos(b1) + 0.4*cos(y*9 + q4));
    dy = q5*(-cos(a1)*sin(b1)) - 0.0015;
    """
    p.olas.append(Ola(samples=400, aditiva=True, grueso=False, smoothing=0.3, por_punto="""
    x = sample;
    y = 0.36 + 0.03*sin(sample*9 + q4*2) + value1*0.05;
    cia = min(q3, 1);
    r = 0.93 - 0.85*cia; g = 0.9 - 0.08*cia; b = 0.82 + 0.15*cia;
    a = 0.35 + 0.5*q1;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.982 - 0.0035;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = dot(c, float3(0.4, 0.4, 0.2));
    float cia = saturate(c.b - c.r);
    c = lerp(float3(l, l, l*0.95), c, saturate(cia*3.0))*1.2 + GetBlur1(uv)*0.2;
""" + final(1.5) + "\n}"
    return p


# --------------------------------------------------------------------------- 7
def isolinea_fria():
    """Plasma grafito de muy bajo contraste (gris sobre negro) con curvas de nivel finas en hueso;
    una sola isolinea es cian y respira con el bombo (su nivel sube y baja). Los medios
    tuercen el campo; el plasma hierve lentisimo."""
    p = nuevo("Isolinea Fria")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.003 + 0.01*q2)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.002 + 0.02*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    q10 = 0.25*q7;
    """
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float v = sin(d.x*3.1 + q4) + sin(d.y*3.7 - q4*0.7) + sin(length(d - float2(0.2*sin(q5), 0.1))*5.0 - q5)
            + sin((d.x - d.y)*2.3 + q5*0.6);
    float niv = pow(abs(sin(v*3.14159)), 50.0);
    float cia = pow(saturate(1.0 - abs(v - 0.5 - q10)*14.0), 3.0);
    float fondo = saturate(v*0.25 + 0.5);
    float3 c = float3(0.06, 0.06, 0.065)*fondo*fondo;
    c += """ + HUESO + """*niv*(0.25 + 0.35*q1)*(1.0 - cia);
    c += """ + CIAN + """*cia*(0.5 + 0.8*q1);
""" + final(1.4) + "\n}"
    return p


# --------------------------------------------------------------------------- 8
def simetria_seis():
    """Caleidoscopio de 6 pliegues sobre el feedback de tres rectas finas hueso que giran muy
    despacio; el centro del caleidoscopio deriva unas centesimas. Los agudos siembran puntos cian
    en las rectas y el bombo las separa y empuja la estela hacia afuera."""
    p = nuevo("Simetria Seis")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.002 + 0.008*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    q10 = 0.03*sin(time*0.05); q11 = 0.02*cos(time*0.04);
    zoom = 1.01 + 0.03*q1;
    """
    p.pixel = "zoom = zoom + 0.01*rad;"
    # tres rectas largas que cruzan cerca del centro y giran despacio: el caleidoscopio las
    # convierte en una red cristalina de 6 ejes (no en una flor)
    p.olas.append(Ola(samples=450, aditiva=True, grueso=False, smoothing=0.0, por_punto="""
    k = int(sample*3);
    u = sample*3 - k;
    an = q4*(0.6 + k*0.25) + k*2.1;
    off = 0.08 + 0.09*k + 0.03*q1;
    l = (u - 0.5)*1.4;
    px = l*cos(an) - off*sin(an);
    py = l*sin(an) + off*cos(an);
    x = 0.5 + px*q19;
    y = 0.5 + py*q19 + value1*0.01;
    r = 0.93; g = 0.9; b = 0.82; a = (0.25 + 0.4*q1)*(1 - abs(u - 0.5)*1.6);
    """))
    p.olas.append(Ola(samples=16, aditiva=True, grueso=True, puntos=True, por_punto="""
    k = rand(3);
    an = q4*(0.6 + k*0.25) + k*2.1;
    off = 0.08 + 0.09*k + 0.03*q1;
    l = (rand(100)*0.01 - 0.5)*0.7;
    x = 0.5 + (l*cos(an) - off*sin(an))*q19;
    y = 0.5 + (l*sin(an) + off*cos(an))*q19;
    r = 0.05; g = 0.82; b = 1; a = min(q3*1.2, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.92 - 0.004;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx - float2(q10, q11);
    float r = length(d);
    float a = atan2(d.y, d.x) + q4*0.1;
    float seg = 1.0472;
    float m = abs(frac(a/seg) - 0.5)*seg;
    float2 u = 0.5 + float2(cos(m), sin(m))*r*aspect.yx;
    float3 c = tex2D(sampler_main, u).xyz*1.3 + GetBlur1(u)*0.3;
""" + final(1.4) + "\n}"
    return p


PRESETS = [rejilla_respirante, onda_expansiva, hilo_constante, tunel_ortogonal,
           reticula_en_deriva, humo_de_grafito, isolinea_fria, simetria_seis]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
