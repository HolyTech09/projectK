"""Genera los presets projectK de Rock Psicodelico (acid rock, space rock, rock lisergico de los 60).

Uso: python gen_rock_psicodelico.py   -> regenera todo en presets_projectK/Rock Psicodelico

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
remolinos, espirografos, plasma, moire, tuneles). Nada figurativo: ni objetos, ni instrumentos,
ni paisajes, ni texto. El genero se nota solo en:
- la paleta: arcoiris saturado de los 60 con dominio de naranja, morado y verde;
- el movimiento: ondulante, derretido, como un "liquid light show" de aceite sobre proyector;
  las curvas se enroscan en gotas tipo paisley abstracto;
- la respuesta al ritmo:
  - graves (q1)  -> pulso de escala/zoom, tamano de las manchas y brillo;
  - medios (q2)  -> giro, ondulacion y "fuzz" (rugosidad con ruido que crece con la guitarra);
  - agudos (q3)  -> destellos finos y detalle;
  - q6 cuenta golpes de bajo, q7 envolvente del ultimo golpe.

Tecnicas (una por preset):
  1. Aceite Sobre Luz       - metaballs de aceite pintadas en el warp sobre un feedback que se
                              derrite: manchas que se funden y dejan estelas de color.
  2. Goteo Cromatico        - feedback que escurre hacia abajo en columnas desiguales; el tono de
                              lo viejo rota (arcoiris) mientras una ola de espectro siembra luz.
  3. Remolino Paisley       - dos vortices opuestos con deriva: las chispas se enroscan en gotas
                              curvas (paisley abstracto) naranja / morado / verde.
  4. Arcoiris Ondulante     - anillos concentricos de arcoiris procedurales cuyo borde ondula en
                              petalos; los medios meten fuzz de ruido en los bordes.
  5. Caleidoscopio Fuzz     - feedback con zoom y giro doblado en 6 sectores; un lissajous
                              descentrado y rugoso (fuzz de medios) lo alimenta.
  6. Moire Lisergico        - interferencia de dos familias de anillos finos que se cruzan y se
                              deforman con un temblor liquido.
  7. Espirografo de Acido   - hipotrocoide no entero con tono que recorre el arcoiris por punto,
                              eco de video espejado y estelas que se abren.
  8. Tunel Derretido        - tunel infinito (1/r, angulo) cuyas paredes se ondulan y escurren en
                              franjas de color.

Aspecto: en shaders (uv - 0.5)/aspect.yx (coordenadas en alturas); en olas un circulo de radio R
va con R*q19 en los dos ejes; q18 estira en x lo que deba llenar el formato ancho.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Rock Psicodelico")
GENERO = "Rock Psicodelico"
DOSPI = 6.2832


def ritmo(kb=0.84, km=0.88, kt=0.76, refr=0.16, umbral=1.22):
    """Bloque per_frame comun (rock: caidas medias, medios sostenidos por la guitarra).

    q1 graves, q2 medios, q3 agudos (lo que pasa por encima del nivel normal, con caida),
    q6 contador de golpes (0..239), q7 envolvente del ultimo golpe, q8/q9 aspecto de figuras,
    q19 aspecto de olas, q18 factor de ancho. Variables: dt (60/fps), golpe, tg.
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


def final(ganancia=1.4, pulso=0.2):
    """Cierre del comp: pulso de brillo con los graves y mapeo suave que no quema."""
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def pal(h):
    """Paleta 60s en HLSL: arcoiris saturado sesgado a naranja / morado / verde."""
    return f"(0.5 + 0.5*cos(6.28318*({h} + float3(0.0, 0.55, 0.28))))"


