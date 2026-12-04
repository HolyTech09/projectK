"""Genera los presets projectK de Bossa Nova (bossa, samba-jazz, MPB suave, tropicalia tranquila).

Uso: python gen_bossa_nova.py   -> regenera todo en presets_projectK/Bossa Nova

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
remolinos, espirografos, plasma, moire, recursion). Nada figurativo: ni objetos, ni paisajes,
ni texto. El genero se nota solo en:
- la paleta: verde agua, arena, azul celeste palido y coral (tonos tibios y lavados, nunca neon);
- el caracter del movimiento: suave, sincopado, deriva elegante, curvas que se balancean sin
  prisa (nada de cortes secos ni giros bruscos);
- la respuesta al ritmo: delicada y con caida larga. El bajo (q1) hace respirar la escala y el
  brillo; los medios (q2, guitarra y voz) tuercen y balancean; los agudos (q3, shaker, platillo)
  dan un brillo fino. q6 cuenta golpes de bajo y con ella se arma el balanceo sincopado del
  tresillo 3+3+2 (el sentido de la deriva cambia en los golpes 0, 3 y 6 de cada ciclo de ocho).

Las ocho tecnicas (cada una con un aspecto distinto):
  1. Deriva Sincopada    - dos lissajous finos en espejo cuadruple con estela que se desliza de
                           lado a lado siguiendo el balanceo 3+3+2.
  2. Interferencia Tibia - moire de tres fuentes de anillos que deambulan (shader comp), franjas
                           finas verde agua / coral sobre fondo profundo.
  3. Caleido Coral       - feedback liquido (remolino per_pixel) doblado en 6 pliegues espejo con
                           centro que vaga.
  4. Espiral Serena      - espiral logaritmica procedural (log r + angulo) que se enrosca lento.
  5. Curvas de Arena     - isolineas de un plasma dibujadas en el warp: el feedback las arrastra
                           en estelas onduladas.
  6. Espirografo Lento   - dos epitrocoides no enteros con eco de video en espejo.
  7. Seda Fluida         - tres hebras sinuosas estiradas por un campo de flujo en pliegues de tela.
  8. Recursion Suave     - siete niveles de poligonos finos anidados en escala geometrica y giro
                           creciente (espiral de poligonos), repetidos hacia afuera por feedback.

Aspecto (como en gen_salsa.py): en shaders se usa (uv - 0.5)/aspect.yx (coordenadas en alturas);
en olas un circulo de radio R va con R*q19 en los dos ejes; en figuras x se escala por q8 e y por q9.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Bossa Nova")
GENERO = "Bossa Nova"
DOSPI = 6.2832

# paleta
AGUA = (0.30, 0.86, 0.74)
ARENA = (0.93, 0.80, 0.56)
CELESTE = (0.62, 0.82, 0.97)
CORAL = (1.00, 0.50, 0.42)


def h3(c):
    return f"float3({c[0]:.2f}, {c[1]:.2f}, {c[2]:.2f})"


PALETA_HLSL = f"""    float3 agua = {h3(AGUA)};
    float3 arena = {h3(ARENA)};
    float3 celeste = {h3(CELESTE)};
    float3 coral = {h3(CORAL)};"""


def ritmo(kb=0.88, km=0.92, kt=0.84, refr=0.20, umbral=1.20):
    """Bloque per_frame comun (bossa: caidas largas, respuesta delicada).

    q1 graves, q2 medios, q3 agudos (lo que pasa por encima del nivel normal, con caida),
    q6 contador de golpes de bajo (0..239), q7 envolvente del ultimo golpe contado,
    q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de ancho.
    Variables: dt (60/fps), golpe, tg.
    """
    return f"""
    dt = 60/max(fps, 15);
    eb = max(bass - max(1.05, bass_att*0.9), 0);
    em = max(mid - max(1.0, mid_att*0.9), 0);
    et = max(treb - max(1.0, treb_att*0.9), 0);
    vb = max(vb*pow({kb}, dt), min(eb*2.0, 1.1));
    vm = max(vm*pow({km}, dt), min(em*2.0, 1.1));
    vt = max(vt*pow({kt}, dt), min(et*2.0, 1.1));
    golpe = above(bass, max(1.15, bass_att*{umbral}))*above(time, tg + {refr});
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


def balanceo():
    """Balanceo sincopado del tresillo 3+3+2: el objetivo cambia de lado en los golpes 0, 3 y 6
    de cada ciclo de ocho; 'bal' lo sigue muy suave (deriva elegante, sin cortes)."""
    return """
    fase8 = cuenta % 8;
    obj = if(below(fase8, 2.5), 1, if(below(fase8, 5.5), -1, 0.4));
    bal = bal + (obj - bal)*min(0.035*dt, 1);
    """


