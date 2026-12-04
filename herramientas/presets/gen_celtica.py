"""Genera los presets projectK de Celtica (jigs, reels, musica celta).

Uso: python gen_celtica.py   -> regenera todo en presets_projectK/Celtica

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos. Nada figurativo.
El genero se nota en la paleta (verde esmeralda, plata, azul niebla), en el movimiento (lazos
que se cruzan por encima y por debajo, giros a saltos de tresillo) y en el ritmo de jig 6/8:
- graves (q1) -> pulso de escala/zoom y brillo;  medios (q2) -> giro y torsion;
- agudos (q3) -> destellos finos;  q6 cuenta golpes; cada golpe avanza el giro un paso y el
  sentido se balancea cada tres golpes (3+3 del compas de 6/8). q20 = giro escalonado suavizado.

Las 8 tecnicas:
1. Nudo Entrelazado      - curvas de nudo toroidal con estelas y espejo cuadruple.
2. Tunel de Bruma        - tunel por zoom por pixel con brazos enroscados.
3. Plasma Trenzado       - plasma de interferencia con bandas trenzadas en el comp.
4. Caleidoscopio Ternario- caleidoscopio de 6 gajos sobre feedback arremolinado.
5. Espirografo de Plata  - hipotrocoides de 3/6/9 lobulos con eco de video.
6. Moire de Niebla       - moire de anillos de dos centros que orbitan.
7. Trama Entretejida     - celosia diagonal por encima/por debajo deformada por el flujo.
8. Recursion Esmeralda   - fractal por recursion (tres copias giradas en el warp).

Aspecto: en shaders (uv - 0.5)/aspect.yx; en olas R*q19 en ambos ejes; q18 estira en x.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Celtica")
GENERO = "Celtica"
DOSPI = 6.2832


def ritmo(kb=0.82, km=0.86, kt=0.74, refr=0.14, umbral=1.22):
    """Bloque per_frame comun: q1/q2/q3 bandas, q6 cuenta, q7 envolvente del golpe,
    q8/q9/q19/q18 aspecto, q20 giro en tresillos, q21 sentido del balanceo (suave)."""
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
    fase6 = cuenta % 6;
    obs = if(below(fase6, 2.5), 1, -1);
    sent = sent + (obs - sent)*min(0.15*dt, 1);
    tgt = tgt + golpe*0.5236*obs + 0.002*dt;
    gs = gs + (tgt - gs)*min(0.16*dt, 1);
    sh = int(tgt/62.832)*62.832;
    tgt = tgt - sh; gs = gs - sh;
    q20 = gs; q21 = sent;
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
def nudo_entrelazado():
    """Dos curvas de nudo toroidal (2,3) y (3,5) que giran a saltos de tresillo; estelas que se
    abren y espejo cuadruple en el comp."""
    p = nuevo("Nudo Entrelazado")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    tw = tw + (0.006 + 0.04*q2)*dt*q21;
    {acota("tw", DOSPI*10)}
    q4 = tw;
    zoom = 1.015 + 0.06*q1;
    rot = 0;
    """
    p.pixel = "rot = 0.01*q21*(1 - rad);"
    nudo = """
    t = sample*6.2832*{vu};
    rr = (cos(t*{q} + q4) + 2.2)/3.2;
    an = t*{p} + q20;
    s = (0.36 + 0.12*q1 + 0.02*value1)*q19;
    x = 0.5 + rr*cos(an)*s*q18;
    y = 0.5 + rr*sin(an)*s;
    r = {r}; g = {g}; b = {b} + 0.2*q3; a = 0.85;
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=True, smoothing=0.2,
                      por_punto=nudo.format(vu="1", p="2", q="3", r="0.1", g="1", b="0.5")))
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.2,
                      por_punto=nudo.format(vu="1", p="3", q="5", r="0.75", g="0.85", b="0.95")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.8, 0.94, 0.92) - 0.02;
}"""
    p.comp = """shader_body
{
    float2 m = float2(0.5 + abs(uv.x - 0.5), 0.5 + abs(uv.y - 0.5));
    float3 c = tex2D(sampler_main, m).xyz;
    c += GetBlur1(m)*float3(0.1, 0.4, 0.3) + GetBlur2(m)*float3(0.03, 0.1, 0.15);
""" + final(1.3) + "\n}"
    return p


