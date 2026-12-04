"""Genera los presets projectK de Stoner (stoner rock, desert rock, stoner doom, fuzz).

Uso: python gen_stoner.py   -> regenera todo en presets_projectK/Stoner

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
remolinos, espirografos, plasma, moire, tuneles, recursion). Nada figurativo: ni objetos, ni
paisajes, ni texto. El genero se nota solo en:
- la paleta: verde musgo, naranja desierto y morado oscuro (rampa morado -> musgo -> naranja);
- el caracter del movimiento: lento, pesado, viscoso; ondas densas y grano de fuzz espeso;
- la respuesta al ritmo: envolventes con caida larga (riffs lentos y pesados), golpes de bajo
  que empujan la escala y el brillo como un muro de amplificadores, medios que tuercen y giran
  despacio, agudos que solo encienden grano fino.

Sincronia comun (ver ritmo()): q1 graves, q2 medios, q3 agudos (lo que pasa por encima del nivel
normal, con caida normalizada por fps), q6 contador de golpes, q7 envolvente del ultimo golpe,
q10 energia sostenida (bass_att) para que en calma siga habiendo imagen densa.

Tecnicas (una distinta por preset):
  1. Lava Espesa          - flujo liquido viscoso por per_pixel + realce contra desenfoque en el
                            warp; rampa morado/musgo/naranja por intensidad.
  2. Tunel de Fuzz        - tunel procedural (1/r, angulo) en el comp con bandas gruesas y grano de
                            ruido; el bajo empuja la profundidad.
  3. Caleido Narcotico    - feedback de curvas gruesas doblado en 6 pliegues de caleidoscopio
                            cuyo giro siguen los medios.
  4. Ondas de Plomo       - cuatro formas de onda gruesas apiladas que se derriten hacia abajo con
                            ondulacion horizontal (ondas densas).
  5. Moire Magnetico      - interferencia de dos fuentes de anillos anchos que se arrastran lento.
  6. Vortice de Humo      - vortice de feedback (giro creciente hacia el centro) sembrado por un
                            anillo difuso que late con el bajo: brazos de humo en espiral.
  7. Abismo Recursivo     - recursion tipo Droste en el warp: pentagonos anidados que giran
                            en espiral con deriva de tono hacia el fondo.
  8. Espirografo Fundido  - dos hipotrocoides lentos con eco espejo y estela que se funde en blur.

Aspecto: en shaders se usa (uv - 0.5)/aspect.yx (coordenadas en alturas); en olas un circulo de
radio R va con R*q19 en los dos ejes; en figuras x se escala por q8 e y por q9.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Stoner")
GENERO = "Stoner"
DOSPI = 6.2832


def ritmo(kb=0.88, km=0.90, kt=0.80, refr=0.30, umbral=1.2):
    """Bloque per_frame comun (stoner: caidas largas, tempo lento y pesado).

    q1 graves, q2 medios, q3 agudos, q6 contador de golpes (0..239), q7 envolvente del ultimo
    golpe, q10 energia sostenida, q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de
    ancho. Variables: dt (60/fps), golpe, tg.
    """
    return f"""
    dt = 60/max(fps, 15);
    eb = max(bass - max(1.05, bass_att*0.9), 0);
    em = max(mid - max(1.0, mid_att*0.9), 0);
    et = max(treb - max(1.0, treb_att*0.9), 0);
    vb = max(vb*pow({kb}, dt), min(eb*2.4, 1.2));
    vm = max(vm*pow({km}, dt), min(em*2.2, 1.2));
    vt = max(vt*pow({kt}, dt), min(et*2.2, 1.2));
    golpe = above(bass, max(1.15, bass_att*{umbral}))*above(time, tg + {refr});
    tg = if(golpe, time, tg);
    cuenta = cuenta + golpe;
    cuenta = cuenta - int(cuenta/240)*240;
    vg = if(golpe, 1, vg*pow({kb}, dt));
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg;
    q10 = min(max(bass_att - 0.5, 0), 1.2);
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


