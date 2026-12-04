"""Genera los presets projectK de Neo Soul (neo soul, R&B organico, soul moderno).

Uso: python gen_neo_soul.py   -> regenera todo en presets_projectK/Neo Soul

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos (feedback, estelas, simetrias,
remolinos, espirografos, plasma, moire, tuneles, recursion). Nada figurativo: ni objetos, ni
paisajes, ni texto. El genero se nota solo en:
- la paleta: terracota, verde salvia y oro mate (tonos de tierra, nunca neon) sobre un fondo
  cafe muy oscuro;
- el caracter: organico, curvas blandas que se derriten, nada de aristas ni cortes secos;
- el ritmo: swing atrasado, "beat perezoso". Cada golpe de bajo se registra pero su respuesta
  visual llega un poco tarde (q7 arranca ~70 ms despues del golpe y sube con ataque suave), como
  el baterista que toca detras del tiempo. Los acordes ricos en medios (q2, q11) mandan sobre la
  forma: giran, tuercen y hinchan las curvas.

Capas de sincronia (ver ritmo()):
  q1 graves (inmediato) -> pulso de escala/zoom/brillo;  q7 golpe atrasado (perezoso);
  q2 medios -> giro y forma;  q11 medios sostenidos (acorde) -> torsion lenta;
  q3 agudos -> chispa fina;  q6 cuenta de golpes (0..239);  q10 vaiven que cambia de lado con
  cada golpe y llega tarde;  q8/q9 aspecto en figuras, q19 en olas, q18 factor de ancho.

Las 8 tecnicas:
  1. Terciopelo Atrasado  - plasma de dominio doblado (senos dentro de senos) en el comp con
                            rampa terracota -> salvia -> oro; el bajo atrasado lo hincha.
  2. Espiral Perezosa     - tunel espiral de feedback (zoom + giro por pixel) alimentado por un
                            anillo de onda; el giro va detras del golpe.
  3. Caleido de Salvia    - feedback liquido de un lissajous doblado en 7 pliegues de espejo
                            por el comp.
  4. Moire de Arcilla     - interferencia de dos familias de anillos concentricos que se mecen.
  5. Espirografo Tibio    - dos epitrocoides no enteros con estela larga y eco de video.
  6. Celulas de Barro     - realce contra el desenfoque en el warp (tipo reaccion-difusion):
                            manchas y laberintos organicos que crecen y se reacomodan.
  7. Recursion de Oro     - poligono de borde fino anidado al infinito por zoom y giro, con
                            deriva de tono dentro de la paleta.
  8. Hebras de Acorde     - campo de flujo de remolinos que estira tres trazos de onda en hebras;
                            los medios tuercen el campo.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Neo Soul")
GENERO = "Neo Soul"
DOSPI = 6.2832


def ritmo(kb=0.87, km=0.92, kt=0.80, refr=0.30, umbral=1.2, atraso=0.07):
    """Bloque per_frame comun (neo soul: 70-95 BPM, caidas largas, golpe atrasado).

    q1 graves inmediatos, q2 medios, q3 agudos (caidas normalizadas por fps); q6 contador de
    golpes; q7 golpe atrasado: se dispara 'atraso' segundos despues del golpe y sube con ataque
    suave; q10 vaiven -1..1 que cambia de lado con cada golpe y se arrastra; q11 medios
    sostenidos (acordes); q8/q9 aspecto de figuras, q19 de olas, q18 factor de ancho.
    Variables: dt, golpe, cuenta.
    """
    return f"""
    dt = 60/max(fps, 15);
    eb = max(bass - max(1.05, bass_att*0.9), 0);
    em = max(mid - max(1.0, mid_att*0.9), 0);
    et = max(treb - max(1.0, treb_att*0.9), 0);
    vb = max(vb*pow({kb}, dt), min(eb*2.2, 1.2));
    vm = max(vm*pow({km}, dt), min(em*2.2, 1.2));
    vt = max(vt*pow({kt}, dt), min(et*2.2, 1.2));
    golpe = above(bass, max(1.15, bass_att*{umbral}))*above(time, tg + {refr});
    tg = if(golpe, time, tg);
    pend = if(golpe, 1, pend);
    tarde = pend*above(time, tg + {atraso});
    pend = if(tarde, 0, pend);
    cuenta = cuenta + tarde;
    cuenta = cuenta - int(cuenta/240)*240;
    obj7 = if(tarde, 1, obj7*pow({kb}, dt));
    vg = vg + (obj7 - vg)*min(0.35*dt, 1);
    lado = if(tarde, -lado + equal(lado, 0), lado);
    vv = vv + (lado*2 - 1 - vv)*min(0.05*dt, 1);
    ms = ms + (min(max(mid_att - 0.7, 0), 1.2) - ms)*min(0.03*dt, 1);
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg; q10 = vv; q11 = ms;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