def tunel_de_bruma():
    """Tunel en espiral: la imagen huye hacia afuera enroscandose; seis rayos esmeralda y plata
    que saltan de angulo en tresillos."""
    p = nuevo("Tunel de Bruma")
    p.base.update(decay=0.94, wave_alpha=0.0)
    p.frame = ritmo() + """
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.03 + 0.08*q1 - 0.025*rad;
    rot = (0.08 + 0.1*q2)*q21*(1.2 - rad*1.2);
    """
    p.olas.append(Ola(samples=600, aditiva=True, grueso=False, smoothing=0.0, por_punto="""
    k = int(sample*6);
    u = sample*6 - k;
    an = k*1.0472 + q20;
    rr = 0.02 + u*(0.45 + 0.1*q1)/q19 + value1*0.01;
    x = 0.5 + rr*cos(an)*q19;
    y = 0.5 + rr*sin(an)*q19;
    r = if(k % 2, 0.7, 0.05); g = if(k % 2, 0.8, 0.9); b = if(k % 2, 0.95, 0.45);
    a = (1 - u*0.6)*0.9*below(u, 0.98);
    """))
    p.olas.append(Ola(samples=256, aditiva=True, grueso=False, por_punto="""
    t = sample*6.2832;
    rr = 0.04 + 0.03*q3 + value2*0.03;
    x = 0.5 + rr*cos(t*3 - q20)*q19;
    y = 0.5 + rr*sin(t*2 - q20)*q19;
    r = 0.85; g = 0.9; b = 1; a = 0.4 + 0.6*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.9, 0.97, 0.98) - 0.01;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.05, 0.12, 0.16);
    c += float3(0.0, 0.012, 0.02);
""" + final(1.3) + "\n}"
    return p


def plasma_trenzado():
    """Plasma de interferencia: tres familias de ondas que se cruzan como hebras de una trenza;
    el bajo empuja las hebras y los agudos encienden las crestas plateadas."""
    p = nuevo("Plasma Trenzado")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.01 + 0.05*q2)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.02 + 0.15*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    zoom = 1.0 + 0.02*q1; rot = 0;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    x = 0.5 + 0.42*sin(t*3 + q20)*q19*1.8;
    y = 0.5 + (0.35*sin(t*2 - q4) + value1*0.08)*q19;
    r = 0.6; g = 0.9; b = 0.8; a = 0.25 + 0.4*q3;
    """))
    p.warp = """shader_body
{
    float2 d = uv - 0.5;
    float3 c = tex2D(sampler_main, 0.5 + d*0.985).xyz;
    ret = c*float3(0.85, 0.93, 0.93) - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float h1 = sin(d.x*5.0 + sin(d.y*6.0 + q4)*1.5 + q5);
    float h2 = sin(d.x*-2.5 + d.y*4.3 + sin(d.x*5.0 - q4)*1.5 - q5*0.7);
    float h3 = sin(d.x*-2.5 - d.y*4.3 + sin(d.y*5.0 + q4*0.8)*1.5 + q20);
    float v = h1 + h2 + h3;
    float fino = pow(abs(sin(v*2.0)), 12.0);
    float suave = 0.5 + 0.5*sin(v*1.2 + q4*0.5);
    float3 pal = lerp(float3(0.0, 0.45, 0.25), float3(0.25, 0.4, 0.7), suave);
    float3 c = pal*(0.15 + 0.5*(0.6 + 0.6*q1)) + float3(0.7, 0.8, 0.9)*fino*(0.25 + 0.6*q3);
    c += tex2D(sampler_main, uv).xyz*0.8 + GetBlur1(uv)*float3(0.1, 0.25, 0.2);
""" + final(1.2) + "\n}"
    return p


def caleidoscopio_ternario():
    """Caleidoscopio de seis gajos sobre un feedback que remolina; el giro del espejo avanza a
    saltos de tresillo y el bajo acerca la imagen."""
    p = nuevo("Caleidoscopio Ternario")
    p.base.update(decay=0.97, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.008 + 0.03*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q5 = 1.0 - 0.25*q1;
    zoom = 1.0;
    """
    p.pixel = """
    dx = 0.006*sin(y*8 + q4)*(1 + q2);
    dy = 0.006*cos(x*7 - q4*1.2)*(1 + q2);
    zoom = 1.01 + 0.03*q1 - 0.02*rad;
    rot = 0.02*q21;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, puntos=True, por_punto="""
    t = sample*6.2832;
    rr = 0.1 + 0.25*sample + value1*0.05;
    x = 0.5 + rr*cos(t*5 + q4)*q19*1.5;
    y = 0.5 + rr*sin(t*4 - q4)*q19;
    r = 0.2 + 0.6*q3; g = 0.9; b = 0.55 + 0.4*sin(t + q4); a = 0.5 + 0.5*min(q1, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.9, 0.97, 0.96) - 0.008;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d)*q5;
    float a = atan2(d.y, d.x) + q20;
    float seg = 1.0472;
    a = frac(a/seg)*seg;
    a = abs(a - seg*0.5);
    float2 m = 0.5 + float2(cos(a), sin(a))*r*aspect.yx;
    float3 c = tex2D(sampler_main, m).xyz + GetBlur1(m)*float3(0.15, 0.3, 0.35);
    c += float3(0.005, 0.015, 0.02);
""" + final(1.4) + "\n}"
    return p


def espirografo_de_plata():
    """Hipotrocoides plata y esmeralda que pasan de 3 a 6 a 9 lobulos cada seis golpes, con eco
    de video invertido para una simetria doble."""
    p = nuevo("Espirografo de Plata")
    p.base.update(decay=0.93, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.4, echo_orient=1)
    p.frame = ritmo() + f"""
    k = int(cuenta/6) % 3;
    obj = 3 + 3*k;
    nk = nk + (obj - nk)*min(0.08*dt, 1);
    q10 = nk;
    fa = fa + (0.01 + 0.05*q2)*dt*q21;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 1.0 + 0.05*q1;
    rot = 0.01*q21 + 0.02*q2*q21;
    """
    p.pixel = "zoom = zoom - 0.02*rad;"
    hipo = """
    t = sample*6.2832*3;
    kk = q10 + {dk};
    dd = 0.6 + 0.25*sin(q4*0.4) + 0.2*q3;
    px = cos(t) + dd*cos(t*kk - q4*{s} + q20);
    py = sin(t) - dd*sin(t*kk - q4*{s} + q20);
    sc = (0.40 + 0.08*q1 + 0.02*value1)/(1 + dd);
    x = 0.5 + px*sc*q19*{ex};
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g}; b = {b}; a = 0.55 + 0.25*q1;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=hipo.format(s="1", dk="-0.5", ex="1.6", r="0.8", g="0.85", b="0.95")))
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=hipo.format(s="-1", dk="0.25", ex="2.1", r="0.05", g="0.9", b="0.45")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.88, 0.97, 0.95) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.25 + GetBlur3(uv)*float3(0.03, 0.08, 0.12);
    c += float3(0.0, 0.01, 0.02);