def acota(var, periodo):
    """Corta un acumulador a un multiplo de su periodo visual (evita perdida de precision)."""
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def rampa(l="l"):
    """HLSL: rampa stoner por intensidad: negro -> morado oscuro -> verde musgo -> naranja."""
    return f"""    float3 col = lerp(float3(0.0, 0.0, 0.0), float3(0.30, 0.06, 0.36), saturate({l}*3.0));
    col = lerp(col, float3(0.36, 0.50, 0.12), saturate({l}*3.0 - 1.0));
    col = lerp(col, float3(1.0, 0.50, 0.10), saturate({l}*3.0 - 2.0));
"""


def fuzz(k="0.05"):
    """HLSL: grano de fuzz (ruido que cambia cada cuadro), mas fuerte con los agudos."""
    return f"""    float2 nz = uv_orig*texsize.xy*texsize_noise_lq.zw*0.5 + rand_frame.xy;
    c += (tex2D(sampler_noise_lq, nz).xyz - 0.5)*({k} + 0.06*q3)*saturate(dot(c, float3(0.4, 0.4, 0.2))*3.0);
"""


def final(ganancia=1.4, pulso=0.3):
    """Cierre del comp: pulso de brillo con los graves y mapeo suave que no quema."""
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def lava_espesa():
    """Liquido viscoso: un campo de flujo lento arrastra la luz, el realce contra el desenfoque
    forma vetas y burbujas espesas. El bajo acelera el flujo y enciende la rampa."""
    p = nuevo("Lava Espesa")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.003 + 0.012*q2 + 0.006*q1)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q11 = 1 + 1.8*min(q1, 1);
    zoom = 1.0 + 0.015*q1;
    """
    p.pixel = """
    dx = (0.004*sin(y*5.0 + q4*1.1) + 0.0025*sin(rad*9 - q4*1.6))*q11;
    dy = (0.004*cos(x*4.0 - q4) + 0.0025*cos(ang*2 + q4*0.8))*q11;
    """
    p.olas.append(Ola(samples=240, aditiva=True, grueso=True, puntos=True, por_punto="""
    t = sample*6.2832;
    rr = 0.22 + 0.12*sin(t*2 + q4) + value1*0.12;
    x = 0.5 + rr*cos(t + q4*0.7)*q19*1.7*q18;
    y = 0.5 + rr*sin(t*2 - q4*0.5)*q19;
    r = 1; g = 0.6; b = 0.3; a = 0.25 + 0.6*min(q1 + 0.3*q10, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float3 b = GetBlur2(uv);
    c += (c - b)*0.05;
    c = saturate(c);
    float ondas = 0.5 + 0.5*sin(uv.x*7.0 + q4*1.5)*sin(uv.y*5.0 - q4);
    c += float3(0.012, 0.012, 0.012)*ondas*(0.5 + q1);
    ret = c*0.97 - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c0 = tex2D(sampler_main, uv).xyz;
    float l = saturate(dot(c0, float3(0.4, 0.4, 0.2))*1.3);
""" + rampa() + """    float banda = pow(abs(sin(l*7.0 + q4)), 6.0);
    float3 c = col + float3(0.25, 0.05, 0.35)*banda*l;
""" + fuzz() + final(1.5) + "\n}"
    return p


def tunel_de_fuzz():
    """Tunel infinito procedural: anillos y gajos gruesos (bordes difusos, como fuzz) que se
    hunden despacio; cada golpe de bajo empuja la profundidad y abre el brillo."""
    p = nuevo("Tunel de Fuzz")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    pr = pr + (0.004 + 0.035*q1 + 0.004*q10)*dt;
    {acota("pr", 20)}
    gi = gi + (0.002 + 0.012*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = pr; q5 = gi;
    q11 = 0.04*sin(time*0.13); q12 = 0.03*cos(time*0.11);
    zoom = 1.0;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.06 + 0.03*q1 + value1*0.04;
    x = 0.5 + rr*cos(t)*q19;
    y = 0.5 + rr*sin(t)*q19;
    r = 1; g = 0.55; b = 0.15; a = 0.5 + 0.5*q3;
    """))
    p.warp = """shader_body
{
    float2 d = uv - 0.5;
    float3 c = tex2D(sampler_main, 0.5 + d*0.97).xyz;
    ret = c*float3(0.9, 0.85, 0.92) - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx - float2(q11, q12);
    float r = length(d) + 0.0001;
    float a = atan2(d.y, d.x);
    float z = 0.22/r + q4;
    float aa = a*3.0/6.2832 + z*0.25 + q5*0.3;
    float anillo = 0.5 + 0.5*sin(z*6.2832);
    float gajo = 0.5 + 0.5*sin(aa*6.2832);
    float l = (anillo*0.6 + gajo*0.5*anillo + 0.15)*saturate(r*3.5 - 0.08);
    l *= 0.55 + 0.45*min(q1 + 0.3*q10, 1.0);
""" + rampa() + """    float3 c = col + tex2D(sampler_main, uv).xyz*float3(1.0, 0.6, 0.3) + GetBlur1(uv)*0.3;
""" + fuzz("0.12") + final(1.4, 0.2) + "\n}"
    return p


