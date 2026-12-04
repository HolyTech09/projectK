"""Genera los presets projectK de Ska.

Uso: python gen_ska.py   -> regenera todo en presets_projectK/Ska

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos. Nada figurativo.
El genero se nota en la paleta (blanco y negro tipo tablero abstracto, con rojo), en un
movimiento saltarin y en el contratiempo: q17 es una envolvente que se dispara a medio camino
entre dos golpes de bajo (el "upbeat" del ska) y q16 alterna +1/-1 en cada contratiempo, sin
suavizar, para que los cambios de sentido sean saltos secos. Los agudos (q3) dan el brillo fino
de los metales.

Tecnicas (una por preset):
1. Moire de Tablero     - dos tableros girados en XOR (interferencia moire) en el comp.
2. Tunel Ajedrezado     - tunel polar de casillas que avanza con el bajo.
3. Espejo Contratiempo  - curvas lissajous en espejo cuadruple con estelas de feedback.
4. Espirografo Saltarin - hipotrocoide que salta de fase y sentido en cada contratiempo.
5. Caleidoscopio Bitono - feedback plegado en ocho gajos (caleidoscopio) y umbral bitono.
6. Plasma en Franjas    - plasma senoidal convertido en franjas blanco/negro con crestas rojas.
7. Vortices Alternos    - dos remolinos per_pixel que invierten su giro en el contratiempo.
8. Rombos en Eco        - reticula de rombos (figuras) en paridad alterna, con eco y zoom.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Ska")
GENERO = "Ska"
DOSPI = 6.2832


def ritmo(kb=0.78, km=0.84, kt=0.70, refr=0.12, umbral=1.22):
    """Bloque per_frame comun (ska: caidas rapidas y contratiempo).

    q1 graves, q2 medios, q3 agudos (con caida), q6 contador de golpes, q7 envolvente del golpe,
    q16 lado del contratiempo (+1/-1, salto seco), q17 envolvente del contratiempo,
    q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de ancho.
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
    per = if(golpe, max(per, 0.2)*0.6 + 0.4*min(max(time - tg, 0.2), 1.2), per);
    tg = if(golpe, time, tg);
    cuenta = cuenta + golpe;
    cuenta = cuenta - int(cuenta/240)*240;
    vg = if(golpe, 1, vg*pow({kb}, dt));
    off = above(time - tg, max(per, 0.2)*0.5)*(1 - hecho);
    hecho = if(golpe, 0, max(hecho, off));
    nc = nc + off;
    nc = nc - int(nc/240)*240;
    vo = if(off, 1, vo*pow(0.76, dt));
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg;
    q16 = if(nc % 2, 1, -1);
    q17 = vo*0.7 + 0.3*vt;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


