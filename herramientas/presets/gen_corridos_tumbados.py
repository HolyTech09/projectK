"""Genera los presets projectK de Corridos Tumbados (corridos belicos, trap corrido, sierreno urbano).

Uso: python gen_corridos_tumbados.py   -> regenera todo en presets_projectK/Corridos Tumbados

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
remolinos, espirografos, plasma, moire, tuneles, recursion). Nada figurativo: ni objetos, ni
instrumentos, ni paisajes, ni texto. El genero se nota solo en:
- la paleta: fondo negro, verde neon, gris humo y dorado (el dorado se guarda para los picos);
- el caracter: relajado pero oscuro, giros lentos y pesados; las guitarras de doce cuerdas son
  filamentos finos y dobles que vibran (detalle fino que tiembla con medios y agudos);
- el ritmo: graves de 808 profundos -> pulsos lentos, largos y pesados (caida larga de la
  envolvente, refractario largo, el zoom "se hunde" y vuelve despacio).

Sincronia comun (ver ritmo()):
- graves (q1)   -> pulso de escala/zoom y brillo, con caida larga (808 que sostiene);
- medios (q2)   -> giro y torsion de las curvas (requintos, docerola);
- agudos (q3)   -> vibracion fina de los filamentos y chispas doradas;
- q6 cuenta golpes de bajo, q7 envolvente del ultimo golpe contado.

Las ocho tecnicas (todas distintas):
  1. Humo de Neon        - adveccion tipo humo: campo de flujo per_pixel que arrastra semillas,
                           difusion con blur en el warp; rampa negro -> gris humo con bordes verdes.
  2. Haz Torcido         - doce filamentos finos en helice (un haz torcido a lo ancho) que vibran
                           con la onda; el feedback los estira en estelas que giran despacio.
  3. Pulso Profundo      - tunel procedural (1/r, angulo) en el comp: anillos verdes que el 808
                           empuja hacia adelante en tirones lentos; nucleo dorado.
  4. Caleido Nocturno    - feedback liquido (remolino per_pixel) doblado en 6 pliegues espejo con
                           centro que deambula.
  5. Rejilla Fantasma    - moire de dos rejillas de lineas finas casi paralelas: las franjas de
                           batido verdes se abren y cierran con los medios; el bajo respira la escala.
  6. Espirografo de Humo - dos hipotrocoides abiertos (dorado y verde) con eco de video espejo y
                           estelas que se hunden con cada 808.
  7. Recursion Oscura    - sistema de funciones iteradas en el warp (dos copias giradas y una en
                           espejo): espiral fractal que se abre con el bajo.
  8. Plasma Toxico       - plasma con dominio deformado en el comp: isolineas verdes finas sobre
                           negro, gris humo en las mesetas y destellos dorados en los picos.

Aspecto (como en gen_salsa): en shaders se usa (uv - 0.5)/aspect.yx (coordenadas en alturas);
en olas un circulo de radio R va con R*q19 en los dos ejes; en figuras x se escala por q8 e y por q9.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402,F401

CARPETA = os.path.join(RAIZ, "presets_projectK", "Corridos Tumbados")
GENERO = "Corridos Tumbados"
DOSPI = 6.2832


def ritmo(kb=0.90, km=0.88, kt=0.76, refr=0.30, umbral=1.22):
    """Bloque per_frame comun (808: caida larga de graves, refractario largo, tempo relajado).

    q1 graves, q2 medios, q3 agudos (lo que pasa por encima del nivel normal, con caida
    normalizada por fps), q6 contador de golpes (0..239), q7 envolvente del ultimo golpe,
    q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de ancho. Variables: dt, golpe, tg.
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