def caleido_narcotico():
    """Caleidoscopio de 6 pliegues sobre un feedback liquido de curvas gruesas: el espejo gira
    despacio con los medios y el bajo abre el radio de las curvas."""
    p = nuevo("Caleido Narcotico")
    p.base.update(decay=0.97, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.002 + 0.015*q2)*dt;
    {acota("gi", DOSPI*10)}
    fa = fa + (0.004 + 0.01*q1)*dt;
    {acota("fa", DOSPI*10)}
    q4 = gi; q5 = fa;
    zoom = 1.01 + 0.03*q1;
    rot = 0.003 + 0.01*q2;
    """
    p.pixel = "dx = 0.003*sin(y*8 + q5*2); dy = 0.003*cos(x*7 - q5*1.5);"
    for (fx, fy, col) in (("3", "2", ("0.4", "0.75", "0.15")), ("2", "5", ("1", "0.5", "0.1"))):
        p.olas.append(Ola(samples=300, aditiva=True, grueso=True, smoothing=0.2, por_punto=f"""
    t = sample*6.2832;
    s = 0.22 + 0.08*q1 + value1*0.06;
    x = 0.5 + (0.12 + s*sin(t*{fx} + q5))*cos(t + q5*0.3)*q19;
    y = 0.5 + (0.12 + s*sin(t*{fy} - q5))*sin(t + q5*0.3)*q19;
    r = {col[0]}; g = {col[1]}; b = {col[2]}; a = 0.6 + 0.3*q1;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.93, 0.97) - 0.008;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x) + q4;
    float seg = 1.0472;
    float m = abs(frac(a/seg) - 0.5)*seg;
    float2 u2 = 0.5 + float2(cos(m), sin(m))*r*aspect.yx;
    float3 c0 = tex2D(sampler_main, u2).xyz + GetBlur1(u2)*0.4;
    float l = saturate(dot(c0, float3(0.4, 0.4, 0.2))*0.75);
