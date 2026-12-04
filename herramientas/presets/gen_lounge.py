"""Genera los presets projectK de Lounge (lounge, chill, downtempo, jazz suave).

Uso: python gen_lounge.py   -> regenera todo en presets_projectK/Lounge

Estilo: ABSTRACTO y PSICODELICO como los MilkDrop clasicos. Nada figurativo.
El genero se nota en la paleta (ambar, verde olivo, crema, turquesa), en el movimiento relajado
de curvas elegantes y en una respuesta al ritmo suave (caidas largas, pulsos amplios):
- graves (q1) -> pulso de escala/zoom y brillo; medios (q2) -> giro y forma; agudos (q3) -> brillo fino.

Tecnicas (una por preset):
1. Cinta de Ambar: lissajous dobles con espejo Rorschach y estelas.
2. Tunel Sereno: tunel en espiral por zoom/rot por pixel.
3. Plasma Olivo: plasma de senos cruzados en el comp sobre feedback.
4. Espirografo Crema: hipotrocoides abiertos con eco de video.
5. Caleidoscopio Turquesa: simetria angular de 6 sectores en el comp.
6. Marmol Liquido: campo de flujo que arrastra chispas (marmoleado).
7. Moire Terciopelo: dos redes de anillos que interfieren (moire).
8. Anillos de Seda: poligonos concentricos girando con estelas de feedback.

Aspecto: shaders usan (uv - 0.5)/aspect.yx; olas R*q19 en ambos ejes; figuras x*q8, y*q9.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Lounge")
GENERO = "Lounge"
DOSPI = 6.2832


def ritmo(kb=0.86, km=0.9, kt=0.82, refr=0.25, umbral=1.2):
    """Bloque per_frame comun (lounge: caidas mas largas, tempo tranquilo).
    q1 graves, q2 medios, q3 agudos, q6 contador de golpes, q7 envolvente del golpe,
    q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de ancho. Variables: dt."""
    return f"""
    dt = 60/max(fps, 15);
    eb = max(bass - max(1.05, bass_att*0.9), 0);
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
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


