"""Genera los presets projectK de Merengue (merengue tipico, perico ripiao, merengue de orquesta).

Uso: python gen_merengue.py   -> regenera todo en presets_projectK/Merengue

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
tuneles, moire, plasma, recursion). Nada figurativo: ni objetos, ni paisajes, ni texto.
El genero se nota solo en:
- la paleta: amarillo, azul rey y rojo vivo (con negro de fondo, sin lavados);
- el caracter del movimiento: rapido, giros cortos y freneticos, "dos por dos" (el sentido de
  giro o la fase se invierte cada DOS golpes de bajo y el cambio es casi inmediato);
- la respuesta al ritmo: la tambora da golpes muy seguidos -> pulsos rapidos de caida corta
  (q1, q7); la guira (agudos, q3) es un rayado constante -> textura fina de rayas/chispas que
  nunca se apaga del todo (fase q5 que siempre avanza y se acelera con los agudos).

Tecnicas (una distinta por preset):
  1. Caleido Dos por Dos     - feedback doblado en 6 sectores (caleidoscopio polar) cuyo giro
                               cambia de sentido cada dos golpes.
  2. Tunel Frenetico         - tunel procedural (1/r, angulo) en el comp con anillos tricolor
                               que corren con la tambora y torsion que se invierte.
  3. Moire Rayado            - dos rejillas finas que giran en sentidos opuestos (interferencia)
                               mas un rayado fino de guira.
  4. Espirografo Veloz       - dos hipotrocoides no enteros + eco de video en espejo, estelas
                               cortas con giro dos por dos.
  5. Plasma Tricolor         - plasma de senos cruzados cuantizado en bandas amarillo/azul/rojo
                               con filos negros, desplazado por el bajo.
  6. Recursion Cuadrada      - cuadrados anidados al infinito (recursion logaritmica en el comp)
                               en espiral; los niveles corren hacia afuera con la tambora.
  7. Remolino de Tambora     - remolino per_pixel fuerte que enrosca tres brazos de chispas
                               tricolor; cada golpe da un empujon radial.
  8. Fractal de Cuatro Espejos - sistema de funciones iteradas (4 copias espejo en el warp) que
                               se abre con el bajo y se tuerce dos por dos.

Sincronia (ver ritmo()): q1 graves, q2 medios, q3 agudos (envolventes con caida normalizada por
fps), q5 fase de guira (siempre avanza), q6 cuenta de golpes, q7 envolvente del ultimo golpe,
q10 sentido dos por dos (+1/-1 suavizado rapido).

Aspecto: en shaders (uv - 0.5)/aspect.yx (coordenadas en alturas); en olas radio R*q19 en los
dos ejes y q18 estira en x para llenar el formato ancho; figuras x*q8, y*q9.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Merengue")
GENERO = "Merengue"
DOSPI = 6.2832


def ritmo(kb=0.70, km=0.80, kt=0.62, refr=0.09, umbral=1.18):
    """Bloque per_frame comun (merengue: tempo muy alto, caidas cortas).

    q1 graves, q2 medios, q3 agudos, q5 fase de guira (siempre avanza, acotada),
    q6 cuenta de golpes (0..239), q7 envolvente del ultimo golpe, q10 sentido dos por dos,
    q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de ancho. Variables: dt, golpe, sent.
    """
    return f"""
    dt = 60/max(fps, 15);
    eb = max(bass - max(1.05, bass_att*0.9), 0);
    em = max(mid - max(1.0, mid_att*0.9), 0);
    et = max(treb - max(0.95, treb_att*0.88), 0);
    vb = max(vb*pow({kb}, dt), min(eb*2.4, 1.2));
    vm = max(vm*pow({km}, dt), min(em*2.2, 1.2));
    vt = max(vt*pow({kt}, dt), min(et*2.4, 1.2));
    golpe = above(bass, max(1.15, bass_att*{umbral}))*above(time, tg + {refr});
    tg = if(golpe, time, tg);
    cuenta = cuenta + golpe;
    cuenta = cuenta - int(cuenta/240)*240;
    vg = if(golpe, 1, vg*pow({kb}, dt));
    fase2 = int(cuenta/2) % 2;
    obj = if(fase2, -1, 1);
    sent = sent + (obj - sent)*min(0.45*dt, 1);
    gu = gu + (0.05 + 0.25*vt + 0.04*treb_att)*dt;
    gu = gu - int(gu/{DOSPI*20})*{DOSPI*20};
    q1 = vb; q2 = vm; q3 = vt;
    q5 = gu; q6 = cuenta; q7 = vg; q10 = sent;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