""" + rampa() + """    float3 c = lerp(col, c0*float3(0.6, 0.7, 0.9), 0.2);
""" + fuzz() + final(1.5) + "\n}"
    return p


def ondas_de_plomo():
    """Cuatro formas de onda gruesas apiladas que se derriten hacia abajo y se ondulan de lado:
    un muro denso de ondas; el bajo hincha la amplitud y empuja el derretido."""
    p = nuevo("Ondas de Plomo")
    p.base.update(decay=0.96, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.003 + 0.012*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    q11 = 0.004 + 0.012*q1;
    zoom = 1.0;
    """
    p.pixel = """
    dy = q11*(0.6 + 0.4*sin(x*6 + q4*2));
    dx = 0.004*sin(y*10 - q4*3)*(0.5 + q2);
    """
    cols = (("0.35", "0.55", "0.12"), ("1", "0.5", "0.1"), ("0.45", "0.1", "0.55"), ("0.8", "0.75", "0.3"))
    for i, c in enumerate(cols):
        p.olas.append(Ola(samples=256, aditiva=True, grueso=True, smoothing=0.7, por_punto=f"""
    yb = {0.28 + i*0.15:.2f} + 0.05*sin(q4*{0.7 + 0.3*i:.1f} + {i});
    x = sample;
    y = yb + value1*(0.12 + 0.12*q1) + 0.03*sin(sample*{6 + 3*i} + q4*{1 + i});
    r = {c[0]}; g = {c[1]}; b = {c[2]}; a = 0.55 + 0.4*min(q1, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*0.8 + GetBlur1(uv)*0.2;
    ret = c*float3(0.975, 0.96, 0.98) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur2(uv)*float3(0.3, 0.2, 0.35);
""" + fuzz("0.08") + final(1.3) + "\n}"
    return p


def moire_magnetico():
    """Moire de dos fuentes de anillos anchos que se arrastran despacio; las bandas de
    interferencia se mueven con el bajo y los centros orbitan con los medios."""
    p = nuevo("Moire Magnetico")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.002 + 0.012*q2)*dt;
    {acota("orb", DOSPI*10)}
    ph = ph + (0.01 + 0.08*q1)*dt;
    {acota("ph", DOSPI*10)}
    q4 = orb; q5 = ph;
    q11 = 0.35*cos(orb); q12 = 0.15*sin(orb*1.3);
    zoom = 1.0;
    """
    p.olas.append(Ola(samples=200, aditiva=True, grueso=True, puntos=True, por_punto="""
    x = rand(1000)*0.001; y = rand(1000)*0.001;
    r = 1; g = 0.6; b = 0.2; a = 0.3*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.85 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r1 = length(d - float2(q11, q12));
    float r2 = length(d + float2(q11, q12));
    float k = 26.0 + 6.0*q2;
    float v = sin(r1*k - q5)*sin(r2*k - q5*0.8);
    float w = 0.5 + 0.5*sin((r1 - r2)*9.0 + q4*2.0);
    float l = (0.5 + 0.5*v)*(0.35 + 0.65*w);
    l = l*(0.6 + 0.6*min(q1 + 0.3*q10, 1.0));
""" + rampa() + """    float3 c = col + float3(0.06, 0.01, 0.08) + tex2D(sampler_main, uv).xyz;
""" + fuzz("0.06") + final(1.3, 0.2) + "\n}"
    return p


def vortice_de_humo():
    """Vortice de feedback: el giro crece hacia el centro y la imagen se hunde lento; un anillo
    difuso que late con el bajo alimenta brazos de humo en espiral."""
    p = nuevo("Vortice de Humo")
    p.base.update(decay=0.98, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.004 + 0.02*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    q11 = 0.05 + 0.05*q2;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.012 + 0.03*q1 - 0.01*rad;
    rot = q11*(1.1 - rad);
    """
    p.olas.append(Ola(samples=360, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.16 + 0.06*q1 + value1*0.06 + 0.03*sin(t*5 + q4*3);
    x = 0.5 + rr*cos(t)*q19*q18;
    y = 0.5 + rr*sin(t)*q19;
    k = 0.5 + 0.5*sin(t*3 + q4);
    r = 0.3 + 0.7*k; g = 0.5 - 0.1*k; b = 0.12 + 0.3*(1 - k); a = 0.5 + 0.5*min(q1, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*0.7 + GetBlur1(uv)*0.3;
    ret = c*float3(0.985, 0.97, 0.985) - 0.005;
}"""
    p.comp = """shader_body
{
    float3 c0 = tex2D(sampler_main, uv).xyz + GetBlur2(uv)*0.25;
    float l = saturate(dot(c0, float3(0.4, 0.4, 0.2))*0.8);
""" + rampa() + """    float3 c = lerp(col, c0*float3(0.5, 0.7, 0.4), 0.25) + float3(0.03, 0.0, 0.04);
""" + fuzz("0.06") + final(1.4) + "\n}"
    return p


def abismo_recursivo():
    """Recursion tipo Droste en el warp: cada cuadro la pantalla entera se copia dentro de si
    misma, mas chica y girada, y un pentagono fino se dibuja encima; resulta un abismo de
    pentagonos anidados que deriva de naranja a musgo a morado hacia el fondo. Los medios giran
    la espiral de copias y el bajo la abre (cambia la razon de escala) y la enciende."""
    p = nuevo("Abismo Recursivo")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.002 + 0.012*q2)*dt;
    {acota("gi", DOSPI*10)}
    tono = tono + (0.002 + 0.004*q1)*dt;
    {acota("tono", DOSPI)}
    q4 = gi; q5 = tono;
    q11 = 0.22 + 0.12*sin(gi*0.7);
    q12 = 0.74 - 0.08*min(q1, 1);
    zoom = 1.0; rot = 0;
    """
    p.figuras.append(Figura(lados=5, aditiva=True, borde_grueso=True, rad=0.4, a=0.0, a2=0.0,
                            borde_a=1.0, por_cuadro="""
    rad = 0.22 + 0.05*q1;
    ang = q4;
    sides = 5;
    x = 0.5; y = 0.5;
    border_r = 1; border_g = 0.55 + 0.15*sin(q5); border_b = 0.12;
    border_a = 0.55 + 0.45*min(q1 + 0.3*q10, 1);
    """))
    p.warp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float ca = cos(q11);
    float sa = sin(q11);
    float2 r2 = float2(d.x*ca - d.y*sa, d.x*sa + d.y*ca)*q12;
    float2 u2 = 0.5 + r2*aspect.yx;
    float m = step(abs(u2.x - 0.5), 0.49)*step(abs(u2.y - 0.5), 0.49);
    float3 c = tex2D(sampler_main, u2).xyz*m;
    ret = float3(c.r*0.72 + c.b*0.2, c.g*0.86 + c.r*0.12, c.b*0.8 + c.g*0.14)*0.97;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.25, 0.15, 0.3);
    c += float3(0.03, 0.0, 0.04);
""" + fuzz("0.05") + final(1.6) + "\n}"
    return p


def espirografo_fundido():
    """Dos hipotrocoides lentos y gruesos con eco de video en espejo; la estela se funde en
    desenfoque como fuzz. Los medios cambian la torsion y el bajo la escala."""
    p = nuevo("Espirografo Fundido")
    p.base.update(decay=0.95, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.45, echo_orient=1)
    p.frame = ritmo() + f"""
    fa = fa + (0.004 + 0.025*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    k = int(cuenta/8) % 3;
    obj = if(equal(k,0), 3.5, if(equal(k,1), 4.25, 2.75));
    nk = nk + (obj - nk)*min(0.03*dt, 1);
    q11 = nk;
    zoom = 1.0 + 0.03*q1;
    rot = 0.004;
    """
    hip = """
    t = sample*6.2832*4;
    kk = q11 + {dk};
    dd = 1.25 + 0.25*sin(q4*0.4);
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t) - dd*sin(t*kk + q4*{s});
    sc = (0.40 + 0.06*q1 + 0.02*value1)/(1 + dd);
    x = 0.5 + {ox} + px*sc*q19*{ex};
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g}; b = {b}; a = 0.45 + 0.3*q1;
    """
    p.olas.append(Ola(samples=500, aditiva=True, grueso=True, smoothing=0.0,
                      por_punto=hip.format(dk="0", s="1", ex="1.9", ox="0.08*sin(q4*0.2)", r="1", g="0.45", b="0.08")))
    p.olas.append(Ola(samples=500, aditiva=True, grueso=True, smoothing=0.0,
                      por_punto=hip.format(dk="0.5", s="-1", ex="1.4", ox="-0.08*sin(q4*0.2)", r="0.3", g="0.55", b="0.1")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*0.75 + GetBlur1(uv)*0.25;
    ret = c*float3(0.96, 0.95, 0.98) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c0 = tex2D(sampler_main, uv).xyz + GetBlur2(uv)*0.3;
    float l = saturate(dot(c0, float3(0.4, 0.4, 0.2))*0.7);
""" + rampa() + """    float3 c = col + float3(0.03, 0.0, 0.045);
""" + fuzz("0.05") + final(1.0) + "\n}"
    return p


PRESETS = [lava_espesa, tunel_de_fuzz, caleido_narcotico, ondas_de_plomo,
           moire_magnetico, vortice_de_humo, abismo_recursivo, espirografo_fundido]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
