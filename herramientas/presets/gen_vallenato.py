"""Genera los presets projectK de Vallenato (paseo, son, merengue y puya vallenatos).

Uso: python gen_vallenato.py   -> regenera todo en presets_projectK/Vallenato

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
plasma, moire, tuneles, recursion, espirografos). Nada figurativo: ni objetos, ni paisajes, ni
texto. El genero se nota solo en la paleta (amarillo mango, verde, azul caribe, rojo), en el
caracter del movimiento y en como responde al ritmo:
- medios (q2)  -> el acordeon: todo ondula en olas y "respira" como un fuelle que abre y cierra
                  (q22, fase del fuelle que avanza mas rapido con los medios);
- graves (q1)  -> pulso de escala/zoom y brillo;
- agudos (q3)  -> caja y guacharaca: rayado fino, estrias diagonales, chispas cortas;
- q21 balanceo de paseo: cambia de lado en cada golpe de bajo (suavizado) y, en calma, sigue
  meciendose despacio solo.

Las ocho tecnicas:
  1. Oleaje Diatonico     - cintas de osciloscopio apiladas que ondulan con los medios; el
                            feedback se abre arriba/abajo como un fuelle.
  2. Rayas de Paseo       - estrias diagonales cortas (la guacharaca) que el warp arrastra en
                            una sola direccion hasta volverlas vetas largas que se mecen.
  3. Caleido Caribe       - feedback liquido con remolino doblado en 6 gajos que se balancean.
  4. Marea Ambar          - plasma con dominio deformado por olas (sin feedback dominante),
                            paleta de cuatro bandas.
  5. Espirografo Parrandero - dos hipotrocoides abiertos cuyo centro se mece de lado a lado.
  6. Tunel Plegado        - tunel polar procedural con pliegues en zigzag que se aprietan y
                            sueltan con el fuelle.
  7. Moire Rayado         - dos rejillas de lineas rectas que giran en contra (balanceo); las
                            franjas de interferencia bailan y los agudos afinan la trama.
  8. Recursion Costena    - rombos de contorno anidados al infinito por feedback (zoom < 1 con
                            giro de vaiven), color que salta de golpe en golpe.

Aspecto (igual que Salsa/Cumbia): en shaders (uv - 0.5)/aspect.yx (coordenadas en alturas);
en olas un circulo de radio R va con R*q19 en los dos ejes; en figuras x se escala por q8 e y por q9.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Vallenato")
GENERO = "Vallenato"
DOSPI = 6.2832

MANGO = (1.0, 0.72, 0.05)
VERDE = (0.1, 0.85, 0.3)
AZUL = (0.0, 0.5, 1.0)
ROJO = (0.95, 0.1, 0.12)


def ritmo(kb=0.85, km=0.88, kt=0.76, refr=0.2, umbral=1.2):
    """Bloque per_frame comun (vallenato: tempo medio, acordeon sostenido).

    q1 graves, q2 medios, q3 agudos (con caida normalizada por fps), q6 contador de golpes,
    q7 envolvente del ultimo golpe, q21 balanceo de paseo (-1..1), q22 fuelle (-1..1),
    q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de ancho.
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
    quieto = min(max((time - tg - 2)*0.5, 0), 1);
    lado = if(cuenta % 2, 1, -1)*(1 - quieto) + sin(time*0.7)*quieto;
    bal = bal + (lado - bal)*min(0.08*dt, 1);
    fu = fu + (0.015 + 0.035*min(mid_att, 2) + 0.08*vm)*dt;
    fu = fu - int(fu/62.832)*62.832;
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg;
    q21 = min(max(bal, -1), 1); q22 = sin(fu);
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