def acota(var, periodo):
    """Corta un acumulador a un multiplo de su periodo visual (evita perdida de precision)."""
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def final(ganancia=1.4, pulso=0.22):
    """Cierre del comp: pulso de brillo con el 808 y mapeo suave que no quema."""
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def humo_de_neon():
    """Humo: un campo de flujo lento arrastra semillas grises; el warp difunde (mezcla con el
    blur) como humo que se abre. El comp pinta gris humo y prende en verde los bordes."""
    p = nuevo("Humo de Neon")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.004 + 0.02*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q11 = 0.8 + 2.2*min(q1, 1);
    zoom = 1.0 + 0.015*q1;
    """
    p.pixel = """
    dx = (0.004*sin(y*5.0 + q4*1.1) + 0.002*sin(y*13 - q4*1.7 + x*4))*q11;
    dy = (-0.003 + 0.003*cos(x*6.0 - q4) + 0.002*cos(x*11 + q4*1.3))*q11;
    rot = 0.008*sin(rad*5 - q4);
    """
    for i in range(3):
        p.olas.append(Ola(samples=300, aditiva=True, grueso=True, smoothing=0.4, por_punto=f"""
    u = sample*2 - 1;
    x = 0.5 + u*0.5*q18*q19/0.5625;
    y = 0.5 + (0.22*sin(u*{2 + i} + q4*{1 + 0.4*i:.1f} + {i*2.1:.1f}) + 0.12*sin(u*7 - q4*1.3) + value1*0.05)*q19/0.5625;
    r = {0.55 if i else 0.2}; g = {0.6 if i else 1}; b = {0.6 if i else 0.45};
    a = 0.15 + 0.35*min(q1, 1) + 0.15*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float3 b = GetBlur1(uv);
    c = lerp(c, b, 0.18);
    ret = c*0.975 - 0.004;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float3 b = GetBlur2(uv);
    float l = dot(c, float3(0.33, 0.34, 0.33));
    float lb = dot(b, float3(0.33, 0.34, 0.33));
    float e = saturate((l - lb)*5.0);
    float3 col = float3(0.42, 0.46, 0.47)*(l*0.9 + lb*0.5) + float3(0.15, 1.0, 0.35)*e*(0.5 + 0.8*q1);
    col += float3(1.0, 0.75, 0.2)*pow(saturate(l*1.3), 5.0)*(0.3 + q3);
    c = col + b*float3(0.03, 0.12, 0.06);
