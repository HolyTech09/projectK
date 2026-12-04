"""Genera los presets projectK de Power Metal (power metal, speed metal melodico, metal sinfonico).

Uso: python gen_power_metal.py   -> regenera todo en presets_projectK/Power Metal

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
remolinos, espirografos, plasma, moire, recursion). Nada figurativo: ni objetos, ni paisajes,
ni simbolos, ni texto. El genero se nota solo en:
- la paleta: azul real profundo, plata fria y dorado brillante (nunca blanco a pantalla llena);
- el caracter del movimiento: epico, brillante, siempre empujando hacia afuera / hacia arriba;
- la respuesta al ritmo: el galope del doble bombo (golpes muy seguidos, caidas cortisimas y
  refractario breve) marca el pulso fino, y los crescendos heroicos (energia sostenida que sube
  durante varios segundos, q12) abren la escala, aceleran el viaje y encienden el dorado.

Sincronia comun (ver ritmo()):
- q1 graves (caida corta: cada golpe del doble bombo se ve), q2 medios (giro/torsion),
  q3 agudos (destellos finos), q6 cuenta de golpes (0..239), q7 envolvente del ultimo golpe,
- q12 crescendo (0..1, sube lento cuando la energia se sostiene por encima de su promedio
  largo y baja lento), q13 densidad del galope (golpes por segundo recientes, 0..1),
- q5 fase que avanza con la energia (acotada), q8/q9 aspecto de figuras, q19 aspecto de olas,
  q18 factor de ancho.

Las 8 tecnicas:
  1. Galope Infinito      - tunel de feedback: cada golpe del bombo siembra un anillo (plata u
                            oro alternado) que el zoom per_pixel empuja hacia afuera.
  2. Ascenso Heroico      - Rorschach de 4 pliegues: dos lissajous que suben con el feedback
                            (dy negativo) y se reflejan en ambos ejes.
  3. Caleido Real         - feedback liquido (remolino per_pixel) doblado en 6 u 8 pliegues espejo
                            en el comp; el crescendo cambia los pliegues.
  4. Plasma de Acero      - plasma procedural con rampa metalica azul -> plata -> oro y brillos
                            especulares finos que siguen al bajo.
  5. Espirografo Dorado   - dos hipotrocoides no enteros (oro y plata) con eco de video espejo.
  6. Moire Galopante      - interferencia de tres rejillas lineales que giran; cada golpe corre la fase.
  7. Torbellino de Plata  - chispas sembradas al azar en un campo de dos vortices opuestos.
  8. Fractal Epico        - recursion tipo curva dragon: dos mapas giro+escala en el warp; el
                            crescendo abre el angulo y el bombo enciende la semilla.

Aspecto: en olas un circulo de radio R va con R*q19 en los dos ejes; en shaders se usa
asp = texsize.x/texsize.y.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402,F401

CARPETA = os.path.join(RAIZ, "presets_projectK", "Power Metal")
GENERO = "Power Metal"
DOSPI = 6.2832


def ritmo(kb=0.70, km=0.84, kt=0.70, refr=0.075, umbral=1.18):
    """Bloque per_frame comun (power metal: doble bombo rapido -> caidas cortas y refractario
    breve; crescendo lento en q12). Variables: dt (60/fps), golpe, tg, cuenta."""
    return f"""
    dt = 60/max(fps, 15);
    eb = max(bass - max(1.08, bass_att*0.9), 0);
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
    en = (bass_att + mid_att + treb_att)/3;
    lento = if(below(lento, 0.01), max(en, 0.5), lento + (en - lento)*0.12/max(fps, 15));
    obj = min(max((en/max(lento, 0.2) - 0.92)*4, 0), 1);
    cres = cres + (obj - cres)*min(0.012*dt, 1);
    dens = dens*pow(0.985, dt) + golpe*0.06;
    fase = fase + (0.01 + 0.03*vb + 0.01*vm + 0.02*cres)*dt;
    fase = fase - int(fase/{DOSPI*20})*{DOSPI*20};
    q1 = vb; q2 = vm; q3 = vt;
    q5 = fase;
    q6 = cuenta; q7 = vg;
    q12 = cres; q13 = min(dens, 1);
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


