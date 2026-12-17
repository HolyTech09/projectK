"""Genera los presets projectK de Flamenco (solea, bulerias, alegrias, siguiriyas, rumba).

Uso: python gen_flamenco.py   -> regenera todo en presets_projectK/Flamenco

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
remolinos, espirografos, plasma, moire, tuneles, recursion). Nada figurativo: ni objetos, ni
personas, ni paisajes, ni texto. El genero se nota solo en:
- la paleta: rojo sangre, negro profundo, dorado y blanco solo en los filos y destellos;
- el caracter del movimiento ("duende"): tension contenida que se rompe en estallidos secos;
- el ritmo: el compas de 12 tiempos con acentos en 3, 6, 8, 10 y 12. Cada golpe de bajo avanza
  la cuenta (q11 = posicion 1..12, 0 = el 12); en los tiempos acentuados salta q10 (envolvente
  de acento) y se invierte el sentido de giro (sent). Los rasgueos (subidas bruscas de medios +
  agudos) disparan q13 = rafagas radiales; las palmas (picos secos de agudos) disparan q12 =
  destellos cortos y pequenos (caida muy rapida, nunca pantalla completa).
- graves (q1) -> pulso de escala/zoom/brillo; medios (q2) -> giro y forma; agudos (q3) -> chispa.

Las 8 tecnicas (cada una con un aspecto distinto):
  1. Quejio en Espejo      - lissajous rojo y oro con estela, doblados en espejo de 4 pliegues.
  2. Espiral Jonda         - espiral logaritmica procedural (shader comp) cuyo giro se invierte
                             en los acentos; el rasgueo lanza un anillo que se expande.
  3. Rafaga de Rasgueo     - 12 rayos que estallan del centro y el feedback los estira hacia
                             afuera; cada rasgueo los alarga y salta el angulo.
  4. Moire de Doce         - dos abanicos de 24 aspas descentrados que interfieren (XOR) en
                             moire; el abanico avanza a saltos en los acentos.
  5. Espirografo de Compas - hipotrocoides cuyo numero de lobulos recorre los divisores de 12
                             (3, 4, 6, 12) con cada compas; el feedback los traga hacia el centro.
  6. Remolino de Duende    - campo de remolinos per_pixel con realce en el warp y rampa de fuego
                             negro -> sangre -> oro.
  7. Recursion Seca        - poligonos de borde grueso anidados al infinito (zoom > 1 + giro);
                             las palmas encienden un anillo de 12 destellos secos.
  8. Fractal de Soleares   - sistema de funciones iteradas en el warp (tres copias, una en
                             espejo); el bajo abre el atractor, los acentos lo giran.

Aspecto (igual que en Salsa): en shaders (uv - 0.5)/aspect.yx; en olas un circulo de radio R va
con R*q19 en los dos ejes (q18 estira a lo ancho); en figuras x se escala por q8 e y por q9.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Flamenco")
GENERO = "Flamenco"
DOSPI = 6.2832


def ritmo(kb=0.80, km=0.85, kt=0.72, refr=0.14, umbral=1.22):
    """Bloque per_frame comun.

    q1 graves, q2 medios, q3 agudos (envolventes con caida normalizada por fps),
    q6 cuenta de golpes (0..239, multiplo de 12), q7 envolvente del ultimo golpe,
    q10 envolvente de acento del compas, q11 posicion en el compas (1..11, 0 = 12),
    q12 palmas (destello seco), q13 rasgueo (rafaga), q20 semilla que cambia en cada palma,
    q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de ancho.
    Variables que quedan: dt, golpe, acento, ras, pal, sent (sentido suavizado), sg (+-1).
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
    pos = cuenta % 12;
    acento = golpe*min(equal(pos,3) + equal(pos,6) + equal(pos,8) + equal(pos,10) + equal(pos,0), 1);
    va = if(acento, 1, va*pow(0.86, dt));
    sg = if(equal(sg, 0), 1, sg);
    sg = if(acento, -sg, sg);
    sent = sent + (sg - sent)*min(0.2*dt, 1);
    er = (mid + treb)*0.5 - max(1.05, (mid_att + treb_att)*0.5*1.15);
    ras = above(er, 0.12)*above(time, tr + 0.3);
    tr = if(ras, time, tr);
    vr = if(ras, 1, vr*pow(0.84, dt));
    pal = above(treb, max(1.3, treb_att*1.3))*above(time, tp + 0.09);
    tp = if(pal, time, tp);
    vp = if(pal, 1, vp*pow(0.5, dt));
    semi = if(pal, rand(1000)*0.001*6.2832, semi);
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg;
    q10 = va; q11 = pos; q12 = vp; q13 = vr; q20 = semi;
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
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1 + 0.5*q10, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def quejio_en_espejo():
    """Dos lissajous (sangre y oro) que se retuercen con los medios; el comp los dobla en espejo
    de 4 pliegues y el feedback abre las estelas. Las palmas siembran chispas blancas simetricas."""
    p = nuevo("Quejio en Espejo")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    tor = tor + (0.006 + 0.05*q2)*dt*sent;
    {acota("tor", DOSPI*10)}
    ab = ab + (0.004 + 0.015*q3)*dt;
    {acota("ab", DOSPI*10)}
    q4 = tor; q5 = ab;
    zoom = 1.012 + 0.05*q1 + 0.03*q10;
    rot = 0.004*sent + 0.02*q2*sent;
    """
    curva = """
    t = sample*6.2832;
    u = sin(t*{a} + q4)*cos(t - q5*0.5);
    w = sin(t*{b} - q4*0.7)*cos(t*{c} + q5);
    s = 0.8 + 0.35*q1 + 0.06*value1;
    x = 0.5 + u*{ex}*s*q19*q18;
    y = 0.5 + w*{ey}*s*q19;
    r = {r}; g = {g} + 0.25*q3; b = {bb};
    a = 0.85;
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=True, smoothing=0.3,
                      por_punto=curva.format(a="3", b="2", c="5", ex="0.85", ey="0.42",
                                             r="1", g="0.03", bb="0.05")))
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto=curva.format(a="2", b="3", c="1", ex="0.6", ey="0.5",
                                             r="1", g="0.7", bb="0.18")))
    p.olas.append(Ola(samples=40, aditiva=True, grueso=True, puntos=True, por_punto="""
    x = rand(1000)*0.0005 + 0.02;
    y = rand(1000)*0.0005 + 0.02;
    r = 1; g = 0.95; b = 0.85; a = q12;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.8, 0.72) - 0.012;
}"""
    p.comp = """shader_body
{
    float2 m = 0.5 - abs(uv - 0.5);
    float3 c = tex2D(sampler_main, m).xyz;
    c += GetBlur1(m)*float3(0.45, 0.1, 0.05) + GetBlur2(m)*float3(0.15, 0.02, 0.01);
""" + final(1.3) + "\n}"
    return p


def espiral_jonda():
    """Espiral logaritmica de tres brazos calculada en el comp: los graves la tragan hacia el
    centro, los acentos invierten la torsion y cada rasgueo suelta un anillo dorado que se abre."""
    p = nuevo("Espiral Jonda")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.01 + 0.07*q1 + 0.02*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    q5 = sent;
    q14 = 0.04 + (1 - q13)*1.1;
    zoom = 1.0; rot = 0;
    """
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d) + 0.0001;
    float a = atan2(d.y, d.x);
    float lr = log(r);
    float f = a*3.0 + lr*6.0*q5 - q4*3.0;
    float bra = pow(0.5 + 0.5*sin(f), 5.0);
    float filo = pow(abs(sin(f*0.5 + 0.8)), 40.0);
    float hoyo = smoothstep(0.02, 0.3, r);
    float3 c = float3(0.75, 0.02, 0.03)*bra*(0.55 + 0.7*q1);
    c += float3(1.0, 0.65, 0.15)*filo*(0.35 + 0.8*q2);
    float anillo = exp(-abs(r - q14)*22.0)*q13;
    c += float3(1.0, 0.75, 0.35)*anillo*0.8;
    float2 n = uv*texsize.xy*texsize_noise_lq.zw*0.5 + rand_frame.xy;
    float ch = step(0.93, tex2D(sampler_noise_lq, n).x)*(q3*0.5 + q12*0.7)*bra;
    c += float3(1.0, 0.95, 0.85)*ch;
    c *= hoyo;
""" + final(1.4) + "\n}"
    return p


def rafaga_de_rasgueo():
    """Doce rayos que salen del centro; el feedback con zoom fuerte los estira en estelas hacia
    afuera. Cada rasgueo alarga los rayos y les hace saltar el angulo (rafaga radial)."""
    p = nuevo("Rafaga de Rasgueo")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    an0 = an0 + ras*0.2618*sg + (0.002 + 0.01*q2)*dt*sent;
    {acota("an0", DOSPI)}
    q4 = an0;
    q14 = 0.12 + 0.3*q13 + 0.15*q1;
    zoom = 1.03 + 0.07*q1 + 0.05*q13;
    rot = 0.006*sent*(1 + 3*q2);
    """
    p.pixel = """
    zoom = zoom + 0.03*rad*q1;
    """
    p.olas.append(Ola(samples=600, aditiva=True, grueso=True, smoothing=0.0, por_punto="""
    k = int(sample*12);
    u = sample*12 - k;
    an = k*0.5236 + q4 + 0.04*sin(u*9 + time*3)*q2;
    rr = 0.03 + u*q14/q19 + value1*0.01;
    x = 0.5 + rr*cos(an)*q19*q18;
    y = 0.5 + rr*sin(an)*q19;
    r = 1; g = if(k % 2, 0.04, 0.62); b = if(k % 2, 0.04, 0.12);
    a = (1 - u*0.7)*0.9*below(u, 0.98);
    """))
    p.olas.append(Ola(samples=128, aditiva=True, grueso=False, por_punto="""
    t = sample*6.2832;
    rr = 0.035 + 0.05*q10 + value2*0.02;
    x = 0.5 + rr*cos(t)*q19;
    y = 0.5 + rr*sin(t)*q19;
    r = 1; g = 0.85; b = 0.55; a = 0.5 + 0.5*q10;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.96, 0.82, 0.76) - 0.012;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.35, 0.08, 0.04);
