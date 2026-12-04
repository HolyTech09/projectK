"""Genera los presets projectK de Emo (emo, screamo, midwest emo, post-hardcore melodico).

Uso: python gen_emo.py   -> regenera todo en presets_projectK/Emo

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
caleidoscopio, espirografos, plasma, moire, tuneles, recursion). Nada figurativo: ni objetos, ni
paisajes, ni texto, ni simbolos. El genero se nota solo en:
- la paleta: negro de fondo, rosa, morado y rojo (nada de blanco puro ni colores calidos claros);
- el caracter del movimiento: emotivo, con inercia lenta y caidas largas en las partes tristes;
- la alternancia calma-explosion: q12 es la ACTIVIDAD sostenida (bateria + guitarras) y q13 la
  EXPLOSION (sube de golpe cuando entra el coro gritado y se apaga despacio). q14 = max(q12, q13)
  es la intensidad general: en calma los trazos son finos, enteros y lentos; en la explosion se
  rompen en pedazos, se desplazan y se encienden en rojo.
Capas de sincronia (caidas normalizadas por fps):
- graves (q1)   -> pulso de escala/zoom y brillo;
- medios (q2)   -> giro y torsion de las curvas;
- agudos (q3)   -> chispas y detalle fino;
- q6 cuenta golpes de bajo, q7 envolvente del ultimo golpe contado.

Las 8 tecnicas:
  1. Hilos Rotos         - hilos finos paralelos que ondulan y se cortan en guiones con la
                           explosion; el feedback los derrite hacia abajo con un vaiven lateral.
  2. Astillas Rosas      - feedback de una curva de lissajous visto a traves de un cristal
                           partido en esquirlas (sectores x anillos) que se desplazan con el golpe.
  3. Tunel de Insomnio   - tunel procedural (1/r) de anillos finos con huecos angulares que se
                           abren con la intensidad.
  4. Caleido Negro       - remolino de feedback per_pixel doblado en caleidoscopio de 6 pliegues,
                           rampa negro -> rojo -> rosa.
  5. Moire Lento         - dos familias de anillos concentricos de centros que orbitan; su
                           interferencia forma franjas de moire que respiran con el bajo.
  6. Recursion Vacia     - cuadrados huecos anidados al infinito en escala logaritmica, con
                           torsion por nivel; fluyen con el bajo y se rompen en la explosion.
  7. Espirografo Roto    - hipotrocoides no enteros con huecos que se multiplican en la explosion,
                           con eco de video volteado.
  8. Plasma Herido       - plasma de dominio deformado con isolineas finas; en calma morado
                           apagado, en la explosion las bandas se encienden en rojo.

Aspecto (igual que en Salsa): en shaders (uv - 0.5)/aspect.yx (coordenadas en alturas); en olas
un circulo de radio R va con R*q19 en los dos ejes; q18 estira en x para el formato ancho.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Emo")
GENERO = "Emo"
DOSPI = 6.2832


def ritmo(kb=0.84, km=0.88, kt=0.76, refr=0.16, umbral=1.22):
    """Bloque per_frame comun (emo: caidas algo largas, contraste calma/explosion).

    q1 graves, q2 medios, q3 agudos (lo que pasa por encima del nivel normal, con caida),
    q6 contador de golpes (0..239), q7 envolvente del ultimo golpe, q12 actividad sostenida,
    q13 explosion, q14 intensidad = max(q12, q13), q8/q9 aspecto de figuras, q19 aspecto de
    olas, q18 factor de ancho. Variables: dt (60/fps), golpe.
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
    act = act + (min(vb*1.4 + vm*0.6, 1) - act)*min(0.02*dt, 1);
    lento = if(below(lento, 0.01), max(bass_att, 0.5), lento + (bass_att - lento)*min(0.004*dt, 1));
    expl = above(bass_att, lento*1.25)*above(time, tex + 3);
    tex = if(expl, time, tex);
    vx = max(vx*pow(0.988, dt), expl);
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg;
    q12 = act; q13 = vx;
    q14 = min(max(act, vx), 1);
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
def hilos_rotos():
    """Hilos finos paralelos a todo lo ancho que ondulan; en calma son continuos y en la
    explosion se cortan en guiones. El feedback los derrite hacia abajo con un vaiven."""
    p = nuevo("Hilos Rotos")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    ph = ph + (0.006 + 0.03*q2)*dt;
    {acota("ph", DOSPI*20)}
    q4 = ph;
    zoom = 1.0;
    """
    p.pixel = """
    dy = 0.0025 + 0.004*q14 + 0.003*q1;
    dx = 0.003*sin(y*9 + q4)*(0.5 + q2);
    """
    hilo = """
    k = int(sample*3);
    u = sample*3 - k;
    y = 0.5 + (k - 1)*0.15 + {off} + 0.05*sin(u*6 + q4*{s} + k*2) + value1*0.05*(0.6 + q14);
    x = u;
    corte = above(sin(u*(38 + k*9) + q4*4*{s} + k*1.7), -1.05 + 1.25*q14);
    r = {r}; g = {g} + 0.2*q3; b = {b};
    a = (0.55 + 0.45*min(q1, 1))*corte*above(u, 0.01)*below(u, 0.985);
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.2,
                      por_punto=hilo.format(off="0.0", s="1", r="1", g="0.25", b="0.6")))
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.2,
                      por_punto=hilo.format(off="0.07", s="-1", r="0.6", g="0.15", b="1")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.975, 0.9, 0.97) - 0.009;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.35, 0.08, 0.4);
    c += float3(0.03, 0.0, 0.03)*(1.0 - abs(uv.y - 0.5)*2.0);