def acota(var, periodo):
    """Corta un acumulador a un multiplo de su periodo visual (evita perdida de precision)."""
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def final(ganancia=1.4, pulso=0.2):
    """Cierre del comp: pulso de brillo con graves inmediatos y atrasados; mapeo que no quema."""
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1*0.6 + q7*0.6, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


# rampa de paleta en HLSL: l (0..1) -> cafe oscuro, terracota, salvia, oro mate
RAMPA = """    float3 c0 = float3(0.06, 0.03, 0.02);
    float3 c1 = float3(0.72, 0.30, 0.17);
    float3 c2 = float3(0.48, 0.60, 0.42);
    float3 c3 = float3(0.80, 0.66, 0.34);
    float3 pal = lerp(c0, c1, saturate(l*3.0));
    pal = lerp(pal, c2, saturate(l*3.0 - 1.0));
    pal = lerp(pal, c3, saturate(l*3.0 - 2.0));"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def terciopelo_atrasado():
    """Plasma de dominio doblado: senos dentro de senos que se derriten despacio; los acordes
    (medios) tuercen el dominio y el golpe atrasado hincha las bandas."""
    p = nuevo("Terciopelo Atrasado")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.006 + 0.03*q2 + 0.01*q11)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.004 + 0.02*q7)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=False, por_punto="""
    t = sample*6.2832;
    rr = 0.18 + 0.06*q1 + value1*0.05;
    x = 0.5 + rr*cos(t + q4)*q19*1.7*q18;
    y = 0.5 + rr*sin(t*2 - q4)*q19;
    r = 0.9; g = 0.75; b = 0.4; a = 0.15 + 0.5*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.9 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float2 w = d*(2.2 - 0.35*q7);
    w += 0.45*float2(sin(w.y*2.3 + q4), cos(w.x*1.9 - q4*0.8))*(0.8 + 0.6*q11);
    w += 0.30*float2(sin(w.y*3.1 - q5*1.3), sin(w.x*2.7 + q5));
    float v = sin(w.x*2.0 + q4*0.6) + sin(w.y*2.4 - q5) + sin(length(w)*3.0 - q4*1.4);
    float l = 0.5 + 0.17*v;
    float fino = pow(abs(sin(v*3.0 + q5)), 6.0);
""" + RAMPA + """
    float3 c = pal*(0.55 + 0.35*q1) + float3(0.8, 0.65, 0.35)*fino*(0.12 + 0.5*q3);
    c += tex2D(sampler_main, uv).xyz*0.5;
