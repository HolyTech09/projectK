"""Genera los presets projectK de Post-Rock (post-rock, crescendo-core, shoegaze instrumental).

Uso: python gen_post_rock.py   -> regenera todo en presets_projectK/Post-Rock

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
tuneles, espirografos, moire, plasma, recursion). Nada figurativo: ni objetos, ni paisajes, ni
texto. El genero se nota solo en la paleta (azul glaciar, gris, dorado tenue), en el caracter del
movimiento (lento, paciente, que se va apilando) y en como responde al ritmo:
- graves (q1)   -> pulso de escala/zoom y brillo;
- medios (q2)   -> giro y forma de las curvas (guitarras en tremolo);
- agudos (q3)   -> destellos finos (platillos, arpegios);
- q20 CARGA del crescendo (0..1): sube despacio mientras hay energia (golpes de graves, medios y
  agudos) y baja despacio en calma. Cada preset empieza minimo (solo gris/azul, una capa) y con
  la carga va sumando capas: mas curvas, mas fuentes, mas brazos, mas brillo; q22 (la parte alta
  de la carga, > 0.65) es el climax, el unico momento en que aparece el dorado.
  q21 es la carga suavizada en S; la respuesta es acumulativa, no por golpe suelto.

Tecnicas (una distinta por preset):
  1. Capas Sucesivas      - caleidoscopio de 6 pliegues sobre feedback en remolino; la segunda curva
                            semilla (dorada) entra con la carga.
  2. Tunel de Hielo       - tunel procedural (1/r, angulo) en el comp; anillos siempre, brazos que
                            se suman con la carga y anillos dorados en el climax.
  3. Espirografo Paciente - hipotrocoide abierto cuyo numero de lazos crece con la carga, con
                            estelas que se hunden hacia el centro (zoom < 1).
  4. Moire Creciente      - interferencia de anillos de tres fuentes en orbita; la tercera fuente se
                            suma con la carga.
  5. Deshielo Liquido     - plasma liquido por feedback (flujo per_pixel) con isolineas cuyo numero
                            aumenta con la carga.
  6. Recursion Gris       - poligonos de contorno anidados al infinito (zoom < 1 + giro); el hexagono
                            y el triangulo se suman con la carga.
  7. Filamentos Lentos    - chispas arrastradas por un vortice espiral que dejan filamentos; un
                            segundo enjambre dorado entra con la carga.
  8. Halo Espectral       - anillo de espectro con centro que deambula, expandido en ondas torcidas
                            (zoom > 1 con giro por radio); se deforma mas con la carga.

Aspecto: en shaders se usa (uv - 0.5)/aspect.yx (coordenadas en alturas); en olas un circulo de
radio R va con R*q19 en los dos ejes; en figuras x se escala por q8 e y por q9. q18 estira en x lo
que deba llenar el formato ancho.
Notas: frac() no existe en las ecuaciones (usar v - int(v)); en el comp uv.y = 0 es arriba.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Post-Rock")
GENERO = "Post-Rock"
DOSPI = 6.2832

# paleta (HLSL)
AZ = "float3(0.42, 0.68, 1.0)"     # azul glaciar
GR = "float3(0.55, 0.59, 0.65)"    # gris frio
OR = "float3(0.85, 0.64, 0.28)"    # dorado tenue


def ritmo(kb=0.88, km=0.90, kt=0.80, refr=0.2, umbral=1.22):
    """Bloque per_frame comun (caidas medias: post-rock respira).

    q1 graves, q2 medios, q3 agudos, q6 cuenta de golpes (0..239), q7 envolvente del golpe,
    q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de ancho. Variables: dt (60/fps).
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