def acota(var, periodo):
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def final(ganancia=1.4, pulso=0.2):
    """Cierre del comp: pulso de brillo con los graves y mapeo suave que no quema."""
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0) + 0.12*q12;
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def galope_infinito():
    """Tunel de feedback: un anillo nace en el centro con cada golpe (alterna plata/oro) y el
    zoom lo empuja hacia afuera; el galope deja anillos apretados, el crescendo acelera el viaje."""
    p = nuevo("Galope Infinito")
    p.base.update(decay=0.96, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    q10 = cuenta % 2;
    gi = gi + (0.004 + 0.02*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.03 + 0.05*q1 + 0.03*q12 + 0.02*rad;
    rot = 0.02*sin(q4) + 0.03*q2*(0.6 - rad);
    """
    p.olas.append(Ola(samples=360, aditiva=True, grueso=True, smoothing=0.2, por_punto="""
    t = sample*6.2832;
    rr = 0.05 + 0.03*q7 + value1*0.015;
    x = 0.5 + rr*cos(t + q4)*q19*q18;
    y = 0.5 + rr*sin(t + q4)*q19;
    r = if(q10, 1.0, 0.8); g = if(q10, 0.78, 0.84); b = if(q10, 0.3, 0.95);
    a = 0.25 + 0.75*q7;
    """))
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, smoothing=0.5, por_punto="""
    t = sample*6.2832;
    rr = 0.12 + 0.03*sin(t*6 + q5) + value2*0.04;
    x = 0.5 + rr*cos(t - q4*1.5)*q19*q18;
    y = 0.5 + rr*sin(t - q4*1.5)*q19;
    r = 0.15; g = 0.3; b = 1; a = 0.35 + 0.4*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.93, 0.95, 0.99) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.3, 0.35, 0.6) + GetBlur2(uv)*float3(0.05, 0.08, 0.25);
    c += float3(0.0, 0.01, 0.04);
""" + final(1.4) + "\n}"
    return p


def ascenso_heroico():
    """Rorschach en cuatro pliegues: dos lissajous finos (oro y plata) suben con el feedback y se
    reflejan en ambos ejes; los medios los retuercen y el crescendo acelera el ascenso."""
    p = nuevo("Ascenso Heroico")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    tor = tor + (0.008 + 0.05*q2)*dt;
    {acota("tor", DOSPI*10)}
    q4 = tor;
    zoom = 1.01 + 0.04*q1;
    """
    p.pixel = """
    dy = -0.006 - 0.008*q1 - 0.006*q12;
    dx = 0.012*sin(y*10 + q4)*(x - 0.5);
    """
    curva = """
    t = sample*6.2832;
    u = sin(t*{a} + q4)*cos(t - q5*0.5);
    w = cos(t*{b} - q4*0.7) + 0.25*sin(t*7 + q5);
    s = 0.8 + 0.3*q1 + 0.05*value1;
    x = 0.5 + u*{ex}*q18*s*q19;
    y = 0.45 + w*{ey}*s*q19;
    r = {r}; g = {g}; b = {bb}; a = 0.75 + 0.25*q3;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto=curva.format(a="3", b="2", ex="0.6", ey="0.3",
                                             r="1", g="0.75", bb="0.25")))
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto=curva.format(a="2", b="5", ex="0.5", ey="0.35",
                                             r="0.75", g="0.82", bb="1")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.9, 0.93, 0.985) - 0.02;
}"""
    p.comp = """shader_body
{
    float2 m = float2(0.5 - abs(uv.x - 0.5), 0.5 - abs(uv.y - 0.5));
    float3 c = tex2D(sampler_main, m).xyz;
    c += GetBlur1(m)*float3(0.2, 0.3, 0.7) + GetBlur2(m)*float3(0.04, 0.06, 0.2);
""" + final(1.3) + "\n}"
    return p