""" + final(1.5) + "\n}"
    return p


def haz_torcido():
    """Doce filamentos finos en helice que atraviesan el ancho; tiemblan con la onda como cuerdas
    dobles y el feedback (zoom leve y giro lento) los deja como estelas que se enroscan."""
    p = nuevo("Haz Torcido")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    tw = tw + (0.006 + 0.04*q2)*dt;
    {acota("tw", DOSPI*10)}
    q4 = tw;
    q5 = 0.07 + 0.06*q1;
    q10 = 0.015 + 0.05*q3;
    zoom = 1.008 + 0.03*q1;
    rot = 0.004*sin(time*0.11);
    """
    p.pixel = "dy = 0.002*sin(x*7 + q4);"
    for i, (r, g, b) in enumerate(((0.2, 1.0, 0.4), (1.0, 0.78, 0.25))):
        p.olas.append(Ola(samples=640, aditiva=True, grueso=False, smoothing=0.0, por_punto=f"""
    k = int(sample*6);
    u = sample*6 - k;
    ph = k*1.0472 + {i*0.5236} + q4;
    xx = u*2 - 1;
    env = sin(u*3.1416);
    th = xx*(3 + 1.5*sin(q4*0.3)) + ph;
    vib = value1*q10*env*(1 + 0.5*sin(sample*400));
    yy = q5*sin(th)*(0.6 + 0.4*env) + vib + 0.03*sin(xx*2 + q4*0.7);
    x = 0.5 + xx*0.48*q18*q19/0.5625;
    y = 0.5 + yy*q19/0.5625;
    lz = 0.5 + 0.5*cos(th);
    r = {r}*lz + 0.15; g = {g}*lz + 0.15; b = {b}*lz + 0.15;
    a = (0.35 + 0.5*lz)*above(u, 0.02)*below(u, 0.98);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.9, 0.96, 0.92) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.2, 0.45, 0.25);
    c += float3(0.012, 0.016, 0.014);
""" + final(1.3) + "\n}"
    return p


def pulso_profundo():
    """Tunel procedural: anillos verdes en (1/r) que el 808 empuja hacia adelante en tirones
    lentos y pesados; rayos finos grises que se tuercen con los medios y nucleo dorado."""
    p = nuevo("Pulso Profundo")
    p.base.update(decay=0.6, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    vi = vi + (0.25 + 2.5*q1)/max(fps, 15);
    {acota("vi", 40)}
    q4 = vi;
    tw = tw + (0.1 + 0.6*q2)/max(fps, 15);
    {acota("tw", DOSPI*10)}
    q5 = tw;
    q10 = 0.08*sin(time*0.13);
    q11 = 0.05*cos(time*0.11);
    """
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx - float2(q10, q11);
    float r = length(d) + 0.0001;
    float a = atan2(d.y, d.x);
    float z = 0.22/r + q4;
    float aa = a + q5 + z*1.1;
    float anillo = pow(abs(sin(z*3.1416 + aa)), 14.0);
    float rayo = pow(abs(sin(aa*3.0)), 24.0);
    float humo = 0.5 + 0.5*sin(z*1.3 + aa*2.0 + q5);
    float vis = saturate(r*3.0 - 0.06);
    float3 col = float3(0.15, 1.0, 0.4)*anillo*(0.55 + 0.8*q1);
    col += float3(0.5, 0.53, 0.55)*rayo*0.55 + float3(0.16, 0.18, 0.18)*humo;
    col *= vis;
    col += float3(1.0, 0.72, 0.2)*saturate(0.05/r - 0.25)*(0.3 + 0.7*q1);
    float3 c = col + tex2D(sampler_main, uv).xyz*0.3;
""" + final(1.3) + "\n}"
    return p


def caleido_nocturno():
    """Feedback liquido: remolino per_pixel que tuerce un trazo de espectro verde y dorado; el
    comp lo dobla en 6 pliegues espejo con centro que deambula despacio."""
    p = nuevo("Caleido Nocturno")
    p.base.update(decay=0.96, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.004 + 0.03*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    q10 = 0.08*sin(fa*0.31) + 0.03*sin(time*0.07);
    q11 = 0.06*cos(fa*0.27);
    zoom = 1.02 + 0.06*q1;
    """
    p.pixel = """
    rot = 0.06*sin(rad*8 - q4*1.5) + 0.05*q2*cos(ang*3 + q4);
    zoom = zoom + 0.04*sin(rad*10 - q4*2)*(0.3 + q1);
    """
    p.olas.append(Ola(samples=300, espectro=True, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto="""
    t = sample*6.2832;
    rr = 0.16 + 0.07*value1*(0.5 + q1) + 0.05*sin(t*3 + q4*2);
    x = 0.5 + rr*cos(t + q4)*q19*1.7;
    y = 0.5 + rr*sin(t*2 + q4)*q19;
    sel = int(sample*3) % 3;
    r = if(equal(sel, 1), 1, 0.15); g = if(equal(sel, 1), 0.75, if(sel, 0.55, 1)); b = if(equal(sel, 1), 0.2, if(sel, 0.58, 0.4));
    a = 0.8;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c += (c - GetBlur1(uv))*0.08;
    ret = saturate(c*0.955 - 0.005);
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx - float2(q10, q11);
    float r = length(d);
    float a = atan2(d.y, d.x) + q4*0.2;
    float seg = 1.0472;
    float m = abs(frac(a/seg) - 0.5)*seg;
    float2 p = float2(cos(m), sin(m))*r;
    float2 u = 0.5 + p*aspect.yx + float2(q10, q11)*0.4;
    float3 c = tex2D(sampler_main, u).xyz + GetBlur1(u)*float3(0.15, 0.35, 0.2);
""" + final(1.4) + "\n}"
    return p


def rejilla_fantasma():
    """Moire: dos rejillas de lineas finas casi paralelas; el angulo entre ellas (medios) abre y
    cierra franjas de batido verdes, el 808 respira la escala y los agudos doran las lineas."""
    p = nuevo("Rejilla Fantasma")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    an = an + (0.003 + 0.02*q2)*dt;
    {acota("an", DOSPI*10)}
    q4 = 0.6*sin(an*0.4) + time*0.01;
    q5 = 0.05 + 0.04*sin(an) + 0.03*q2;
    q10 = 46 - 8*q1;
    ph = ph + (0.3 + 1.5*q1)/max(fps, 15);
    {acota("ph", DOSPI*10)}
    q11 = ph;
    """
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float esc = clamp(texsize.y/600.0, 0.5, 1.0);
    float f = q10*esc;
    float c1 = cos(q4);
    float s1 = sin(q4);
    float c2 = cos(q4 + q5);
    float s2 = sin(q4 + q5);
    float2 o = float2(0.35*c2, 0.2*s2);
    float g1 = d.x*c1 + d.y*s1;
    float g2 = length(d - o);
    float g3 = length(d + o);
    float l1 = pow(abs(sin(g1*f)), 6.0);
    float l2 = pow(abs(sin(g2*f - q11)), 6.0);
    float l3 = pow(abs(sin(g3*f + q11)), 6.0);
    float m = l1*l2 + l2*l3*0.8;
    float3 col = float3(0.4, 0.43, 0.45)*(l1 + l2 + l3)*0.12;
    col += float3(0.1, 1.0, 0.35)*m*(0.8 + 1.2*q1);
    col += float3(1.0, 0.75, 0.2)*l1*l3*q3*1.2;
    float3 c = col + tex2D(sampler_main, uv).xyz*0.25;
""" + final(1.4) + "\n}"
    return p


def espirografo_de_humo():
    """Espirografo: dos hipotrocoides abiertos (dorado y verde) que cruzan el centro, con eco de
    video en espejo; cada 808 el feedback se hunde y deja estelas grises."""
    p = nuevo("Espirografo de Humo")
    p.base.update(decay=0.94, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.35, echo_orient=1)
    p.frame = ritmo() + f"""
    fa = fa + (0.006 + 0.04*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    q10 = 3.6 + 1.3*sin(time*0.04);
    zoom = 0.99 - 0.035*q1;
    rot = 0.006 + 0.015*q2;
    """
    p.pixel = "zoom = zoom + 0.02*rad;"
    epi = """
    t = sample*6.2832*{vueltas} + q4*{s};
    k = q10 + {dk};
    d = (k - 1)*1.25;
    sc = (0.30 + 0.06*q1)*k/(k - 1 + d);
    px = sc*((k-1)/k*cos(t) + d/k*cos((k-1)*t));
    py = sc*((k-1)/k*sin(t) - d/k*sin((k-1)*t));
    x = 0.5 + ({ox} + px*(1 + 0.1*value1)*1.4*q18)*q19;
    y = 0.5 + (py*(1 + 0.1*value1))*q19;
    r = {r}; g = {g}; b = {b}; a = 0.16 + 0.25*q1;
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(vueltas=7, s="0.4", dk="0", ox="0.06",
                                           r="1", g="0.75", b="0.22")))
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(vueltas=9, s="-0.3", dk="0.7", ox="-0.06",
                                           r="0.15", g="1", b="0.4")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = dot(c, float3(0.33, 0.34, 0.33));
    c = lerp(c, float3(l, l, l)*1.05, 0.04);
    ret = c*0.955 - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.25 + GetBlur3(uv)*float3(0.04, 0.1, 0.06);
    c += float3(0.01, 0.014, 0.012);
""" + final(1.2) + "\n}"
    return p


def recursion_oscura():
    """Sistema de funciones iteradas en el warp: dos copias de la pantalla giradas y reducidas
    mas una en espejo; el atractor es una espiral fractal que se abre con el 808."""
    p = nuevo("Recursion Oscura")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.003 + 0.02*q2)*dt;
    {acota("gi", DOSPI)}
    q4 = 0.5 + 0.35*sin(gi) ;
    q5 = 1.6 - 0.2*q1;
    q10 = 0.2*cos(gi*2);  q11 = 0.12*sin(gi*2);
    q12 = -0.2*cos(gi*2 + 1); q13 = -0.12*sin(gi*2 + 1);
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.16 + 0.07*q1 + value1*0.05;
    x = 0.5 + rr*cos(t*2)*q19*2.4*q18;
    y = 0.5 + rr*sin(t*3)*q19*2.2;
    r = 0.25 + 0.75*q3; g = 1; b = 0.4; a = 1;
    """))
    p.warp = """shader_body
{
    float2 p = uv - 0.5;
    float ca = cos(q4);
    float sa = sin(q4);
    float2 d1 = (p - float2(q10, q11))*q5;
    float2 d2 = (p - float2(q12, q13))*q5;
    float2 d3 = p*float2(-1.0, 1.0)*1.6;
    float2 u1 = 0.5 + float2(d1.x*ca - d1.y*sa, d1.x*sa + d1.y*ca);
    float2 u2 = 0.5 + float2(d2.x*ca + d2.y*sa, -d2.x*sa + d2.y*ca);
    float2 u3 = 0.5 + float2(d3.y, d3.x);
    float m1 = step(abs(u1.x - 0.5), 0.49)*step(abs(u1.y - 0.5), 0.49);
    float m2 = step(abs(u2.x - 0.5), 0.49)*step(abs(u2.y - 0.5), 0.49);
    float m3 = step(abs(u3.x - 0.5), 0.49)*step(abs(u3.y - 0.5), 0.49);
    float3 c = tex2D(sampler_main, u1).xyz*m1*float3(0.75, 0.95, 0.8);
    c = max(c, tex2D(sampler_main, u2).xyz*m2*float3(1.0, 0.85, 0.55));
    c = max(c, tex2D(sampler_main, u3).xyz*m3*float3(0.6, 0.62, 0.62));
    ret = c*0.995 - 0.002;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.2 + GetBlur1(uv)*float3(0.4, 0.9, 0.5) + GetBlur2(uv)*float3(0.15, 0.3, 0.2);
    c += float3(0.01, 0.02, 0.015);
""" + final(1.6) + "\n}"
    return p


def plasma_toxico():
    """Plasma con dominio deformado: isolineas verdes finas sobre negro, gris humo en las mesetas
    y dorado solo en los picos. El 808 empuja la deformacion; los medios la tuercen."""
    p = nuevo("Plasma Toxico")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.06 + 0.3*q2)/max(fps, 15);
    {acota("fa", DOSPI*10)}
    fb = fb + (0.08 + 0.9*q1)/max(fps, 15);
    {acota("fb", DOSPI*10)}
    q4 = fa; q5 = fb;
    """
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx*2.5;
    float2 w = float2(sin(d.y*1.7 + q4), cos(d.x*1.3 - q4*0.8));
    d += w*(0.5 + 0.35*min(q1, 1.0));
    float v = sin(d.x*2.1 + q5) + sin(d.y*2.6 - q4) + sin((d.x - d.y)*1.6 + q5*0.6);
    float iso = pow(abs(sin(v*3.0)), 18.0);
    float meseta = 0.5 + 0.5*sin(v*0.9 + q4);
    float pico = saturate(v - 1.9);
    float3 col = float3(0.2, 0.22, 0.22)*meseta*meseta + float3(0.12, 1.0, 0.38)*iso*(0.5 + 0.7*q1);
    col += float3(1.0, 0.72, 0.18)*pico*(0.4 + 1.2*q3);
    float3 c = col + tex2D(sampler_main, uv).xyz*0.2;
""" + final(1.3) + "\n}"
    return p


PRESETS = [humo_de_neon, haz_torcido, pulso_profundo, caleido_nocturno,
           rejilla_fantasma, espirografo_de_humo, recursion_oscura, plasma_toxico]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