""" + final(1.1) + "\n}"
    return p


def moire_de_niebla():
    """Moire: dos familias de anillos finos con centros que orbitan a saltos; donde se cruzan
    nacen franjas que respiran con el bajo. Estelas suaves por debajo."""
    p = nuevo("Moire de Niebla")
    p.base.update(decay=0.92, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.004 + 0.02*q2)*dt;
    {acota("orb", DOSPI*10)}
    q4 = orb;
    q10 = 0.18*cos(q20*0.5 + orb); q11 = 0.12*sin(orb*1.3);
    q12 = -q10; q13 = -q11;
    q5 = 34.0 - 8.0*q1;
    zoom = 1.01 + 0.02*q1;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.25 + value1*0.06;
    x = 0.5 + rr*cos(t + q20)*q19*1.4;
    y = 0.5 + rr*sin(t*2 + q20)*q19;
    r = 0.6; g = 0.75; b = 1; a = 0.3 + 0.4*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.9, 0.95, 0.98) - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r1 = length(d - float2(q10, q11));
    float r2 = length(d - float2(q12, q13));
    float a1 = 0.5 + 0.5*cos(r1*q5 - q4*3.0);
    float a2 = 0.5 + 0.5*cos(r2*q5 + q4*3.0);
    float m = a1*a2;
    float lento = 0.5 + 0.5*cos((r1 - r2)*q5*0.5);
    float3 c = lerp(float3(0.05, 0.35, 0.3), float3(0.3, 0.45, 0.7), lento)*m*(0.7 + 0.5*q1);
    c += float3(0.7, 0.75, 0.85)*pow(m, 6.0)*(0.2 + 0.6*q3);
    c += tex2D(sampler_main, uv).xyz*0.7;
""" + final(1.2) + "\n}"
    return p


