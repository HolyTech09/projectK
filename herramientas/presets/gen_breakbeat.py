"""Genera los presets projectK de Breakbeat (breaks, nu skool breaks, big beat, funky breaks).

Uso: python gen_breakbeat.py   -> regenera todo en presets_projectK/Breakbeat

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
tuneles, espirografos, plasma, moire, recursion). Nada figurativo: ni objetos, ni paisajes, ni
texto. El genero se nota solo en la paleta (naranja quemado, azul electrico y gris asfalto), en el
caracter del movimiento (quebrado y funky: el patron no es un 4/4 parejo) y en como responde al
ritmo:
- graves (q1)   -> pulso de escala/zoom y brillo;
- medios (q2)   -> giro y torsion de las formas;
- agudos (q3)   -> chispas y detalle fino (hi-hats, ghost notes);
- q6 cuenta golpes de bajo; en los golpes IMPARES la fase da un salto de un cuarto de vuelta
  (q11, que se alcanza rapido: se siente como un corte), q10 cambia de signo en cada golpe
  (vaiven funky) y q13 es la envolvente del golpe "quebrado" (solo los impares).

Tecnicas (una distinta por preset):
  1. Caleido Quebrado     - feedback con remolino doblado en un caleidoscopio de 6 pliegues
                            cuyo angulo salta un cuarto de pliegue en golpes alternos.
  2. Tunel Desfasado      - tunel procedural (1/r, angulo) en el comp con anillos naranjas y
                            rayos azules; los rayos brincan de fase en los golpes impares.
  3. Moire Asfalto        - interferencia de dos familias de anillos finos cuyos centros se
                            reacomodan a saltos; fondo gris, cruces naranja/azul.
  4. Espirografo Roto     - dos epitrocoides abiertos con eco de video; la curva se corta y
                            rearma (salto de fase) en golpes alternos.
  5. Plasma Callejero     - plasma de senos cruzados con crestas finas; el dominio se desplaza
                            a tirones (no continuo) con el patron quebrado.
  6. Rebanadas de Fase    - feedback por franjas horizontales que se deslizan en sentidos
                            opuestos y cambian de sentido en cada golpe (corte tipo break).
  7. Recursion Escalonada - cuadrados anidados al infinito (escala logaritmica en el comp) que se
                            tuercen nivel a nivel y giran a saltos de 45 grados en golpes impares.
  8. Vortices Funk        - dos vortices excentricos que arrastran chispas; el giro se invierte
                            en cada golpe y el impar los empuja de lugar.

Aspecto (medido en el probador): en shaders se usa (uv - 0.5)/aspect.yx (coordenadas en alturas);
en olas un circulo de radio R va con R*q19 en los dos ejes; en figuras x se escala por q8 e y por q9.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Breakbeat")
GENERO = "Breakbeat"
DOSPI = 6.2832


def ritmo(kb=0.80, km=0.85, kt=0.72, refr=0.14, umbral=1.22):
    """Bloque per_frame comun (breaks: caidas cortas, golpes secos).

    q1 graves, q2 medios, q3 agudos (lo que pasa por encima del nivel normal, con caida),
    q6 contador de golpes de bajo (0..239), q7 envolvente del ultimo golpe contado,
    q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de ancho.
    Quiebre: q10 vaiven (+1/-1 alterno, suavizado corto), q11 fase con saltos de un cuarto de
    vuelta en golpes impares (alcance rapido), q13 envolvente del golpe impar.
    Variables: dt (60/fps), golpe, tg, impar.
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
    impar = cuenta % 2;
    salto = salto + golpe*impar*1.5708;
    fs = fs + (salto - fs)*min(0.4*dt, 1);
    envs = int(salto/62.832)*62.832;
    salto = salto - envs; fs = fs - envs;
    va = va + ((impar*2 - 1) - va)*min(0.3*dt, 1);
    vi = if(golpe*impar, 1, vi*pow({kb}, dt));
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg;
    q10 = va; q11 = fs; q13 = vi;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