""" + final(1.4) + "\n}"
    return p


def astillas_rosas():
    """Feedback de una curva de lissajous visto a traves de un cristal partido en esquirlas
    (8 sectores x anillos); cada esquirla se desplaza un poco mas en la explosion."""
    p = nuevo("Astillas Rosas")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    ph = ph + (0.008 + 0.04*q2)*dt;
    {acota("ph", DOSPI*20)}
    q4 = ph;
    q5 = 0.008 + 0.06*q14 + 0.03*q1;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.012 + 0.03*q1;
    rot = 0.006 + 0.02*q2;
    """
    p.olas.append(Ola(samples=400, aditiva=True, grueso=True, smoothing=0.3, por_punto="""
    t = sample*6.2832;
    s = 0.32 + 0.08*q1 + value1*0.04;
    x = 0.5 + s*sin(t*3 + q4)*q19*1.3*q18;
    y = 0.5 + s*sin(t*2 - q4*0.7)*q19;
    r = 1; g = 0.3 + 0.3*q3; b = 0.7; a = 0.7;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.86, 0.96) - 0.012;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x);
    float fa = a*1.2732 + 4.0;
    float s = floor(fa);
    float k = floor(r*5.0 + 0.3*sin(s*1.7));
    float h = frac(sin(s*12.9898 + k*78.233)*43758.5453);
    float2 off = float2(cos(h*6.2832), sin(h*6.2832))*q5;
    float3 c = tex2D(sampler_main, uv + off).xyz;
    c += GetBlur1(uv + off)*float3(0.3, 0.05, 0.35);
    float ea = abs(frac(fa)*2.0 - 1.0);
    float er = abs(frac(r*5.0 + 0.3*sin(s*1.7))*2.0 - 1.0);
    float borde = max(smoothstep(0.93, 1.0, ea), smoothstep(0.9, 1.0, er));
    c += float3(0.8, 0.15, 0.45)*borde*(0.15 + 0.5*q3 + 0.3*q14);
    c += float3(0.03, 0.0, 0.04);
""" + final(1.35) + "\n}"
    return p


def tunel_de_insomnio():
    """Tunel procedural: anillos finos en profundidad (1/r) que avanzan con el bajo, con huecos
    angulares que se abren con la intensidad; una espiral fina vive dentro del feedback."""
    p = nuevo("Tunel de Insomnio")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    av = av + (0.01 + 0.05*q1 + 0.02*q14)*dt;
    {acota("av", DOSPI*20)}
    gi = gi + (0.003 + 0.015*q2)*dt;
    {acota("gi", DOSPI*20)}
    q4 = av; q5 = gi;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 0.97 - 0.03*q1;
    rot = 0.02 + 0.03*q2;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=False, smoothing=0.0, por_punto="""
    t = sample*6.2832*3;
    rr = 0.03 + sample*0.42 + value1*0.02;
    x = 0.5 + rr*cos(t + q5*3)*q19;
    y = 0.5 + rr*sin(t + q5*3)*q19;
    r = 0.8; g = 0.2; b = 1; a = (0.5 + 0.5*q3)*(0.3 + sample);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.9, 0.82, 0.95) - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d) + 0.001;
    float a = atan2(d.y, d.x) + q5;
    float z = 0.5/r + q4;
    float anillo = pow(abs(sin(z*3.1416)), 16.0 + 160.0*r*r);
    float zi = floor(z);
    float hueco = step(-0.75 + 1.1*q14, sin(a*5.0 + zi*2.3));
    float niebla = saturate(r*2.2);
    float3 col = lerp(float3(0.55, 0.05, 0.75), float3(1.0, 0.15, 0.35), 0.5 + 0.5*sin(zi*1.3));
    float3 c = col*anillo*hueco*niebla*(1.2 + 0.8*q1) + col*0.17*niebla;
    c += tex2D(sampler_main, uv).xyz*0.8 + GetBlur1(uv)*float3(0.2, 0.03, 0.25);
    c += float3(0.05, 0.0, 0.06)*niebla;
""" + final(1.3) + "\n}"
    return p


def caleido_negro():
    """Remolino de feedback per_pixel doblado en caleidoscopio de 6 pliegues; rampa de color
    negro -> rojo profundo -> rosa segun la intensidad acumulada."""
    p = nuevo("Caleido Negro")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.005 + 0.03*q2)*dt;
    {acota("fl", DOSPI*20)}
    q4 = fl;
    zoom = 1.0;
    """
    p.pixel = """
    rot = (0.03 + 0.04*q2)*sin(rad*7 - q4);
    zoom = 1.008 + 0.04*q1 + 0.01*q14;
    dx = 0.003*sin(y*11 + q4);
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, puntos=True, por_punto="""
    t = sample*6.2832;
    rr = 0.1 + 0.25*sample + value1*0.05;
    x = 0.5 + rr*cos(t*5 + q4*2)*q19;
    y = 0.5 + rr*sin(t*4 - q4)*q19;
    r = 1; g = 0.5; b = 0.7; a = 0.25 + 0.6*min(q1 + q3*0.5, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.955 - 0.008;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x) + q4*0.2;
    float seg = 1.0472;
    float f = a/seg;
    a = abs(frac(f) - 0.5)*seg;
    float2 m = 0.5 + float2(cos(a), sin(a))*r*aspect.yx;
    float3 c = tex2D(sampler_main, m).xyz + GetBlur1(m)*0.5;
    float l = saturate(dot(c, float3(0.4, 0.3, 0.3))*1.3);
    c = float3(saturate(l*2.2), saturate(l*2.0 - 0.9)*0.45, saturate(l*2.2 - 0.6)*0.6);
    c += float3(0.04, 0.0, 0.02);
""" + final(1.4) + "\n}"
    return p


def moire_lento():
    """Dos familias de anillos concentricos cuyos centros orbitan; donde se cruzan nacen franjas
    de moire que respiran con el bajo. Los medios mueven los centros."""
    p = nuevo("Moire Lento")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.003 + 0.02*q2)*dt;
    {acota("orb", DOSPI)}
    fa = fa + (0.02 + 0.12*q1)*dt;
    {acota("fa", DOSPI*20)}
    q4 = orb; q5 = fa;
    q10 = 0.22*cos(orb); q11 = 0.12*sin(orb*1.3);
    q15 = 40.0 - 6.0*q1;
    zoom = 1.0;
    """
    p.pixel = "zoom = 1.01 + 0.02*q1;"
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, por_punto="""
    t = sample*6.2832;
    rr = 0.06 + 0.05*q3 + value1*0.04;
    x = 0.5 + rr*cos(t)*q19;
    y = 0.5 + rr*sin(t)*q19;
    r = 1; g = 0.3; b = 0.8; a = 0.3 + 0.6*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.92 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r1 = length(d - float2(q10, q11));
    float r2 = length(d + float2(q10, q11));
    float g1 = 0.5 + 0.5*sin(r1*q15 - q5);
    float g2 = 0.5 + 0.5*sin(r2*q15 + q5*0.7);
    float m = g1*g2;
    float franja = 0.5 + 0.5*cos((r1 - r2)*q15*0.5);
    float3 col = lerp(float3(0.35, 0.03, 0.55), float3(1.0, 0.2, 0.5), franja);
    float3 c = col*m*(0.6 + 0.35*q14) + col*pow(m, 6.0)*(0.4 + 0.5*q1);
    c += tex2D(sampler_main, uv).xyz;