def crescendo(sube=0.0045, baja=0.0009):
    """Carga acumulativa del crescendo (q20 0..1, q21 en S, q22 climax 0..1).

    Sube con la energia (golpes de las tres bandas + nivel sostenido) y baja despacio: con ritmo
    constante se llena en ~20 s y en calma se vacia en ~20 s.
    """
    return f"""
    act = min(q1 + 0.6*q2 + 0.3*q3 + 0.4*max(bass_att + mid_att - 1.9, 0), 2);
    carga = carga + ({sube}*act - {baja})*dt;
    carga = min(max(carga, 0), 1);
    q20 = carga;
    q21 = carga*carga*(3 - 2*carga);
    q22 = max(carga - 0.65, 0)/0.35;
    """


def acota(var, periodo):
    """Corta un acumulador a un multiplo de su periodo visual (evita perdida de precision)."""
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def final(ganancia=1.4, pulso=0.2):
    """Cierre del comp: pulso de brillo con los graves, crece con la carga, mapeo que no quema."""
    base = 1.0 - pulso*0.5
    return f"""    c *= ({base:.3f} + {pulso:.3f}*min(q1, 1.0))*(0.82 + 0.3*q21);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def capas_sucesivas():
    """Caleidoscopio de 6 pliegues sobre un feedback que se enrosca: una curva azul siempre, una
    dorada que entra con la carga; el remolino se aprieta con los medios."""
    p = nuevo("Capas Sucesivas")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + crescendo() + f"""
    gi = gi + (0.003 + 0.02*q2 + 0.004*q20)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    zoom = 1.012 + 0.04*q1 + 0.01*q20;
    rot = 0.003 + 0.012*q2;
    """
    p.pixel = "rot = rot + 0.04*sin(rad*6 - q4*2)*(0.3 + q2);"
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, smoothing=0.3, por_punto="""
    t = sample*6.2832;
    rr = 0.07 + 0.04*q1 + value1*0.03;
    x = 0.5 + (0.16 + rr*sin(t*3 + q4))*q19;
    y = 0.5 + (0.05 + rr*cos(t*2 - q4*0.7))*q19;
    r = 0.45 + 0.2*q3; g = 0.7 + 0.2*q3; b = 1; a = 0.8;
    """))
    p.olas.append(Ola(samples=300, aditiva=True, grueso=False, smoothing=0.3, por_punto="""
    t = sample*6.2832;
    rr = 0.1 + 0.06*q1 + value2*0.04;
    x = 0.5 + (0.3 + rr*cos(t*2 + q4*1.3))*q19;
    y = 0.5 + (rr*sin(t*5 - q4))*q19;
    r = 0.9; g = 0.68; b = 0.3; a = 0.9*q21;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.962, 0.975) - 0.006;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x) + q4*0.2;
    float seg = 1.0472;
    a = abs(frac(a/seg + 0.5) - 0.5)*seg;
    float2 k = 0.5 + float2(cos(a), sin(a))*r*aspect.yx;
    float3 c = tex2D(sampler_main, k).xyz + GetBlur1(k)*0.35;
    c += """ + GR + """*0.03;
""" + final(1.4) + "\n}"
    return p


def tunel_de_hielo():
    """Tunel procedural: anillos azules que viajan con el bajo; con la carga se suman brazos
    grises en espiral y en el climax anillos dorados intercalados."""
    p = nuevo("Tunel de Hielo")
    p.base.update(decay=0.8, wave_alpha=0.0)
    p.frame = ritmo() + crescendo() + f"""
    viaje = viaje + (0.004 + 0.03*q1 + 0.01*q20)*dt;
    {acota("viaje", 40)}
    q4 = viaje;
    tw = tw + (0.002 + 0.012*q2)*dt;
    {acota("tw", DOSPI*10)}
    q5 = tw;
    q10 = 0.06*sin(time*0.23); q11 = 0.04*cos(time*0.19);
    """
    # destellos finos de los agudos (quedan en el feedback y el comp los suma)
    p.olas.append(Ola(samples=120, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 0.7; g = 0.85; b = 1; a = min(q3*1.2, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.85 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx - float2(q10, q11);
    float r = length(d) + 0.001;
    float a = atan2(d.y, d.x);
    float z = 0.3/r + q4;
    float an = pow(abs(sin(z*3.1416)), 14.0);
    float br = pow(abs(sin(a*6.0 + z*0.6 + q5)), 24.0)*saturate(q20*2.0);
    float br2 = pow(abs(sin(a*12.0 - z*0.9 - q5)), 30.0)*saturate(q20*2.0 - 1.0);
    float oro = pow(abs(sin(z*1.5708 + 0.8)), 40.0)*q22;
    float fade = saturate(r*2.5)*saturate(1.6 - r);
    float3 c = """ + AZ + """*an*(0.45 + 0.8*q1) + """ + GR + """*(br + br2)*0.8 + """ + OR + """*oro*1.2;
    c = c*fade + """ + GR + """*0.04*fade;
    c += tex2D(sampler_main, uv).xyz*0.8;
""" + final(1.3) + "\n}"
    return p