def acota(var, periodo):
    """Corta un acumulador a un multiplo de su periodo visual (evita perdida de precision)."""
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def final(ganancia=1.4, pulso=0.18):
    """Cierre del comp: pulso de brillo con los graves y mapeo suave que no quema."""
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def caleido_quebrado():
    """Feedback con remolino per_pixel que tuerce dos lissajous (naranja y azul); el comp lo
    dobla en 6 pliegues espejo y el angulo del caleidoscopio salta en golpes impares."""
    p = nuevo("Caleido Quebrado")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.008 + 0.04*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q5 = q11*0.333;
    zoom = 1.02 + 0.06*q1;
    """
    p.pixel = """
    rot = (0.05*sin(rad*8 - q4*2) + 0.04*q2*cos(ang*3 + q4))*q10;
    zoom = zoom + 0.04*sin(rad*12 - q4*3)*(0.3 + q1);
    """
    liss = """
    t = sample*6.2832;
    rr = 0.22 + 0.06*value1 + 0.05*q1;
    x = 0.5 + rr*cos(t*{a} + q4)*q19*1.4;
    y = 0.5 + rr*sin(t*{b} - q4*0.7)*q19;
    r = {r}; g = {g} + 0.15*q3; b = {bb}; a = 0.45;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto=liss.format(a="3", b="2", r="1", g="0.45", bb="0.08")))
    p.olas.append(Ola(samples=300, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto=liss.format(a="2", b="5", r="0.15", g="0.45", bb="1")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c += (c - GetBlur1(uv))*0.08;
    ret = saturate(c*0.955 - 0.006);
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x) + q5;
    float seg = 1.0472;
    float m = abs(frac(a/seg) - 0.5)*seg;
    float2 u = 0.5 + float2(cos(m), sin(m))*r*aspect.yx;
    float3 c = tex2D(sampler_main, u).xyz + GetBlur1(u)*(0.25 + 0.4*q1);
    float g = dot(c, float3(0.33, 0.33, 0.33));
    c = lerp(float3(g, g, g)*float3(0.75, 0.78, 0.82), c, 0.8);
    c = c*c*1.6;
""" + final(1.1) + "\n}"
    return p


def tunel_desfasado():
    """Tunel infinito en el comp: anillos naranjas que avanzan con el bajo y rayos azules que
    dan un brinco de fase en cada golpe impar; el fondo es gris asfalto."""
    p = nuevo("Tunel Desfasado")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    vj = vj + (0.008 + 0.05*q1 + 0.01*q2)*dt;
    {acota("vj", 40)}
    q4 = vj;
    tw = tw + (0.003 + 0.012*q2)*dt*q10;
    {acota("tw", DOSPI*10)}
    q5 = tw + q11;
    zoom = 1.0;
    """
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, por_punto="""
    t = sample*6.2832;
    rr = 0.05 + 0.03*q3 + value1*0.03;
    x = 0.5 + rr*cos(t)*q19;
    y = 0.5 + rr*sin(t)*q19;
    r = 0.4; g = 0.6; b = 1; a = 0.3 + 0.6*q3;
    """))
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
    float z = 0.22/r + q4;
    float aa = a + q5 + z*0.25;
    float anillos = pow(abs(sin(z*6.2832)), 14.0);
    float rayos = pow(abs(sin(aa*3.0)), 24.0);
    float malla = pow(abs(sin(z*12.566)*sin(aa*6.0)), 6.0);
    float fondo = saturate(r*3.0 - 0.1);
    float3 c = float3(1.0, 0.45, 0.08)*anillos*(0.6 + 0.8*q1);
    c += float3(0.12, 0.4, 1.0)*rayos*(0.5 + 0.8*q13 + 0.3*q2);
    c += float3(0.45, 0.47, 0.5)*(malla*0.35 + 0.06)*fondo;
    c += float3(0.6, 0.75, 1.0)*0.5*q3*pow(abs(sin(aa*9.0 + z*5.0)), 30.0);
    c *= fondo;
    c += tex2D(sampler_main, uv).xyz;
""" + final(1.3) + "\n}"
    return p


def moire_asfalto():
    """Moire: dos familias de anillos concentricos muy finos cuyos centros se reacomodan a
    tirones; donde se cruzan nacen franjas grandes naranjas y azules sobre gris."""
    p = nuevo("Moire Asfalto")
    p.base.update(decay=0.85, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    ob = ob + (0.004 + 0.015*q2)*dt;
    {acota("ob", DOSPI*10)}
    q4 = ob;
    pa = pa + (0.03 + 0.15*q1)*dt;
    {acota("pa", DOSPI*10)}
    q5 = pa;
    q14 = 0.22*cos(ob + q11);       q15 = 0.15*sin(ob*1.3 + q11);
    q16 = -0.22*cos(ob*0.8 - q11);  q17 = 0.15*sin(ob - q11*0.5);
    zoom = 1.0;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 0.7; g = 0.8; b = 1; a = 0.6*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.8 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r1 = length(d - float2(q14, q15));
    float r2 = length(d - float2(q16, q17));
    float k = 55.0 + 10.0*q1;
    float a1 = 0.5 + 0.5*sin(r1*k - q5);
    float a2 = 0.5 + 0.5*sin(r2*k + q5*0.7);
    float m = a1*a2;
    float grande = 0.5 + 0.5*sin((r1 - r2)*k*0.5 + q4);
    float3 col = lerp(float3(0.15, 0.4, 1.0), float3(1.0, 0.45, 0.06), grande);
    float3 c = float3(0.32, 0.33, 0.36)*m*0.8 + col*pow(m, 2.0)*(1.2 + 0.8*q1);
    c += col*0.4*q13*pow(m, 6.0);
    c += tex2D(sampler_main, uv).xyz;
""" + final(1.2) + "\n}"
    return p


