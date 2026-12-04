"""Genera los presets projectK de Black Metal (segunda ola, atmosferico, depresivo, post-black).

Uso: python gen_black_metal.py   -> regenera todo en presets_projectK/Black Metal

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
remolinos, espirografos, plasma, recursion). Nada figurativo: ni objetos, ni paisajes, ni texto,
ni simbolos. El genero se nota solo en:
- la paleta: blanco y negro frio con azul helado (sin calidez; el color casi monocromo);
- el caracter del movimiento: frio caotico y atmosferico, como una ventisca de particulas que
  nunca se detiene; el tremolo picking es un temblor fino y continuo, no un golpe;
- la respuesta al ritmo: el blast beat (graves muy rapidos) acelera y empuja la ventisca, los
  medios (guitarras en tremolo) tuercen y hacen vibrar las curvas, los agudos (platillos en
  rafaga) encienden chispas finas. Caidas muy cortas y refractario minimo para seguir blast beats.

Las 8 tecnicas (una distinta por preset):
  1. Ventisca Eterna      - campo de flujo turbulento que arrastra miles de puntos al azar;
                            el blast beat acelera la corriente y las estelas se alargan.
  2. Tremolo Glacial      - haz de lineas finas apiladas que vibran a alta frecuencia (tremolo),
                            reflejadas en espejo vertical con estela que se desliza hacia afuera.
  3. Abismo Helado        - tunel procedural (1/r, angulo) en comp con franjas que se tuercen;
                            el bajo empuja el viaje hacia dentro.
  4. Caleido de Escarcha  - feedback liquido doblado en 7 pliegues (caleidoscopio) con centro
                            errante; los medios cambian el giro.
  5. Moire del Vacio      - interferencia de dos rejillas de anillos finos descentradas, en
                            blanco y negro; los graves separan las fuentes.
  6. Vortice Negro        - dos vortices excentricos (per_pixel) que tragan chispas en espiral;
                            centros oscuros, bordes helados.
  7. Espectro Errante     - espirografo abierto (epitrocoide no entero) blanco y azul que tiembla
                            con los agudos; eco de video para simetria doble.
  8. Plasma Gelido        - plasma de crestas (valor absoluto de senos cruzados) en el comp que se
                            mezcla con feedback; isolineas finas azul helado.

Aspecto (igual que Salsa): en shaders (uv - 0.5)/aspect.yx; en olas un circulo de radio R va con
R*q19 en los dos ejes; q18 estira en x lo que debe llenar el formato ancho.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Black Metal")
GENERO = "Black Metal"
DOSPI = 6.2832


def ritmo(kb=0.74, km=0.82, kt=0.66, refr=0.07, umbral=1.18):
    """Bloque per_frame comun (black metal: blast beats, caidas muy cortas).

    q1 graves, q2 medios, q3 agudos (lo que pasa por encima del nivel normal, con caida
    normalizada por fps), q6 contador de golpes (0..239), q7 envolvente del ultimo golpe,
    q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de ancho, q17 nivel suave de
    graves (vida en calma). Variables: dt (60/fps), golpe, tg, cuenta.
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
    q17 = min(max(bass_att - 0.5, 0), 1.2);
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


# ---------------------------------------------------------------------------
def ventisca_eterna():
    """Ventisca: miles de puntos sembrados al azar que un campo turbulento arrastra en diagonal;
    el blast beat acelera la corriente (estelas largas), los agudos encienden chispas."""
    p = nuevo("Ventisca Eterna")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.008 + 0.03*q2 + 0.02*q1)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q5 = 0.004 + 0.012*q1 + 0.004*q17;
    zoom = 1.0;
    """
    p.pixel = """
    a1 = y*7.0 + q4*1.4 + 1.3*sin(x*3.0 - q4*0.5);
    b1 = x*5.0 - q4*0.9;
    dx = -q5*(1.0 + 0.6*sin(a1)*cos(b1));
    dy = q5*(0.45 + 0.9*cos(a1*1.3) *sin(b1*0.7 + y*4.0));
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 0.75 + 0.25*q3; g = 0.85 + 0.15*q3; b = 1;
    a = 0.35 + 0.5*min(q1 + q3*0.5, 1);
    """))
    p.olas.append(Ola(samples=256, aditiva=True, grueso=True, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 0.4; g = 0.6; b = 1;
    a = 0.15 + 0.5*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.955, 0.97, 0.985) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.25, 0.35, 0.6);
    c += float3(0.006, 0.01, 0.025);
""" + final(1.6) + "\n}"
    return p