""" + final(1.3) + "\n}"
    return p


def espiral_perezosa():
    """Tunel espiral de feedback: un anillo de onda se enrosca hacia afuera; el giro sigue al
    vaiven atrasado q10 (llega tarde y se arrastra)."""
    p = nuevo("Espiral Perezosa")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.008 + 0.03*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.03 + 0.05*q1 + 0.03*q7 - 0.025*rad;
    rot = (0.05 + 0.08*q2 + 0.04*q11)*q10*(1.1 - rad);
    """
    p.olas.append(Ola(samples=360, aditiva=True, grueso=True, smoothing=0.5, por_punto="""
    t = sample*6.2832;
    rr = 0.06 + 0.02*q7 + value1*0.04 + 0.012*sin(t*5 + q4*2);
    x = 0.5 + rr*cos(t)*q19;
    y = 0.5 + rr*sin(t)*q19;
    k = 0.5 + 0.5*sin(t*3 + q4);
    r = 0.75 + 0.1*k; g = 0.32 + 0.3*k; b = 0.18 + 0.15*k; a = 0.7;
    """))
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, puntos=True, por_punto="""
    t = sample*6.2832;
    rr = 0.12 + 0.05*sin(t*7 - q4);
    x = 0.5 + rr*cos(t*2 + q4)*q19;
    y = 0.5 + rr*sin(t*2 + q4)*q19;
    r = 0.5; g = 0.65; b = 0.45; a = 0.2 + 0.7*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.975, 0.955, 0.94) - 0.007;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.25, 0.16, 0.08);
    c += float3(0.03, 0.015, 0.008);
""" + final(1.4) + "\n}"
    return p


def caleido_de_salvia():
    """Caleidoscopio de 7 pliegues: feedback liquido de un lissajous salvia/oro, doblado en
    espejo angular en el comp; el centro deambula con los acordes."""
    p = nuevo("Caleido de Salvia")
    p.base.update(decay=0.96, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.007 + 0.035*q2)*dt;
    {acota("fa", DOSPI*20)}
    gi = gi + (0.002 + 0.01*q11)*dt*q10;
    {acota("gi", DOSPI)}
    q4 = fa; q5 = gi;
    zoom = 1.01 + 0.04*q1;
    rot = 0.01*q10;
    """
    p.pixel = """
    dx = 0.004*sin(y*8 + q4);
    dy = 0.004*cos(x*7 - q4*0.7);
    """
    p.olas.append(Ola(samples=420, aditiva=True, grueso=True, smoothing=0.3, por_punto="""
    t = sample*6.2832;
    u = sin(t*3 + q4)*(0.2 + 0.06*q1);
    w = sin(t*2 - q4*0.6 + q2)*(0.16 + 0.05*q7) + value1*0.03;
    x = 0.5 + (u + 0.08)*q19;
    y = 0.5 + w*q19;
    k = 0.5 + 0.5*sin(t*2 + q4);
    r = 0.5 + 0.35*k; g = 0.62 + 0.05*k; b = 0.42 - 0.08*k; a = 0.55;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.975, 0.95) - 0.006;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x) + q5;
    float s = 0.8976;
    a = abs(frac(a/s + 0.5) - 0.5)*s;
    float2 m = 0.5 + float2(cos(a), sin(a))*r*aspect.yx;
    float3 c = tex2D(sampler_main, m).xyz*1.2 + GetBlur1(m)*float3(0.35, 0.3, 0.15);
    c += float3(0.035, 0.02, 0.01);
""" + final(1.3) + "\n}"
    return p


def moire_de_arcilla():
    """Moire: dos familias de anillos concentricos finos cuyos centros se mecen con swing; sus
    cruces dibujan franjas que se abren con el bajo."""
    p = nuevo("Moire de Arcilla")
    p.base.update(decay=0.85, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.005 + 0.02*q2)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.03 + 0.12*q1 + 0.06*q7)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    q12 = 0.22*sin(fa*0.7) + 0.06*q10;
    q13 = 0.12*cos(fa*0.5);
    zoom = 1.0; rot = 0;
    """
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.85 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float2 p1 = d - float2(q12, q13);
    float2 p2 = d + float2(q12, q13);
    float f = 42.0 + 10.0*q11 - 6.0*q1;
    float a1 = sin(length(p1)*f - q5);
    float a2 = sin(length(p2)*f*1.04 + q5*0.7 + q4);
    float v = a1*a2;
    float l = saturate(0.5 + 0.45*v);
    float halo = 1.0 - saturate(length(d)*0.9);
""" + RAMPA + """
    float3 c = pal*(0.45 + 0.55*halo)*(0.45 + 0.75*min(q1*0.7 + q7*0.6, 1.0));
    c += float3(0.85, 0.7, 0.4)*pow(saturate(v), 12.0)*q3*0.6;