def espirografo_roto():
    """Espirografo: dos epitrocoides abiertos (naranja y azul) con eco de video espejado; en
    cada golpe impar la curva se corta y se rearma con la fase un cuarto de vuelta adelante."""
    p = nuevo("Espirografo Roto")
    p.base.update(decay=0.93, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.35, echo_orient=1)
    p.frame = ritmo() + f"""
    k = int(q6/4) % 3;
    obj = if(equal(k,0), 3.5, if(equal(k,1), 5.5, 4.25));
    nk = nk + (obj - nk)*min(0.1*dt, 1);
    q14 = nk;
    fa = fa + (0.008 + 0.05*q2)*dt*q10;
    {acota("fa", DOSPI*20)}
    q4 = fa + q11;
    zoom = 1.0 + 0.04*q1;
    rot = 0.006*q10;
    """
    p.pixel = "zoom = zoom - 0.015*rad;"
    epi = """
    t = sample*6.2832*2;
    kk = q14 + {dk};
    dd = 0.9 + 0.25*sin(q4*0.3) + 0.2*q3;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t) - dd*sin(t*kk - q4*{s});
    sc = (0.40 + 0.06*q1 + 0.02*value1)/(1 + dd);
    x = 0.5 + px*sc*1.7*q18*q19;
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g}; b = {b}; a = 0.22 + 0.25*q1;
    """
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="1", dk="0", r="1", g="0.5", b="0.1")))
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="-1", dk="1.5", r="0.15", g="0.45", b="1")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.95, 0.97) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.25 + GetBlur3(uv)*float3(0.06, 0.065, 0.07);
    c += float3(0.012, 0.013, 0.016);
""" + final(1.15) + "\n}"
    return p


def plasma_callejero():
    """Plasma de interferencia gris-azul con crestas naranjas finas; el dominio del plasma se
    desplaza a tirones con los golpes impares y las crestas brillan con los agudos."""
    p = nuevo("Plasma Callejero")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.01 + 0.04*q2)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.015 + 0.12*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    q14 = 0.3*sin(q11*1.3); q15 = 0.25*cos(q11*0.9);
    zoom = 1.0 + 0.02*q1;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    x = 0.5 + 0.4*sin(t*3 + q4)*q19*1.8;
    y = 0.5 + (0.3*sin(t*2 - q4) + value1*0.08)*q19;
    r = 1; g = 0.5; b = 0.1; a = 0.2 + 0.4*q3;
    """))
    p.warp = """shader_body
{
    float2 d = uv - 0.5;
    float3 c = tex2D(sampler_main, 0.5 + d*0.99).xyz;
    ret = c*0.88 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx + float2(q14, q15);
    float v = sin(d.x*6.0 + q4) + sin(d.y*8.0 - q4*0.7) + sin(length(d)*14.0 - q5*2.0)
            + sin((d.x - d.y)*5.0 + q4*1.2);
    float suave = 0.5 + 0.5*sin(v*1.3 + q4*0.4);
    float cresta = pow(abs(sin(v*2.5)), 12.0);
    float3 base = lerp(float3(0.22, 0.24, 0.28), float3(0.08, 0.25, 0.7), suave);
    float3 c = base*(0.35 + 0.35*q1) + float3(1.0, 0.5, 0.1)*cresta*(0.5 + 0.6*q3 + 0.5*q13);
    c += tex2D(sampler_main, uv).xyz*0.8;
""" + final(1.2) + "\n}"
    return p


def rebanadas_de_fase():
    """Feedback por franjas: la imagen se corta en bandas horizontales que se deslizan en
    sentidos opuestos (par/impar) y cambian de sentido con cada golpe; un trazo de onda
    naranja/azul alimenta las estelas, que quedan como un cizallado quebrado."""
    p = nuevo("Rebanadas de Fase")
    p.base.update(decay=0.97, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.01 + 0.04*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q5 = (0.004 + 0.012*q1)*q10;
    q14 = 7 + 4*(int(q6/8) % 2);
    zoom = 1.005 + 0.03*q1;
    """
    p.pixel = """
    banda = int(y*q14);
    lado = (banda % 2)*2 - 1;
    dx = q5*lado*(1 + 0.5*sin(banda*1.7 + q4));
    dy = 0.002*sin(x*8 + q4);
    """
    onda = """
    t = sample;
    x = t;
    y = 0.5 + ({y0})*q19 + value1*0.22*q19 + 0.08*sin(t*12 + q4*{f})*q19;
    r = {r}; g = {g}; b = {b}; a = 0.75;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, smoothing=0.4,
                      por_punto=onda.format(y0="0.12", f="1", r="1", g="0.5", b="0.1")))
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, smoothing=0.4,
                      por_punto=onda.format(y0="-0.12", f="-1.3", r="0.15", g="0.45", b="1")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float g = dot(c, float3(0.33, 0.33, 0.33));
    c = lerp(c, float3(g, g, g), 0.03);
    ret = c*0.975 - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.2, 0.2, 0.25);
    c += float3(0.6, 0.75, 1.0)*0.15*q3*GetBlur2(uv);