def espirografo_paciente():
    """Hipotrocoide abierto: el numero de lazos pasa de 3 a 8 a medida que crece la carga; las
    estelas se hunden hacia el centro. En el climax entra una segunda curva dorada."""
    p = nuevo("Espirografo Paciente")
    p.base.update(decay=1.0, wave_alpha=0.0, tex_wrap=0)
    p.frame = ritmo() + crescendo() + f"""
    obj = 3 + int(q20*5.5);
    nk = nk + (obj - nk)*min(0.02*dt, 1);
    q10 = nk;
    fa = fa + (0.004 + 0.03*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 0.988 - 0.02*q1;
    rot = 0.006 + 0.015*q2;
    """
    curva = """
    t = sample*6.2832*2;
    kk = q10 + {dk};
    px = cos(t) + {dd}*cos(t*kk + q4*{s});
    py = sin(t) - {dd}*sin(t*kk + q4*{s});
    sc = ({esc} + 0.06*q1 + 0.02*value1)/(1 + {dd});
    x = 0.5 + px*sc*q19*1.7*q18;
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g}; b = {b}; a = {a};
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=curva.format(dk="0.37", dd="1.35", s="1", esc="0.5",
                                             r="0.5 + 0.2*q3", g="0.72 + 0.2*q3", b="1",
                                             a="0.55 + 0.3*q1")))
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=curva.format(dk="1.13", dd="1.2", s="-1.3", esc="0.55",
                                             r="0.9", g="0.68", b="0.3", a="0.8*q22 + 0.25*q21")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.955, 0.965, 0.98) - 0.005;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.3 + GetBlur3(uv)*""" + GR + """*0.2;
""" + final(1.3) + "\n}"
    return p