def acota(var, periodo):
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def final(ganancia=1.4, pulso=0.22):
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def cinta_de_ambar():
    """Rorschach: dos cintas lissajous (ambar y turquesa) en espejo con estelas que suben."""
    p = nuevo("Cinta de Ambar")
    p.base.update(decay=0.85, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    tor = tor + (0.004 + 0.03*q2)*dt;
    {acota("tor", DOSPI*10)}
    ab = ab + (0.003 + 0.008*q3)*dt;
    {acota("ab", DOSPI*10)}
    q4 = tor; q5 = ab;
    zoom = 1.008 + 0.05*q1;
    rot = 0;
    """
    p.pixel = """
    sx2 = x - 0.5;
    dx = 0.015*sin(y*6 + q5*2)*sx2;
    dy = -0.003 - 0.005*q1*cos(sx2*5);
    """
    curva = """
    t = sample*6.2832;
    u = sin(t*{a} + q4)*cos(t - q5*0.5);
    w = sin(t*{c} - q4*0.5) + 0.25*sin(t*4 + q5);
    s = 0.85 + 0.4*q1 + 0.04*value1;
    x = 0.5 + u*{ex}*q18*s*q19;
    y = 0.5 + w*{ey}*s*q19;
    r = {r}; g = {g}; b = {bb} + 0.25*q3;
    a = 0.85;
    """
    p.olas.append(Ola(samples=512, grueso=False, smoothing=0.3,
                      por_punto=curva.format(a="2", c="3", ex="0.7", ey="0.32",
                                             r="1", g="0.62", bb="0.18")))
    p.olas.append(Ola(samples=512, grueso=False, smoothing=0.3,
                      por_punto=curva.format(a="3", c="2", ex="0.5", ey="0.36",
                                             r="0.2", g="0.85", bb="0.75")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.94, 0.92, 0.88) - 0.02;
}"""
    p.comp = """shader_body
{
    float2 m = float2(0.5 + abs(uv.x - 0.5), uv.y);
    float2 m2 = float2(0.5 - abs(uv.x - 0.5), uv.y);
    float3 c = max(tex2D(sampler_main, m).xyz, tex2D(sampler_main, m2).xyz);
    c += GetBlur1(m)*float3(0.35, 0.25, 0.15) + GetBlur2(m)*float3(0.05, 0.1, 0.1);
""" + final(1.3) + "\n}"
    return p


def tunel_sereno():
    """Tunel en espiral lento: la imagen se enrosca hacia afuera; los medios tuercen los brazos."""
    p = nuevo("Tunel Sereno")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.006 + 0.025*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q10 = sin(time*0.05)*0.5 + 0.8;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.025 + 0.07*q1 - 0.02*rad;
    rot = (0.05 + 0.08*q2)*q10*(1.2 - rad*1.2);
    """
    p.olas.append(Ola(samples=400, grueso=False, smoothing=0.0, por_punto="""
    k = int(sample*4);
    u = sample*4 - k;
    an = k*1.5708 + q4;
    rr = 0.02 + u*(0.42 + 0.1*q1)/q19 + value1*0.01;
    x = 0.5 + rr*cos(an)*q19;
    y = 0.5 + rr*sin(an)*q19;
    r = if(k % 2, 0.25, 1); g = if(k % 2, 0.85, 0.7); b = if(k % 2, 0.75, 0.3);
    a = (1 - u*0.6)*0.9*below(u, 0.98);
    """))
    p.olas.append(Ola(samples=256, por_punto="""
    t = sample*6.2832;
    rr = 0.05 + 0.03*q3 + value2*0.02;
    x = 0.5 + rr*cos(t - q4)*q19;
    y = 0.5 + rr*sin(t - q4)*q19;
    r = 1; g = 0.93; b = 0.78; a = 0.4 + 0.6*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.96, 0.94) - 0.01;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.12, 0.1, 0.08);
    c += float3(0.015, 0.012, 0.006);
""" + final(1.3) + "\n}"
    return p


def plasma_olivo():
    """Plasma de senos cruzados (olivo -> ambar -> crema) que respira con el bajo."""
    p = nuevo("Plasma Olivo")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.006 + 0.03*q2)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.01 + 0.08*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    zoom = 1.0 + 0.02*q1; rot = 0;
    """
    p.olas.append(Ola(samples=256, por_punto="""
    t = sample*6.2832;
    x = 0.5 + 0.4*sin(t*2 + q4)*q19*1.8;
    y = 0.5 + (0.32*sin(t*3 - q4) + value1*0.06)*q19;
    r = 0.3; g = 0.9; b = 0.85; a = 0.2 + 0.5*q3;
    """))
    p.warp = """shader_body
{
    float2 d = uv - 0.5;
    float3 c = tex2D(sampler_main, 0.5 + d*0.99).xyz;
    ret = c*0.9 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float v = sin(d.x*4.0 + q4) + sin(d.y*5.0 - q4*0.7) + sin(r*9.0 - q5*1.5)
            + sin((d.x - d.y)*3.5 + q4*1.2);
    float s = 0.5 + 0.5*sin(v*1.3);
    float3 pal = lerp(float3(0.25, 0.3, 0.06), float3(1.0, 0.62, 0.18), s);
    pal = lerp(pal, float3(1.0, 0.92, 0.75), pow(s, 6.0));
    float3 c = pal*(0.28 + 0.35*q1) + tex2D(sampler_main, uv).xyz*0.8;
""" + final(1.2, 0.3) + "\n}"
    return p