def acota(var, periodo):
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def final(ganancia=1.4, pulso=0.22):
    """Cierre del comp: pulso de brillo con la tambora y mapeo suave que no quema."""
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1 + q7*0.5, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def tricolor(var, idx):
    """{var}r/g/b = amarillo (0), azul rey (1), rojo vivo (2) segun idx (0..2) en ecuaciones."""
    return (f"{var}r = equal({idx},0)*1 + equal({idx},1)*0.12 + equal({idx},2)*1; "
            f"{var}g = equal({idx},0)*0.82 + equal({idx},1)*0.25 + equal({idx},2)*0.06; "
            f"{var}b = equal({idx},0)*0.05 + equal({idx},1)*1 + equal({idx},2)*0.1;")


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def caleido_dos_por_dos():
    p = nuevo("Caleido Dos por Dos")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.02 + 0.06*q2 + 0.05*q7)*dt*sent;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    zoom = 1.02 + 0.07*q1;
    rot = 0.03*sent;
    """
    p.pixel = "dx = 0.006*sin(y*8 + q5*0.3); dy = 0.006*cos(x*7 - q5*0.3);"
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, smoothing=0.2, por_punto="""
    t = sample*6.2832;
    rr = 0.12 + 0.08*q1 + value1*0.05;
    x = 0.5 + (0.12 + rr*cos(t*3 + q4))*q19;
    y = 0.5 + rr*sin(t*2 - q4)*q19;
    r = 1; g = 0.8; b = 0.05; a = 0.8;
    """))
    p.olas.append(Ola(samples=300, aditiva=True, grueso=False, smoothing=0.2, por_punto="""
    t = sample*6.2832;
    rr = 0.2 + 0.05*q2 + value2*0.06;
    x = 0.5 + rr*cos(t*5 - q4*1.3)*q19;
    y = 0.5 + (0.06 + rr*sin(t*4 + q4))*q19;
    r = 0.15; g = 0.3; b = 1; a = 0.9;
    """))
    # rayado de guira: puntos finos rojos dispersos
    p.olas.append(Ola(samples=160, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = 0.5 + (rand(1000)*0.001 - 0.5)*0.6*q19;
    y = 0.5 + (rand(1000)*0.001 - 0.5)*0.6*q19;
    r = 1; g = 0.1; b = 0.1; a = 0.3 + 0.7*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.96, 0.93, 0.97) - 0.012;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x) + q4*0.2;
    float seg = 1.0472;
    a = a - seg*floor(a/seg);
    a = abs(a - seg*0.5);
    float2 m = 0.5 + float2(cos(a), sin(a))*r*aspect.yx;
    float3 c = tex2D(sampler_main, m).xyz + GetBlur1(m)*0.3;
    float l = saturate(dot(c, float3(0.35, 0.4, 0.25))*1.2);
    float3 az = float3(0.08, 0.18, 0.9);
    float3 ro = float3(1.0, 0.06, 0.08);
    float3 am = float3(1.0, 0.85, 0.1);
    c = lerp(lerp(az*l*2.0, ro, saturate(l*2.5 - 0.6)), am, saturate(l*2.5 - 1.5));
    c *= saturate(l*4.0);
""" + final(1.5) + "\n}"
    return p


