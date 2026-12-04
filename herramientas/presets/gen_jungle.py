"""Genera los presets projectK de Jungle (jungle, ragga jungle, drum and bass de los 90).

Uso: python gen_jungle.py   -> regenera todo en presets_projectK/Jungle

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
espirales, moire, plasma, recursion). Nada figurativo: ni objetos, ni paisajes, ni texto.
El genero se nota solo en:
- la paleta: verde selva, amarillo, rojo rasta sobre negro profundo (rojo + verde aditivos
  dan amarillo, asi que los cruces de capas caen solos en la paleta);
- el caracter del movimiento: el "amen break" troceado. Cada golpe de caja/platillo (medios o
  agudos) es un CORTE: un valor al azar nuevo (q7) desplaza franjas, salta fases o invierte
  giros; a veces la fase RETROCEDE (repeticion, como un sample re-disparado);
- el contraste de tempos: el sub-bajo es un pulso lento y profundo (q11, envolvente larga) que
  respira la escala/zoom, mientras la percusion rapida (q20, caida muy corta) trocea encima.

Sincronia comun (ver ritmo()):
  q1 graves (caida media), q2 medios, q3 agudos (caidas cortas), q4 envolvente del golpe de bajo,
  q5 fase que avanza con la energia, q6 contador de cortes, q7 valor al azar del ultimo corte
  (0..1), q10 indice de corte 0..3, q11 oleaje lento del sub-bajo, q20 envolvente de corte
  (salta a 1 en cada caja y cae en ~0.1 s), q8/q9 aspecto de figuras, q19 aspecto de olas,
  q18 factor de ancho.

Las 8 tecnicas:
  1. Corte Ritmico      - feedback de curvas espejo, el comp lo trocea en franjas horizontales
                          que se desplazan al azar con cada corte y vuelven a su sitio.
  2. Espiral Profunda   - espiral logaritmica procedural de tres colores; el sub la abre, cada
                          corte salta su fase y a veces invierte el sentido.
  3. Raiz Espejo        - lissajous en espejo de 4 cuadrantes (4 olas) cuyo dibujo tartamudea
                          (fase en escalones por corte); estelas que se vuelven verdes al apagarse.
  4. Plasma Rebobinado  - plasma con dominio torcido cortado en bandas rojo/amarillo/verde;
                          su tiempo retrocede con algunos cortes (repeticion).
  5. Moire Quebrado     - dos rejillas de lineas (roja y verde, cruce amarillo) cuyo angulo
                          relativo salta en cada corte; el sub comprime la frecuencia.
  6. Eco Fractal        - recursion en el comp: anillo de espectro y poligono repetidos en
                          5 escalas, el giro entre copias salta con los cortes.
  7. Venas de Sub       - campo de flujo per_pixel que arrastra chispas sembradas al azar
                          en vetas; el sub acelera el caudal, los agudos siembran.
  8. Espirografo Roto   - dos hipotrocoides (verde y rojo) descentrados cuya razon salta al
                          azar con cada corte; feedback con giro por radio que cambia de sentido.

Aspecto: en shaders se usa texsize (asp = x/y); en olas un circulo de radio R va con R*q19 en
los dos ejes y lo que deba llenar el ancho se multiplica ademas por q18.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Jungle")
GENERO = "Jungle"
DOSPI = 6.2832

# Paleta: 0 verde selva, 1 amarillo, 2 rojo rasta, 3 verde profundo.
PALETA = [(0.05, 0.85, 0.15), (1.0, 0.82, 0.05), (0.95, 0.08, 0.04), (0.0, 0.5, 0.12)]


def ritmo(kb=0.88, km=0.72, kt=0.62, refr=0.12):
    """Bloque per_frame comun: sub lento contra percusion troceada."""
    return f"""
    dt = 60/max(fps, 15);
    eb = max(bass - max(1.05, bass_att*0.9), 0);
    em = max(mid - max(1.0, mid_att*0.9), 0);
    et = max(treb - max(1.0, treb_att*0.9), 0);
    vb = max(vb*pow({kb}, dt), min(eb*2.0, 1.2));
    vm = max(vm*pow({km}, dt), min(em*2.4, 1.2));
    vt = max(vt*pow({kt}, dt), min(et*2.4, 1.2));
    golpe = above(bass, max(1.15, bass_att*1.2))*above(time, tg + {refr});
    tg = if(golpe, time, tg);
    vg = if(golpe, 1, vg*pow(0.86, dt));
    corte = max(above(treb, max(1.1, treb_att*1.18)), above(mid, max(1.1, mid_att*1.18)));
    corte = bor(corte, golpe)*above(time, tc + 0.09);
    tc = if(corte, time, tc);
    cortes = cortes + corte;
    cortes = cortes - int(cortes/240)*240;
    azar = if(corte, rand(1000)/1000, azar);
    ic = if(corte, rand(4), ic);
    vc = if(corte, 1, vc*pow(0.6, dt));
    sub = sub + (min(bass_att, 2) - sub)*min(0.03*dt, 1);
    fase = fase + (0.008 + 0.025*vb + 0.01*vm)*dt;
    fase = fase - int(fase/62.832)*62.832;
    q1 = vb; q2 = vm; q3 = vt; q4 = vg; q5 = fase;
    q6 = cortes; q7 = azar; q10 = ic; q20 = vc;
    q11 = min(max(sub - 0.6, 0)*1.5, 1.2) + 0.25*vb;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