def f3(c):
    return f"float3({c[0]}, {c[1]}, {c[2]})"


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def oleaje_diatonico():
    """Cuatro cintas de osciloscopio apiladas (mango, verde, azul, rojo) que ondulan con los
    medios; el feedback abre la imagen arriba y abajo al ritmo del fuelle, dejando olas."""
    p = nuevo("Oleaje Diatonico")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    ph = ph + (0.03 + 0.1*q2)*dt;
    {acota("ph", DOSPI*10)}
    q4 = ph;
    zoom = 1.0 + 0.025*q1;
    """
    p.pixel = """
    dy = (y - 0.5)*(0.012 + 0.012*q22 + 0.02*q1);
    dx = 0.006*sin(y*14 + q4)*(0.4 + q2) + 0.004*q21;
    """
    cinta = """
    t = sample;
    xx = (t - 0.5)*2;
    env = 1 - xx*xx*0.6;
    ola = sin(t*6.2832*{f} + q4*{v} + q21*1.5)*(0.05 + 0.1*q2)*env + value1*0.05;
    x = t;
    y = 0.5 + ({y0} + ola)*q19*1.6;
    r = {r}; g = {g}; b = {b}; a = 0.9;
    """
    for (f, v, y0), col in zip((("1.5", "1", "-0.15"), ("2", "-1.2", "-0.05"),
                                ("2.5", "0.8", "0.05"), ("3", "-0.7", "0.15")),
                               (MANGO, VERDE, AZUL, ROJO)):
        p.olas.append(Ola(samples=300, aditiva=True, grueso=True, smoothing=0.5,
                          por_punto=cinta.format(f=f, v=v, y0=y0, r=col[0], g=col[1], b=col[2])))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.94, 0.93) - 0.012;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.25 + GetBlur2(uv)*0.1;
    c += float3(0.0, 0.01, 0.03);
""" + final(1.2) + "\n}"
    return p


def rayas_de_paseo():
    """Guacharaca hecha luz: muchas estrias diagonales cortas aparecen con los agudos y el warp
    las arrastra siempre en la misma direccion (inclinada por el balanceo) hasta volverlas vetas
    largas; los graves engrosan y avivan las vetas."""
    p = nuevo("Rayas de Paseo")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    sd = sd + (0.3 + 2*q3)*dt;
    {acota("sd", 1000)}
    q4 = sd;
    q10 = 0.0035 + 0.003*q1;
    q11 = 0.45 + 0.35*q21;
    zoom = 1.0;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0, por_punto="""
    k = int(sample*24);
    u = sample*24 - k;
    h1 = sin(k*12.9898 + int(q4)*4.1414)*43758.5;
    h1 = h1 - int(h1);
    h2 = sin(k*78.233 + int(q4)*1.731)*24634.6;
    h2 = h2 - int(h2);
    cx0 = 0.5 + (abs(h1) - 0.5)*1.0;
    cy0 = 0.5 + (abs(h2) - 0.5)*0.9;
    an = 0.785 + q21*0.35;
    l = (u - 0.5)*(0.05 + 0.06*q3);
    x = cx0 + l*cos(an)*q8;
    y = cy0 + l*sin(an)*q9 + value1*0.01;
    c = k % 4;
    r = if(equal(c,0), 1, if(equal(c,1), 0.1, if(equal(c,2), 0.0, 0.95)));
    g = if(equal(c,0), 0.72, if(equal(c,1), 0.85, if(equal(c,2), 0.5, 0.1)));
    b = if(equal(c,0), 0.05, if(equal(c,1), 0.3, if(equal(c,2), 1, 0.12)));
    a = (0.35 + 0.65*min(q3 + 0.3*q1, 1))*below(u, 0.97);
    """))
    p.warp = """shader_body
{
    float2 dir = float2(cos(q11*1.745), sin(q11*1.745))*q10;
    float3 c = tex2D(sampler_main, uv - dir).xyz*0.6 + tex2D(sampler_main, uv - dir*2.0).xyz*0.4;
    ret = c*float3(0.975, 0.97, 0.98) - 0.004;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.2 + GetBlur1(uv)*0.35;
    c += float3(0.01, 0.015, 0.03);
""" + final(1.4) + "\n}"
    return p