def espirografo_crema():
    """Espirografo: dos hipotrocoides abiertos (crema y turquesa) con eco invertido."""
    p = nuevo("Espirografo Crema")
    p.base.update(decay=0.95, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.35, echo_orient=3)
    p.frame = ritmo() + f"""
    k = int(cuenta/8) % 3;
    obj = if(equal(k,0), 3, if(equal(k,1), 5, 4));
    nk = nk + (obj - nk)*min(0.04*dt, 1);
    q10 = nk;
    fa = fa + (0.006 + 0.04*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 1.0 + 0.045*q1;
    rot = 0.004 + 0.015*q2;
    """
    p.pixel = "zoom = zoom - 0.015*rad;"
    epi = """
    t = sample*6.2832*2;
    kk = q10 + {dk};
    dd = 0.7 + 0.25*sin(q4*0.3) + 0.2*q3;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t) - dd*sin(t*kk - q4*{s});
    sc = (0.40 + 0.06*q1 + 0.02*value1)/(1 + dd);
    x = 0.5 + px*sc*1.8*q18*q19;
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g}; b = {b}; a = 0.5 + 0.25*q1;
    """
    p.olas.append(Ola(samples=420, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="1", dk="0.5", r="1", g="0.9", b="0.7")))
    p.olas.append(Ola(samples=420, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="-1", dk="1.25", r="0.15", g="0.8", b="0.75")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.96, 0.95, 0.93) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.2 + GetBlur3(uv)*float3(0.08, 0.06, 0.03);
""" + final(1.15) + "\n}"
    return p


def caleidoscopio_turquesa():
    """Caleidoscopio de 6 sectores sobre un feedback que gira; el bajo abre el radio."""
    p = nuevo("Caleidoscopio Turquesa")
    p.base.update(decay=0.92, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.003 + 0.02*q2)*dt;
    {acota("gi", DOSPI)}
    q4 = gi;
    q5 = 1.0 - 0.12*q1;
    zoom = 1.01 + 0.04*q1;
    rot = 0.006 + 0.02*q2;
    """
    p.pixel = "dx = 0.004*sin(y*8 + time*0.3); dy = 0.004*cos(x*7 - time*0.25);"
    p.olas.append(Ola(samples=300, por_punto="""
    t = sample*6.2832;
    rr = 0.18 + 0.08*sin(t*5 + q4*3) + value1*0.05;
    x = 0.5 + rr*cos(t)*q19*1.4 + 0.1*sin(q4*2);
    y = 0.5 + rr*sin(t*2)*q19;
    r = 1; g = 0.65 + 0.25*q3; b = 0.2 + 0.4*q3; a = 0.7;
    """))
    p.olas.append(Ola(samples=200, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001; y = rand(1000)*0.001;
    r = 0.2; g = 0.9; b = 0.8; a = 0.2 + 0.7*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.93, 0.95, 0.95) - 0.012;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d)*q5;
    float a = atan2(d.y, d.x) + q4;
    float sec = 1.0472;
    a = abs(a - sec*floor(a/sec) - sec*0.5);
    float2 m = 0.5 + float2(cos(a), sin(a))*r*aspect.yx;
    float3 c = tex2D(sampler_main, m).xyz + GetBlur1(m)*float3(0.1, 0.3, 0.28);
    c += float3(0.01, 0.025, 0.022);