def tunel_frenetico():
    p = nuevo("Tunel Frenetico")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    av = av + (0.03 + 0.18*q1 + 0.08*q7)*dt;
    {acota("av", 30)}
    tw = tw + (0.01 + 0.03*q2)*dt*sent;
    {acota("tw", DOSPI*10)}
    q4 = av; q11 = tw;
    zoom = 1.0;
    """
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, puntos=True, por_punto="""
    t = sample*6.2832;
    rr = 0.3 + 0.2*rand(100)*0.01;
    x = 0.5 + rr*cos(t*7 + q5)*q19*q18;
    y = 0.5 + rr*sin(t*7 + q5)*q19;
    r = 1; g = 0.9; b = 0.4; a = 0.2 + 0.8*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, 0.5 + (uv - 0.5)*0.97).xyz;
    ret = c*0.85 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d) + 0.002;
    float a = atan2(d.y, d.x)/6.2832;
    float z = 0.25/r + q4;
    float aa = a + q11*0.15 + 0.08*sin(z*1.5)*q10;
    float k = frac(floor(z*3.0)/3.0);
    float3 col = lerp(float3(1.0, 0.8, 0.05), float3(0.1, 0.22, 1.0), step(0.3, k));
    col = lerp(col, float3(1.0, 0.05, 0.08), step(0.6, k));
    float anillo = smoothstep(0.0, 0.12, frac(z*3.0))*smoothstep(1.0, 0.8, frac(z*3.0));
    float rayo = 0.55 + 0.45*sin(aa*6.2832*8.0);
    float raya = pow(abs(sin(aa*6.2832*40.0 + z*20.0 + q5)), 30.0)*(0.3 + q3);
    float3 c = col*anillo*rayo*saturate(r*2.5)*(0.6 + 0.5*q1);
    c += float3(1.0, 0.95, 0.7)*raya*saturate(r*3.0)*0.5;
    c += tex2D(sampler_main, uv).xyz*0.5;
""" + final(1.3) + "\n}"
    return p


def moire_rayado():
    p = nuevo("Moire Rayado")
    p.base.update(decay=0.85, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    ga = ga + (0.006 + 0.03*q2 + 0.02*q7)*dt*sent;
    {acota("ga", DOSPI*10)}
    q4 = ga;
    q11 = 55 + 18*q1;
    zoom = 1.0;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.08 + 0.1*q1 + value1*0.03;
    x = 0.5 + rr*cos(t)*q19;
    y = 0.5 + rr*sin(t)*q19;
    r = 1; g = 0.1; b = 0.1; a = 0.6;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, 0.5 + (uv - 0.5)*1.03).xyz;
    ret = c*0.9 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float ca = cos(q4);
    float sa = sin(q4);
    float2 r1 = float2(d.x*ca - d.y*sa, d.x*sa + d.y*ca);
    float2 r2 = float2(d.x*ca + d.y*sa, -d.x*sa + d.y*ca);
    float g1 = pow(abs(sin(r1.x*q11 + length(d)*8.0)), 6.0);
    float g2 = pow(abs(sin(length(d - float2(0.3*r2.x, 0.15*r2.y) - 0.25*float2(sin(q4*1.7), cos(q4*1.3)))*q11)), 6.0);
    float3 c = float3(1.0, 0.8, 0.05)*g1*0.55 + float3(0.1, 0.22, 1.0)*g2*0.7;
    c += float3(1.0, 0.05, 0.08)*g1*g2*1.2*(0.6 + q1);
    float raya = pow(abs(sin(d.y*260.0 + sin(d.x*30.0 + q5)*4.0)), 40.0);
    c += float3(1.0, 0.95, 0.8)*raya*(0.08 + 0.5*q3);
    c *= 0.55 + 0.45*saturate(1.2 - length(d));
    c += tex2D(sampler_main, uv).xyz*0.8;
""" + final(1.3) + "\n}"
    return p


def espirografo_veloz():
    p = nuevo("Espirografo Veloz")
    p.base.update(decay=0.9, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.3, echo_orient=1)
    p.frame = ritmo() + f"""
    fa = fa + (0.03 + 0.1*q2 + 0.06*q7)*dt*sent;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    k = int(cuenta/4) % 3;
    obj2 = if(equal(k,0), 3.5, if(equal(k,1), 5.25, 4.5));
    nk = nk + (obj2 - nk)*min(0.2*dt, 1);
    q11 = nk;
    zoom = 1.0 + 0.05*q1;
    rot = 0.04*sent;
    """
    epi = """
    t = sample*6.2832*2;
    kk = q11 + {dk};
    dd = 0.9 + 0.3*sin(q4*0.4) + 0.2*q3;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t) - dd*sin(t*kk - q4*{s});
    sc = (0.34 + 0.08*q1 + 0.02*value1)/(1 + dd);
    x = 0.5 + px*sc*q19*q18*1.3;
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g}; b = {b}; a = 0.32 + 0.25*q1;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="1", dk="0", r="1", g="0.8", b="0.05")))
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="-1.5", dk="0.75", r="0.15", g="0.3", b="1")))
    p.olas.append(Ola(samples=120, aditiva=True, grueso=True, puntos=True, por_punto="""
    t = sample*6.2832;
    rr = 0.05 + 0.4*sample;
    x = 0.5 + rr*cos(t*9 + q5)*q19*q18;
    y = 0.5 + rr*sin(t*9 + q5)*q19;
    r = 1; g = 0.06; b = 0.1; a = 0.2 + 0.8*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.93, 0.9, 0.94) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c = c - min(c.r, min(c.g, c.b))*0.5;
    c += GetBlur2(uv)*float3(0.35, 0.02, 0.04);