def caleido_caribe():
    """Feedback liquido: un remolino per_pixel (giro que depende del radio y de los medios)
    enrosca dos lazos de color; el comp lo dobla en 6 gajos cuyo angulo se mece con el paseo."""
    p = nuevo("Caleido Caribe")
    p.base.update(decay=0.96, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    ph = ph + (0.01 + 0.04*q2)*dt;
    {acota("ph", DOSPI*10)}
    q4 = ph;
    q10 = q21*0.5 + 0.1*sin(time*0.13);
    zoom = 1.01 + 0.04*q1;
    """
    p.pixel = """
    rot = (0.02 + 0.05*q2)*sin(rad*8 - q4*2) + 0.01*q21;
    zoom = zoom + 0.015*sin(ang*3 + q4)*q22;
    """
    for col, fx, fy, s in ((MANGO, 2, 3, 1), (AZUL, 3, 2, -1)):
        p.olas.append(Ola(samples=240, aditiva=True, grueso=True, smoothing=0.3, por_punto=f"""
    t = sample*6.2832;
    rr = 0.12 + 0.08*sin(t*{fx} + q4*{s}) + 0.04*q1 + value1*0.04;
    x = 0.5 + rr*cos(t + q4*{s}*0.5)*q19*1.3;
    y = 0.5 + rr*sin(t*{fy}/2 + q4*{s}*0.5)*q19*1.3;
    r = {col[0]}; g = {col[1]}; b = {col[2]}; a = 0.8;
    """))
    p.olas.append(Ola(samples=96, aditiva=True, grueso=False, puntos=True, por_punto="""
    t = sample*6.2832;
    rr = 0.05 + 0.3*sample;
    x = 0.5 + rr*cos(t*5 - q4)*q19;
    y = 0.5 + rr*sin(t*5 - q4)*q19;
    r = 0.95; g = 0.15; b = 0.1; a = 0.2 + 0.8*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.96, 0.955) - 0.012;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x) + q10;
    float seg = 1.0472;
    float af = abs(frac(a/seg) - 0.5)*seg;
    float2 u = 0.5 + float2(cos(af), sin(af))*r*aspect.yx;
    float3 c = tex2D(sampler_main, u).xyz + GetBlur1(u)*0.3;
    c += float3(0.01, 0.02, 0.04);
""" + final(1.3) + "\n}"
    return p


def marea_ambar():
    """Plasma con el dominio deformado por olas: los medios curvan las bandas como un fuelle que
    respira, el balanceo las inclina y la paleta corre por cuatro tonos (mango, rojo, azul,
    verde). Un hilo de feedback suaviza y los agudos encienden filos finos."""
    p = nuevo("Marea Ambar")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.008 + 0.035*q2)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.01 + 0.06*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    zoom = 1.0;
    """
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 1; g = 0.9; b = 0.5; a = q3*0.8;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv + float2(0.0, 0.002)).xyz;
    ret = c*0.9 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float w1 = sin(d.y*5.0 + q4*1.3 + q21*0.8)*(0.15 + 0.15*q22);
    float w2 = sin(d.x*4.0 - q4)*0.12;
    float2 e = d + float2(w1, w2);
    float v = sin(e.x*6.0 + e.y*2.0*q21 + q5) + sin(e.y*7.0 - q4*0.7) + 0.6*sin(length(e)*9.0 - q5*1.5);
    float h = frac(v*0.25 + q4*0.05);
    float3 c1 = float3(1.0, 0.72, 0.05);
    float3 c2 = float3(0.95, 0.12, 0.12);
    float3 c3 = float3(0.0, 0.45, 1.0);
    float3 c4 = float3(0.1, 0.85, 0.3);
    float3 pal = lerp(lerp(c1, c2, saturate(h*4.0)), lerp(c3, c4, saturate(h*4.0 - 2.0)), saturate(h*4.0 - 1.0));
    pal = lerp(pal, c1, saturate(h*4.0 - 3.0));
    float filo = pow(abs(sin(v*3.0)), 12.0);
    float3 c = pal*(0.22 + 0.15*q1) + float3(1.0, 0.95, 0.7)*filo*(0.08 + 0.4*q3);
    c += tex2D(sampler_main, uv).xyz*0.6;