def pal_eel(h, pre=""):
    """Misma paleta en ecuaciones: deja {pre}r, {pre}g, {pre}b."""
    return (f"{pre}r = 0.5 + 0.5*cos(6.28318*({h})); "
            f"{pre}g = 0.5 + 0.5*cos(6.28318*({h} + 0.55)); "
            f"{pre}b = 0.5 + 0.5*cos(6.28318*({h} + 0.28));")


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def aceite_sobre_luz():
    """Liquid light show: cinco manchas de aceite (metaballs) se pintan dentro del feedback; el
    campo previo se ondula y escurre, asi que las manchas se funden y dejan colas de color."""
    p = nuevo("Aceite Sobre Luz")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.008 + 0.03*q2)*dt;
    {acota("fl", DOSPI*10)}
    hu = hu + (0.0015 + 0.006*q3 + 0.004*q1)*dt;
    {acota("hu", 1)}
    q4 = fl; q5 = hu;
    q10 = 0.30*sin(fl*1.1);          q11 = 0.22*cos(fl*0.9);
    q12 = 0.35*sin(fl*0.7 + 2.0);    q13 = 0.20*sin(fl*1.3 + 1.0);
    q14 = 0.28*cos(fl*0.8 + 4.0);    q15 = 0.24*sin(fl*0.6 + 3.0);
    q16 = 0.40*sin(fl*0.5 + 5.0);    q17 = 0.18*cos(fl*1.2 + 2.5);
    q20 = 0.085 + 0.045*min(q1, 1) + 0.015*sin(fl*2.0);
    zoom = 1.0;
    """
    p.pixel = """
    dx = 0.005*sin(y*8 + q4*1.5)*(0.6 + q2);
    dy = 0.005*cos(x*7 - q4) - 0.002;
    """
    p.warp = """shader_body
{
    float3 v = tex2D(sampler_main, uv).xyz;
    float2 d = (uv_orig - 0.5)/aspect.yx;
    float r2 = q20*q20;
    float2 a1 = d - float2(q10, q11);
    float2 a2 = d - float2(q12, q13);
    float2 a3 = d - float2(q14, q15);
    float2 a4 = d - float2(q16, q17);
    float2 a5 = d - float2(-q10*0.8, q13*1.2);
    float f = r2/(dot(a1, a1) + 0.001) + r2/(dot(a2, a2) + 0.001) + r2/(dot(a3, a3) + 0.001)
            + r2/(dot(a4, a4) + 0.001) + r2/(dot(a5, a5) + 0.001);
    float m = smoothstep(0.7, 1.2, f);
    float borde = smoothstep(0.35, 0.7, f)*(1.0 - m);
    float3 col = """ + pal("q5 + f*0.12") + """;
    v = lerp(v*0.99 - 0.003, col*0.95, m*0.3);
    v += col.gbr*borde*0.04;
    ret = v;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.35 + GetBlur2(uv)*float3(0.2, 0.05, 0.25);
    c += float3(0.03, 0.0, 0.04);
""" + final(1.4) + "\n}"
    return p


def goteo_cromatico():
    """Lo viejo escurre hacia abajo en columnas de velocidad desigual y su tono rota por el
    arcoiris; una ola de espectro (fuzz de medios) siembra luz arriba."""
    p = nuevo("Goteo Cromatico")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.006 + 0.02*q2)*dt;
    {acota("fl", DOSPI*10)}
    hu = hu + (0.002 + 0.006*q1)*dt;
    {acota("hu", 1)}
    q4 = fl; q5 = hu;
    q10 = 1 + 1.5*min(q1, 1);
    zoom = 1.0;
    """
    p.pixel = """
    dy = (0.0025 + 0.0025*sin(x*23 + q4) + 0.0015*sin(x*7 - q4*0.6))*q10;
    dx = 0.002*sin(y*12 + q4*2)*(0.5 + q2);
    """
    p.olas.append(Ola(samples=320, espectro=True, aditiva=True, grueso=True, smoothing=0.2, por_punto="""
    x = sample;
    y = 0.88 + 0.04*sin(sample*12 + q4) + value1*(0.06 + 0.10*q2);
    h = sample*1.5 + q5;
    """ + pal_eel("h") + """
    a = 0.75;
    """))
    p.olas.append(Ola(samples=320, aditiva=True, grueso=True, smoothing=0.3, por_punto="""
    x = sample;
    y = 0.55 + 0.12*sin(sample*9 - q4*1.4) + 0.04*sin(sample*31 + q4)*q2 + value1*0.05;
    h = sample*1.5 + q5 + 0.5;
    """ + pal_eel("h") + """
    a = 0.35 + 0.55*min(q3 + q1*0.5, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c = lerp(c, c.gbr, 0.025);
    float l = dot(c, float3(0.33, 0.34, 0.33));
    c = saturate(l + (c - l)*1.06);
    ret = c*0.985 - 0.003;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.2 + GetBlur1(uv)*0.5 + GetBlur2(uv)*float3(0.25, 0.1, 0.3);
    c += float3(0.03, 0.005, 0.045);
""" + final(1.6) + "\n}"
    return p


def remolino_paisley():
    """Dos vortices opuestos con una deriva lateral: las chispas se enroscan en gotas curvas
    (paisley abstracto). El bajo aprieta los vortices, los medios cambian la deriva."""
    p = nuevo("Remolino Paisley")
    p.base.update(decay=0.985, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.003 + 0.012*q2)*dt;
    {acota("orb", DOSPI)}
    hu = hu + (0.002 + 0.004*q3)*dt;
    {acota("hu", 1)}
    q4 = orb; q5 = hu;
    q10 = 0.5 + 0.2*cos(orb)*q8;  q11 = 0.5 + 0.12*sin(orb*1.3)*q9;
    q12 = 1 - q10;                q13 = 1 - q11;
    q14 = 0.004 + 0.006*min(q1, 1) + 0.002*q2;
    q15 = 0.002*sin(orb*2.0)*(1 + q2);
    zoom = 1.0;
    """
    p.pixel = """
    ax = x - q10; ay = y - q11; d1 = ax*ax + ay*ay + 0.008;
    bx = x - q12; by = y - q13; d2 = bx*bx + by*by + 0.008;
    dx = q14*(-ay/d1 + by/d2)*0.5 + q15;
    dy = q14*(ax/d1 - bx/d2)*0.5 + 0.001;
    zoom = 1.002 + 0.02*q1 - 0.01*rad;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=True, puntos=True, por_punto="""
    k = int(sample*3);
    u = sample*3 - k;
    t = u*6.2832;
    rr = 0.05 + 0.25*u + value1*0.02;
    x = 0.5 + rr*cos(t*2 + q4*3 + k*2.1)*q19*1.8*q18;
    y = 0.5 + rr*sin(t*2 + q4*3 + k*2.1)*q19;
    h = q5 + k*0.33;
    """ + pal_eel("h") + """
    a = 0.35 + 0.6*min(q1 + q3*0.5, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.975, 0.95, 0.975) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.45;
    c += float3(0.03, 0.005, 0.04);
""" + final(1.5) + "\n}"
    return p


def arcoiris_ondulante():
    """Anillos concentricos de arcoiris que salen del centro; el borde de cada anillo ondula en
    petalos que giran con los medios y se ensucian con fuzz de ruido. El bajo los empuja."""
    p = nuevo("Arcoiris Ondulante")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    sa = sa + (0.008 + 0.04*q1)*dt;
    {acota("sa", 100)}
    gi = gi + (0.004 + 0.03*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = sa; q5 = gi;
    q10 = 5 + int(q6/8) % 3;
    zoom = 1.0;
    """
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.9 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d) + 0.0001;
    float a = atan2(d.y, d.x);
    float2 nu = uv*texsize.xy*texsize_noise_lq.zw*0.25 + float2(q4*0.3, q5*0.2);
    float fz = (tex2D(sampler_noise_lq, nu).x - 0.5)*(0.01 + 0.06*q2);
    float w = r + 0.05*sin(a*q10 + q5 + r*8.0) + 0.02*sin(a*3.0 - q5*1.7) + fz;
    float h = w*2.2 - q4;
    float3 col = """ + pal("h") + """;
    float banda = 0.55 + 0.45*pow(abs(sin(w*18.0 - q4*6.28)), 0.6);
    float3 c = col*banda*(0.45 + 0.25*saturate(r*2.0));
    c += float3(1.0, 0.9, 0.7)*pow(abs(sin(w*36.0 - q4*12.0)), 30.0)*q3*0.6;
    c += tex2D(sampler_main, uv).xyz*0.3;
""" + final(1.4) + "\n}"
    return p


def caleidoscopio_fuzz():
    """Feedback con zoom y giro doblado en 6 sectores (caleidoscopio). Una ola de espectro
    rugosa (fuzz) alimenta el centro; el bajo acelera el zoom hacia afuera."""
    p = nuevo("Caleidoscopio Fuzz")
    p.base.update(decay=0.97, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.003 + 0.02*q2)*dt;
    {acota("gi", DOSPI*10)}
    hu = hu + (0.002 + 0.005*q1)*dt;
    {acota("hu", 1)}
    q4 = gi; q5 = hu;
    zoom = 1.008 + 0.04*q1;
    rot = 0.006 + 0.02*q2;
    """
    p.pixel = """
    zoom = zoom + 0.012*sin(rad*10 - q4*3);
    rot = rot + 0.03*sin(rad*6 + q4)*(0.5 + q2);
    """
    # trazo de lissajous descentrado y rugoso (fuzz): al doblarse en 6 sectores forma el roseton
    p.olas.append(Ola(samples=360, aditiva=True, grueso=True, smoothing=0.1, por_punto="""
    t = sample*6.2832;
    rr = 0.06 + 0.02*q1;
    px = 0.12 + 0.18*sin(t*3 + q4) + value1*(0.02 + 0.06*q2);
    py = 0.10*sin(t*2 - q4*1.3) + value2*(0.02 + 0.06*q2);
    x = 0.5 + px*q19*q18;
    y = 0.5 + py*q19;
    h = sample*1.5 + q5;
    """ + pal_eel("h") + """
    a = 0.6 + 0.3*q1;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.94, 0.97) - 0.006;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x) + q4*0.2;
    float s = 1.0472;
    float k = a/s;
    float fa = (k - floor(k))*s;
    fa = min(fa, s - fa);
    float2 m = float2(cos(fa), sin(fa))*r;
    float2 tu = 0.5 + m*aspect.yx;
    float3 c = tex2D(sampler_main, tu).xyz + GetBlur1(tu)*0.4;
    c += float3(0.025, 0.0, 0.03);
""" + final(1.4) + "\n}"
    return p


def moire_lisergico():
    """Interferencia de dos familias de anillos finos con centros que vagan; un temblor liquido
    deforma las franjas. El bajo acerca los centros, los agudos afilan las crestas."""
    p = nuevo("Moire Lisergico")
    p.base.update(decay=0.92, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.005 + 0.025*q2)*dt;
    {acota("fl", DOSPI*10)}
    sa = sa + (0.01 + 0.06*q1)*dt;
    {acota("sa", DOSPI*10)}
    q4 = fl; q5 = sa;
    sep = 0.25 - 0.08*min(q1, 1);
    q10 = sep*cos(fl);  q11 = sep*0.6*sin(fl*1.3);
    zoom = 1.0;
    """
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.85 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    d += 0.02*float2(sin(d.y*9.0 + q4*2.0), cos(d.x*8.0 - q4*1.5))*(1.0 + q2);
    float r1 = length(d - float2(q10, q11));
    float r2 = length(d + float2(q10, q11));
    float s1 = sin(r1*70.0 - q5*3.0);
    float s2 = sin(r2*70.0 + q5*2.0);
    float mo = s1*s2;
    float fino = pow(abs(mo), 2.0 + 4.0*q3);
    float3 cA = """ + pal("0.08 + r1*0.6 + q4*0.05") + """;
    float3 cB = """ + pal("0.75 + r2*0.6 - q4*0.05") + """;
    float3 c = lerp(cB, cA, step(0.0, mo))*(0.18 + 0.6*fino);
    c += tex2D(sampler_main, uv).xyz*0.4;
""" + final(1.3) + "\n}"
    return p


def espirografo_de_acido():
    """Hipotrocoide no entero (nunca se cierra) cuyo tono recorre el arcoiris punto a punto;
    eco de video espejado y zoom suave hacen que las estelas se abran en encaje de color."""
    p = nuevo("Espirografo de Acido")
    p.base.update(decay=0.95, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.35, echo_orient=1)
    p.frame = ritmo() + f"""
    fa = fa + (0.008 + 0.05*q2)*dt;
    {acota("fa", DOSPI*20)}
    hu = hu + (0.002 + 0.006*q3)*dt;
    {acota("hu", 1)}
    q4 = fa; q5 = hu;
    q10 = 2.35 + 0.4*sin(fa*0.13) + 0.25*int(q6/8) % 3;
    zoom = 1.01 + 0.05*q1;
    rot = 0.006 + 0.02*q2;
    """
    p.pixel = "zoom = zoom - 0.015*rad;"
    p.olas.append(Ola(samples=500, aditiva=True, grueso=False, smoothing=0.0, por_punto="""
    t = sample*6.2832*3;
    kk = q10;
    dd = 0.9 + 0.3*sin(q4*0.4);
    px = cos(t) + dd*cos(t*kk + q4);
    py = sin(t) - dd*sin(t*kk + q4);
    sc = (0.30 + 0.06*q1 + 0.01*value1)/(1 + dd);
    x = 0.5 + px*sc*q19*1.5*q18;
    y = 0.5 + py*sc*q19;
    h = sample*2 + q5;
    """ + pal_eel("h") + """
    a = 0.6 + 0.3*q1;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.95, 0.975) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.3 + GetBlur3(uv)*float3(0.12, 0.04, 0.14);
    c += float3(0.02, 0.0, 0.025);
""" + final(1.3) + "\n}"
    return p


def tunel_derretido():
    """Tunel infinito en coordenadas (1/r, angulo) cuyas paredes se ondulan y escurren; franjas
    de color que bajan por las paredes. El bajo empuja el viaje, los medios tuercen."""
    p = nuevo("Tunel Derretido")
    p.base.update(decay=0.6, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    vi = vi + (0.006 + 0.04*q1)*dt;
    {acota("vi", 40)}
    tw = tw + (0.003 + 0.02*q2)*dt;
    {acota("tw", DOSPI*10)}
    q4 = vi; q5 = tw;
    q10 = 0.08*sin(time*0.23); q11 = 0.05*cos(time*0.31);
    zoom = 1.0;
    """
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.6;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx - float2(q10, q11);
    float r = length(d) + 0.0001;
    float a = atan2(d.y, d.x);
    float z = 0.22/r + q4;
    float aa = a + q5*0.4 + 0.3*sin(z*2.0 + q5);
    float derr = z + 0.25*sin(aa*3.0 + z*1.5) + 0.15*sin(aa*5.0 - q5*2.0);
    float3 col = """ + pal("derr*0.35") + """;
    float franja = 0.5 + 0.5*sin(derr*6.28318);
    float lin = pow(abs(sin(aa*4.0 + derr)), 12.0);
    float3 c = col*(0.25 + 0.6*franja) + float3(0.9, 0.8, 0.5)*lin*(0.15 + 0.5*q3);
    c *= saturate(r*3.5);
    c += tex2D(sampler_main, uv).xyz*0.25;
""" + final(1.4) + "\n}"
    return p


PRESETS = [aceite_sobre_luz, goteo_cromatico, remolino_paisley, arcoiris_ondulante,
           caleidoscopio_fuzz, moire_lisergico, espirografo_de_acido, tunel_derretido]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
