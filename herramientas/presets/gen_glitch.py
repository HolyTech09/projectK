"""Genera los presets projectK de Glitch (glitch, IDM, glitch-hop, breakcore digital).

Uso: python gen_glitch.py   -> regenera todo en presets_projectK/Glitch

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
remolinos, espirografos, plasma, moire, tuneles, recursion). Nada figurativo: ni objetos, ni
paisajes, ni texto, ni simbolos. El genero se nota solo en:
- la paleta: canales RGB separados (rojo / verde / azul puros), blanco y negro;
- el caracter del movimiento: errores digitales abstractos (bloques que se desplazan, saltos
  bruscos, repeticiones, cuantizacion) sobre un flujo psicodelico que nunca se detiene;
- la respuesta al ritmo: cada golpe de bajo "rompe" la imagen un instante (q22, caida muy
  rapida) con una semilla aleatoria nueva (q10, q11, q12) y luego se recompone.

Sincronia comun (ver ritmo()):
  q1 graves (escala, zoom, brillo), q2 medios (giro, forma), q3 agudos (chispa fina),
  q6 contador de golpes, q7 envolvente del ultimo golpe, q22 "corte" (el instante roto),
  q10/q11/q12 semillas 0..1 que cambian en cada golpe, q13 semilla que cambia con los agudos,
  q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de ancho.
Todas las caidas se normalizan por fps (pow(k, 60/fps)).

Las 8 tecnicas:
  1. Fantasma Cromatico   - lissajous blancos con estela; el comp separa R/G/B en radial y cada
                            golpe dispara los canales en una direccion aleatoria; espejo doble.
  2. Bandas Desplazadas   - plasma en franjas RGB puras; en cada golpe franjas horizontales del
                            plasma se corren de lado (cada canal un poco distinto).
  3. Mosaico Recursivo    - feedback en remolino de tres anillos R, G, B; el comp lo repite en
                            una rejilla espejo cuyo numero de celdas salta con los golpes.
  4. Tunel Cuantizado     - tunel infinito (1/r, angulo) partido en celdas; cada golpe baraja
                            que celdas se encienden y de que canal.
  5. Rejilla de Fase      - moire de tres rejillas de lineas, una por canal; cada golpe da un
                            salto de fase a cada rejilla.
  6. Datamosh Espiral     - feedback en espiral con un warp por bloques: en cada golpe algunos
                            bloques arrastran la imagen en direcciones aleatorias (datamosh).
  7. Espirografo Binario  - hipotrocoide con estela giratoria, posterizado en el comp a canales
                            encendidos/apagados (umbral que baja con el bajo).
  8. Columnas Derretidas  - ondas horizontales en R/G/B; cada golpe hace caer columnas a
                            velocidades aleatorias (slit-scan) y el comp lo dobla en caleido 2x2.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402,F401

CARPETA = os.path.join(RAIZ, "presets_projectK", "Glitch")
GENERO = "Glitch"
DOSPI = 6.2832


def ritmo(kb=0.80, km=0.86, kt=0.72, kc=0.62, refr=0.12, umbral=1.2):
    """Bloque per_frame comun. kc = caida del corte (muy rapida: la imagen se rompe un instante)."""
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
    corte = if(golpe, 1, corte*pow({kc}, dt));
    s1 = if(golpe, rand(1000)/1000, s1);
    s2 = if(golpe, rand(1000)/1000, s2);
    s3 = if(golpe, rand(1000)/1000, s3);
    chis = above(treb, max(1.15, treb_att*1.2))*above(time, tc + 0.09);
    tc = if(chis, time, tc);
    s4 = if(chis, rand(1000)/1000, s4);
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg; q22 = corte;
    q10 = s1; q11 = s2; q12 = s3; q13 = s4;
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


# --------------------------------------------------------------------------- 1
def fantasma_cromatico():
    """Lissajous blancos finos con estela que se abre; el comp separa los canales en radial
    (rojo hacia afuera, azul hacia adentro) y cada golpe los dispara en una direccion aleatoria."""
    p = nuevo("Fantasma Cromatico")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.008 + 0.04*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    q14 = (q10 - 0.5)*2; q15 = (q11 - 0.5)*2;
    zoom = 1.02 + 0.06*q1;
    rot = 0.01*sin(time*0.2) + 0.03*q2;
    """
    for k, (a, b, fase) in enumerate(((3, 2, 0.0), (5, 4, 1.7))):
        p.olas.append(Ola(samples=400, aditiva=True, grueso=False, smoothing=0.0, por_punto=f"""
    t = sample*6.2832;
    s = 0.3 + 0.08*q1 + 0.03*value1;
    x = 0.5 + s*sin(t*{a} + q4 + {fase})*q19*1.5*q18;
    y = 0.5 + s*sin(t*{b} - q4*0.7)*q19;
    r = 1; g = 1; b = 1; a = 0.55 + 0.3*q1;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.93 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 m = float2(0.5 - abs(uv.x - 0.5), uv.y);
    float2 d = m - 0.5;
    float k = 0.01 + 0.03*q1 + 0.05*q22;
    float2 o = float2(q14, q15)*q22*0.05;
    float r = tex2D(sampler_main, 0.5 + d*(1.0 - k) + o).x;
    float g = tex2D(sampler_main, m).y;
    float b = tex2D(sampler_main, 0.5 + d*(1.0 + k) - o).z;
    float3 c = float3(r, g, b) + GetBlur1(m)*float3(0.3, 0.15, 0.35);
""" + final(1.5) + "\n}"
    return p


# --------------------------------------------------------------------------- 2
def bandas_desplazadas():
    """Plasma procedural en franjas de canal puro; en cada golpe franjas horizontales del plasma
    se corren de lado (desplazamiento distinto por canal) y vuelven al decaer el corte."""
    p = nuevo("Bandas Desplazadas")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    pl = pl + (0.3 + 1.2*q1 + 0.6*q2)/max(fps, 15);
    {acota("pl", DOSPI*10)}
    q4 = pl;
    q5 = 10 + int(q12*18);
    q14 = 2.2 + 0.5*q1;
    """
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float fila = uv.y*q5;
    fila = fila - frac(fila);
    float n = tex2D(sampler_noise_lq, float2(fila*0.0371 + q10, q11)).x - 0.5;
    float sal = n*step(0.15, abs(n))*q22*0.5;
    float2 p = (uv - 0.5)*float2(asp, 1.0)*q14;
    float pr = p.x + sal*1.3;
    float pg = p.x + sal;
    float pb = p.x + sal*0.7;
    float vr = sin(pr*3.0 + q4) + sin(p.y*4.0 - q4*0.8) + sin(length(float2(pr, p.y))*5.0 - q4*1.3);
    float vg = sin(pg*3.0 + q4) + sin(p.y*4.0 - q4*0.8) + sin(length(float2(pg, p.y))*5.0 - q4*1.3);
    float vb = sin(pb*3.0 + q4) + sin(p.y*4.0 - q4*0.8) + sin(length(float2(pb, p.y))*5.0 - q4*1.3);
    float3 c;
    c.x = pow(abs(sin(vr*2.0)), 6.0);
    c.y = pow(abs(sin(vg*2.0 + 2.094)), 6.0);
    c.z = pow(abs(sin(vb*2.0 + 4.189)), 6.0);
    c *= 0.55 + 0.5*q1;
    c += float3(1.0, 1.0, 1.0)*pow(abs(sin(vg*6.0)), 40.0)*(0.1 + 0.5*q3);
    c += tex2D(sampler_main, uv + float2(sal*0.1, 0.0)).xyz*0.25;
""" + final(1.3, 0.0) + "\n}"
    return p


# --------------------------------------------------------------------------- 3
def mosaico_recursivo():
    """Remolino de feedback con tres anillos (R, G, B) que se cruzan; el comp lo repite en una
    rejilla espejo (caleidoscopio en cuadricula) cuyo numero de celdas salta con los golpes."""
    p = nuevo("Mosaico Recursivo")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.01 + 0.05*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    nc = if(golpe*equal(cuenta % 2, 0), 1 + int(rand(3)), nc);
    nc = max(nc, 1);
    q5 = nc;
    q14 = 0.05*sin(time*0.17);
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.03 + 0.05*q1 - 0.02*rad;
    rot = (0.04 + 0.06*q2)*sin(rad*5 - q4);
    """
    for k, (r, g, b) in enumerate(((1, 0, 0), (0, 1, 0), (0, 0.3, 1))):
        p.olas.append(Ola(samples=200, aditiva=True, grueso=True, smoothing=0.0, por_punto=f"""
    t = sample*6.2832;
    rr = 0.22 + 0.08*q1 + 0.03*value1 + 0.06*sin(t*{3 + k} + q4*{1 + k*0.3:.1f});
    ox = 0.2*sin(q4*0.6 + {k*2.094:.3f});
    oy = 0.12*cos(q4*0.5 + {k*2.094:.3f});
    x = 0.5 + (ox + rr*cos(t))*q19*q18;
    y = 0.5 + (oy + rr*sin(t))*q19;
    r = {r}; g = {g}; b = {b}; a = 0.35 + 0.65*min(q1, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.93 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 t = uv*q5 + float2(q14, 0.0);
    float2 f = frac(t);
    float2 i = t - f;
    float2 sgn = frac(i*0.5)*2.0;
    f = lerp(f, 1.0 - f, sgn);
    float2 u = 0.5 + (f - 0.5)*(1.0 - 0.1*q22);
    float3 c = tex2D(sampler_main, u).xyz;
    c += GetBlur1(u)*0.4;
    float borde = step(0.985, max(abs(f.x - 0.5), abs(f.y - 0.5))*2.0)*q22;
    c += float3(1.0, 1.0, 1.0)*borde*0.3;
""" + final(1.4, 0.7) + "\n}"
    return p


# --------------------------------------------------------------------------- 4
def tunel_cuantizado():
    """Tunel infinito (profundidad 1/r y angulo) partido en celdas; una textura de ruido decide
    que celdas se encienden y en que canal. Cada golpe baraja la semilla y adelanta el viaje."""
    p = nuevo("Tunel Cuantizado")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    vi = vi + (0.4 + 1.8*q1)/max(fps, 15) + golpe*0.25;
    {acota("vi", 64)}
    q4 = vi;
    gi = gi + (0.05 + 0.3*q2)/max(fps, 15);
    {acota("gi", DOSPI*10)}
    q5 = gi;
    q14 = 0.08*sin(time*0.23); q15 = 0.05*cos(time*0.19);
    """
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 d = (uv - 0.5 - float2(q14, q15))*float2(asp, 1.0);
    float r = length(d) + 0.0001;
    float a = atan2(d.y, d.x)/6.28318 + 0.5;
    float z = 0.3/r + q4;
    float a2 = frac(a + q5*0.05 + z*0.02);
    float2 cel = float2(z*2.0, a2*24.0);
    float2 fc = frac(cel);
    float2 ic = cel - fc;
    float4 n = tex2D(sampler_noise_lq, ic*float2(0.0137, 0.0411) + float2(q10, q11)*q22 + float2(0.0, ic.x*0.003));
    float on = step(0.62 - 0.22*min(q1, 1.0), n.x);
    float marco = step(0.1, fc.x)*step(0.1, fc.y);
    float3 col = float3(step(n.y, 0.4), step(0.4, n.y)*step(n.y, 0.7), step(0.7, n.y));
    col = lerp(col, float3(0.9, 0.9, 0.9), step(0.92, n.z));
    float prof = saturate(r*3.0 - 0.06);
    float3 c = col*on*marco*prof*(0.35 + 0.9*q1);
    c += col*pow(abs(sin(z*3.14159)), 30.0)*0.3*prof;
    c += tex2D(sampler_main, uv).xyz*0.3;
""" + final(1.4, 0.4) + "\n}"
    return p


# --------------------------------------------------------------------------- 5
def rejilla_de_fase():
    """Moire: tres rejillas de lineas finas, una por canal (R, G, B), giradas entre si y curvadas
    por una onda radial. Cada golpe da un salto de fase a cada rejilla; los medios las giran."""
    p = nuevo("Rejilla de Fase")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fr = fr + golpe*(0.5 + 2.5*q10);
    fg = fg + golpe*(0.5 + 2.5*q11);
    fb = fb + golpe*(0.5 + 2.5*q12);
    {acota("fr", DOSPI*10)} {acota("fg", DOSPI*10)} {acota("fb", DOSPI*10)}
    q14 = fr; q15 = fg; q16 = fb;
    gi = gi + (0.03 + 0.25*q2)/max(fps, 15);
    {acota("gi", DOSPI*10)}
    q4 = gi;
    q5 = 30 + 8*q1;
    ond = ond + (0.5 + 2*q1)/max(fps, 15);
    {acota("ond", DOSPI*10)}
    q17 = ond;
    """
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 p = (uv - 0.5)*float2(asp, 1.0);
    float fq = q5*clamp(texsize.y/600.0, 0.5, 1.0);
    float w = 0.06*sin(length(p)*9.0 - q17);
    float2 dr = float2(cos(q4), sin(q4));
    float2 dg = float2(cos(q4*1.3 + 2.094), sin(q4*1.3 + 2.094));
    float2 db = float2(cos(-q4*0.8 + 4.189), sin(-q4*0.8 + 4.189));
    float lr = pow(abs(sin((dot(p, dr) + w)*fq + q14)), 10.0);
    float lg = pow(abs(sin((dot(p, dg) - w)*fq + q15)), 10.0);
    float lb = pow(abs(sin((dot(p, db) + w*1.5)*fq + q16)), 10.0);
    float3 c = float3(lr, lg, lb)*(0.45 + 0.6*q1);
    float blanco = lr*lg*lb;
    c += float3(1.0, 1.0, 1.0)*blanco*(0.2 + 0.6*q3);
    c *= 0.6 + 0.4*sin(length(p)*3.0 - q17*0.5);
    c += tex2D(sampler_main, uv).xyz*0.3;
""" + final(1.3, 0.0) + "\n}"
    return p


# --------------------------------------------------------------------------- 6
def datamosh_espiral():
    """Espiral de feedback (zoom + giro por pixel) alimentada por puntos de espectro en R, G, B.
    El warp trabaja por bloques: en cada golpe algunos bloques arrastran la imagen en direcciones
    aleatorias y el feedback conserva la mancha (datamosh)."""
    p = nuevo("Datamosh Espiral")
    p.base.update(decay=0.98, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.01 + 0.04*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.015 + 0.04*q1 - 0.01*rad;
    rot = (0.03 + 0.05*q2)*(1.1 - rad);
    """
    for k, (r, g, b) in enumerate(((1, 0.05, 0.05), (0.05, 1, 0.1), (0.1, 0.3, 1))):
        p.olas.append(Ola(samples=256, espectro=True, puntos=True, grueso=True, aditiva=True,
                          smoothing=0.0, por_punto=f"""
    t = sample*6.2832*2 + q4*{1 + k*0.5:.1f} + {k*2.094:.3f};
    rr = 0.05 + sample*0.35 + value1*0.04;
    x = 0.5 + rr*cos(t)*q19*q18;
    y = 0.5 + rr*sin(t)*q19;
    r = {r}; g = {g}; b = {b}; a = 0.4 + 0.5*q1 + 0.3*q3;
    """))
    p.warp = """shader_body
{
    float2 bq = uv*float2(16.0, 9.0);
    bq = bq - frac(bq);
    float4 n = tex2D(sampler_noise_lq, bq*0.0313 + float2(q10, q11));
    float act = step(0.5, n.z);
    float2 mv = (n.xy - 0.5)*(0.05*q22*act + 0.002);
    float3 c = tex2D(sampler_main, uv + mv).xyz;
    ret = c*0.965 - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c.x = tex2D(sampler_main, uv + float2(0.004 + 0.01*q22, 0.0)).x;
    c += GetBlur1(uv)*float3(0.3, 0.3, 0.4);
""" + final(1.4) + "\n}"
    return p


# --------------------------------------------------------------------------- 7
def espirografo_binario():
    """Hipotrocoide de razon no entera con estela que gira; el comp posteriza cada canal a
    encendido/apagado (umbral que baja con el bajo), asi el color solo puede ser R, G, B, sus
    mezclas puras, blanco o negro. Los agudos corren el umbral de un canal (parpadeo fino)."""
    p = nuevo("Espirografo Binario")
    p.base.update(decay=0.92, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.005 + 0.03*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    q5 = 3.4 + 1.3*sin(time*0.05);
    zoom = 1.015 + 0.05*q1;
    rot = 0.015 + 0.04*q2;
    """
    for k in range(2):
        p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.0, por_punto=f"""
    t = sample*6.2832*{7 + k*3} + q4*{0.3 + k*0.4:.1f};
    kk = q5 + {k*0.7};
    d = (kk - 1)*1.2;
    s = (0.4 + 0.07*q1)*kk/(kk - 1 + d);
    px = s*((kk-1)/kk*cos(t) + d/kk*cos((kk-1)*t));
    py = s*((kk-1)/kk*sin(t) - d/kk*sin((kk-1)*t));
    x = 0.5 + px*q19*q18*1.6 + 0.08*sin(q4*0.7 + {k*3});
    y = 0.5 + py*q19;
    m = int(sample*{12 + k*6}) % 3;
    r = equal(m, 0); g = equal(m, 1); b = equal(m, 2);
    a = 0.2 + 0.3*q1;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.9 - 0.012;
}"""
    p.comp = """shader_body
{
    float3 b = tex2D(sampler_main, uv).xyz;
    float u = 0.34 - 0.1*min(q1, 1.0);
    float3 th = float3(u, u + 0.05*q3*step(0.5, q13), u);
    float3 c = step(th, b)*0.6;
    c += b*0.2 + GetBlur1(uv)*float3(0.25, 0.2, 0.3);
    ret = saturate(c);
}"""
    return p


# --------------------------------------------------------------------------- 8
def columnas_derretidas():
    """Tres ondas horizontales (R, G, B) que se cruzan; en cada golpe columnas verticales caen
    a velocidades aleatorias (slit-scan por feedback) y luego se asientan. El comp lo dobla en
    un caleidoscopio 2x2 que se desliza."""
    p = nuevo("Columnas Derretidas")
    p.base.update(decay=0.97, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.01 + 0.04*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    q5 = q10*97.3 + q11*13.1;
    q14 = 0.1*sin(time*0.13); q15 = 0.08*cos(time*0.11);
    zoom = 1.0 + 0.02*q1;
    """
    p.pixel = """
    col = int(x*24);
    h = sin(col*12.9898 + q5)*437.58;
    h = h - int(h);
    dy = (0.002 + 0.035*q22*abs(h))*sign(h + 0.001) + 0.0015*sin(col*1.7 + time);
    dx = 0.003*sin(y*8 + q4)*q2;
    """
    for k, (r, g, b) in enumerate(((1, 0, 0), (0, 1, 0), (0, 0.25, 1))):
        p.olas.append(Ola(samples=320, aditiva=True, grueso=True, smoothing=0.2, por_punto=f"""
    xx = sample;
    x = xx;
    y = 0.5 + (0.12*sin(xx*{6 + k*3}*3.1416 + q4*{1 + k*0.4:.1f}) + 0.06*value1*(0.6 + q1))*(0.6 + 0.5*q1)*q19;
    r = {r}; g = {g}; b = {b}; a = 0.7 + 0.3*q1;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.955 - 0.006;
}"""
    p.comp = """shader_body
{
    float2 u = abs(uv - 0.5 - float2(q14, q15));
    u = 0.5 - abs(frac(u + 0.5) - 0.5);
    u = 0.25 + u;
    float3 c = tex2D(sampler_main, u).xyz + GetBlur1(u)*0.35;
""" + final(1.4) + "\n}"
    return p


PRESETS = [fantasma_cromatico, bandas_desplazadas, mosaico_recursivo, tunel_cuantizado,
           rejilla_de_fase, datamosh_espiral, espirografo_binario, columnas_derretidas]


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