def tremolo_glacial():
    """Tremolo: siete lineas horizontales finas apiladas que vibran a alta frecuencia (medios),
    reflejadas en espejo y arrastradas hacia arriba y abajo por el feedback."""
    p = nuevo("Tremolo Glacial")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    tr = tr + (0.05 + 0.4*q2 + 0.2*q3)*dt;
    {acota("tr", DOSPI*20)}
    q4 = tr;
    le = le + 0.004*dt;
    {acota("le", DOSPI*10)}
    q5 = le;
    zoom = 1.0;
    """
    p.pixel = """
    sy2 = y - 0.5;
    dy = -sign(sy2)*(0.006 + 0.016*q1)*(0.5 + abs(sy2)*2);
    sx = 1.0 - 0.01*q1;
    dx = 0.003*sin(y*30 + q5*3);
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.0, por_punto="""
    k = int(sample*7);
    u = sample*7 - k;
    fy = (k - 3)*0.055;
    vib = sin(u*90 + q4*(1 + k*0.3))*(0.006 + 0.03*q2) + value1*0.04*(0.4 + q1);
    x = 0.5 + (u - 0.5)*q18*1.1;
    y = 0.5 + (fy + vib)*q19*1.6;
    r = 0.7 + 0.3*q3; g = 0.85 + 0.15*q3; b = 1;
    a = (0.5 + 0.4*min(q1, 1))*below(u, 0.985)*above(u, 0.015);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.93, 0.955, 0.98) - 0.01;
}"""
    p.comp = """shader_body
{
    float2 m = float2(uv.x, 0.5 + abs(uv.y - 0.5));
    float2 m2 = float2(uv.x, 0.5 - abs(uv.y - 0.5));
    float3 c = max(tex2D(sampler_main, m).xyz, tex2D(sampler_main, m2).xyz);
    c += GetBlur1(uv)*float3(0.2, 0.3, 0.55) + GetBlur2(uv)*float3(0.05, 0.08, 0.2);
""" + final(1.4) + "\n}"
    return p


def abismo_helado():
    """Tunel infinito procedural en el comp: franjas finas en (1/r, angulo) que se tuercen; el
    bajo empuja el viaje, los medios cambian la torsion. Centro negro, paredes heladas."""
    p = nuevo("Abismo Helado")
    p.base.update(decay=0.6, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    vi = vi + (0.012 + 0.07*q1 + 0.01*q17)*dt;
    {acota("vi", 40)}
    q4 = vi;
    tw = tw + (0.004 + 0.02*q2)*dt;
    {acota("tw", DOSPI*10)}
    q5 = tw;
    q10 = 0.08*sin(time*0.23);
    q11 = 0.05*cos(time*0.19);
    zoom = 1.0;
    """
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 0.8; g = 0.9; b = 1; a = 0.3 + 0.6*q3;
    """))
    p.warp = """shader_body
{
    float2 d = uv - 0.5;
    float3 c = tex2D(sampler_main, 0.5 + d*0.96).xyz;
    ret = c*0.9 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx - float2(q10, q11);
    float r = length(d) + 0.0001;
    float a = atan2(d.y, d.x);
    float z = 0.3/r + q4;
    float t = a*3.0/6.2832*2.0 + z*0.35 + sin(z*0.7 + q5)*0.4;
    float franja = pow(abs(sin(z*6.2832*0.5)), 18.0);
    float brazo = pow(abs(sin(t*6.2832)), 10.0);
    float niebla = saturate(r*2.2);
    float3 c = float3(0.55, 0.75, 1.0)*(franja*0.8 + brazo*0.45)*niebla*(0.6 + 0.5*q3);
    c += float3(0.03, 0.05, 0.1)*niebla;
    c += tex2D(sampler_main, uv).xyz*0.8;
""" + final(1.5, 0.3) + "\n}"
    return p


