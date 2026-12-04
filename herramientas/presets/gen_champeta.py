"""Genera los presets projectK de Champeta (champeta criolla, terapia, picotero).

Uso: python gen_champeta.py   -> regenera todo en presets_projectK/Champeta

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
remolinos, espirografos, plasma, moire, tuneles, recursion). Nada figurativo.
El genero se nota solo en:
- la paleta: verde lima, rosa fucsia y amarillo saturados sobre negro; el color "activo" salta
  al siguiente en cada golpe de bajo (como las luces del picotero);
- el movimiento: arpegios brillantes y rapidos (guitarra africana) -> detalles que avanzan a
  saltos con los agudos/medios; y una cadera que rebota: un resorte amortiguado que recibe un
  empujon en cada golpe y sube/baja toda la imagen;
- el ritmo: graves (q1) -> pulso de escala/zoom/brillo; medios (q2) -> giro y forma;
  agudos (q3) -> chispas y detalle fino; q6 cuenta golpes, q7 envolvente del ultimo golpe,
  q20 posicion del resorte (rebote), q21..q23 color activo, q24..q26 color siguiente,
  q27 paso del arpegio (avanza a saltos).

Las 8 tecnicas:
  1. Cadera Electrica     - caleidoscopio de 6 pliegues en el comp sobre feedback de lissajous
                            cuyo centro rebota con el resorte.
  2. Arpegio Picotero     - anillos concentricos de puntos que se encienden en secuencia rapida
                            (arpegio) y el zoom del feedback los convierte en tunel de estelas.
  3. Tunel Saturado       - tunel procedural (1/r, angulo) en el comp con damero torcido de dos
                            colores que cambian por golpe.
  4. Plasma Fucsia        - plasma de senos cruzados cuantizado en bandas lima/fucsia/amarillo con
                            filos negros; la fase salta en cada golpe.
  5. Moire Rebotante      - interferencia de dos fuentes de anillos finos cuyos centros rebotan.
  6. Espirografo Lima     - dos epitrocoides abiertos con eco de video invertido.
  7. Flujo de Cadera      - campo de flujo per_pixel que arrastra chispas en venas de luz,
                            rampa negro -> verde -> lima -> amarillo con acentos fucsia.
  8. Fractal Picoteado    - recursion IFS de cuatro copias giradas en el warp.

Aspecto (como en Salsa): en shaders (uv - 0.5)/aspect.yx; en olas radios por q19 (q18 estira
a lo ancho); en figuras x por q8 e y por q9.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402,F401

CARPETA = os.path.join(RAIZ, "presets_projectK", "Champeta")
GENERO = "Champeta"
DOSPI = 6.2832

# lima, fucsia, amarillo
PAL = [(0.55, 1.0, 0.05), (1.0, 0.05, 0.65), (1.0, 0.85, 0.05)]


def ritmo(kb=0.80, km=0.84, kt=0.72, refr=0.14, umbral=1.2):
    """Bloque per_frame comun: envolventes con caida normalizada por fps, contador de golpes,
    resorte de la cadera, paleta que salta por golpe y paso del arpegio."""
    def sel(idx, k):
        return " + ".join(f"equal({idx},{i})*{PAL[i][k]}" for i in range(3))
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
    vel = vel - pos*0.16*dt;
    vel = vel*pow(0.86, dt) + golpe*(0.05 + 0.03*vb);
    pos = pos + vel*dt;
    pos = min(max(pos, -0.12), 0.12);
    q20 = pos + 0.015*sin(time*2.1);
    ci = cuenta % 3;
    cj = (cuenta + 1) % 3;
    tr = {sel("ci", 0)}; tgr = {sel("ci", 1)}; tb = {sel("ci", 2)};
    ur = {sel("cj", 0)}; ug = {sel("cj", 1)}; ub = {sel("cj", 2)};
    kc = min(0.45*dt, 1);
    c1 = c1 + (tr - c1)*kc; c2 = c2 + (tgr - c2)*kc; c3 = c3 + (tb - c3)*kc;
    d1 = d1 + (ur - d1)*kc; d2 = d2 + (ug - d2)*kc; d3 = d3 + (ub - d3)*kc;
    q21 = c1; q22 = c2; q23 = c3;
    q24 = d1; q25 = d2; q26 = d3;
    arp = arp + (0.10 + 0.35*vt + 0.15*vm)*dt;
    arp = arp - int(arp/240)*240;
    q27 = int(arp);
    """