""" + final(1.3) + "\n}"
    return p


def espirografo_parrandero():
    """Dos hipotrocoides abiertos (mango y azul) que cambian de lazos cada cuatro golpes; su
    centro se mece de lado a lado con el paseo y el feedback gira con el balanceo."""
    p = nuevo("Espirografo Parrandero")
    p.base.update(decay=0.93, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    k = int(cuenta/4) % 3;
    obj = if(equal(k,0), 3, if(equal(k,1), 5, 4));
    nk = nk + (obj - nk)*min(0.06*dt, 1);
    q10 = nk;
    fa = fa + (0.01 + 0.05*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 0.995 + 0.04*q1;
    rot = 0.012*q21;
    """
    p.pixel = "zoom = zoom + 0.01*q22*rad;"
    epi = """
    t = sample*6.2832*2;
    kk = q10 + {dk};
    dd = 0.9 + 0.3*sin(q4*0.4) + 0.2*q3;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t) - dd*sin(t*kk - q4*{s});
    sc = (0.36 + 0.06*q1 + 0.02*value1)/(1 + dd);
    ccx = {ox} + 0.18*q21;
    x = 0.5 + (ccx + px*sc*1.2)*q19;
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g}; b = {b}; a = 0.35 + 0.25*q1;
    """
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="1", dk="0.5", ox="-0.25", r=MANGO[0], g=MANGO[1], b=MANGO[2])))
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="-1", dk="1.25", ox="0.25", r=AZUL[0], g=AZUL[1], b=AZUL[2])))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.93, 0.91, 0.92) - 0.014;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.12;
    c += float3(0.01, 0.01, 0.025);
""" + final(1.2) + "\n}"
    return p


def tunel_plegado():
    """Tunel polar procedural: anillos que avanzan (mas rapido con los graves) con pliegues en
    zigzag alrededor; el fuelle (medios) aprieta y suelta los pliegues, el balanceo tuerce el
    tunel y cada anillo toma uno de los cuatro colores."""
    p = nuevo("Tunel Plegado")
    p.base.update(decay=0.85, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    av = av + (0.012 + 0.05*q1)*dt;
    {acota("av", 40)}
    q4 = av;
    q5 = 0.35 + 0.25*q22 + 0.3*q2;
    q10 = q21*0.6;
    zoom = 1.0;
    """
    p.olas.append(Ola(samples=180, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.06 + 0.03*q1 + value1*0.03;
    x = 0.5 + rr*cos(t)*q19;
    y = 0.5 + rr*sin(t)*q19;
    r = 1; g = 0.8; b = 0.3; a = 0.3 + 0.7*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, 0.5 + (uv - 0.5)*0.97).xyz;
    ret = c*0.92 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d) + 0.001;
    float a = atan2(d.y, d.x);
    float z = 0.35/r + q4;
    float tw = a + q10*(1.0/(r + 0.3)) + z*0.9;
    float zig = abs(frac(tw*2.5465 + z*0.8) - 0.5);
    float zz = z + zig*q5;
    float ani = frac(zz);
    float lin = pow(1.0 - abs(ani - 0.5)*2.0, 6.0);
    float idx = frac(floor(zz)*0.25);
    float3 c1 = lerp(float3(1.0, 0.72, 0.05), float3(0.1, 0.85, 0.3), step(0.2, idx));
    float3 c2 = lerp(float3(0.0, 0.5, 1.0), float3(0.95, 0.1, 0.12), step(0.7, idx));
    float3 col = lerp(c1, c2, step(0.45, idx));
    float niebla = saturate(r*2.2);
    float3 c = col*(0.1 + lin*(0.5 + 1.3*min(q1, 1.0)))*niebla;
    c += tex2D(sampler_main, uv).xyz*0.8;