def trama_entretejida():
    """Celosia diagonal de hebras que pasan por encima y por debajo (tejido abstracto); el flujo
    por pixel la ondula, los medios la tuercen y el bajo engrosa las hebras."""
    p = nuevo("Trama Entretejida")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.006 + 0.03*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q5 = 0.18 + 0.12*q1;
    zoom = 1.0;
    """
    p.pixel = """
    dx = 0.004*sin(y*9 + q4*2)*q21;
    dy = 0.004*cos(x*8 - q4*1.5);
    rot = 0.004*q21;
    """
    p.olas.append(Ola(samples=220, aditiva=True, grueso=True, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 0.75; g = 0.85; b = 1; a = 0.2 + 0.7*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.9, 0.95, 0.96) - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float ca = cos(q20*0.25);
    float sa = sin(q20*0.25);
    float2 p = float2(d.x*ca - d.y*sa, d.x*sa + d.y*ca)*5.0;
    p += 0.25*float2(sin(p.y*1.3 + q4), sin(p.x*1.1 - q4));
    float u = p.x + p.y;
    float v = p.x - p.y;
    float h1 = smoothstep(q5, 0.0, abs(frac(u) - 0.5) - 0.22);
    float h2 = smoothstep(q5, 0.0, abs(frac(v) - 0.5) - 0.22);
    float arriba = step(0.5, frac(floor(u) * 0.5 + floor(v) * 0.5));
    float3 e = float3(0.05, 0.75, 0.4);
    float3 n = float3(0.35, 0.5, 0.8);
    float3 c = lerp(n*h2*(1.0 - h1*0.8) + e*h1*0.5, e*h1*(1.0 - h2*0.8) + n*h2*0.5, arriba);
    c *= 0.55 + 0.5*q1;
    c += tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.1, 0.2, 0.25);
""" + final(1.3) + "\n}"
    return p


def recursion_esmeralda():
    """Fractal por recursion: cada cuadro la pantalla se vuelve tres copias suyas giradas y a
    escala; el atractor se dobla con los medios y gira a saltos de tresillo."""
    p = nuevo("Recursion Esmeralda")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.002 + 0.01*q3)*dt;
    {acota("orb", DOSPI)}
    q4 = q20*0.5 + 0.3*sin(time*0.19) + 0.2*q2;
    q5 = 1.85 - 0.25*q1;
    dd = 0.23 + 0.04*sin(time*0.13);
    q10 = dd*cos(orb);          q11 = dd*sin(orb);
    q12 = dd*cos(orb + 2.094);  q13 = dd*sin(orb + 2.094);
    q14 = dd*cos(orb + 4.189);  q15 = dd*sin(orb + 4.189);
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.10 + 0.05*q1 + value1*0.05;
    x = 0.5 + rr*sin(t*2)*q19*2;
    y = 0.5 + rr*sin(t*3)*q19*2;
    r = 0.6 + 0.3*q3; g = 1; b = 0.7; a = 1;
    """))
    p.warp = """shader_body
{
    float2 p = uv - 0.5;
    float ca = cos(q4);
    float sa = sin(q4);
    float2 d1 = (p - float2(q10, q11))*q5;
    float2 d2 = (p - float2(q12, q13))*q5;
    float2 d3 = (p - float2(q14, q15))*q5;
    float2 u1 = 0.5 + float2(d1.x*ca - d1.y*sa, d1.x*sa + d1.y*ca);
    float2 u2 = 0.5 + float2(d2.x*ca + d2.y*sa, -d2.x*sa + d2.y*ca);
    float2 u3 = 0.5 + float2(d3.y*ca - d3.x*sa, d3.y*sa + d3.x*ca);
    float m1 = step(abs(u1.x - 0.5), 0.49)*step(abs(u1.y - 0.5), 0.49);
    float m2 = step(abs(u2.x - 0.5), 0.49)*step(abs(u2.y - 0.5), 0.49);
    float m3 = step(abs(u3.x - 0.5), 0.49)*step(abs(u3.y - 0.5), 0.49);
    float3 c = tex2D(sampler_main, u1).xyz*m1*float3(0.6, 1.0, 0.8);
    c = max(c, tex2D(sampler_main, u2).xyz*m2*float3(0.85, 0.9, 1.0));
    c = max(c, tex2D(sampler_main, u3).xyz*m3*float3(0.55, 0.8, 1.0));
    ret = c*0.995 - 0.002;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.3 + GetBlur1(uv)*1.0 + GetBlur2(uv)*float3(0.1, 0.35, 0.3);
    c = float3(c.r*0.7, c.g, c.b*0.95) + float3(0.0, 0.03, 0.04);
""" + final(1.8) + "\n}"
    return p


PRESETS = [nudo_entrelazado, tunel_de_bruma, plasma_trenzado, caleidoscopio_ternario,
           espirografo_de_plata, moire_de_niebla, trama_entretejida, recursion_esmeralda]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