def moire_creciente():
    """Moire de interferencia: dos fuentes de anillos en orbita lenta; la tercera fuente se suma
    con la carga y en el climax las crestas coinciden en dorado."""
    p = nuevo("Moire Creciente")
    p.base.update(decay=0.7, wave_alpha=0.0)
    p.frame = ritmo() + crescendo() + f"""
    orb = orb + (0.002 + 0.008*q2)*dt;
    {acota("orb", DOSPI)}
    fa = fa + (0.02 + 0.12*q1)*dt;
    {acota("fa", DOSPI*20)}
    q5 = fa;
    q10 = 0.32*cos(orb);          q11 = 0.18*sin(orb*2);
    q12 = 0.32*cos(orb + 3.1416); q13 = 0.18*sin(orb*2 + 3.1416);
    q14 = 0.25*sin(orb*1.5);      q15 = 0.22*cos(orb);
    q16 = 30 + 7*q1;
    """
    p.olas.append(Ola(samples=100, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 0.8; g = 0.9; b = 1; a = min(q3*1.2, 1);
    """))
    p.warp = """shader_body
{
    ret = tex2D(sampler_main, uv).xyz*0.8 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r1 = length(d - float2(q10, q11));
    float r2 = length(d - float2(q12, q13));
    float r3 = length(d - float2(q14, q15));
    float w3 = saturate(q20*1.6);
    float v = sin(r1*q16 - q5) + sin(r2*q16 + q5*0.7) + w3*sin(r3*q16*0.8 - q5*1.2);
    float lin = pow(saturate(abs(v)/(2.0 + w3)), 2.0);
    float cresta = pow(saturate((v - 1.6)/(1.0 + w3)), 2.0)*q22;
    float3 c = lerp(""" + GR + """*0.5, """ + AZ + """, lin)*lin*(1.2 + 0.6*q1) + """ + OR + """*cresta*1.4;
    c += tex2D(sampler_main, uv).xyz;
""" + final(2.2) + "\n}"
    return p


def deshielo_liquido():
    """Plasma liquido: dos lineas de onda se disuelven en un flujo per_pixel; el comp pinta
    isolineas cuyo numero crece con la carga (las capas del crescendo)."""
    p = nuevo("Deshielo Liquido")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + crescendo() + f"""
    fl = fl + (0.004 + 0.02*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q5 = 0.003 + 0.005*q1 + 0.002*q20;
    q10 = 3 + 9*q21;
    zoom = 1.0 + 0.015*q1;
    """
    p.pixel = """
    dx = q5*(sin(y*5.0 + q4) + 0.6*sin(rad*9 - q4*1.4));
    dy = q5*(cos(x*4.0 - q4*0.8) + 0.6*cos(ang*2 + q4));
    """
    for k, (col, alfa) in enumerate((("r = 0.5; g = 0.7; b = 1;", "0.7 + 0.3*q1"),
                                    ("r = 0.85; g = 0.68; b = 0.35;", "0.15 + 0.8*q21"))):
        p.olas.append(Ola(samples=256, aditiva=True, grueso=True, smoothing=0.5, por_punto=f"""
    x = sample;
    y = 0.5 + 0.16*sin(sample*{5 + 3*k} + q4*{1 + k}) + value{k + 1}*0.12;
    {col} a = {alfa};
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float3 b = GetBlur1(uv);
    c += (c - b)*0.05;
    ret = saturate(c)*0.975 - 0.004;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = saturate(dot(c, float3(0.35, 0.4, 0.25))*1.4);
    float iso = pow(abs(sin(l*q10 + q4)), 6.0)*l;
    float3 col = """ + GR + """*l*0.9 + """ + AZ + """*iso*1.1 + """ + OR + """*saturate(l*2.0 - 1.0)*q21*0.8;
    c = col + GetBlur2(uv)*""" + AZ + """*0.25;
""" + final(1.5) + "\n}"
    return p


def recursion_gris():
    """Poligonos de contorno que se repiten hacia adentro sin fin (zoom < 1 + giro); el cuadrado
    esta siempre, el hexagono se suma con la carga y el triangulo dorado llega en el climax."""
    p = nuevo("Recursion Gris")
    p.base.update(decay=1.0, wave_alpha=0.0, tex_wrap=0)
    p.frame = ritmo() + crescendo() + f"""
    gi = gi + (0.004 + 0.03*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    zoom = 0.972 - 0.02*q1;
    rot = 0.015 + 0.04*q2;
    """
    for lados, rad, col, alfa, giro in (
            (4, "0.9 + 0.12*q1", (0.6, 0.65, 0.72), "0.85", "q4"),
            (6, "0.72 + 0.1*q1", (0.45, 0.7, 1.0), "min(q20*1.6, 1)", "-q4*1.3"),
            (3, "0.6 + 0.12*q1", (0.9, 0.68, 0.3), "q22", "q4*0.7")):
        p.figuras.append(Figura(lados=lados, aditiva=True, borde_grueso=True, a=0.0, a2=0.0,
                                borde_r=col[0], borde_g=col[1], borde_b=col[2], borde_a=1.0,
                                por_cuadro=f"""
    x = 0.5; y = 0.5;
    rad = {rad};
    ang = {giro};
    border_a = {alfa};
    """))
    p.olas.append(Ola(samples=90, aditiva=True, grueso=False, puntos=True, por_punto="""
    t = sample*6.2832;
    rr = 0.45 + 0.05*rand(100)*0.01;
    x = 0.5 + rr*cos(t + q4)*q19;
    y = 0.5 + rr*sin(t + q4)*q19;
    r = 0.8; g = 0.9; b = 1; a = min(q3*1.3, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.962, 0.968, 0.98) - 0.004;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.45 + GetBlur2(uv)*""" + AZ + """*0.15;
""" + final(1.3) + "\n}"
    return p


def filamentos_lentos():
    """Chispas arrastradas por un vortice espiral lento: dejan filamentos que se abren desde el
    centro; un segundo enjambre dorado se suma con la carga."""
    p = nuevo("Filamentos Lentos")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + crescendo() + f"""
    fl = fl + (0.004 + 0.02*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q5 = 0.007 + 0.012*q1;
    zoom = 1.0;
    """
    p.pixel = """
    rot = (0.02 + 0.03*q2)*(1.1 - rad);
    zoom = 1.006 + 0.05*q1 - 0.01*rad;
    dx = q5*sin(y*8 + q4*1.3);
    dy = q5*cos(x*7 - q4);
    """
    p.olas.append(Ola(samples=400, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 0.55 + 0.3*q3; g = 0.75 + 0.2*q3; b = 1; a = 0.06 + 0.4*min(q1, 1);
    """))
    p.olas.append(Ola(samples=300, aditiva=True, grueso=False, puntos=True, por_punto="""
    an = rand(1000)*0.006283;
    rr = 0.05 + rand(1000)*0.0003;
    x = 0.5 + rr*cos(an)*q19*q18;
    y = 0.5 + rr*sin(an)*q19;
    r = 0.9; g = 0.68; b = 0.3; a = 0.9*q21;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.962, 0.968, 0.978) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = pow(saturate(dot(c, float3(0.4, 0.4, 0.2))*1.6), 1.3);
    float3 col = lerp(""" + GR + """*0.8, """ + AZ + """, saturate(l*1.5))*l*1.1;
    col += c*float3(0.5, 0.35, 0.1)*q21;
    c = col + GetBlur1(uv)*0.3;
""" + final(1.6, 0.6) + "\n}"
    return p


def halo_espectral():
    """Anillo de espectro que se expande en ondas: un giro que depende del radio tuerce las ondas
    en espiral; los petalos del anillo crecen con la carga y se doran en el climax."""
    p = nuevo("Halo Espectral")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + crescendo() + f"""
    gi = gi + (0.003 + 0.02*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    q10 = 0.01 + 0.06*q21;
    cx = 0.5 + 0.12*sin(q4*0.7);
    cy = 0.5 + 0.08*cos(q4*0.53);
    q11 = cx; q12 = cy;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.025 + 0.05*q1;
    rot = (0.03 + 0.04*q2)*sin(rad*6 - q4*2);
    """
    p.olas.append(Ola(samples=256, espectro=True, aditiva=True, grueso=True, smoothing=0.5,
                      por_punto="""
    t = sample*6.2832;
    rr = 0.05 + 0.04*q1 + value1*0.1 + q10*sin(t*3 + q4);
    x = q11 + rr*cos(t + q4)*q19*q18;
    y = q12 + rr*sin(t + q4)*q19;
    r = 0.5 + 0.4*q22; g = 0.7 + 0.0*q22; b = 1 - 0.65*q22; a = 0.85;
    """))
    p.olas.append(Ola(samples=64, aditiva=True, grueso=False, puntos=True, por_punto="""
    t = sample*6.2832;
    rr = 0.08 + rand(100)*0.0008;
    x = q11 + rr*cos(t*7 - q4)*q19;
    y = q12 + rr*sin(t*7 - q4)*q19;
    r = 0.85; g = 0.92; b = 1; a = min(q3*1.3, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.958, 0.972) - 0.005;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.35 + GetBlur3(uv)*""" + GR + """*0.3;
""" + final(1.3) + "\n}"
    return p


PRESETS = [capas_sucesivas, tunel_de_hielo, espirografo_paciente, moire_creciente,
           deshielo_liquido, recursion_gris, filamentos_lentos, halo_espectral]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