def acota(var, periodo):
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def final(ganancia=1.4, pulso=0.2):
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def cadera_electrica():
    """Caleidoscopio de 6 pliegues sobre feedback de dos lissajous (color activo y siguiente);
    el centro del espejo rebota con el resorte y gira con los medios."""
    p = nuevo("Cadera Electrica")
    p.base.update(decay=0.92, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.004 + 0.03*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    zoom = 1.02 + 0.06*q1;
    rot = 0.01 + 0.03*q2;
    """
    curva = """
    t = sample*6.2832;
    px = sin(t*{a} + q4)*(0.22 + 0.08*q1);
    py = sin(t*{b} - q4*0.7)*(0.16 + 0.06*q1) + value1*0.03;
    x = 0.5 + px*q19*q18;
    y = 0.5 + (py + q20)*q19;
    r = {r}; g = {g}; b = {bb}; a = 0.35 + 0.2*q1;
    """
    p.olas.append(Ola(samples=400, aditiva=True, grueso=True, smoothing=0.2,
                      por_punto=curva.format(a="3", b="4", r="q21", g="q22", bb="q23")))
    p.olas.append(Ola(samples=400, aditiva=True, grueso=False, smoothing=0.2,
                      por_punto=curva.format(a="5", b="2", r="q24", g="q25", bb="q26")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.92 - 0.02;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    d.y -= q20*0.6;
    float r = length(d);
    float a = atan2(d.y, d.x) + q4*0.2;
    float n = 1.0472;
    a = frac(a/n)*n;
    a = abs(a - n*0.5);
    float2 m = 0.5 + float2(cos(a), sin(a))*r*aspect.yx;
    float3 c = tex2D(sampler_main, m).xyz*0.8 + GetBlur1(m)*0.2;
    c *= smoothstep(0.0, 0.05, r) + 0.2;
""" + final(1.0, 0.4) + "\n}"
    return p


def arpegio_picotero():
    """Cinco anillos de puntos: el anillo 'encendido' avanza a saltos con el paso del arpegio
    (q27, mas rapido con agudos); el feedback hace zoom hacia afuera y deja un tunel de estelas."""
    p = nuevo("Arpegio Picotero")
    p.base.update(decay=0.93, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.01 + 0.05*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    zoom = 1.05 + 0.07*q1;
    rot = 0.02*sin(time*0.4) + 0.03*q2;
    cy = 0.5 - q20*0.5;
    """
    p.olas.append(Ola(samples=500, aditiva=True, grueso=True, puntos=True, smoothing=0.0,
                      por_punto="""
    k = int(sample*5);
    u = sample*5 - k;
    on = equal(k, q27 % 5);
    an = u*6.2832 + q4*(1 + k*0.4)*if(k % 2, 1, -1);
    rr = 0.05 + k*0.055 + 0.03*q1*on;
    x = 0.5 + rr*cos(an)*q19;
    y = 0.5 + (rr*sin(an) + q20)*q19;
    r = if(on, q21, q24*0.5); g = if(on, q22, q25*0.5); b = if(on, q23, q26*0.5);
    a = 0.25 + 0.75*on + 0.3*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.955 - 0.01;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.6 + GetBlur2(uv)*0.25;
""" + final(1.4) + "\n}"
    return p


def tunel_saturado():
    """Tunel procedural: damero torcido (profundidad 1/r x angulo) en color activo y siguiente,
    con filos negros; el bajo empuja el viaje, los medios tuercen, el centro rebota."""
    p = nuevo("Tunel Saturado")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    via = via + (0.012 + 0.06*q1)*dt;
    {acota("via", 40)}
    tor = tor + (0.004 + 0.02*q2)*dt;
    {acota("tor", DOSPI*10)}
    q4 = via; q5 = tor;
    zoom = 1.0;
    """
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    d.y -= q20*0.8;
    float r = length(d) + 0.001;
    float a = atan2(d.y, d.x);
    float u = 0.25/r + q4;
    float v = a*0.9549 + u*0.5*sin(q5) + q5;
    float su = frac(u*2.0);
    float sv = frac(v*2.0);
    float ch = abs(step(0.5, su) - step(0.5, sv));
    float filo = smoothstep(0.0, 0.06, min(abs(su - 0.5), min(su, 1.0 - su)))
               * smoothstep(0.0, 0.06, min(abs(sv - 0.5), min(sv, 1.0 - sv)));
    float3 col = lerp(float3(q21, q22, q23), float3(q24, q25, q26), ch);
    float3 c = col*filo*saturate(r*2.5)*(0.55 + 0.35*q1 + 0.2*q3);
    c += GetBlur1(uv)*0.15;
""" + final(1.3) + "\n}"
    return p


def plasma_fucsia():
    """Plasma de interferencia cuantizado en tres bandas saturadas con filos negros; la fase
    salta un tercio en cada golpe (cambio de color por golpe) y los medios deforman las manchas."""
    p = nuevo("Plasma Fucsia")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.008 + 0.04*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    sal = sal + (q6/3 - sal)*min(0.3*dt, 1);
    sal = if(above(abs(q6/3 - sal), 5), q6/3, sal);
    q5 = sal;
    zoom = 1.0;
    """
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    d.y -= q20*0.5;
    float v = sin(d.x*5.0 + q4) + sin(d.y*6.0 - q4*1.3) + sin(length(d)*9.0 - q4*0.8 - q1*1.5)
            + sin((d.x - d.y)*4.0 + q4*0.6);
    float f = frac(v*0.45 + q5);
    float3 lima = float3(0.55, 1.0, 0.05);
    float3 fuc = float3(1.0, 0.05, 0.65);
    float3 ama = float3(1.0, 0.85, 0.05);
    float3 col = lima*step(f, 0.333) + fuc*step(0.333, f)*step(f, 0.666) + ama*step(0.666, f);
    float g = frac(f*3.0);
    float filo = smoothstep(0.0, 0.12, g)*smoothstep(1.0, 0.75, g);
    float chisp = pow(abs(sin(v*14.0 + q4*3.0)), 30.0)*q3;
    float3 c = col*filo*(0.45 + 0.3*q1) + chisp*0.5;
    c += tex2D(sampler_main, uv).xyz*0.2;
""" + final(1.3) + "\n}"
    return p


def moire_rebotante():
    """Moire: dos fuentes de anillos finos cuyos centros rebotan en contrafase con el resorte y
    se separan con los medios; las zonas de interferencia toman color activo / siguiente."""
    p = nuevo("Moire Rebotante")
    p.base.update(decay=0.85, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    sep = sep + (0.2 + 0.25*sin(time*0.23) + 0.3*q2 - sep)*min(0.1*dt, 1);
    q4 = sep;
    fr = fr + (0.03 + 0.2*q1)*dt;
    {acota("fr", DOSPI*20)}
    q5 = fr;
    gi = gi + (0.003 + 0.02*q2)*dt;
    {acota("gi", DOSPI*10)}
    q10 = gi;
    zoom = 1.0;
    """
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float2 o = float2(cos(q10), sin(q10))*q4;
    float2 a1 = d - o - float2(0.0, q20);
    float2 a2 = d + o + float2(0.0, q20);
    float r1 = length(a1);
    float r2 = length(a2);
    float w1 = sin(r1*70.0 - q5);
    float w2 = sin(r2*70.0 - q5*1.1);
    float m = w1*w2;
    float3 c = float3(q21, q22, q23)*saturate(m*1.6) + float3(q24, q25, q26)*saturate(-m*1.6)*0.8;
    float fino = pow(abs(sin(r1*35.0 + r2*35.0)), 40.0);
    c += float3(1.0, 0.9, 0.3)*fino*(0.2 + 0.8*q3);
    c *= 0.55 + 0.4*q1 + 0.15*q7;
    c += tex2D(sampler_main, uv).xyz*0.15;
""" + final(1.2) + "\n}"
    return p


def espirografo_lima():
    """Dos epitrocoides abiertos (lima/fucsia y amarillo saltando por golpe) que cambian de
    numero de lazos cada 6 golpes, con eco de video invertido y estelas que rebotan."""
    p = nuevo("Espirografo Lima")
    p.base.update(decay=0.93, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.25, echo_orient=1)
    p.frame = ritmo() + f"""
    k = int(cuenta/6) % 4;
    obj = if(equal(k,0), 3, if(equal(k,1), 5, if(equal(k,2), 7, 4)));
    nk = nk + (obj - nk)*min(0.1*dt, 1);
    q10 = nk;
    fa = fa + (0.012 + 0.07*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 1.0 + 0.04*q1;
    rot = 0.01 + 0.02*q2;
    dy = -q20*0.03;
    """
    p.pixel = "zoom = zoom - 0.015*rad;"
    epi = """
    t = sample*6.2832*2;
    kk = q10 + {dk};
    dd = 0.9 + 0.3*sin(q4*0.3) + 0.25*q3;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t) - dd*sin(t*kk - q4*{s});
    sc = (0.38 + 0.06*q1 + 0.02*value1)/(1 + dd);
    x = 0.5 + px*sc*1.6*q18*q19;
    y = 0.5 + (py*sc + q20)*q19;
    r = {r}; g = {g}; b = {b}; a = 0.28 + 0.22*q1;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="1", dk="0.5", r="q21", g="q22", b="q23")))
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="-1", dk="1.33", r="q24", g="q25", b="q26")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.94 - 0.014;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.15 + GetBlur3(uv)*0.05;
""" + final(1.0, 0.4) + "\n}"
    return p


def flujo_de_cadera():
    """Venas de luz: campo de flujo per_pixel que se mece de lado a lado con el resorte arrastra
    chispas al azar; rampa de intensidad negro -> verde -> lima -> amarillo y acentos fucsia
    con los agudos."""
    p = nuevo("Flujo de Cadera")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.008 + 0.03*q2 + 0.04*q3)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q5 = 0.005 + 0.006*q3 + 0.004*q1;
    zoom = 1.0;
    """
    p.pixel = """
    a1 = x*5.0 + q4;
    b1 = y*6.0 - q4*0.8 + 0.8*sin(x*3 + q4*0.5);
    dx = q5*(sin(a1)*cos(b1) + 0.4*cos(y*10 + q4*1.5)) + q20*0.02*sin(y*6.28);
    dy = q5*(-cos(a1)*sin(b1) + 0.4*sin(x*8 - q4*1.2)) - q20*0.01;
    """
    p.olas.append(Ola(samples=450, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 0.7; g = 1; b = 0.3;
    a = 0.45 + 0.4*min(q1, 1);
    """))
    p.olas.append(Ola(samples=120, aditiva=True, grueso=True, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 1; g = 0.05; b = 0.65;
    a = min(q3*1.2, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.982, 0.965) - 0.0045;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = dot(c, float3(0.2, 0.7, 0.1));
    l = pow(saturate(l*1.5), 1.5)*1.6;
    float fu = saturate(c.r - c.g)*2.0;
    float3 col = float3(saturate(l*2.0 - 0.8), saturate(l*3.0), saturate(l*2.5 - 2.0)*0.2);
    col += float3(1.0, 0.05, 0.65)*fu;
    c = col + GetBlur1(uv)*float3(0.1, 0.3, 0.05);
""" + final(1.6) + "\n}"
    return p


def fractal_picoteado():
    """Recursion IFS en el warp: cada cuadro la pantalla se vuelve cuatro copias suyas giradas
    y reducidas, en esquinas de un rombo que respira con el bajo; cada copia lleva un tinte
    de la paleta y el giro cambia de sentido cada cuatro golpes."""
    p = nuevo("Fractal Picoteado")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    sen = if(int(cuenta/4) % 2, -1, 1);
    se = se + (sen - se)*min(0.15*dt, 1);
    gi = gi + (0.005 + 0.03*q2)*dt*se;
    {acota("gi", DOSPI)}
    q4 = gi + 0.25*sin(time*0.19);
    q5 = 2.05 - 0.25*q1;
    q10 = 0.22 + 0.03*sin(time*0.3) + 0.02*q1;
    q11 = q20*0.6;
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832*3;
    rr = 0.02 + sample*(0.12 + 0.06*q1) + value1*0.03;
    x = 0.5 + rr*cos(t + q4*3)*q19*2;
    y = 0.5 + rr*sin(t + q4*3)*q19*2;
    r = q21; g = q22; b = q23; a = 0.4 + 0.6*min(q1 + q3, 1);
    """))
    p.warp = """shader_body
{
    float2 p = uv - 0.5;
    p.y -= q11;
    float ca = cos(q4);
    float sa = sin(q4);
    float2 d1 = (p - float2(q10, 0.0))*q5;
    float2 d2 = (p + float2(q10, 0.0))*q5;
    float2 d3 = (p - float2(0.0, q10))*q5;
    float2 d4 = (p + float2(0.0, q10))*q5;
    float2 u1 = 0.5 + float2(d1.x*ca - d1.y*sa, d1.x*sa + d1.y*ca);
    float2 u2 = 0.5 + float2(d2.x*ca + d2.y*sa, -d2.x*sa + d2.y*ca);
    float2 u3 = 0.5 + float2(d3.x*sa - d3.y*ca, d3.x*ca + d3.y*sa);
    float2 u4 = 0.5 + float2(d4.x*ca - d4.y*sa, d4.x*sa + d4.y*ca);
    float m1 = step(abs(u1.x - 0.5), 0.49)*step(abs(u1.y - 0.5), 0.49);
    float m2 = step(abs(u2.x - 0.5), 0.49)*step(abs(u2.y - 0.5), 0.49);
    float m3 = step(abs(u3.x - 0.5), 0.49)*step(abs(u3.y - 0.5), 0.49);
    float m4 = step(abs(u4.x - 0.5), 0.49)*step(abs(u4.y - 0.5), 0.49);
    float3 c = tex2D(sampler_main, u1).xyz*m1*float3(0.8, 1.0, 0.6);
    c = max(c, tex2D(sampler_main, u2).xyz*m2*float3(1.0, 0.6, 0.9));
    c = max(c, tex2D(sampler_main, u3).xyz*m3*float3(1.0, 0.95, 0.5));
    c = max(c, tex2D(sampler_main, u4).xyz*m4*float3(0.9, 1.0, 0.7));
    ret = c*0.993 - 0.002;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.2 + GetBlur1(uv)*0.9 + GetBlur2(uv)*float3(0.15, 0.3, 0.1);
""" + final(1.7, 0.5) + "\n}"
    return p


PRESETS = [cadera_electrica, arpegio_picotero, tunel_saturado, plasma_fucsia,
           moire_rebotante, espirografo_lima, flujo_de_cadera, fractal_picoteado]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