def acota(var, periodo):
    """Corta un acumulador a un multiplo de su periodo visual (evita perdida de precision)."""
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def final(ganancia=1.4, pulso=0.45):
    """Cierre del comp: pulso de brillo con los graves y mapeo suave que no quema."""
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1 + 0.3*q7, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# --------------------------------------------------------------------------- 1
def deriva_sincopada():
    """Dos lissajous finos (verde agua y coral) en espejo de cuatro pliegues; la estela se
    desliza de lado a lado con el balanceo 3+3+2 y respira con el bajo."""
    p = nuevo("Deriva Sincopada")
    p.base.update(decay=0.93, wave_alpha=0.0)
    p.frame = ritmo() + balanceo() + f"""
    fa = fa + (0.004 + 0.025*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa; q10 = bal;
    zoom = 1.006 + 0.035*q1;
    dx = -0.004*bal;
    rot = 0.006*bal;
    """
    p.pixel = "dy = 0.002*sin(x*6 + q4);"
    # 4 olas: dos curvas, cada una con su copia espejo en x y en y
    for k, (col, fx, fy, sg) in enumerate(((AGUA, "2", "3", "1"), (CORAL, "3", "4", "-1"),
                                           (ARENA, "2", "3", "-1"), (CELESTE, "3", "4", "1"))):
        p.olas.append(Ola(samples=360, aditiva=True, grueso=False, smoothing=0.0, por_punto=f"""
    t = sample*6.2832;
    s = 0.85 + 0.3*q1;
    px = sin(t*{fx} + q4*0.6 + 0.4*q10)*(0.30 + 0.05*value1);
    py = sin(t*{fy} - q4*0.4)*0.22 + 0.04*q2*sin(t*7 + q4);
    x = 0.5 + {sg}*px*s*q18*q19*1.2;
    y = 0.5 + py*s*q19*{'1' if k < 2 else '-1'};
    r = {col[0]}; g = {col[1]}; b = {col[2]};
    a = 0.22 + 0.3*q1;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.93, 0.955, 0.95) - 0.01;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.12, 0.2, 0.18);
    c += float3(0.006, 0.02, 0.025);
""" + final(1.3) + "\n}"
    return p


# --------------------------------------------------------------------------- 2
def interferencia_tibia():
    """Moire: tres fuentes de anillos que deambulan lentas; la suma se afila en franjas finas
    verde agua / coral. El bajo comprime la longitud de onda y aviva las crestas."""
    p = nuevo("Interferencia Tibia")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + balanceo() + f"""
    ph = ph + (0.03 + 0.10*q1 + 0.03*q2)*dt;
    {acota("ph", DOSPI*10)}
    q4 = ph;
    q10 = 0.35*sin(time*0.11 + 0.3*bal); q11 = 0.22*cos(time*0.13);
    q12 = 0.35*sin(time*0.09 + 2); q13 = 0.22*cos(time*0.15 + 1 + 0.3*bal);
    q14 = 0.25*sin(time*0.07 + 4); q15 = 0.2*cos(time*0.12 + 3);
    q16 = 30 + 8*q1;
    tono = tono + (0.002 + 0.004*q3)*dt;
    {acota("tono", DOSPI)}
    q5 = tono;
    """
    p.comp = """shader_body
{
""" + PALETA_HLSL + """
    float2 p = (uv - 0.5)/aspect.yx;
    float fq = q16;
    float d1 = length(p - float2(q10, q11));
    float d2 = length(p - float2(q12, q13));
    float d3 = length(p - float2(q14, q15));
    float v = sin(d1*fq - q4) + sin(d2*fq*0.9 - q4*1.1) + sin(d3*fq*0.75 + q4*0.8);
    float m = pow(saturate(abs(v)/3.0), 2.0);
    float fino = pow(abs(sin(v*1.5708)), 16.0);
    float s = 0.5 + 0.5*sin(v*0.6 + q5 + d1*2.0);
    float3 col = lerp(agua, coral, smoothstep(0.3, 0.8, s));
    col = lerp(col, celeste, 0.3*(0.5 + 0.5*sin(d2*3.0 - q5)));
    float3 c = col*(m*0.5 + fino*0.8)*(0.5 + 0.9*q1) + arena*fino*0.35*q3;
    c += tex2D(sampler_main, uv).xyz*0.25 + float3(0.01, 0.03, 0.04);
""" + final(1.3) + "\n}"
    return p


# --------------------------------------------------------------------------- 3
def caleido_coral():
    """Feedback liquido: un remolino per_pixel suave tuerce un trazo de espectro; el comp lo
    dobla en 6 pliegues espejo cuyo centro vaga con el balanceo."""
    p = nuevo("Caleido Coral")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + balanceo() + f"""
    fa = fa + (0.005 + 0.03*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    q10 = 0.10*sin(q4*0.3) + 0.04*bal;
    q11 = 0.07*cos(q4*0.23);
    q12 = q4*0.1 + 0.15*bal;
    zoom = 1.02 + 0.04*q1;
    """
    p.pixel = """
    rot = 0.05*sin(rad*7 - q4*1.4) + 0.05*q2*cos(ang*3 + q4);
    zoom = zoom + 0.03*sin(rad*10 - q4*2)*(0.4 + q1);
    dx = 0.004*sin(y*9 + q4);
    dy = 0.004*cos(x*8 - q4*0.8);
    """
    p.olas.append(Ola(samples=300, espectro=True, aditiva=True, grueso=False, smoothing=0.4,
                      por_punto=f"""
    t = sample*6.2832;
    rr = 0.18 + 0.07*value1*(0.5 + q1) + 0.05*sin(t*3 + q4*2);
    x = 0.5 + rr*cos(t + q4)*q19*1.4;
    y = 0.5 + rr*sin(t*2 + q4)*q19;
    k = 0.5 + 0.5*sin(t*2 + q4);
    r = {CORAL[0]}*k + {AGUA[0]}*(1 - k); g = {CORAL[1]}*k + {AGUA[1]}*(1 - k); b = {CORAL[2]}*k + {AGUA[2]}*(1 - k);
    a = 0.8;
    """))
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, smoothing=0.5, por_punto=f"""
    t = sample*6.2832;
    x = 0.5 + (0.25 + 0.04*value1)*cos(t*3 - q4)*sin(t + q4*0.2)*q19*1.5;
    y = 0.5 + (0.18 + 0.04*value1)*sin(t*2 + q4*0.7)*q19;
    r = {ARENA[0]}; g = {ARENA[1]}; b = {ARENA[2]};
    a = 0.3 + 0.5*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c += (c - GetBlur1(uv))*0.06;
    ret = saturate(c*0.955 - 0.005);
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx - float2(q10, q11);
    float r = length(d);
    float a = atan2(d.y, d.x) + q12;
    float seg = 1.0472;
    float m = abs(frac(a/seg) - 0.5)*seg;
    float2 pp = float2(cos(m), sin(m))*r;
    float2 u = 0.5 + pp*aspect.yx + float2(q10, q11)*0.5;
    float3 c = tex2D(sampler_main, u).xyz + GetBlur1(u)*0.3;
    float l = saturate(dot(c, float3(0.33, 0.34, 0.33))*1.4);
    c = lerp(c, lerp(float3(0.95, 0.40, 0.34), float3(0.35, 0.90, 0.80), smoothstep(0.25, 0.7, l))*l*1.3, 0.6);
    c += float3(0.01, 0.025, 0.03);
""" + final(1.4) + "\n}"
    return p


# --------------------------------------------------------------------------- 4
def espiral_serena():
    """Espiral logaritmica procedural: bandas (log r + n*angulo) que se enroscan sin prisa; el
    bajo empuja el viaje hacia adentro y aviva el brillo, los medios tuercen los brazos."""
    p = nuevo("Espiral Serena")
    p.base.update(decay=0.6, wave_alpha=0.0)
    p.frame = ritmo() + balanceo() + f"""
    vi = vi + (0.008 + 0.05*q1)*dt;
    {acota("vi", DOSPI*10)}
    q4 = vi;
    tw = tw + (0.002 + 0.01*q2)*dt*(0.5 + 0.5*bal);
    {acota("tw", DOSPI*10)}
    q5 = tw;
    q10 = 0.06*sin(time*0.13) + 0.03*bal; q11 = 0.04*cos(time*0.11);
    """
    p.comp = """shader_body
{
""" + PALETA_HLSL + """
    float2 d = (uv - 0.5)/aspect.yx - float2(q10, q11);
    float r = length(d) + 0.0001;
    float a = atan2(d.y, d.x);
    float lr = log(r);
    float s1 = sin(lr*5.0 + a*3.0 - q4*2.0 + q5);
    float s2 = sin(lr*7.0 - a*2.0 - q4*1.4 - q5*0.7);
    float b1 = pow(abs(s1), 10.0);
    float b2 = pow(abs(s2), 14.0);
    float cerca = saturate(r*5.0);
    float k = 0.5 + 0.5*sin(lr*1.5 - q4*0.5);
    float3 col = lerp(agua, celeste, k)*b1 + lerp(coral, arena, k)*b2*0.8;
    float3 c = col*cerca*(0.55 + 0.7*q1) + arena*b1*b2*q3*0.6;
    c += tex2D(sampler_main, uv).xyz*0.3 + float3(0.01, 0.02, 0.03);
""" + final(1.3) + "\n}"
    return p


# --------------------------------------------------------------------------- 5
def curvas_de_arena():
    """Isolineas de un plasma lento dibujadas en el warp; el feedback (giro per_pixel ondulado)
    las arrastra en estelas que se balancean. Arena / verde agua / coral."""
    p = nuevo("Curvas de Arena")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + balanceo() + f"""
    f = f + (0.004 + 0.02*q1 + 0.008*q2)*dt;
    {acota("f", DOSPI*10)}
    q4 = f;
    q5 = 3.0 + 0.6*q1;
    q10 = bal;
    zoom = 1.008 + 0.02*q1;
    """
    p.pixel = """
    rot = 0.018*sin(rad*5 - q4*0.9) + 0.012*q10*sin(ang*2 + q4*0.5);
    zoom = zoom + 0.006*sin(ang*3 + q4*0.7);
    """
    p.warp = """shader_body
{
""" + PALETA_HLSL + """
    float3 viejo = tex2D(sampler_main, uv).xyz*0.9 - 0.006;
    float2 p = (uv - 0.5)/aspect.yx*3.0;
    float v = sin(p.x*1.5 + q4) + sin(p.y*2.0 - q4*0.7)
            + sin((p.x + p.y)*1.2 + q4*0.5) + sin(length(p - float2(sin(q4*0.3), cos(q4*0.4)))*2.3 - q4);
    float k = v*q5;
    float lin = pow(abs(sin(k)), 24.0);
    float lin2 = pow(abs(sin(k*0.5 + 0.8)), 28.0);
    float s = 0.5 + 0.5*sin(v*0.7 + q4*0.3);
    float3 pal = lerp(arena, agua, s);
    float3 col = pal*lin*(0.35 + 0.5*q1) + coral*lin2*(0.2 + 0.4*q3);
    ret = max(viejo, col);
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.3;
    c += float3(0.01, 0.02, 0.03);
""" + final(1.4) + "\n}"
    return p


# --------------------------------------------------------------------------- 6
def espirografo_lento():
    """Dos epitrocoides con razon no entera (nunca se cierran) en coral y celeste, con eco de
    video volteado para simetria doble; el numero de lazos cambia cada ocho golpes."""
    p = nuevo("Espirografo Lento")
    p.base.update(decay=0.95, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.35, echo_orient=1)
    p.frame = ritmo() + balanceo() + f"""
    kk = int(cuenta/8) % 3;
    objk = if(equal(kk, 0), 3, if(equal(kk, 1), 5, 4));
    nk = nk + (objk - nk)*min(0.03*dt, 1);
    q10 = nk;
    fa = fa + (0.005 + 0.03*q2)*dt*(0.3 + 0.7*bal);
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 1.0 + 0.025*q1;
    rot = 0.004*bal;
    """
    p.pixel = "zoom = zoom - 0.012*rad;"
    epi = """
    t = sample*6.2832*2;
    kk = q10 + {dk};
    dd = 0.7 + 0.25*sin(q4*0.3) + 0.2*q3;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t) - dd*sin(t*kk - q4*{s});
    sc = (0.36 + 0.06*q1 + 0.02*value1)/(1 + dd);
    x = 0.5 + (0.08*sin(q4*{fx}) + px*sc*1.6*q18)*q19;
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g}; b = {b}; a = 0.28 + 0.25*q1;
    """
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="1", dk="0.5", fx="0.7",
                                           r=CORAL[0], g=CORAL[1], b=CORAL[2])))
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="-1", dk="1.25", fx="-0.9",
                                           r=AGUA[0], g=AGUA[1], b=AGUA[2])))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.965, 0.955, 0.95) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.15;
    c += float3(0.008, 0.018, 0.025);