""" + final(1.35, 0.4) + "\n}"
    return p


def moire_de_doce():
    """Interferencia: dos abanicos de 24 aspas con centros separados se combinan en XOR y forman
    un moire que respira; los graves separan los centros y encienden los anillos, el abanico
    avanza a saltos secos en los acentos del compas y las palmas iluminan el cruce central."""
    p = nuevo("Moire de Doce")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + acento*0.1309*sg + (0.004 + 0.02*q2)*dt;
    {acota("fa", DOSPI*10)}
    fb = fb + (0.003 + 0.012*q2)*dt;
    {acota("fb", DOSPI*10)}
    fr = fr + (0.01 + 0.08*q1)*dt;
    {acota("fr", DOSPI*10)}
    q4 = fa; q5 = fb; q14 = fr;
    q15 = 0.06 + 0.05*q1 + 0.03*sin(time*0.23);
    zoom = 1.0; rot = 0;
    """
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float2 o = float2(q15*cos(q5), q15*sin(q5*1.3)*0.6);
    float2 d1 = d - o;
    float2 d2 = d + o;
    float f1 = step(0.0, sin(atan2(d1.y, d1.x)*12.0 + q4));
    float f2 = step(0.0, sin(atan2(d2.y, d2.x)*12.0 - q4));
    float m = abs(f1 - f2);
    float r = length(d);
    float an = 0.5 + 0.5*sin(r*28.0 - q14*4.0);
    float3 c = float3(0.62, 0.02, 0.03)*m*(0.45 + 0.4*an);
    c += float3(1.0, 0.68, 0.18)*m*pow(an, 6.0)*(0.25 + 0.9*q1);
    c += float3(1.0, 0.95, 0.85)*f1*f2*q12*0.5*(1.0 - smoothstep(0.0, 0.35, r));
    c += float3(1.0, 0.9, 0.7)*m*q3*0.15*step(0.9, an);
    c *= 1.0 - 0.6*smoothstep(0.3, 0.9, r);