def caleido_real():
    """Feedback liquido (remolino per_pixel) que tuerce una ola de espectro; el comp lo dobla en
    6 pliegues (8 cuando el crescendo sube) con centro que deambula."""
    p = nuevo("Caleido Real")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + """
    q10 = if(above(q12, 0.5), 8, 6);
    q11 = 0.1*sin(q5*0.31);
    q14 = 0.07*cos(q5*0.27);
    q15 = q5*0.12;
    zoom = 1.025 + 0.05*q1;
    """
    p.pixel = """
    rot = 0.07*sin(rad*8 - time*1.5) + 0.06*q2*cos(ang*3 + time);
    zoom = zoom + 0.04*sin(rad*12 - time*2.5)*(0.4 + q1);
    """
    p.olas.append(Ola(samples=300, espectro=True, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto="""
    t = sample*6.2832;
    rr = 0.18 + 0.07*value1*(0.5 + q1) + 0.05*sin(t*3 + q5*2);
    x = 0.5 + rr*cos(t + q5)*q19*1.3;
    y = 0.5 + rr*sin(t*2 + q5)*q19;
    k = sample*3 - int(sample*3);
    r = 0.2 + 0.8*above(k, 0.5); g = 0.35 + 0.45*above(k, 0.5); b = 1 - 0.7*above(k, 0.5);
    a = 0.85;
    """))
    p.olas.append(Ola(samples=160, aditiva=True, grueso=False, puntos=True, por_punto="""
    t = sample*6.2832;
    x = 0.5 + 0.3*cos(t*5 + q5)*sin(t)*q19*1.5;
    y = 0.5 + 0.25*sin(t*3 - q5)*q19;
    r = 0.85; g = 0.88; b = 1; a = 0.2 + 0.8*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    c += (c - GetBlur1(uv))*0.08;
    ret = saturate(c*float3(0.95, 0.955, 0.975) - 0.005);
}"""
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 d = uv - 0.5 - float2(q11, q14);
    d.x *= asp;
    float r = length(d);
    float a = atan2(d.y, d.x) + q15;
    float seg = 6.28318/q10;
    float m = abs(frac(a/seg) - 0.5)*seg;
    float2 p = float2(cos(m), sin(m))*r;
    p.x /= asp;
    float2 u = 0.5 + p + float2(q11, q14)*0.5;
    float3 c = tex2D(sampler_main, u).xyz + GetBlur1(u)*float3(0.2, 0.25, 0.5);
""" + final(1.4) + "\n}"
    return p


def plasma_de_acero():
    """Plasma procedural: suma de senos cruzados con rampa metalica azul real -> plata -> oro;
    brillos especulares finos en las crestas que laten con el bombo y chispean con los agudos."""
    p = nuevo("Plasma de Acero")
    p.base.update(decay=0.8, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.01 + 0.04*q2)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.015 + 0.12*q1 + 0.03*q12)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q10 = fb;
    zoom = 1.0 + 0.02*q1;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=False, por_punto="""
    t = sample*6.2832;
    x = 0.5 + 0.4*sin(t*3 + q4)*q19*1.7;
    y = 0.5 + (0.3*sin(t*2 - q4) + value1*0.06)*q19;
    r = 0.8; g = 0.85; b = 1; a = 0.2 + 0.5*q3;
    """))
    p.warp = """shader_body
{
    float2 d = uv - 0.5;
    float3 c = tex2D(sampler_main, 0.5 + d*0.98).xyz;
    ret = c*0.9 - 0.01;
}"""
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 d = (uv - 0.5)*float2(asp, 1.0);
    float v = sin(d.x*5.0 + q4) + sin(d.y*7.0 - q4*0.7) + sin(length(d)*11.0 - q10*2.0)
            + sin((d.x - d.y)*4.0 + q4*1.2);
    float s = 0.5 + 0.5*sin(v*1.4);
    float3 azul = float3(0.05, 0.12, 0.6);
    float3 plata = float3(0.62, 0.66, 0.78);
    float3 oro = float3(0.95, 0.7, 0.2);
    float3 pal = lerp(azul, plata, saturate(s*1.6));
    pal = lerp(pal, oro, saturate(s*2.5 - 1.6)*(0.5 + 0.5*q12));
    float brillo = pow(abs(sin(v*2.0)), 14.0);
    float3 c = pal*(0.25 + 0.25*q1) + float3(0.85, 0.85, 1.0)*brillo*(0.15 + 0.4*q1 + 0.35*q3);
    c += tex2D(sampler_main, uv).xyz*0.6;
""" + final(1.3) + "\n}"
    return p


def espirografo_dorado():
    """Dos hipotrocoides de razon no entera (oro y plata) que cruzan el centro; eco de video
    en espejo vertical, estelas giratorias. El galope late el radio, los medios giran la fase."""
    p = nuevo("Espirografo Dorado")
    p.base.update(decay=0.93, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.35, echo_orient=1)
    p.frame = ritmo() + f"""
    fa = fa + (0.01 + 0.05*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    q10 = 3.6 + 1.4*sin(time*0.05) + 0.5*q12;
    zoom = 1.0 + 0.04*q1;
    rot = 0.01 + 0.03*q2;
    """
    p.pixel = "zoom = zoom - 0.015*rad;"
    epi = """
    t = sample*6.2832*{v} + q4*{s};
    k = q10 + {dk};
    d = (k - 1)*1.2;
    sc = (0.3 + 0.07*q1 + 0.02*value1)*k/(k - 1 + d);
    px = sc*((k-1)/k*cos(t) + d/k*cos((k-1)*t));
    py = sc*((k-1)/k*sin(t) - d/k*sin((k-1)*t));
    x = 0.5 + px*q19*1.6*q18;
    y = 0.5 + py*q19;
    r = {r}; g = {g}; b = {b}; a = 0.1 + 0.2*q1;
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(v="7", s="0.4", dk="0", r="1", g="0.76", b="0.22")))
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(v="9", s="-0.6", dk="0.7", r="0.2", g="0.4", b="1")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.9, 0.91, 0.96) - 0.012;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.25 + GetBlur3(uv)*float3(0.05, 0.08, 0.3);
    c += float3(0.0, 0.01, 0.035);
""" + final(1.2) + "\n}"
    return p


def moire_galopante():
    """Interferencia de tres rejillas lineales que giran a distinto ritmo; cada golpe del bombo
    corre la fase (el galope se ve como un tren de saltos) y los agudos afilan las franjas."""
    p = nuevo("Moire Galopante")
    p.base.update(decay=0.5, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    ph = ph + (0.6 + 3.0*q1 + 1.0*q12)/max(fps, 15) + golpe*0.5;
    {acota("ph", DOSPI*10)}
    gi = gi + (0.002 + 0.01*q2)*dt;
    {acota("gi", DOSPI)}
    q4 = ph; q10 = gi;
    q11 = 22 + 8*q1;
    """
    p.comp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 p = (uv - 0.5)*float2(asp, 1.0);
    float fq = q11*clamp(texsize.y/600.0, 0.5, 1.0);
    float a1 = q10;
    float a2 = q10*-1.3 + 1.05;
    float a3 = q10*0.7 + 2.1;
    float v1 = sin(dot(p, float2(cos(a1), sin(a1)))*fq - q4);
    float v2 = sin(dot(p, float2(cos(a2), sin(a2)))*fq*1.07 + q4*0.8);
    float v3 = sin(dot(p, float2(cos(a3), sin(a3)))*fq*0.93 - q4*0.6);
    float v = v1 + v2 + v3;
    float m = pow(saturate(abs(v)/3.0), 2.0);
    float fino = pow(abs(sin(v*1.5708)), 20.0);
    float3 azul = float3(0.1, 0.22, 0.95);
    float3 plata = float3(0.75, 0.8, 0.95);
    float3 oro = float3(1.0, 0.75, 0.25);
    float3 col = lerp(azul, plata, saturate(m*1.5));
    float3 c = col*m*(0.5 + 0.5*q1) + oro*fino*(0.2 + 0.5*q3 + 0.3*q12);
    c += tex2D(sampler_main, uv).xyz*0.3;
""" + final(1.5) + "\n}"
    return p


def torbellino_de_plata():
    """Chispas plateadas sembradas al azar en todo el cuadro; dos vortices opuestos que deambulan
    las enroscan en espirales. El bombo aprieta los remolinos, los agudos las vuelven doradas."""
    p = nuevo("Torbellino de Plata")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.004 + 0.015*q2)*dt;
    {acota("orb", DOSPI)}
    q10 = 0.5 + 0.2*cos(orb)*q8;          q11 = 0.5 + 0.15*sin(orb*1.3)*q9;
    q14 = 0.5 - 0.2*cos(orb)*q8;          q15 = 0.5 - 0.15*sin(orb*1.3)*q9;
    q16 = 0.006 + 0.008*q1 + 0.004*q12;
    zoom = 1.0;
    """
    p.pixel = """
    ax = x - q10; ay = y - q11; d1 = ax*ax + ay*ay + 0.008;
    bx = x - q14; by = y - q15; d2 = bx*bx + by*by + 0.008;
    dx = q16*(-ay/d1 + by/d2);
    dy = q16*(ax/d1 - bx/d2);
    zoom = 1.002 + 0.02*q1;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=True, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    k = rand(3);
    r = if(k, 0.75, 0.2) + 0.25*q3; g = if(k, 0.8, 0.35) + 0.1*q3; b = 1 - 0.6*q3*equal(k, 2);
    a = 0.6 + 0.4*min(q1, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.975, 0.978, 0.985) - 0.005;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.4 + GetBlur1(uv)*float3(0.25, 0.3, 0.6);
    c += float3(0.0, 0.01, 0.04);
""" + final(1.8) + "\n}"
    return p


def fractal_epico():
    """Recursion tipo curva dragon en el warp: cada cuadro la imagen se reemplaza por dos copias
    suyas giradas y escaladas (~1/raiz 2); el angulo respira con los medios y el crescendo, y la
    semilla (una ola corta) se enciende con el bombo. Azul a un lado, oro al otro."""
    p = nuevo("Fractal Epico")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.003 + 0.02*q2)*dt;
    {acota("gi", DOSPI)}
    q4 = 0.785 + 0.18*sin(gi) + 0.1*q12;
    q10 = 1.3 - 0.1*q1;
    q11 = 0.3 + 0.04*sin(time*0.13);
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=240, aditiva=True, grueso=True, smoothing=0.2, por_punto="""
    t = sample*6.2832;
    rr = 0.08 + 0.05*q1 + value1*0.03;
    x = 0.5 + rr*cos(t*2 + q5)*q19*2*q18;
    y = 0.5 + rr*sin(t*3)*q19*2;
    r = 1; g = 0.85; b = 0.55 + 0.4*q3; a = 0.6 + 0.4*q7;
    """))
    p.warp = """shader_body
{
    float asp = texsize.x/texsize.y;
    float2 p = (uv - 0.5)*float2(asp, 1.0);
    float ca = cos(q4);
    float sa = sin(q4);
    float2 d1 = (p - float2(-q11, 0.0))*q10;
    float2 d2 = (p - float2(q11, 0.0))*q10;
    float2 r1 = float2(d1.x*ca - d1.y*sa, d1.x*sa + d1.y*ca);
    float2 r2 = float2(-d2.x*ca + d2.y*sa, -d2.x*sa - d2.y*ca);
    float2 u1 = 0.5 + r1/float2(asp, 1.0);
    float2 u2 = 0.5 + r2/float2(asp, 1.0);
    float m1 = step(abs(u1.x - 0.5), 0.49)*step(abs(u1.y - 0.5), 0.49);
    float m2 = step(abs(u2.x - 0.5), 0.49)*step(abs(u2.y - 0.5), 0.49);
    float3 c = tex2D(sampler_main, u1).xyz*m1*float3(0.7, 0.8, 1.0);
    c = max(c, tex2D(sampler_main, u2).xyz*m2*float3(1.0, 0.88, 0.6));
    ret = c*0.995 - 0.002;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.2 + GetBlur1(uv)*0.8 + GetBlur2(uv)*float3(0.1, 0.15, 0.45);
    c += float3(0.0, 0.01, 0.05);
""" + final(1.6) + "\n}"
    return p


PRESETS = [galope_infinito, ascenso_heroico, caleido_real, plasma_de_acero,
           espirografo_dorado, moire_galopante, torbellino_de_plata, fractal_epico]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