def acota(var, periodo):
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def color(var, idx):
    """{var}r/g/b = color de la paleta segun indice 0..3 (expresion)."""
    c = f"({idx})"
    comps = []
    for k in range(3):
        partes = [f"equal({c},{i})*{PALETA[i][k]}" for i in range(4) if PALETA[i][k]]
        comps.append(" + ".join(partes) if partes else "0")
    return f"{var}r = {comps[0]}; {var}g = {comps[1]}; {var}b = {comps[2]};"


def final(ganancia=1.4, pulso=0.2):
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# --------------------------------------------------------------------------- 1
def corte_ritmico():
    """Curvas espejo con estela; el comp corta la pantalla en franjas que se desplazan al azar
    con cada corte (q20) y regresan: el break troceado hecho imagen."""
    p = nuevo("Corte Ritmico")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + """
    zoom = 1.01 + 0.06*q1 + 0.02*q11;
    rot = 0.01*sin(time*0.2) + 0.03*q2*(q10 - 1.5)/1.5;
    q12 = 6 + q10*2;
    """
    p.pixel = """
    rot = rot + 0.02*sin(rad*8 - q5*2);
    """
    for i in range(2):
        p.olas.append(Ola(samples=400, aditiva=True, grueso=False, smoothing=0.2, por_punto=f"""
    t = sample*6.2832;
    s = 0.85 + 0.3*q11 + 0.2*q1;
    u = sin(t*{2 + i} + q5*{1 + i*0.4}) * cos(t*{1 + i} - q5*0.5);
    w = sin(t*{3 - i} - q5*0.7) + 0.2*value1;
    x = 0.5 + {'' if i == 0 else '-'}u*0.36*s*q18*q19;
    y = 0.5 + w*0.3*s*q19;
    {color('', i*2)}
    a = 0.7;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.96, 0.85) - 0.008;
}"""
    p.comp = """shader_body
{
    float n = q12;
    float b = uv.y*n - frac(uv.y*n);
    float h = frac(sin(b*12.9898 + q7*78.233)*43758.5453);
    float2 u = uv;
    u.x = u.x + (h - 0.5)*0.3*q20;
    float3 c = tex2D(sampler_main, u).xyz;
    c.r = tex2D(sampler_main, u + float2(0.015*q20*h, 0.0)).x;
    c += GetBlur1(u)*float3(0.35, 0.4, 0.1);
    float borde = pow(abs(sin(uv.y*n*3.14159)), 40.0)*q20;
    c = c*(1.0 - 0.6*borde)*(0.2 + 1.3*min(q1, 1.0));
""" + final(1.4) + "\n}"
    return p


# --------------------------------------------------------------------------- 2
def espiral_profunda():
    """Espiral logaritmica de tres brazos en el comp; el sub la abre (escala lenta), los cortes
    saltan su fase y, uno de cada cuatro, invierten el sentido del giro."""
    p = nuevo("Espiral Profunda")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    sent = if(corte*equal(q10, 0), -sent, if(equal(sent, 0), 1, sent));
    gi = gi + (0.02 + 0.06*q2)*dt*sent + corte*q7*1.5;
    {acota("gi", DOSPI*10)}
    q12 = gi;
    q13 = 0.35 + 0.25*q11 + 0.1*q1;
    q14 = time*0.03 - int(time*0.03);
    """
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 d = (uv - 0.5)*float2(asp, 1.0);
    float r = length(d) + 0.0001;
    float a = atan2(d.y, d.x);
    float s = log(r/q13)*4.0 - a*3.0 + q12;
    float v = sin(s);
    float lum = smoothstep(0.15, 0.75, v)*saturate(r*6.0);
    float k = frac(s/18.8496 + q14);
    float3 col = lerp(float3(0.05, 0.85, 0.15), float3(1.0, 0.82, 0.05), smoothstep(0.25, 0.4, k));
    col = lerp(col, float3(0.95, 0.08, 0.04), smoothstep(0.6, 0.75, k));
    float fino = pow(abs(sin(s*0.5 + a)), 30.0);
    float3 viejo = tex2D(sampler_main, uv).xyz;
    float3 c = col*lum*(0.55 + 0.6*q1) + float3(1.0, 0.9, 0.3)*fino*(0.15 + 0.6*q3) + viejo*0.4;
""" + final(1.3) + "\n}"
    return p


# --------------------------------------------------------------------------- 3
def raiz_espejo():
    """Lissajous en 4 cuadrantes espejo; la fase del dibujo avanza a saltos (tartamudeo) con los
    cortes y las estelas se tinen de verde al apagarse. El sub respira el zoom."""
    p = nuevo("Raiz Espejo")
    p.base.update(decay=0.96, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    salto = salto + corte*(0.4 + q7*1.2);
    {acota("salto", DOSPI*10)}
    q12 = salto + q5*0.3;
    zoom = 1.0 + 0.02*q11 + 0.04*q1;
    rot = 0;
    """
    p.pixel = """
    dy = 0.004*sin(x*10 + q5*2)*(0.5 + q2);
    dx = 0.004*cos(y*8 - q5)*(0.5 + q2);
    """
    for i, (sx, sy) in enumerate(((1, 1), (-1, 1), (1, -1), (-1, -1))):
        p.olas.append(Ola(samples=320, aditiva=True, grueso=False, smoothing=0.0, por_punto=f"""
    t = sample*6.2832;
    px = sin(t*3 + q12)*(0.2 + 0.05*q1) + 0.2;
    py = sin(t*4 - q12*0.7)*(0.17 + 0.04*q1) + 0.03*value1*q3 + 0.12;
    x = 0.5 + {sx}*px*q18*q19;
    y = 0.5 + {sy}*py*q19;
    {color('', 2 if i in (0, 3) else 1)}
    a = 0.35 + 0.35*q1;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c = float3(c.r*0.88, c.g*0.93 + c.r*0.03, c.b*0.7);
    ret = c - 0.02;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*0.8 + GetBlur1(uv)*float3(0.2, 0.25, 0.05);
""" + final(1.1) + "\n}"
    return p


# --------------------------------------------------------------------------- 4
def plasma_rebobinado():
    """Plasma de dominio torcido cortado en bandas rojo / amarillo / verde con lineas negras;
    su tiempo avanza con la energia y retrocede de golpe en algunos cortes (repeticion)."""
    p = nuevo("Plasma Rebobinado")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    tp = tp + (0.15 + 0.6*q2 + 0.3*q1)/max(fps, 15);
    tp = if(corte*above(q7, 0.55), tp - 0.4 - q7*0.5, tp);
    {acota("tp", DOSPI*20)}
    q12 = tp;
    q13 = 2.2 - 0.6*q11;
    """
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 p = (uv - 0.5)*float2(asp, 1.0)*q13*2.0;
    float2 w = p + 0.6*float2(sin(p.y*1.3 + q12), cos(p.x*1.1 - q12*0.8));
    float v = sin(w.x*2.0 + q12) + sin(w.y*2.3 - q12*0.7) + sin((w.x + w.y)*1.4 + q12*0.4);
    float k = frac(v*0.35 + q7*0.0);
    float3 col = lerp(float3(0.95, 0.08, 0.04), float3(1.0, 0.82, 0.05), smoothstep(0.28, 0.36, k));
    col = lerp(col, float3(0.05, 0.85, 0.15), smoothstep(0.62, 0.7, k));
    float linea = smoothstep(0.0, 0.06, k)*smoothstep(1.0, 0.94, k);
    float sep = 1.0 - pow(abs(sin(v*4.712)), 30.0)*0.8;
    float3 c = col*linea*sep*(0.45 + 0.5*q1 + 0.25*q4);
    c += float3(1.0, 0.9, 0.4)*pow(abs(sin(v*9.0 + q12*3.0)), 60.0)*q3*0.6;
""" + final(1.2) + "\n}"
    return p


# --------------------------------------------------------------------------- 5
def moire_quebrado():
    """Dos rejillas de lineas (roja y verde; donde se cruzan, amarillo) con angulo relativo que
    salta en cada corte; el sub comprime la separacion de las lineas."""
    p = nuevo("Moire Quebrado")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    obj = if(corte, (q7 - 0.5)*0.5, obj);
    an = an + (obj - an)*min(0.5*dt, 1);
    q12 = an + 0.08*sin(time*0.1);
    q13 = 40 + 18*q11;
    gi = gi + (0.004 + 0.01*q2)*dt;
    {acota("gi", DOSPI*10)}
    q14 = gi;
    q15 = 0.12*sin(time*0.13); q16 = 0.08*cos(time*0.11);
    """
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 p = (uv - 0.5)*float2(asp, 1.0) - float2(q15, q16);
    float fq = q13*clamp(texsize.y/600.0, 0.5, 1.0);
    float r = length(p);
    float a1 = q14;
    float a2 = q14 + q12;
    float l1 = dot(p, float2(cos(a1), sin(a1)))*(1.0 + 0.3*r);
    float l2 = dot(p, float2(cos(a2), sin(a2)))*(1.0 - 0.2*r);
    float g1 = pow(abs(sin(l1*fq)), 3.0);
    float g2 = pow(abs(sin(l2*fq*1.05 + q5)), 3.0);
    float3 c = float3(0.95, 0.1, 0.03)*g1 + float3(0.05, 0.9, 0.12)*g2;
    c *= 0.4 + 0.45*q1 + 0.2*q4;
    float onda = pow(abs(sin((l1 + l2)*fq*0.5)), 20.0);
    c += float3(1.0, 0.85, 0.1)*onda*(0.1 + 0.5*q3);
    float3 viejo = tex2D(sampler_main, uv).xyz;
    c += viejo*0.25;
""" + final(1.2) + "\n}"
    return p


# --------------------------------------------------------------------------- 6
def eco_fractal():
    """Anillo de espectro y poligono de contorno; el comp los repite en 5 escalas anidadas con
    un giro entre copias que salta en cada corte (recursion que tartamudea)."""
    p = nuevo("Eco Fractal")
    p.base.update(decay=0.85, wave_alpha=0.0, tex_wrap=0)
    p.frame = ritmo() + """
    obj = if(corte, (q7 - 0.5)*1.4, obj);
    gr = gr + (obj - gr)*min(0.35*dt, 1);
    q12 = cos(gr); q13 = sin(gr);
    q14 = 1.5 + 0.25*q11 + 0.15*q1;
    zoom = 1.02 + 0.03*q1;
    rot = 0.01*sin(time*0.2);
    """
    p.olas.append(Ola(samples=256, espectro=True, aditiva=True, grueso=True, smoothing=0.4,
                      por_punto="""
    t = sample*6.2832;
    rr = 0.3 + 0.08*q11 + 0.1*value1*(0.5 + q3);
    x = 0.5 + rr*cos(t + q5)*q19;
    y = 0.5 + rr*sin(t + q5)*q19;
    r = 1; g = 0.82; b = 0.05; a = 0.85;
    """))
    p.figuras.append(Figura(lados=3, rad=0.2, a=0.0, a2=0.0, borde_a=1.0, borde_grueso=True,
                            por_cuadro="""
    sides = 3 + q10;
    rad = 0.22 + 0.05*q1 + 0.04*q11;
    ang = -q5*0.8;
    border_r = 0.95; border_g = 0.08; border_b = 0.04; border_a = 0.9;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.88, 0.93, 0.8) - 0.01;
}"""
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 d = (uv - 0.5)*float2(asp, 1.0);
    float2x2 m = float2x2(q12, -q13, q13, q12);
    float3 acc = tex2D(sampler_main, uv).xyz;
    d = mul(m, d)*q14;
    float2 u1 = 0.5 + d/float2(asp, 1.0);
    acc += tex2D(sampler_main, u1).xyz*float3(0.2, 1.0, 0.3)*0.8*step(abs(u1.x - 0.5), 0.5)*step(abs(u1.y - 0.5), 0.5);
    d = mul(m, d)*q14;
    float2 u2 = 0.5 + d/float2(asp, 1.0);
    acc += tex2D(sampler_main, u2).xyz*float3(1.0, 0.4, 0.2)*0.65*step(abs(u2.x - 0.5), 0.5)*step(abs(u2.y - 0.5), 0.5);
    d = mul(m, d)*q14;
    float2 u3 = 0.5 + d/float2(asp, 1.0);
    acc += tex2D(sampler_main, u3).xyz*float3(0.3, 1.0, 0.2)*0.5*step(abs(u3.x - 0.5), 0.5)*step(abs(u3.y - 0.5), 0.5);
    d = mul(m, d)*q14;
    float2 u4 = 0.5 + d/float2(asp, 1.0);
    acc += tex2D(sampler_main, u4).xyz*0.4*step(abs(u4.x - 0.5), 0.5)*step(abs(u4.y - 0.5), 0.5);
    float3 c = acc + GetBlur1(uv)*float3(0.3, 0.35, 0.05);
""" + final(1.4) + "\n}"
    return p


# --------------------------------------------------------------------------- 7
def venas_de_sub():
    """Campo de flujo per_pixel (senos cruzados) que arrastra chispas sembradas al azar en toda
    la pantalla: forman vetas verdes que el sub acelera; los agudos siembran chispas rojas."""
    p = nuevo("Venas de Sub")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.006 + 0.02*q2)*dt + corte*q7*0.8;
    {acota("fl", DOSPI*10)}
    q12 = fl;
    q13 = 0.6 + 1.6*q11 + 0.8*q1;
    zoom = 1.0; rot = 0;
    """
    p.pixel = """
    dx = (0.006*sin(y*7.0 + q12*1.3) + 0.004*sin(rad*12 - q12*2))*q13;
    dy = (0.006*cos(x*6.0 - q12) + 0.004*cos(ang*3 + q12))*q13;
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=True, puntos=True, por_punto="""
    x = rand(1000)/1000;
    y = rand(1000)/1000;
    sel = rand(3);
    r = if(equal(sel, 2), 0.95, if(equal(sel, 1), 1, 0.05));
    g = if(equal(sel, 2), 0.08, if(equal(sel, 1), 0.82, 0.85));
    b = 0.05;
    a = if(equal(sel, 2), 0.3 + 0.7*q3, 0.35 + 0.4*q1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float3 b = GetBlur1(uv);
    c += (c - b)*0.08;
    ret = saturate(c)*float3(0.95, 0.965, 0.9) - 0.004;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = dot(c, float3(0.4, 0.5, 0.1));
    float banda = pow(abs(sin(l*12.0 + q5*2.0)), 10.0);
    c = c*(0.7 + 1.6*min(q1, 1.0)) + GetBlur1(uv)*float3(0.3, 0.4, 0.05)*(0.5 + q1) + GetBlur2(uv)*float3(0.2, 0.5, 0.05) + float3(1.0, 0.8, 0.05)*banda*l*0.6;
""" + final(1.3) + "\n}"
    return p