def caleido_de_escarcha():
    """Caleidoscopio de 7 pliegues sobre feedback liquido: un remolino per_pixel fuerte enrosca
    trazos finos, y el comp dobla el plano en sectores; el centro deambula."""
    p = nuevo("Caleido de Escarcha")
    p.base.update(decay=0.97, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.004 + 0.03*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    q10 = 0.06*sin(time*0.17);
    q11 = 0.04*cos(time*0.13);
    zoom = 1.025 + 0.06*q1;
    rot = 0.01 + 0.03*q2;
    """
    p.pixel = """
    rot = rot + 0.06*sin(rad*8 - q4*2)*(0.5 + q2);
    zoom = zoom - 0.02*rad;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=False, smoothing=0.2, por_punto="""
    t = sample*6.2832;
    rr = 0.24 + 0.12*sin(t*5 + q4*3) + value1*0.1 + 0.08*q1;
    x = 0.5 + rr*cos(t*2 - q4)*q19;
    y = 0.5 + rr*sin(t*3 + q4)*q19;
    r = 0.7; g = 0.85; b = 1; a = 0.6 + 0.4*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.965, 0.985) - 0.008;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx - float2(q10, q11);
    float r = length(d);
    float a = atan2(d.y, d.x) + q4*0.3;
    float s = 6.2832/7.0;
    float k = a/s;
    float f = abs(frac(k) - 0.5)*s;
    float2 m = float2(cos(f), sin(f))*r;
    float2 u2 = 0.5 + m*aspect.yx*0.7;
    float3 c = tex2D(sampler_main, u2).xyz*1.2 + GetBlur1(u2)*float3(0.25, 0.35, 0.6);
    c = float3(c.r*0.85, c.g*0.95, c.b) + float3(0.005, 0.01, 0.025);
""" + final(1.5) + "\n}"
    return p


def moire_del_vacio():
    """Moire: dos fuentes de anillos muy finos descentradas que interfieren; los graves las
    separan, los medios las hacen orbitar. Blanco y negro con filo azul."""
    p = nuevo("Moire del Vacio")
    p.base.update(decay=0.85, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.003 + 0.02*q2)*dt;
    {acota("orb", DOSPI*10)}
    fa = fa + (0.03 + 0.15*q1)*dt;
    {acota("fa", DOSPI*20)}
    sep = 0.08 + 0.06*q1 + 0.03*sin(time*0.11);
    q10 = sep*cos(orb); q11 = sep*sin(orb)*0.6;
    q4 = fa;
    zoom = 1.0 + 0.02*q1;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=False, smoothing=0.3, por_punto="""
    x = sample;
    y = 0.5 + value1*0.15*(0.5 + q1);
    r = 0.6; g = 0.8; b = 1; a = 0.3 + 0.4*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.86 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r1 = length(d - float2(q10, q11));
    float r2 = length(d + float2(q10, q11));
    float a1 = sin(r1*90.0 - q4*2.0);
    float a2 = sin(r2*90.0 - q4*2.0);
    float m = a1*a2;
    float v = smoothstep(0.1, 0.9, m*0.5 + 0.5);
    float fade = saturate(1.3 - length(d)*1.2);
    float3 c = lerp(float3(0.0, 0.01, 0.03), float3(0.55, 0.65, 0.8), v*fade*(0.55 + 0.4*q2));
    c += float3(0.4, 0.6, 1.0)*pow(abs(m), 12.0)*q3*fade;
    c += tex2D(sampler_main, uv).xyz*0.7;
""" + final(1.3, 0.3) + "\n}"
    return p


def vortice_negro():
    """Dos vortices excentricos que orbitan y se tragan anillos de chispas en espirales; en el
    centro de cada uno la luz se apaga (pozo negro), en los bordes queda escarcha azul."""
    p = nuevo("Vortice Negro")
    p.base.update(decay=0.985, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.004 + 0.02*q2)*dt;
    {acota("orb", DOSPI)}
    q4 = orb;
    q10 = 0.5 + 0.2*cos(orb)*q8;            q11 = 0.5 + 0.2*sin(orb)*q9;
    q12 = 0.5 + 0.2*cos(orb + 3.1416)*q8;   q13 = 0.5 + 0.2*sin(orb + 3.1416)*q9;
    q16 = 0.005 + 0.007*q1 + 0.002*q2;
    zoom = 1.0;
    """
    p.pixel = """
    ax = x - q10; ay = y - q11; d1 = ax*ax + ay*ay + 0.008;
    bx = x - q12; by = y - q13; d2 = bx*bx + by*by + 0.008;
    dx = q16*(-ay/d1 - by/d2) + 0.02*ax*q1 + 0.02*bx*q1;
    dy = q16*(ax/d1 + bx/d2) + 0.02*ay*q1 + 0.02*by*q1;
    zoom = 1.003 + 0.02*q1 - 0.01*rad;
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=True, puntos=True, por_punto="""
    k = int(sample*8);
    u = sample*8 - k;
    an = k*0.7854 + q4*2;
    rr = 0.05 + u*0.45 + value1*0.03;
    x = 0.5 + rr*cos(an)*q19*1.7;
    y = 0.5 + rr*sin(an)*q19;
    r = 0.6 + 0.4*q3; g = 0.75 + 0.25*q3; b = 1;
    a = (0.35 + 0.6*min(q1 + q7*0.4, 1))*below(u, 0.97);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.96, 0.975, 0.99) - 0.007;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.25, 0.35, 0.6);
    float2 a = (uv - float2(q10, 1.0 - q11))/aspect.yx;
    float2 b = (uv - float2(q12, 1.0 - q13))/aspect.yx;
    float pozo = saturate(length(a)*9.0)*saturate(length(b)*9.0);
    c = c*pozo + float3(0.004, 0.008, 0.02);
""" + final(1.6, 0.45) + "\n}"
    return p


def espectro_errante():
    """Espirografo abierto: dos epitrocoides con razon no entera, blanco y azul, que no se
    cierran y cambian de forma continuo; tiemblan con los agudos; eco de video en espejo."""
    p = nuevo("Espectro Errante")
    p.base.update(decay=0.93, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.35, echo_orient=1)
    p.frame = ritmo() + f"""
    k = int(cuenta/16) % 3;
    obj = if(equal(k,0), 3.5, if(equal(k,1), 5.25, 4.75));
    nk = nk + (obj - nk)*min(0.05*dt, 1);
    q10 = if(below(nk, 1), obj, nk);
    nk = q10;
    fa = fa + (0.01 + 0.05*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 1.0 + 0.035*q1;
    rot = -0.01 - 0.02*q2;
    """
    p.pixel = "zoom = zoom - 0.015*rad;"
    epi = """
    t = sample*6.2832*2;
    kk = q10 + {dk};
    dd = 0.9 + 0.3*sin(q4*0.4) + 0.2*q2;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t) - dd*sin(t*kk - q4*{s});
    sc = (0.36 + 0.06*q1 + 0.02*value1)/(1 + dd);
    jit = 0.012*q3*sin(t*80 + q4*9);
    x = 0.5 + (px*sc*1.6*q18 + jit)*q19;
    y = 0.5 + (py*sc + jit)*q19;
    r = {r}; g = {g}; b = 1; a = 0.5 + 0.25*q1;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="1", dk="0", r="0.9", g="0.95")))
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="-1", dk="0.75", r="0.3", g="0.55")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.965, 0.985) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.25 + GetBlur3(uv)*float3(0.03, 0.06, 0.15);
    c += float3(0.004, 0.008, 0.02);
""" + final(1.2) + "\n}"
    return p


def plasma_gelido():
    """Plasma de crestas: senos cruzados doblados con valor absoluto dan venas finas que se
    ramifican y fluyen; mezclado con feedback que se estira. Crestas blancas, fondo azul negro."""
    p = nuevo("Plasma Gelido")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.006 + 0.03*q2)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.01 + 0.06*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    zoom = 1.0 + 0.03*q1;
    """
    p.pixel = """
    dx = 0.004*sin(y*12 + q4*2);
    dy = 0.003*cos(x*10 - q4*1.5);
    """
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 0.9; g = 0.95; b = 1; a = 0.2 + 0.7*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.9 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float v1 = abs(sin(d.x*5.0 + sin(d.y*3.0 + q4)*1.5 + q5));
    float v2 = abs(sin(d.y*6.0 - sin(d.x*4.0 - q4*0.8)*1.3 - q5*0.7));
    float v3 = abs(sin((d.x - d.y)*4.0 + q4*1.2));
    float v = v1*v2 + 0.5*v3*v1;
    float cresta = pow(saturate(1.0 - v), 6.0);
    float suave = pow(saturate(1.0 - v), 2.0);
    float3 c = float3(0.02, 0.04, 0.1) + float3(0.12, 0.25, 0.55)*suave*(0.6 + 0.4*q2)
             + float3(0.7, 0.85, 1.0)*cresta*(0.45 + 0.5*q1);
    c += tex2D(sampler_main, uv).xyz*0.8;
""" + final(1.3, 0.25) + "\n}"
    return p


PRESETS = [ventisca_eterna, tremolo_glacial, abismo_helado, caleido_de_escarcha,
           moire_del_vacio, vortice_negro, espectro_errante, plasma_gelido]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