def acota(var, periodo):
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def final(ganancia=1.4, pulso=0.3):
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1 + q17*0.5, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def moire_de_tablero():
    """Dos tableros finos girando en sentidos opuestos; su XOR forma franjas moire que se
    reorganizan. El contratiempo empuja el giro de un salto y los graves cambian la escala."""
    p = nuevo("Moire de Tablero")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    ga = ga + (0.002 + 0.01*q2)*dt + 0.02*q17*q16*dt;
    {acota("ga", DOSPI*10)}
    q4 = ga;
    q5 = 16 + 5*q1;
    zoom = 1.02 + 0.04*q1;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.25 + 0.1*q1 + value1*0.05;
    x = 0.5 + rr*cos(t + q4*3)*q19*q18;
    y = 0.5 + rr*sin(t*2 - q4*2)*q19;
    r = 1; g = 0.1; b = 0.1; a = 0.6;
    """))
    p.warp = """shader_body
{
    ret = tex2D(sampler_main, uv).xyz*float3(0.95, 0.85, 0.85) - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float ca = cos(q4);
    float sa = sin(q4);
    float2 r1 = float2(d.x*ca - d.y*sa, d.x*sa + d.y*ca)*q5;
    float2 r2 = float2(d.x*ca + d.y*sa, -d.x*sa + d.y*ca)*q5*1.04;
    float c1 = step(0.0, sin(r1.x)*sin(r1.y));
    float c2 = step(0.0, sin(r2.x)*sin(r2.y));
    float m = abs(c1 - c2);
    float v = 1.0 - smoothstep(0.3, 0.9, length(d));
    float3 c = float3(0.55, 0.55, 0.55)*m*v*(0.45 + 0.4*q1 + 0.3*q17);
    c += tex2D(sampler_main, uv).xyz*1.2 + GetBlur1(uv)*float3(0.5, 0.05, 0.05);
""" + final(1.3) + "\n}"
    return p


def tunel_ajedrezado():
    """Tunel polar de casillas blancas y negras que avanza con el bajo; en el contratiempo el
    tunel gira de golpe una casilla y se enciende un anillo rojo."""
    p = nuevo("Tunel Ajedrezado")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    av = av + (0.01 + 0.06*q1)*dt;
    {acota("av", 20)}
    gi = gi + 0.004*dt*q16 + 0.03*q17*q16*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi; q5 = av;
    zoom = 1.0;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.06 + 0.25*(1 - q17) + value1*0.02;
    x = 0.5 + rr*cos(t)*q19;
    y = 0.5 + rr*sin(t)*q19;
    r = 1; g = 0.05; b = 0.08; a = q17;
    """))
    p.warp = """shader_body
{
    float2 d = uv - 0.5;
    ret = tex2D(sampler_main, 0.5 + d*0.97).xyz*0.9 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d) + 0.001;
    float a = atan2(d.y, d.x);
    float u = 0.35/r + q5;
    float v = a*2.546 + q4;
    float ck = step(0.0, sin(u*3.1416*2.0)*sin(v*3.1416));
    float prof = saturate(r*2.2);
    float3 c = float3(0.6, 0.6, 0.6)*ck*prof*(0.5 + 0.4*q1);
    c += float3(0.5, 0.0, 0.03)*(1.0 - ck)*prof*q17;
    c += tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.4, 0.0, 0.0);
    c += float3(1.0, 1.0, 1.0)*pow(abs(sin(u*6.2832)), 30.0)*prof*q3*0.4;
""" + final(1.3) + "\n}"
    return p


def espejo_contratiempo():
    """Rorschach cuadruple: curvas finas roja y blanca que se reflejan en los dos ejes; las
    estelas se abren hacia afuera y en cada contratiempo la fase da un brinco."""
    p = nuevo("Espejo Contratiempo")
    p.base.update(decay=0.82, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.006 + 0.04*q2)*dt + 0.08*q17*q16*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    zoom = 1.015 + 0.06*q1;
    """
    curva = """
    t = sample*6.2832;
    u = sin(t*{a} + q4)*cos(t - q4*0.5);
    w = sin(t*{b} - q4*0.7);
    s = 0.8 + 0.4*q1 + 0.06*value1;
    x = 0.5 + u*0.42*q18*s*q19;
    y = 0.5 + w*0.36*s*q19;
    r = 1; g = {g} + 0.4*q3; b = {g} + 0.4*q3;
    a = 0.85;
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto=curva.format(a="3", b="2", g="0.05")))
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto=curva.format(a="2", b="5", g="0.8")))
    p.warp = """shader_body
{
    ret = tex2D(sampler_main, uv).xyz*float3(0.93, 0.86, 0.86) - 0.025;
}"""
    p.comp = """shader_body
{
    float2 m = float2(0.5 + abs(uv.x - 0.5), 0.5 + abs(uv.y - 0.5));
    float3 c = tex2D(sampler_main, m).xyz + GetBlur1(m)*float3(0.45, 0.08, 0.08);
""" + final(1.3) + "\n}"
    return p