""" + final(1.3) + "\n}"
    return p


def moire_rayado():
    """Moire de rejillas: dos familias de lineas rectas finas giran en sentidos contrarios
    siguiendo el balanceo; donde se cruzan salen franjas de interferencia gruesas que bailan.
    Los agudos afinan la trama, los medios la ondulan y los graves la encienden."""
    p = nuevo("Moire Rayado")
    p.base.update(decay=0.8, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.003 + 0.01*q2)*dt;
    {acota("gi", DOSPI)}
    q4 = gi;
    q10 = 0.35 + 0.18*q21 + gi*0.2;
    q11 = -0.35 + 0.18*q21 - gi*0.15;
    q12 = 38.0 + 10.0*q3;
    ph = ph + (0.02 + 0.08*q2)*dt;
    {acota("ph", DOSPI*10)}
    q5 = ph;
    zoom = 1.0;
    """
    p.olas.append(Ola(samples=64, aditiva=True, grueso=True, puntos=True, por_punto="""
    x = rand(1000)*0.001; y = rand(1000)*0.001;
    r = 0.95; g = 0.2; b = 0.1; a = 0.0;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.8;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float2 n1 = float2(cos(q10), sin(q10));
    float2 n2 = float2(cos(q11), sin(q11));
    float o = 0.03*sin(dot(d, float2(0.0, 1.0))*8.0 + q5)*(0.5 + q2);
    float s1 = 0.5 + 0.5*sin((dot(d, n1) + o)*q12);
    float s2 = 0.5 + 0.5*sin((dot(d, n2) - o)*q12*1.04);
    float m = s1*s2;
    float lin = pow(m, 3.0);
    float banda = 0.5 + 0.5*sin(dot(d, n1 - n2)*q12*0.5 + q5*0.3);
    float3 cA = lerp(float3(0.0, 0.45, 1.0), float3(1.0, 0.72, 0.05), banda);
    float3 cB = lerp(float3(0.1, 0.85, 0.3), float3(0.95, 0.1, 0.12), 1.0 - banda);
    float3 c = cA*lin*0.7 + cB*(pow(s1, 8.0) + pow(s2, 8.0))*(0.35 + 0.3*q3) + tex2D(sampler_main, uv).xyz*0.2;
    c *= 0.7 + 0.6*min(q1, 1.0);
""" + final(1.2, 0.0) + "\n}"
    return p


def recursion_costena():
    """Rombos de contorno fino anidados al infinito: cada cuadro se dibuja un rombo y el
    feedback lo encoge (zoom < 1) girandolo con el balanceo, asi se forma un tunel de rombos que
    se mece; el color del rombo nuevo salta en cada golpe y el bajo lo agranda."""
    p = nuevo("Recursion Costena")
    p.base.update(decay=0.97, wave_alpha=0.0)
    p.frame = ritmo() + """
    zoom = 0.965 - 0.03*q1;
    rot = 0.03*q21 + 0.015*q22;
    ci = cuenta % 4;
    q10 = ci;
    """
    p.pixel = "zoom = zoom + 0.01*sin(ang*4 + time)*q2;"
    for k in range(2):
        p.olas.append(Ola(samples=200, aditiva=True, grueso=True, smoothing=0.0, por_punto=f"""
    ci = (q10 + {k*2}) % 4;
    t = sample*4;
    s = int(t);
    u = t - s;
    ca = if(equal(s,0), 1, if(equal(s,1), 0, if(equal(s,2), -1, 0)));
    sa = if(equal(s,0), 0, if(equal(s,1), 1, if(equal(s,2), 0, -1)));
    cb = if(equal(s,0), 0, if(equal(s,1), -1, if(equal(s,2), 0, 1)));
    sb = if(equal(s,0), 1, if(equal(s,1), 0, if(equal(s,2), -1, 0)));
    px = ca + (cb - ca)*u;
    py = sa + (sb - sa)*u;
    rr = ({0.44 - 0.08*k} + 0.08*q1 + 0.02*q3 + value1*0.02)*(1 + 0.15*q22);
    an = {k}*0.785 + 0.4*q21;
    qx = (px*cos(an) - py*sin(an))*rr;
    qy = (px*sin(an) + py*cos(an))*rr;
    x = 0.5 + qx*q19*1.5*q18;
    y = 0.5 + qy*q19;
    r = if(equal(ci,0), 1, if(equal(ci,1), 0.1, if(equal(ci,2), 0.0, 0.95)));
    g = if(equal(ci,0), 0.72, if(equal(ci,1), 0.85, if(equal(ci,2), 0.5, 0.1)));
    b = if(equal(ci,0), 0.05, if(equal(ci,1), 0.3, if(equal(ci,2), 1, 0.12)));
    a = 0.85;
    """))
    p.olas.append(Ola(samples=128, aditiva=True, grueso=False, puntos=True, por_punto="""
    t = sample*6.2832;
    rr = 0.45 + value1*0.05;
    x = 0.5 + rr*cos(t*4 + time)*q19*1.4;
    y = 0.5 + rr*sin(t*4 + time)*q19;
    r = 1; g = 0.9; b = 0.6; a = q3*0.9;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.975, 0.97, 0.98) - 0.004;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.3;
    c += float3(0.01, 0.01, 0.03);
""" + final(1.3) + "\n}"
    return p


PRESETS = [oleaje_diatonico, rayas_de_paseo, caleido_caribe, marea_ambar,
           espirografo_parrandero, tunel_plegado, moire_rayado, recursion_costena]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