# --------------------------------------------------------------------------- 8
def espirografo_roto():
    """Dos hipotrocoides descentrados (verde y rojo; amarillo al cruzarse) cuya razon k salta al
    azar con cada corte (se rompe y se rearma); estela de feedback con giro por radio que cambia
    de sentido segun el corte."""
    p = nuevo("Espirografo Roto")
    p.base.update(decay=0.93, wave_alpha=0.0)
    p.frame = ritmo() + """
    kobj = if(corte*above(q7, 0.3), 2.3 + q7*3.0, kobj);
    kobj = if(equal(kobj, 0), 3.4, kobj);
    kk = kk + (kobj - kk)*min(0.4*dt, 1);
    q12 = kk;
    q13 = q5*0.12 + q10*0.2;
    q15 = 0.22*sin(time*0.13 + q5*0.2); q16 = 0.1*cos(time*0.17);
    zoom = 1.0 + 0.03*q1 + 0.02*q11;
    rot = 0.02*sin(time*0.3) + 0.03*q2;
    """
    p.pixel = """
    zoom = zoom - 0.015*rad;
    rot = rot + (0.04 + 0.05*q2)*sin(rad*5 - q5)*if(q10 % 2, 1, -1);
    """
    for i in range(2):
        p.olas.append(Ola(samples=380, aditiva=True, grueso=False, smoothing=0.0, por_punto=f"""
    t = sample*6.2832*{6 + i*3} + q5*{0.4 + i*0.3};
    k = q12 + {i*0.45};
    d = (k - 1)*1.2;
    s = (0.22 + 0.04*q1 + 0.03*q11)*k/(k - 1 + d);
    px = s*((k-1)/k*cos(t) + d/k*cos((k-1)*t));
    py = s*((k-1)/k*sin(t) - d/k*sin((k-1)*t));
    x = 0.5 + 0.18*sin(q5*0.3 + {i*2}) + px*(1 + 0.1*value1)*q19*1.6;
    y = 0.5 + 0.1*cos(q5*0.23 + {i}) + py*(1 + 0.1*value1)*q19*1.6;
    {color('', i*2)}
    a = 0.3 + 0.3*q4;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.9, 0.94, 0.85) - 0.008;
}"""
    p.comp = """shader_body
{
    float2 u = uv;
    float3 c = tex2D(sampler_main, u).xyz*1.2 + GetBlur1(u)*float3(0.4, 0.45, 0.1);
    c += float3(0.0, 0.35, 0.06)*GetBlur2(uv)*q11;
    c *= 0.55 + 0.9*min(q1, 1.0);
""" + final(1.4) + "\n}"
    return p


PRESETS = [corte_ritmico, espiral_profunda, raiz_espejo, plasma_rebobinado, moire_quebrado,
           eco_fractal, venas_de_sub, espirografo_roto]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    prefijo = f"projectK - {GENERO} - "
    for f in os.listdir(CARPETA):
        if f.startswith(prefijo) and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for hacer in PRESETS:
        print(hacer().guardar(CARPETA))


if __name__ == "__main__":
    main()