def espirografo_saltarin():
    """Hipotrocoide blanco con eco rojo: el numero de lazos cambia cada cuatro contratiempos y
    el sentido de giro salta de un lado a otro, sin transicion."""
    p = nuevo("Espirografo Saltarin")
    p.base.update(decay=0.93, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.35, echo_orient=1)
    p.frame = ritmo() + f"""
    k = int(nc/4) % 3;
    q10 = if(equal(k, 0), 5, if(equal(k, 1), 7, 3));
    fa = fa + (0.01 + 0.05*q2)*dt*q16;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 1.0 + 0.05*q1;
    rot = 0.02*q16*(0.3 + q17);
    """
    p.pixel = "zoom = zoom - 0.02*rad;"
    epi = """
    t = sample*6.2832*{v};
    kk = q10;
    px = cos(t) + {d}*cos(t*kk + q4);
    py = sin(t) - {d}*sin(t*kk + q4);
    sc = (0.36 + 0.07*q1 + 0.02*value1)/(1 + {d});
    x = 0.5 + px*sc*q19*q18*1.3;
    y = 0.5 + py*sc*q19;
    r = 1; g = {g}; b = {g}; a = 0.55 + 0.3*q3;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(v="1", d="0.9", g="0.85")))
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(v="1", d="0.5", g="0.05")))
    p.warp = """shader_body
{
    ret = tex2D(sampler_main, uv).xyz*float3(0.97, 0.88, 0.88) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.25 + GetBlur3(uv)*float3(0.15, 0.0, 0.0);
""" + final(1.2) + "\n}"
    return p


def caleidoscopio_bitono():
    """Feedback plegado en ocho gajos: la imagen previa se refleja y gira cada cuadro; el comp
    la parte en blanco o negro segun su luz y deja bordes rojos entre las zonas."""
    p = nuevo("Caleidoscopio Bitono")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.003 + 0.02*q2)*dt + 0.02*q17*q16*dt;
    {acota("gi", DOSPI)}
    q4 = gi;
    q5 = 0.985 - 0.03*q1;
    zoom = 1.0;
    """
    p.olas.append(Ola(samples=200, aditiva=True, grueso=True, puntos=True, por_punto="""
    t = sample*6.2832;
    rr = 0.05 + sample*0.45 + value1*0.06;
    x = 0.5 + rr*cos(t*5 + q4*4)*q19*q18;
    y = 0.5 + rr*sin(t*5 + q4*4)*q19;
    r = 1; g = 1; b = 1; a = 0.6 + 0.4*q1;
    """))
    p.warp = """shader_body
{
    float2 d = uv - 0.5;
    float r = length(d);
    float a = atan2(d.y, d.x) + q4;
    float g = 0.7854;
    a = abs(a - g*floor(a/g + 0.5));
    float2 u = 0.5 + float2(cos(a), sin(a))*r*q5;
    ret = tex2D(sampler_main, u).xyz*0.975 - 0.003;
}"""
    p.comp = """shader_body
{
    float3 t = tex2D(sampler_main, uv).xyz;
    float l = dot(t, float3(0.33, 0.33, 0.33));
    float b = GetBlur1(uv).x;
    float w = smoothstep(0.06, 0.12, l);
    float borde = saturate(abs(l - b)*6.0);
    float3 c = float3(0.6, 0.6, 0.6)*w + float3(0.9, 0.02, 0.05)*(borde + 0.15*(1.0 - w))*(0.6 + q17);
""" + final(1.2) + "\n}"
    return p


def plasma_en_franjas():
    """Plasma de senos cruzados convertido en franjas blanco/negro (cebra de contorno); las
    crestas se encienden en rojo con el contratiempo y los agudos chispean en los bordes."""
    p = nuevo("Plasma en Franjas")
    p.base.update(decay=0.85, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.01 + 0.04*q2)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.02 + 0.12*q1)*dt + 0.05*q17*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    zoom = 1.0;
    """
    p.olas.append(Ola(samples=128, aditiva=True, grueso=True, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 1; g = 1; b = 1; a = min(q3*1.5, 1)*0.7;
    """))
    p.warp = """shader_body
{
    ret = tex2D(sampler_main, uv).xyz*0.85 - 0.02;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float v = sin(d.x*6.0 + q4) + sin(d.y*7.0 - q4*0.7) + sin(length(d)*12.0 - q5*2.0)
            + sin((d.x - d.y)*5.0 + q4*1.4);
    float s = sin(v*2.5);
    float zebra = smoothstep(-0.1, 0.1, s);
    float cresta = pow(1.0 - abs(s), 12.0);
    float3 c = float3(0.5, 0.5, 0.5)*zebra*(0.5 + 0.5*q1);
    c += float3(0.9, 0.02, 0.06)*cresta*(0.3 + 0.9*q17);
    c += tex2D(sampler_main, uv).xyz;
""" + final(1.3) + "\n}"
    return p