""" + final(1.3) + "\n}"
    return p


def espirografo_tibio():
    """Espirografo: dos epitrocoides no enteros (terracota y oro) que cambian de numero de
    lazos cada 8 golpes, con estela larga y eco de video espejado."""
    p = nuevo("Espirografo Tibio")
    p.base.update(decay=0.95, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.35, echo_orient=1)
    p.frame = ritmo() + f"""
    k = int(cuenta/8) % 3;
    obj = if(equal(k,0), 3.5, if(equal(k,1), 5.25, 4.5));
    nk = nk + (obj - nk)*min(0.03*dt, 1);
    q12 = nk;
    fa = fa + (0.006 + 0.04*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 1.0 + 0.03*q1 + 0.02*q7;
    rot = 0.006*q10;
    """
    epi = """
    t = sample*6.2832*2;
    kk = q12 + {dk};
    dd = 0.9 + 0.25*sin(q4*0.4) + 0.3*q11;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t) - dd*sin(t*kk - q4*{s});
    sc = (0.36 + 0.06*q1 + 0.03*q7 + 0.02*value1)/(1 + dd);
    x = 0.5 + px*sc*1.5*q18*q19;
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g}; b = {b}; a = 0.45 + 0.2*q1;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="1", dk="0", r="0.85", g="0.36", b="0.2")))
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="-0.7", dk="0.75", r="0.8", g="0.68", b="0.35")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.975, 0.97, 0.94) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.2, 0.22, 0.12) + GetBlur3(uv)*0.08;
    c += float3(0.025, 0.018, 0.01);