""" + final(1.9) + "\n}"
    return p


def plasma_tricolor():
    p = nuevo("Plasma Tricolor")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.015 + 0.05*q2)*dt*sent;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.01 + 0.2*q1 + 0.05*q7)*dt;
    {acota("fb", 30)}
    q4 = fa; q11 = fb;
    zoom = 1.0;
    """
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, 0.5 + (uv - 0.5)*0.98).xyz;
    ret = c*0.8 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float v = sin(d.x*6.0 + q4) + sin(d.y*7.0 - q4*1.3) + sin(length(d - float2(0.2*sin(q4), 0.0))*12.0 - q11*2.0)
            + sin((d.x - d.y)*5.0 + q4*0.7);
    float w = v*0.6 + q11*0.5;
    float f = frac(w);
    float k = frac(floor(w)/3.0);
    float3 col = lerp(float3(1.0, 0.8, 0.05), float3(0.1, 0.22, 1.0), step(0.3, k));
    col = lerp(col, float3(1.0, 0.05, 0.08), step(0.6, k));
    float filo = smoothstep(0.0, 0.08, f)*smoothstep(1.0, 0.9, f);
    float grano = pow(abs(sin(d.x*180.0 + v*9.0 + q5*2.0)), 24.0)*q3;
    float3 c = col*filo*(0.35 + 0.35*f + 0.4*q1) + float3(1.0, 1.0, 0.8)*grano*0.4;
    c += tex2D(sampler_main, uv).xyz*0.4;
""" + final(1.2) + "\n}"
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001; y = rand(1000)*0.001;
    r = 1; g = 1; b = 0.8; a = 0.15 + 0.6*q3;
    """))
    return p


def recursion_cuadrada():
    """Cuadrados anidados al infinito (recursion logaritmica, procedural en el comp): cada nivel
    gira un poco mas que el anterior formando una espiral cuadrada; la tambora hace correr los
    niveles hacia afuera y la torsion se invierte dos por dos."""
    p = nuevo("Recursion Cuadrada")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    ph = ph + (0.03 + 0.25*q1 + 0.1*q7)*dt;
    {acota("ph", 3)}
    gi = gi + (0.01 + 0.04*q2)*dt*sent;
    {acota("gi", DOSPI*10)}
    q11 = ph; q4 = gi;
    zoom = 1.0;
    """
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001; y = rand(1000)*0.001;
    r = 1; g = 0.95; b = 0.75; a = 0.1 + 0.6*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, 0.5 + (uv - 0.5)*0.96).xyz;
    ret = c*0.8 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float lr = log(max(length(d), 0.002));
    float an = lr*0.9*q10 + q4;
    float ca = cos(an);
    float sa = sin(an);
    float2 p = float2(d.x*ca - d.y*sa, d.x*sa + d.y*ca);
    float m = max(max(abs(p.x), abs(p.y)), 0.002);
    float lm = log(m)*3.0 - q11;
    float f = frac(lm);
    float k = frac(floor(lm)/3.0);
    float3 col = lerp(float3(1.0, 0.82, 0.05), float3(0.1, 0.22, 1.0), step(0.3, k));
    col = lerp(col, float3(1.0, 0.05, 0.08), step(0.6, k));
    float borde = pow(1.0 - f, 6.0) + 0.35*pow(f, 3.0);
    float3 c = col*borde*(0.5 + 0.6*q1 + 0.3*q7)*saturate(length(d)*6.0);
    c += tex2D(sampler_main, uv).xyz*0.6;
""" + final(1.5) + "\n}"
    return p