def vortices_alternos():
    """Dos remolinos enfrentados arrastran chispas rojas y blancas; en cada contratiempo los dos
    invierten su giro de golpe y las espirales se deshacen y se rehacen al reves."""
    p = nuevo("Vortices Alternos")
    p.base.update(decay=0.98, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.003 + 0.015*q2)*dt;
    {acota("orb", DOSPI)}
    q4 = orb;
    q10 = 0.5 + 0.2*cos(orb)*q8; q11 = 0.5 + 0.2*sin(orb)*q9;
    q12 = 1 - q10; q13 = 1 - q11;
    q14 = (0.004 + 0.006*q1 + 0.004*q17)*q16;
    zoom = 1.0;
    """
    p.pixel = """
    ax = x - q10; ay = y - q11; d1 = ax*ax + ay*ay + 0.008;
    bx = x - q12; by = y - q13; d2 = bx*bx + by*by + 0.008;
    dx = q14*(-ay/d1 + by/d2);
    dy = q14*(ax/d1 - bx/d2);
    zoom = 1.003 + 0.03*q1 - 0.01*rad;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=True, puntos=True, por_punto="""
    k = int(sample*8);
    u = sample*8 - k;
    an = k*0.7854 + q4*2;
    rr = 0.03 + u*0.45 + value1*0.02;
    x = 0.5 + rr*cos(an)*q19*1.7;
    y = 0.5 + rr*sin(an)*q19;
    r = 1; g = if(k % 2, 0.9, 0.05); b = if(k % 2, 0.9, 0.08);
    a = (0.4 + 0.6*min(q1 + q17*0.5, 1))*below(u, 0.97);
    """))
    p.warp = """shader_body
{
    ret = tex2D(sampler_main, uv).xyz*float3(0.975, 0.95, 0.95) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.4, 0.15, 0.15);
""" + final(1.5) + "\n}"
    return p


def rombos_en_eco():
    """Reticula de rombos blancos y rojos: las casillas pares e impares crecen por turnos en el
    contratiempo; el zoom y el giro del feedback los multiplican en ecos que se alejan."""
    p = nuevo("Rombos en Eco")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.002 + 0.01*q2)*dt;
    {acota("gi", DOSPI)}
    q4 = gi;
    zoom = 1.015 + 0.04*q1;
    rot = 0.01*q16 + 0.03*q2*q16;
    """
    p.pixel = "rot = rot*(0.5 + rad);"
    p.figuras.append(Figura(lados=4, instancias=24, aditiva=True, rad=0.05, ang=0.7854,
                            r=1, g=1, b=1, a=0.8, r2=0.4, g2=0.0, b2=0.0, a2=0.6,
                            borde_a=0.0, por_cuadro="""
    i = instance;
    cx0 = i % 6;
    cy0 = int(i/6);
    par = (cx0 + cy0) % 2;
    lado = if(equal(par, 0), 1, -1);
    act = above(lado*q16, 0);
    x = 0.5 + (cx0 - 2.5)*0.16*q8;
    y = 0.5 + (cy0 - 1.5)*0.2*q9;
    rad = 0.09 + 0.06*act*q17 + 0.02*q1 + 0.01*q3;
    ang = 0.7854 + q4*lado*3;
    r = 1; g = if(par, 0.05, 0.9); b = if(par, 0.08, 0.9);
    a = 0.5 + 0.5*act*q17 + 0.2*q1;
    r2 = 0.6; g2 = 0; b2 = 0; a2 = a*0.6;
    """))
    p.warp = """shader_body
{
    ret = tex2D(sampler_main, uv).xyz*float3(0.96, 0.9, 0.9) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.3, 0.05, 0.05);
""" + final(1.3) + "\n}"
    return p


PRESETS = [moire_de_tablero, tunel_ajedrezado, espejo_contratiempo, espirografo_saltarin,
           caleidoscopio_bitono, plasma_en_franjas, vortices_alternos, rombos_en_eco]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