""" + final(1.2) + "\n}"
    return p


def celulas_de_barro():
    """Celulas organicas: el warp realza la diferencia contra el desenfoque (como
    reaccion-difusion) y el campo lento las arrastra; el bajo atrasado inyecta energia."""
    p = nuevo("Celulas de Barro")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.004 + 0.02*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    zoom = 1.0 + 0.012*q7;
    rot = 0.004*q10;
    """
    p.pixel = """
    dx = 0.0015*sin(y*5 + q4)*(1 + q11);
    dy = 0.0015*cos(x*4 - q4)*(1 + q11);
    """
    p.olas.append(Ola(samples=240, aditiva=True, grueso=True, puntos=True, por_punto="""
    t = sample*6.2832;
    rr = 0.15 + 0.12*sin(t*5 + q4) + value1*0.08;
    x = 0.5 + rr*cos(t + q4*0.5)*q19*1.6*q18;
    y = 0.5 + rr*sin(t*2 - q4*0.3)*q19;
    r = 1; g = 1; b = 1; a = 0.25 + 0.6*q1;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float3 b1 = GetBlur1(uv);
    float3 b2 = GetBlur2(uv);
    c += (b1 - b2)*0.55 + (c - b1)*0.08;
    float2 n = uv_orig*texsize.xy*texsize_noise_lq.zw*0.5 + rand_frame.xy;
    c += (tex2D(sampler_noise_lq, n).xyz - 0.5)*0.03;
    ret = saturate(c*0.985 - 0.012);
}"""
    p.comp = """shader_body
{
    float3 s = tex2D(sampler_main, uv).xyz;
    float l = saturate(dot(s, float3(0.33, 0.34, 0.33))*0.78);
""" + RAMPA + """
    float borde = saturate(length(GetBlur1(uv) - s)*4.0);
    float3 c = pal*0.8 + float3(0.8, 0.66, 0.34)*borde*(0.15 + 0.5*q3);
""" + final(1.2, 0.35) + "\n}"
    return p


def recursion_de_oro():
    """Recursion: un pentagono de borde fino oro mate se copia hacia adentro por zoom y giro del
    feedback, formando tuneles anidados; el tono deriva entre oro, terracota y salvia."""
    p = nuevo("Recursion de Oro")
    p.base.update(decay=0.97, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    hu = hu + (0.003 + 0.01*q2)*dt;
    {acota("hu", DOSPI)}
    q4 = hu;
    zoom = 1.045 + 0.05*q1 + 0.02*q7;
    rot = (0.02 + 0.05*q2)*q10 + 0.01;
    """
    p.figuras.append(Figura(lados=7, aditiva=True, borde_grueso=True, a=0.0, a2=0.0, borde_a=1.0,
                            por_cuadro="""
    rad = 0.10 + 0.03*q1 + 0.02*q7;
    ang = q4*2;
    k = 0.5 + 0.5*sin(q4*3);
    border_r = 0.8 - 0.25*k; border_g = 0.62 + 0.0*k; border_b = 0.32 + 0.12*k;
    border_a = 0.8;
    a = 0; a2 = 0;
    """))
    p.figuras.append(Figura(lados=40, aditiva=True, r=0.9, g=0.6, b=0.3, a=0.0, r2=0.0, g2=0.0,
                            b2=0.0, a2=0.0, por_cuadro="""
    rad = 0.03 + 0.04*q3;
    a = 0.1 + 0.6*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.975, 0.96, 0.94) - 0.005;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.3, 0.22, 0.12);
    float2 d = (uv - 0.5)/aspect.yx;
    float t = 0.5 + 0.5*sin(length(d)*6.0 - q4*3.0);
    c *= lerp(float3(1.0, 0.75, 0.6), float3(0.75, 1.0, 0.8), t);
    c += float3(0.03, 0.017, 0.01);
""" + final(1.4) + "\n}"
    return p


def hebras_de_acorde():
    """Hebras: tres trazos de onda (terracota, salvia, oro) arrastrados por un campo de remolinos
    lento; el feedback los estira en hebras largas que se enredan. Los acordes (medios) tuercen el campo."""
    p = nuevo("Hebras de Acorde")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.004 + 0.02*q2 + 0.01*q11)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q5 = 0.008 + 0.008*q7 + 0.006*q2;
    zoom = 1.0;
    """
    p.pixel = """
    a1 = x*4.5 + q4;
    b1 = y*3.5 - q4*0.6 + 1.2*sin(x*2 + q4*0.3);
    dx = q5*(sin(a1)*cos(b1) + 0.4*cos(y*7 + q4)*q10);
    dy = q5*(-cos(a1)*sin(b1) + 0.4*sin(x*6 - q4));
    """
    curva = """
    t = sample;
    yy = {y0} + 0.12*sin(t*{f}*6.2832 + q4*{s}) + value1*(0.04 + 0.05*q1);
    x = 0.5 + (t - 0.5)*1.05;
    y = 0.5 + (yy - 0.5)*q19*1.8;
    r = {r}; g = {g}; b = {b};
    a = 0.25 + 0.7*min(q1 + q7*0.5, 1);
    """
    p.olas.append(Ola(samples=320, aditiva=True, grueso=True, smoothing=0.4,
                      por_punto=curva.format(y0="0.35", f="1.5", s="1", r="0.85", g="0.36", b="0.2")))
    p.olas.append(Ola(samples=320, aditiva=True, grueso=True, smoothing=0.4,
                      por_punto=curva.format(y0="0.5", f="2.5", s="-1.3", r="0.5", g="0.66", b="0.45")))
    p.olas.append(Ola(samples=320, aditiva=True, grueso=True, smoothing=0.4,
                      por_punto=curva.format(y0="0.65", f="1", s="0.8", r="0.82", g="0.68", b="0.34")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.975 - 0.005;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.8 + GetBlur1(uv)*float3(0.5, 0.38, 0.22);
    c *= 0.45 + 1.1*min(q1*0.8 + q7*0.5, 1.0);
    c += float3(0.03, 0.018, 0.01);
""" + final(1.7, 0.6) + "\n}"
    return p


PRESETS = [terciopelo_atrasado, espiral_perezosa, caleido_de_salvia, moire_de_arcilla,
           espirografo_tibio, celulas_de_barro, recursion_de_oro, hebras_de_acorde]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