""" + final(1.3) + "\n}"
    return p


def recursion_vacia():
    """Cuadrados huecos de borde fino anidados al infinito en escala logaritmica (recursion
    procedural en el comp): cada nivel gira un poco mas que el anterior (torsion), los niveles
    fluyen hacia fuera con el bajo y sus bordes se rompen en tramos con la explosion. Una
    estela de feedback de chispas finas los acompana."""
    p = nuevo("Recursion Vacia")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.004 + 0.03*q2)*dt;
    {acota("gi", DOSPI*20)}
    fl = fl + (0.006 + 0.05*q1)*dt;
    {acota("fl", 20)}
    q4 = gi; q5 = fl;
    q10 = 1.0 + 0.6*sin(time*0.05) + 0.4*q2;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.03 + 0.03*q1;
    rot = 0.01 + 0.02*q2;
    """
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, puntos=True, por_punto="""
    t = sample*6.2832;
    rr = 0.05 + 0.03*q1 + value1*0.03;
    x = 0.5 + rr*cos(t*4 + q4)*q19;
    y = 0.5 + rr*sin(t*4 + q4)*q19;
    r = 1; g = 0.4; b = 0.8; a = 0.3 + 0.6*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.93, 0.85, 0.95) - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d) + 0.001;
    float t = q4 + log(r)*q10;
    float ct = cos(t);
    float st = sin(t);
    float2 e = float2(d.x*ct - d.y*st, d.x*st + d.y*ct);
    float sq = max(abs(e.x), abs(e.y)) + 0.0001;
    float v = log(sq)*2.6 - q5;
    float nivel = floor(v);
    float lin = pow(abs(sin(v*3.1416)), 12.0);
    float hueco = step(-0.85 + 1.15*q14, sin(atan2(e.y, e.x)*4.0 + nivel*1.9 + q4));
    float h = frac(nivel*0.37);
    float3 col = lerp(float3(1.0, 0.2, 0.55), float3(0.55, 0.1, 1.0), h);
    col = lerp(col, float3(1.0, 0.05, 0.12), saturate(q13*1.2)*step(0.5, frac(nivel*0.5)));
    float3 c = col*lin*hueco*saturate(r*3.5)*(0.9 + 0.6*q1);
    c += col*0.13*saturate(r*3.0);
    c += tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.2, 0.03, 0.25);
""" + final(1.35) + "\n}"
    return p