""" + final(1.4) + "\n}"
    return p


def marmol_liquido():
    """Marmoleado: un campo de flujo suave arrastra chispas ambar y crema en vetas lentas."""
    p = nuevo("Marmol Liquido")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.004 + 0.02*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q5 = 0.004 + 0.006*q1 + 0.003*q2;
    zoom = 1.0;
    """
    p.pixel = """
    a1 = x*4.0 + q4;
    b1 = y*3.0 - q4*0.6 + 0.8*sin(x*2 + q4*0.3);
    dx = q5*(sin(a1)*cos(b1) + 0.4*cos(y*7 + q4));
    dy = q5*(-cos(a1)*sin(b1) + 0.4*sin(x*6 - q4));
    """
    p.olas.append(Ola(samples=420, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    k = rand(3);
    r = if(equal(k,0), 0.2, 1); g = if(equal(k,0), 0.85, if(equal(k,1), 0.65, 0.92));
    b = if(equal(k,0), 0.75, if(equal(k,1), 0.2, 0.75)) + 0.2*q3;
    a = 0.35 + 0.5*min(q1, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.982, 0.978, 0.972) - 0.004;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.2 + GetBlur1(uv)*float3(0.3, 0.25, 0.15);
    c += float3(0.02, 0.022, 0.01);
""" + final(1.5) + "\n}"
    return p


def moire_terciopelo():
    """Moire: dos redes de anillos con centros que orbitan; donde interfieren nacen franjas."""
    p = nuevo("Moire Terciopelo")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.003 + 0.02*q2)*dt;
    {acota("orb", DOSPI)}
    fb = fb + (0.02 + 0.12*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = orb; q5 = fb;
    q10 = 0.25*cos(orb); q11 = 0.15*sin(orb*1.3);
    zoom = 1.0 + 0.03*q1;
    rot = 0.003;
    """
    p.olas.append(Ola(samples=256, por_punto="""
    t = sample*6.2832;
    rr = 0.3 + 0.05*q1 + value1*0.04;
    x = 0.5 + rr*cos(t)*q19*1.6;
    y = 0.5 + rr*sin(t)*q19;
    r = 1; g = 0.7; b = 0.3; a = 0.2 + 0.5*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.88 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r1 = length(d - float2(q10, q11));
    float r2 = length(d + float2(q10, q11));
    float a1 = 0.5 + 0.5*sin(r1*60.0 - q5);
    float a2 = 0.5 + 0.5*sin(r2*60.0 - q5);
    float m = a1*a2;
    float f = 0.5 + 0.5*sin((r1 - r2)*12.0 + q4*3.0);
    float3 pal = lerp(float3(0.15, 0.65, 0.6), float3(1.0, 0.65, 0.2), f);
    float3 c = pal*m*(0.35 + 0.35*q1 + 0.2*q3) + tex2D(sampler_main, uv).xyz;
""" + final(1.3, 0.3) + "\n}"
    return p


def anillos_de_seda():
    """Poligonos concentricos (instancias) que giran a distinto paso y dejan estelas en feedback."""
    p = nuevo("Anillos de Seda")
    p.base.update(decay=0.96, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.004 + 0.03*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    zoom = 1.02 + 0.05*q1;
    rot = 0.005 + 0.02*q2;
    """
    p.pixel = "zoom = zoom + 0.01*sin(ang*3 + time*0.3)*rad;"
    p.figuras.append(Figura(lados=5, instancias=6, aditiva=True, a=0.0, a2=0.0, borde_a=0.8,
                            por_cuadro="""
    k = instance;
    rad = (0.1 + k*0.08)*(1 + 0.25*q1);
    ang = q4*(1 + k*0.3)*if(k % 2, -1, 1);
    sides = 3 + (k % 4);
    x = 0.5; y = 0.5;
    border_r = if(k % 2, 0.2, 1); border_g = if(k % 2, 0.85, 0.7 + 0.2*q3);
    border_b = if(k % 2, 0.78, 0.3);
    border_a = 0.55 + 0.4*min(q1, 1);
    """))
    p.olas.append(Ola(samples=200, grueso=False, puntos=True, por_punto="""
    t = sample*6.2832;
    rr = 0.45*sqrt(rand(1000)*0.001);
    x = 0.5 + rr*cos(t*7 + q4)*q19*1.6;
    y = 0.5 + rr*sin(t*7 + q4)*q19;
    r = 1; g = 0.93; b = 0.78; a = 0.6*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.96, 0.93) - 0.005;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.5, 0.45, 0.3) + GetBlur2(uv)*float3(0.25, 0.3, 0.25) + float3(0.02, 0.02, 0.012);
""" + final(1.4) + "\n}"
    return p


PRESETS = [cinta_de_ambar, tunel_sereno, plasma_olivo, espirografo_crema,
           caleidoscopio_turquesa, marmol_liquido, moire_terciopelo, anillos_de_seda]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