""" + final(1.2) + "\n}"
    return p


# --------------------------------------------------------------------------- 7
def seda_fluida():
    """Seda: tres hebras sinuosas que cruzan todo el ancho se sueltan en un campo de flujo
    ondulado; el feedback las estira en pliegues de tela luminosa que se mecen con el balanceo.
    El bajo acelera el arrastre y abre las hebras, los agudos encienden un brillo fino."""
    p = nuevo("Seda Fluida")
    p.base.update(decay=0.98, wave_alpha=0.0)
    p.frame = ritmo() + balanceo() + f"""
    fl = fl + (0.003 + 0.015*q2 + 0.01*q1)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q5 = 0.004 + 0.006*q1 + 0.002*q2;
    q10 = bal;
    zoom = 1.0;
    """
    p.pixel = """
    a1 = x*4.0 + q4;
    b1 = y*3.0 - q4*0.6 + 0.8*sin(x*2.2 + q4*0.4);
    dx = q5*(sin(a1)*cos(b1) + 0.5*q10);
    dy = q5*(-cos(a1)*sin(b1)*1.4 + 0.5*sin(x*6 - q4));
    """
    for k, (col, fy, fa) in enumerate(((AGUA, "0.3", "1.0"), (CORAL, "0.5", "1.6"), (ARENA, "0.7", "2.3"))):
        p.olas.append(Ola(samples=300, aditiva=True, grueso=False, smoothing=0.3, por_punto=f"""
    t = sample;
    x = -0.05 + t*1.1;
    y = {fy} + 0.12*sin(t*6.0 + q4*{fa}) + 0.05*sin(t*15 - q4*2)*(0.4 + q2) + 0.03*value1*(0.5 + q1);
    r = {col[0]}; g = {col[1]}; b = {col[2]};
    a = 0.35 + 0.35*min(q1 + 0.5*q3, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.975, 0.982, 0.982) - 0.004;
}"""
    p.comp = """shader_body
{
""" + PALETA_HLSL + """
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = saturate(dot(c, float3(0.33, 0.34, 0.33))*1.4);
    c = lerp(c, celeste*l, 0.2) + GetBlur1(uv)*float3(0.12, 0.18, 0.18) + float3(0.006, 0.015, 0.022);
""" + final(1.4) + "\n}"
    return p


# --------------------------------------------------------------------------- 8
def recursion_suave():
    """Recursion de poligonos: siete pentagonos (y siete cuadrados) de contorno fino anidados en
    escala geometrica, cada nivel girado un poco mas que el anterior (espiral de poligonos); el
    feedback con zoom > 1 los repite hacia afuera. El bajo separa los niveles, los medios tuercen
    el desfase entre ellos y el tono deriva de un nivel al siguiente."""
    p = nuevo("Recursion Suave")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + balanceo() + f"""
    gi = gi + (0.003 + 0.02*q2)*dt*(0.4 + 0.6*bal);
    {acota("gi", DOSPI*10)}
    q4 = gi; q10 = bal;
    q11 = 0.13 + 0.05*sin(gi*0.7) + 0.06*q2;
    q12 = 1.38 + 0.12*q1;
    zoom = 1.012 + 0.03*q1;
    rot = 0.004*bal;
    """
    poli = """
    n = {n};
    lv = int(sample*7);
    u = sample*7 - lv;
    sc = 0.035*pow(q12, lv)*(1 + 0.08*q1);
    tw = {sg}*(q4 + lv*q11);
    lado = int(u*n);
    f = u*n - lado;
    a0 = tw + lado*6.2832/n;
    a1 = a0 + 6.2832/n;
    px = cos(a0)*(1 - f) + cos(a1)*f;
    py = sin(a0)*(1 - f) + sin(a1)*f;
    x = 0.5 + px*sc*q19;
    y = 0.5 + py*sc*q19;
    k = 0.5 + 0.5*sin(lv*0.9 + q4*0.5);
    r = {c1[0]}*k + {c2[0]}*(1 - k); g = {c1[1]}*k + {c2[1]}*(1 - k); b = {c1[2]}*k + {c2[2]}*(1 - k);
    a = (0.28 + 0.35*min(q1 + 0.3*q7, 1))*below(f, 0.999)*above(f, 0.001);
    """
    p.olas.append(Ola(samples=700, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=poli.format(n=5, sg=1, c1=CORAL, c2=AGUA)))
    p.olas.append(Ola(samples=560, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=poli.format(n=4, sg=-1, c1=CELESTE, c2=ARENA)))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = lerp(c, c.gbr, 0.02)*float3(0.92, 0.9, 0.9) - 0.01;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.25;
    c += float3(0.008, 0.02, 0.028);
""" + final(1.4) + "\n}"
    return p


PRESETS = [deriva_sincopada, interferencia_tibia, caleido_coral, espiral_serena,
           curvas_de_arena, espirografo_lento, seda_fluida, recursion_suave]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