def espirografo_roto():
    """Dos hipotrocoides no enteros (rosa y rojo) que no se cierran; en calma son trazos
    continuos y en la explosion se rompen en fragmentos. Eco de video volteado."""
    p = nuevo("Espirografo Roto")
    p.base.update(decay=0.95, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.35, echo_orient=1)
    p.frame = ritmo() + f"""
    fa = fa + (0.006 + 0.04*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 1.0 + 0.03*q1;
    rot = 0.004 + 0.012*q2;
    """
    p.pixel = "zoom = zoom - 0.015*rad;"
    epi = """
    t = sample*6.2832*3;
    kk = {kk};
    dd = 0.9 + 0.3*sin(q4*0.4) + 0.2*q3;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t) - dd*sin(t*kk + q4*{s});
    sc = (0.38 + 0.06*q1 + 0.02*value1)/(1 + dd);
    x = 0.5 + px*sc*q19*1.25*q18;
    y = 0.5 + py*sc*q19;
    roto = above(sin(sample*{n} + q4*3), -1.05 + 1.3*q14);
    r = {r}; g = {g}; b = {b}; a = (0.5 + 0.3*min(q1, 1))*roto;
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(kk="2.37", s="1", n="90", r="1", g="0.3", b="0.7")))
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(kk="-3.61", s="-1", n="130", r="1", g="0.05", b="0.15")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.88, 0.95) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.25, 0.05, 0.3) + GetBlur3(uv)*0.08;
    c += float3(0.025, 0.0, 0.03);
""" + final(1.2) + "\n}"
    return p


def plasma_herido():
    """Plasma de dominio deformado con isolineas finas: en calma morado apagado que fluye
    lento; con la explosion las bandas se encienden en rojo y se agitan."""
    p = nuevo("Plasma Herido")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.006 + 0.03*q2 + 0.03*q14)*dt;
    {acota("fl", DOSPI*20)}
    fb = fb + (0.01 + 0.08*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fl; q5 = fb;
    zoom = 1.0;
    """
    p.pixel = "zoom = 1.0 + 0.015*q1;"
    p.olas.append(Ola(samples=160, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 1; g = 0.5; b = 0.8; a = 0.6*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.88 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float2 w = d + 0.25*float2(sin(d.y*4.0 + q4), cos(d.x*3.0 - q4*0.8));
    float v = sin(w.x*5.0 + q4) + sin(w.y*6.0 - q4*0.7) + sin(length(w)*9.0 - q5);
    float iso = pow(abs(sin(v*3.0)), 18.0);
    float suave = 0.5 + 0.5*sin(v*1.2);
    float3 base = lerp(float3(0.06, 0.0, 0.1), float3(0.3, 0.03, 0.4), suave);
    float3 linea = lerp(float3(0.75, 0.2, 0.9), float3(1.0, 0.08, 0.15), saturate(q14*1.2));
    float3 c = base*(0.8 + 0.4*q14) + linea*iso*(0.5 + 0.7*q1);
    c += tex2D(sampler_main, uv).xyz;
""" + final(1.3) + "\n}"
    return p


PRESETS = [hilos_rotos, astillas_rosas, tunel_de_insomnio, caleido_negro,
           moire_lento, recursion_vacia, espirografo_roto, plasma_herido]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