""" + final(1.3) + "\n}"
    return p


def espirografo_de_compas():
    """Hipotrocoides oro y sangre cuyo numero de lobulos recorre los divisores de 12 (3, 4, 6,
    12) con cada compas completo; el feedback con zoom < 1 las traga en espiral hacia el centro
    y un eco en espejo horizontal duplica la simetria."""
    p = nuevo("Espirografo de Compas")
    p.base.update(decay=0.94, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.35, echo_orient=1)
    p.frame = ritmo() + f"""
    k = int(cuenta/12) % 4;
    obj = if(equal(k,0), 3, if(equal(k,1), 4, if(equal(k,2), 6, 12)));
    nk = nk + (obj - nk)*min(0.06*dt, 1);
    q14 = nk;
    fa = fa + (0.01 + 0.06*q2)*dt*sent;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 0.995 - 0.015*q1;
    rot = 0.008*sent + 0.025*q2*sent;
    """
    hipo = """
    t = sample*6.2832*{v};
    kk = q14 - 1 + {dk};
    dd = {d0} + 0.25*q10 + 0.1*sin(q4*0.4);
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t) - dd*sin(t*kk + q4*{s});
    sc = ({r0} + 0.07*q1 + 0.02*value1)/(1 + dd);
    x = 0.5 + px*sc*q19*q18*1.9;
    y = 0.5 + py*sc*q19*1.25;
    r = {r}; g = {g}; b = {b}; a = 0.75 + 0.25*q1;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=hipo.format(v="1", dk="0", d0="0.7", s="1", r0="0.42",
                                            r="1", g="0.72", b="0.2")))
    p.olas.append(Ola(samples=480, aditiva=True, grueso=True, smoothing=0.0,
                      por_punto=hipo.format(v="2", dk="0.5", d0="0.45", s="-1.3", r0="0.3",
                                            r="1", g="0.04", b="0.06")))
    p.olas.append(Ola(samples=96, aditiva=True, grueso=True, puntos=True, smoothing=0.0, por_punto="""
    t = sample*6.2832;
    kk = q14 - 1;
    px = cos(t) + 0.7*cos(t*kk + q4);
    py = sin(t) - 0.7*sin(t*kk + q4);
    sc = 0.42/1.7;
    x = 0.5 + px*sc*q19*q18*1.9;
    y = 0.5 + py*sc*q19*1.25;
    r = 1; g = 0.95; b = 0.85; a = min(q3 + q12, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.985, 0.9, 0.84) - 0.005;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.3 + GetBlur1(uv)*float3(0.6, 0.18, 0.08) + GetBlur2(uv)*float3(0.25, 0.04, 0.02);
""" + final(1.5) + "\n}"
    return p


def remolino_de_duende():
    """Liquido incandescente: un campo de remolinos cruzados arrastra la luz, el warp realza
    contra el desenfoque (vetas que se reorganizan) y el comp lo pasa por una rampa
    negro -> sangre -> oro -> blanco. El sentido del remolino sigue los acentos del compas."""
    p = nuevo("Remolino de Duende")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.006 + 0.03*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q5 = sent;
    q14 = 1 + 2*min(q1 + q13, 1.2);
    zoom = 1.0 + 0.02*q1;
    """
    p.pixel = """
    dx = (0.005*sin(y*8.0 + q4*1.4) + 0.003*sin(rad*12 - q4*2))*q14;
    dy = (0.005*cos(x*7.0 - q4) + 0.003*cos(ang*3 + q4))*q14;
    rot = 0.025*sin(rad*5 - q4)*(0.5 + q2)*q5;
    """
    p.olas.append(Ola(samples=220, aditiva=True, grueso=True, puntos=True, por_punto="""
    t = sample*6.2832;
    rr = 0.22 + 0.12*sin(t*4 + q4) + value1*0.08;
    x = 0.5 + rr*cos(t*3 + q4)*q19*1.6*q18;
    y = 0.5 + rr*sin(t*2 - q4)*q19;
    r = 1; g = 0.3 + 0.4*q1; b = 0.1; a = 0.2 + 0.6*q1;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float3 b = GetBlur2(uv);
    c += (c - b)*0.05;
    c = saturate(c);
    float2 n = uv_orig*texsize.xy*texsize_noise_lq.zw*0.5 + rand_frame.xy;
    c += (tex2D(sampler_noise_lq, n).xyz - 0.5)*(0.02 + 0.04*q12);
    float v = 0.5 + 0.5*sin(uv.x*11.0 + q4*2.0)*sin(uv.y*8.0 - q4);
    c += float3(0.03, 0.008, 0.002)*v*(0.6 + q1);
    ret = c*0.962 - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = saturate(dot(c, float3(0.45, 0.4, 0.15))*1.2);
    c = float3(saturate(l*2.2)*0.95, saturate(l*2.2 - 0.85)*0.75, saturate(l*3.0 - 2.4)*0.85);
    c += GetBlur1(uv)*float3(0.12, 0.01, 0.0);
""" + final(1.3) + "\n}"
    return p


def recursion_seca():
    """Recursion por feedback: un cuadrado y un triangulo de borde grueso que giran en sentidos
    opuestos; el zoom > 1 con giro los anida al infinito en un tunel de marcos que se abre. El color del
    marco cambia de sangre a oro en cada acento y las palmas encienden un anillo de 12 chispas."""
    p = nuevo("Recursion Seca")
    p.base.update(decay=0.97, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.01 + 0.05*q2)*dt*sent;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    col = if(acento, 1 - col, col);
    q5 = col;
    zoom = 1.045 + 0.06*q1;
    rot = 0.025*sent + 0.03*q2*sent;
    """
    p.pixel = "zoom = zoom + 0.03*rad*(1 + q1);"
    p.figuras.append(Figura(lados=4, aditiva=True, borde_grueso=True, rad=0.3, a=0.0, a2=0.0,
                            borde_a=1.0, por_cuadro="""
    x = 0.5; y = 0.5;
    rad = 0.22 + 0.1*q1;
    ang = q4;
    a = 0.0; a2 = 0.0;
    border_r = 1; border_g = 0.05 + 0.65*q5; border_b = 0.05 + 0.15*q5;
    border_a = 0.8 + 0.2*q1;
    """))
    p.figuras.append(Figura(lados=3, aditiva=True, borde_grueso=True, rad=0.2, a=0.0, a2=0.0,
                            borde_a=1.0, por_cuadro="""
    x = 0.5; y = 0.5;
    rad = 0.13 + 0.08*q13 + 0.04*q2;
    ang = -q4*1.5;
    a = 0.0; a2 = 0.0;
    border_r = 1; border_g = 0.75 - 0.7*q5; border_b = 0.2 - 0.15*q5;
    border_a = 0.7;
    """))
    p.figuras.append(Figura(lados=12, instancias=12, aditiva=True, rad=0.01, a=1.0, a2=0.0,
                            por_cuadro="""
    an = instance*0.5236 + q20;
    x = 0.5 + 0.4*cos(an)*q8;
    y = 0.5 + 0.4*sin(an)*q9;
    rad = 0.004 + 0.018*q12;
    r = 1; g = 0.95; b = 0.85; a = q12;
    r2 = 1; g2 = 0.6; b2 = 0.2; a2 = 0;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.87, 0.82) - 0.01;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.2 + GetBlur1(uv)*float3(0.15, 0.03, 0.01);
""" + final(1.3, 0.3) + "\n}"
    return p


def fractal_de_soleares():
    """Sistema de funciones iteradas en el warp: cada cuadro la pantalla se vuelve tres copias de
    si misma (una en espejo), giradas y a la mitad. El bajo abre el atractor, los acentos
    invierten su giro y el rasgueo siembra una rafaga de rayos que el fractal multiplica."""
    p = nuevo("Fractal de Soleares")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.004 + 0.03*q2)*dt*sent;
    {acota("gi", DOSPI)}
    orb = orb + (0.002 + 0.01*q3)*dt;
    {acota("orb", DOSPI)}
    q4 = gi + 0.3*sin(time*0.19);
    q5 = 1.95 - 0.3*q1;
    dd = 0.25 + 0.04*sin(time*0.13);
    q14 = dd*cos(orb);          q15 = dd*sin(orb);
    q16 = dd*cos(orb + 2.094);  q17 = dd*sin(orb + 2.094);
    q21 = dd*cos(orb + 4.189);  q22 = dd*sin(orb + 4.189);
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=240, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.15 + 0.06*q1 + value1*0.05;
    x = 0.5 + rr*cos(t)*q19*1.6;
    y = 0.5 + rr*sin(t*2)*q19*1.6;
    r = 1; g = 0.15 + 0.5*q3; b = 0.08; a = 1;
    """))
    p.olas.append(Ola(samples=240, aditiva=True, grueso=False, smoothing=0.0, por_punto="""
    k = int(sample*12);
    u = sample*12 - k;
    an = k*0.5236 + q4;
    rr = u*0.45*q13;
    x = 0.5 + rr*cos(an)*q19;
    y = 0.5 + rr*sin(an)*q19;
    r = 1; g = 0.8; b = 0.45; a = q13;
    """))
    p.warp = """shader_body
{
    float2 p = uv - 0.5;
    float ca = cos(q4);
    float sa = sin(q4);
    float2 d1 = (p - float2(q14, q15))*q5;
    float2 d2 = (p - float2(q16, q17))*q5;
    float2 d3 = (p - float2(q21, q22))*q5;
    float2 u1 = 0.5 + float2(d1.x*ca - d1.y*sa, d1.x*sa + d1.y*ca);
    float2 u2 = 0.5 + float2(-(d2.x*ca + d2.y*sa), -d2.x*sa + d2.y*ca);
    float2 u3 = 0.5 + float2(d3.x*sa + d3.y*ca, d3.x*ca - d3.y*sa);
    float m1 = step(abs(u1.x - 0.5), 0.49)*step(abs(u1.y - 0.5), 0.49);
    float m2 = step(abs(u2.x - 0.5), 0.49)*step(abs(u2.y - 0.5), 0.49);
    float m3 = step(abs(u3.x - 0.5), 0.49)*step(abs(u3.y - 0.5), 0.49);
    float3 c = tex2D(sampler_main, u1).xyz*m1*float3(1.0, 0.5, 0.45);
    c = max(c, tex2D(sampler_main, u2).xyz*m2*float3(1.0, 0.85, 0.6));
    c = max(c, tex2D(sampler_main, u3).xyz*m3*float3(1.0, 0.95, 0.9));
    ret = c*0.996 - 0.001;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.2 + GetBlur1(uv)*0.9 + GetBlur2(uv)*float3(0.5, 0.06, 0.04);
    c = float3(c.r, c.g*0.7, c.b*0.55) + float3(0.05, 0.0, 0.0);
""" + final(2.4) + "\n}"
    return p


PRESETS = [quejio_en_espejo, espiral_jonda, rafaga_de_rasgueo, moire_de_doce,
           espirografo_de_compas, remolino_de_duende, recursion_seca, fractal_de_soleares]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