def remolino_de_tambora():
    p = nuevo("Remolino de Tambora")
    p.base.update(decay=0.98, wave_alpha=0.0)
    p.frame = ritmo() + """
    q11 = 0.06 + 0.06*q2;
    zoom = 1.0;
    """
    p.pixel = """
    rot = (q11 + 0.04)*q10*(1.1 - rad);
    zoom = 1.006 + 0.09*q1*(0.4 + rad) - 0.01*rad;
    dx = 0.003*sin(y*20 + q5);
    """
    p.olas.append(Ola(samples=420, aditiva=True, grueso=True, puntos=True, por_punto="""
    k = int(sample*3);
    u = sample*3 - k;
    rr = 0.03 + u*0.5;
    an = k*2.094 + u*2.5*q10 + q5*0.4 + rand(100)*0.003;
    x = 0.5 + rr*cos(an)*q19*q18;
    y = 0.5 + rr*sin(an)*q19;
    r = if(equal(k,1), 0.12, 1); g = if(equal(k,0), 0.82, if(equal(k,1), 0.25, 0.05));
    b = if(equal(k,1), 1, 0.06);
    a = 0.6 + 0.4*min(q1 + q7*0.5, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.965, 0.955, 0.97) - 0.007;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.2 + GetBlur1(uv)*0.4;
    c = c - min(c.r, min(c.g, c.b))*0.6;
""" + final(2.0) + "\n}"
    return p


def fractal_cuatro_espejos():
    p = nuevo("Fractal de Cuatro Espejos")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.01 + 0.04*q2 + 0.03*q7)*dt*sent;
    {acota("gi", DOSPI)}
    q4 = gi;
    q11 = 2.05 - 0.3*q1;
    q12 = 0.2 + 0.03*sin(time*0.7);
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.08 + 0.05*q1 + value1*0.04;
    rr = 0.13 + 0.06*q1 + 0.025*sin(t*3 + q5) + 0.02*sin(t*7 - q5*1.3) + value1*0.04;
    x = 0.5 + rr*cos(t)*q19;
    y = 0.5 + rr*sin(t)*q19;
    r = 1; g = 0.9; b = 0.5 + 0.5*q3; a = 1;
    """))
    p.warp = """shader_body
{
    float2 p = uv - 0.5;
    float ca = cos(q4);
    float sa = sin(q4);
    float2 a1 = (p - float2(q12, q12))*q11;
    float2 a2 = (p - float2(-q12, q12))*q11;
    float2 a3 = (p - float2(-q12, -q12))*q11;
    float2 a4 = (p - float2(q12, -q12))*q11;
    float2 u1 = 0.5 + float2(a1.x*ca - a1.y*sa, a1.x*sa + a1.y*ca);
    float2 u2 = 0.5 + float2(-a2.x*ca + a2.y*sa, a2.x*sa + a2.y*ca);
    float2 u3 = 0.5 + float2(a3.x*ca + a3.y*sa, -a3.x*sa + a3.y*ca);
    float2 u4 = 0.5 + float2(a4.x*ca - a4.y*sa, -a4.x*sa - a4.y*ca);
    float m1 = step(abs(u1.x - 0.5), 0.49)*step(abs(u1.y - 0.5), 0.49);
    float m2 = step(abs(u2.x - 0.5), 0.49)*step(abs(u2.y - 0.5), 0.49);
    float m3 = step(abs(u3.x - 0.5), 0.49)*step(abs(u3.y - 0.5), 0.49);
    float m4 = step(abs(u4.x - 0.5), 0.49)*step(abs(u4.y - 0.5), 0.49);
    float3 c = tex2D(sampler_main, u1).xyz*m1*float3(1.0, 0.9, 0.3);
    c = max(c, tex2D(sampler_main, u2).xyz*m2*float3(0.4, 0.6, 1.0));
    c = max(c, tex2D(sampler_main, u3).xyz*m3*float3(1.0, 0.4, 0.4));
    c = max(c, tex2D(sampler_main, u4).xyz*m4*float3(0.9, 0.85, 0.9));
    ret = c*0.997;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.6 + GetBlur1(uv)*1.2 + GetBlur2(uv)*float3(0.2, 0.3, 0.7);
""" + final(2.0) + "\n}"
    return p


PRESETS = [caleido_dos_por_dos, tunel_frenetico, moire_rayado, espirografo_veloz,
           plasma_tricolor, recursion_cuadrada, remolino_de_tambora, fractal_cuatro_espejos]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