""" + final(1.3) + "\n}"
    return p


def recursion_escalonada():
    """Recursion: cuadrados anidados al infinito (escala logaritmica en el comp) que se tuercen
    nivel a nivel; el giro del conjunto va a saltos de 45 grados en cada golpe impar, el bajo
    hace que los marcos avancen hacia afuera y cada nivel alterna naranja, azul y gris."""
    p = nuevo("Recursion Escalonada")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    vj = vj + (0.004 + 0.03*q1)*dt;
    {acota("vj", 30)}
    q4 = vj;
    tw = tw + (0.002 + 0.01*q2)*dt*q10;
    {acota("tw", DOSPI*10)}
    q5 = q11*0.5 + tw;
    q14 = 0.4 + 0.25*sin(time*0.13);
    zoom = 1.0;
    """
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 0.7; g = 0.8; b = 1; a = 0.7*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.8 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d) + 0.0001;
    float a = q5 + log(r)*q14;
    float ca = cos(a);
    float sa = sin(a);
    float2 e = float2(d.x*ca - d.y*sa, d.x*sa + d.y*ca);
    float m = max(abs(e.x), abs(e.y)) + 0.0001;
    float nv = log(m)*4.48 - q4;
    float marco = pow(abs(sin(nv*3.1416)), 16.0);
    float k = frac(floor(nv)/3.0);
    float3 col = lerp(float3(1.0, 0.47, 0.08), float3(0.15, 0.45, 1.0), step(0.3, k));
    col = lerp(col, float3(0.55, 0.57, 0.62), step(0.6, k));
    float3 c = col*marco*(0.55 + 0.7*q1)*saturate(m*8.0);
    c += float3(1.0, 0.7, 0.4)*0.4*q13*pow(abs(sin(nv*3.1416)), 60.0);
    c += tex2D(sampler_main, uv).xyz;
""" + final(1.3) + "\n}"
    return p


def vortices_funk():
    """Dos vortices excentricos que tragan chispas naranjas y azules en espirales enlazadas;
    el sentido de giro se invierte en cada golpe (vaiven) y los impares los empujan de lugar."""
    p = nuevo("Vortices Funk")
    p.base.update(decay=0.98, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.004 + 0.02*q2)*dt;
    {acota("orb", DOSPI)}
    q4 = orb;
    q14 = 0.5 + 0.2*cos(orb + q11)*q8;    q15 = 0.5 + 0.2*sin(orb + q11)*q9;
    q16 = 0.5 - 0.2*cos(orb + q11)*q8;    q17 = 0.5 - 0.2*sin(orb + q11)*q9;
    q5 = (0.005 + 0.006*q1 + 0.002*q2)*q10;
    zoom = 1.0;
    """
    p.pixel = """
    ax = x - q14; ay = y - q15; d1 = ax*ax + ay*ay + 0.008;
    bx = x - q16; by = y - q17; d2 = bx*bx + by*by + 0.008;
    dx = q5*(-ay/d1 + by/d2);
    dy = q5*(ax/d1 - bx/d2);
    zoom = 1.004 + 0.03*q1 - 0.012*rad;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=True, puntos=True, por_punto="""
    k = int(sample*8);
    u = sample*8 - k;
    an = k*0.7854 + q4*2;
    rr = 0.04 + u*0.42 + value1*0.02;
    x = 0.5 + rr*cos(an)*q19*1.7;
    y = 0.5 + rr*sin(an)*q19;
    par = k % 2;
    r = if(par, 1, 0.15); g = if(par, 0.48, 0.45) + 0.2*q3; b = if(par, 0.08, 1);
    a = (0.4 + 0.6*min(q1 + q13*0.5, 1))*below(u, 0.97);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.972 - 0.007;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.4;
    c += float3(0.035, 0.037, 0.042);
""" + final(1.5) + "\n}"
    return p


PRESETS = [caleido_quebrado, tunel_desfasado, moire_asfalto, espirografo_roto,
           plasma_callejero, rebanadas_de_fase, recursion_escalonada, vortices_funk]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
