"""Genera los presets projectK de Folk (folk, acustico, cantautor, country suave).

Uso: python gen_folk.py   -> regenera todo en presets_projectK/Folk

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos. Nada figurativo.
El genero se nota en la paleta (verde musgo, cafe, crema, azul palido), en un movimiento
organico, lento y calido (caidas largas, giros suaves que respiran) y en la respuesta al ritmo:
- graves (q1) -> pulso de escala/zoom y brillo;
- medios (q2) -> giro y forma de las curvas (guitarra, voz);
- agudos (q3) -> destellos finos (cuerdas punteadas).

Tecnicas (una por preset):
1. Espejo de Musgo     - Rorschach: curvas finas reflejadas izquierda/derecha con estelas.
2. Tunel Sereno        - tunel en espiral por zoom/rot por pixel con rayos que se enroscan.
3. Plasma Tibio        - plasma de interferencia de senos en el comp.
4. Espirografo Crema   - espirografo (hipotrocoide) con eco de video en espejo.
5. Moire de Lino       - moire de anillos concentricos de dos centros que derivan.
6. Vetas Tibias        - campo de flujo que concentra chispas en filamentos.
7. Caleidoscopio Verde - plegado polar de la imagen (caleidoscopio de 6 gajos) sobre feedback.
8. Remolino Lento      - dos vortices que orbitan y enroscan anillos de puntos.

Aspecto: en shaders (uv - 0.5)/aspect.yx; en olas R*q19 en los dos ejes; q18 estira lo ancho.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Folk")
GENERO = "Folk"
DOSPI = 6.2832


def ritmo(kb=0.86, km=0.90, kt=0.80, refr=0.2, umbral=1.2):
    """Bloque per_frame comun (folk: caidas largas y suaves).
    q1 graves, q2 medios, q3 agudos, q6 golpes, q7 envolvente del golpe, q8/q9/q19/q18 aspecto."""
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
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def final(ganancia=1.4, pulso=0.18):
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def espejo_de_musgo():
    p = nuevo("Espejo de Musgo")
    p.base.update(decay=0.82, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    tor = tor + (0.004 + 0.03*q2)*dt*(0.7 + 0.3*sin(time*0.13));
    {acota("tor", DOSPI*10)}
    ab = ab + (0.003 + 0.01*q3)*dt;
    {acota("ab", DOSPI*10)}
    q4 = tor; q5 = ab;
    zoom = 1.01 + 0.04*q1;
    """
    p.pixel = """
    sx2 = x - 0.5;
    dx = 0.015*sin(y*7 + q5*2)*sx2;
    dy = -0.003 - 0.005*q1*cos(sx2*6);
    """
    curva = """
    t = sample*6.2832;
    u = sin(t*{a} + q4)*cos(t*{b} - q5*0.7);
    w = sin(t*{c} - q4*0.6) + 0.3*sin(t*4 + q5);
    s = 0.85 + 0.3*q1 + 0.05*value1;
    x = 0.5 + u*{ex}*q18*s*q19;
    y = 0.5 + w*{ey}*s*q19;
    r = {r}; g = {g}; b = {bb} + 0.2*q3;
    a = 0.85;
    """
    p.olas.append(Ola(samples=512, grueso=False, smoothing=0.3,
                      por_punto=curva.format(a="2", b="1", c="3", ex="0.75", ey="0.32",
                                             r="0.45", g="0.75", bb="0.25")))
    p.olas.append(Ola(samples=512, grueso=False, smoothing=0.3,
                      por_punto=curva.format(a="3", b="2", c="1", ex="0.55", ey="0.38",
                                             r="0.95", g="0.88", bb="0.65")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.86, 0.93, 0.84) - 0.024;
}"""
    p.comp = """shader_body
{
    float2 m = float2(0.5 + abs(uv.x - 0.5), uv.y);
    float2 m2 = float2(0.5 - abs(uv.x - 0.5), uv.y);
    float3 c = max(tex2D(sampler_main, m).xyz, tex2D(sampler_main, m2).xyz);
    c += GetBlur1(m)*float3(0.25, 0.35, 0.15) + GetBlur2(m)*float3(0.08, 0.06, 0.03);
""" + final(1.25) + "\n}"
    return p


def tunel_sereno():
    p = nuevo("Tunel Sereno")
    p.base.update(decay=0.94, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.007 + 0.03*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q10 = sin(time*0.07);
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.03 + 0.06*q1 - 0.025*rad;
    rot = (0.06 + 0.08*q2)*(0.4 + 0.6*q10)*(1.2 - rad*1.2);
    """
    p.olas.append(Ola(samples=600, grueso=False, smoothing=0.0, por_punto="""
    k = int(sample*5);
    u = sample*5 - k;
    an = k*1.2566 + q4;
    rr = 0.02 + u*(0.45 + 0.1*q1)/q19 + value1*0.01;
    x = 0.5 + rr*cos(an)*q19;
    y = 0.5 + rr*sin(an)*q19;
    r = if(k % 2, 0.4, 0.9); g = if(k % 2, 0.6, 0.8); b = if(k % 2, 0.25, 0.55);
    a = (1 - u*0.6)*0.9*below(u, 0.98);
    """))
    p.olas.append(Ola(samples=256, grueso=False, por_punto="""
    t = sample*6.2832;
    rr = 0.04 + 0.03*q3 + value2*0.03;
    x = 0.5 + rr*cos(t - q4)*q19;
    y = 0.5 + rr*sin(t - q4)*q19;
    r = 0.65; g = 0.8; b = 0.95; a = 0.4 + 0.6*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.96, 0.97, 0.93) - 0.01;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.1, 0.12, 0.06);
    c += float3(0.012, 0.012, 0.006);
""" + final(1.3) + "\n}"
    return p


def plasma_tibio():
    p = nuevo("Plasma Tibio")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.008 + 0.03*q2)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.012 + 0.1*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    zoom = 1.0 + 0.02*q1;
    """
    p.olas.append(Ola(samples=256, por_punto="""
    t = sample*6.2832;
    x = 0.5 + 0.42*sin(t*2 + q4)*q19*1.8;
    y = 0.5 + (0.35*sin(t*3 - q4) + value1*0.08)*q19;
    r = 0.95; g = 0.9; b = 0.7; a = 0.2 + 0.4*q3;
    """))
    p.warp = """shader_body
{
    float2 d = uv - 0.5;
    float3 c = tex2D(sampler_main, 0.5 + d*0.988).xyz;
    ret = c*float3(0.9, 0.93, 0.9) - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float v = sin(d.x*5.0 + q4) + sin(d.y*7.0 - q4*0.7) + sin(r*12.0 - q5*1.5)
            + sin((d.x - d.y)*4.0 + q4*1.2);
    float suave = 0.5 + 0.5*sin(v*1.3 + q4*0.4);
    float fino = pow(abs(sin(v*2.0)), 8.0);
    float3 pal = lerp(float3(0.22, 0.32, 0.1), float3(0.45, 0.28, 0.13), suave);
    pal = lerp(pal, float3(0.55, 0.7, 0.85), saturate(sin(v*0.7 - q5*0.3))*0.5);
    float3 c = pal*(0.35 + 0.25*q1) + float3(0.9, 0.85, 0.65)*fino*(0.25 + 0.5*q3);
    c += tex2D(sampler_main, uv).xyz*0.6;
""" + final(1.2) + "\n}"
    return p


def espirografo_crema():
    p = nuevo("Espirografo Crema")
    p.base.update(decay=0.94, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.4, echo_orient=1)
    p.frame = ritmo() + f"""
    k = int(cuenta/8) % 3;
    obj = if(equal(k,0), 3, if(equal(k,1), 5, 4));
    nk = nk + (obj - nk)*min(0.04*dt, 1);
    q10 = nk;
    fa = fa + (0.008 + 0.04*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 1.0 + 0.035*q1;
    rot = 0.006 + 0.015*q2;
    """
    p.pixel = "zoom = zoom - 0.015*rad;"
    hipo = """
    t = sample*6.2832*3;
    kk = q10 + {dk};
    dd = 0.7 + 0.25*sin(q4*0.3) + 0.2*q3;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t) - dd*sin(t*kk + q4*{s});
    sc = (0.40 + 0.06*q1 + 0.02*value1)/(1 + dd);
    x = 0.5 + px*sc*1.6*q18*q19;
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g}; b = {b}; a = 0.55 + 0.2*q1;
    """
    p.olas.append(Ola(samples=480, grueso=False, smoothing=0.0,
                      por_punto=hipo.format(s="1", dk="0.33", r="0.95", g="0.88", b="0.68")))
    p.olas.append(Ola(samples=480, grueso=False, smoothing=0.0,
                      por_punto=hipo.format(s="-1", dk="1.5", r="0.5", g="0.65", b="0.9")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.96, 0.93) - 0.007;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.15, 0.2, 0.1) + GetBlur3(uv)*0.06;
    c += float3(0.012, 0.014, 0.006);
""" + final(1.1) + "\n}"
    return p


def moire_de_lino():
    p = nuevo("Moire de Lino")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    or1 = or1 + (0.003 + 0.012*q2)*dt;
    {acota("or1", DOSPI)}
    fr = fr + (0.01 + 0.06*q1)*dt;
    {acota("fr", DOSPI*20)}
    q4 = or1; q5 = fr;
    q10 = 0.22*cos(or1); q11 = 0.14*sin(or1*1.3);
    zoom = 1.0;
    """
    p.olas.append(Ola(samples=300, grueso=False, por_punto="""
    t = sample*6.2832;
    rr = 0.12 + 0.04*q1 + value1*0.04;
    x = 0.5 + rr*cos(t)*q19*q18*1.4;
    y = 0.5 + rr*sin(t)*q19;
    r = 0.95; g = 0.9; b = 0.7; a = 0.3 + 0.5*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.9 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r1 = length(d - float2(q10, q11));
    float r2 = length(d + float2(q10, q11));
    float a1 = 0.5 + 0.5*sin(r1*60.0 - q5*2.0);
    float a2 = 0.5 + 0.5*sin(r2*60.0 - q5*2.0 + q4);
    float m = a1*a2;
    float3 col = lerp(float3(0.28, 0.38, 0.14), float3(0.9, 0.84, 0.64), m);
    col = lerp(col, float3(0.42, 0.26, 0.12), saturate(abs(a1 - a2))*0.6);
    float3 c = col*(0.4 + 0.25*q1 + 0.2*m*q3);
    c += tex2D(sampler_main, uv).xyz*0.5;
""" + final(1.1) + "\n}"
    return p


def vetas_tibias():
    p = nuevo("Vetas Tibias")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.005 + 0.025*q2 + 0.03*q3)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q5 = 0.004 + 0.005*q3 + 0.003*q1;
    zoom = 1.0;
    """
    p.pixel = """
    a1 = x*5.0 + q4;
    b1 = y*4.0 - q4*0.6 + 0.8*sin(x*2.2 + q4*0.4);
    dx = q5*(sin(a1)*cos(b1) + 0.4*cos(y*9 + q4*1.4));
    dy = q5*(-cos(a1)*sin(b1) + 0.4*sin(x*8 - q4*1.1));
    """
    p.olas.append(Ola(samples=420, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 0.8; g = 0.65 + 0.2*q3; b = 0.4 + 0.3*q3;
    a = 0.4 + 0.4*min(q1, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.975, 0.98, 0.97) - 0.0045;
}"""
    # rampa: cafe -> musgo -> crema; las crestas finas en azul palido
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = saturate(dot(c, float3(0.4, 0.4, 0.2))*1.6);
    float3 col = lerp(float3(0.35, 0.2, 0.08), float3(0.4, 0.55, 0.2), saturate(l*2.0));
    col = lerp(col, float3(0.95, 0.9, 0.72), saturate(l*2.0 - 1.0));
    col *= saturate(l*3.0);
    c = col + GetBlur1(uv)*float3(0.2, 0.25, 0.3);
""" + final(1.6) + "\n}"
    return p


def caleidoscopio_verde():
    p = nuevo("Caleidoscopio Verde")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.003 + 0.02*q2)*dt;
    {acota("gi", DOSPI)}
    q4 = gi;
    zoom = 1.015 + 0.04*q1;
    rot = 0.004 + 0.01*q2;
    """
    p.pixel = "dx = 0.004*sin(y*8 + q4*3); dy = 0.004*cos(x*7 - q4*2);"
    p.olas.append(Ola(samples=320, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.18 + 0.08*sin(t*3 + q4*2) + value1*0.06 + 0.1*q1;
    x = 0.5 + rr*cos(t + q4)*q19;
    y = 0.5 + rr*sin(t*2 - q4)*q19;
    r = 0.45; g = 0.7; b = 0.3; a = 0.8;
    """))
    p.olas.append(Ola(samples=200, grueso=False, puntos=True, por_punto="""
    t = sample*6.2832;
    rr = 0.3*sample + 0.05;
    x = 0.5 + rr*cos(t*5 - q4*3)*q19;
    y = 0.5 + rr*sin(t*5 - q4*3)*q19;
    r = 0.7; g = 0.82; b = 0.95; a = 0.2 + 0.8*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.965, 0.94) - 0.008;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x) + q4;
    float seg = 1.0472;
    float f = a/seg;
    a = abs(frac(f)*2.0 - 1.0)*seg*0.5;
    float2 k = 0.5 + float2(cos(a), sin(a))*r*aspect.yx;
    float3 c = tex2D(sampler_main, k).xyz + GetBlur1(k)*float3(0.2, 0.18, 0.1);
    c = c*float3(0.9, 1.0, 0.8)*(0.7 + 0.6*min(q1, 1.0)) + float3(0.02, 0.015, 0.005);
""" + final(1.3, 0.4) + "\n}"
    return p


def remolino_lento():
    p = nuevo("Remolino Lento")
    p.base.update(decay=0.98, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.003 + 0.015*q2)*dt;
    {acota("orb", DOSPI)}
    q4 = orb;
    q10 = 0.5 + 0.2*cos(orb)*q8;   q11 = 0.5 + 0.2*sin(orb)*q9;
    q12 = 0.5 - 0.2*cos(orb)*q8;   q13 = 0.5 - 0.2*sin(orb)*q9;
    q16 = 0.004 + 0.004*q1 + 0.002*q2;
    zoom = 1.0;
    """
    p.pixel = """
    ax = x - q10; ay = y - q11; d1 = ax*ax + ay*ay + 0.008;
    bx = x - q12; by = y - q13; d2 = bx*bx + by*by + 0.008;
    dx = q16*(-ay/d1 - by/d2);
    dy = q16*(ax/d1 + bx/d2);
    zoom = 1.004 + 0.025*q1 - 0.012*rad;
    """
    p.olas.append(Ola(samples=512, grueso=True, puntos=True, por_punto="""
    k = int(sample*8);
    u = sample*8 - k;
    an = k*0.7854 + q4*2;
    rr = 0.04 + u*0.42 + value1*0.02;
    x = 0.5 + rr*cos(an)*q19*1.7;
    y = 0.5 + rr*sin(an)*q19;
    r = if(k % 2, 0.45, 0.6); g = if(k % 2, 0.6, 0.45); b = if(k % 2, 0.25, 0.22);
    r = r + 0.3*q3; g = g + 0.3*q3; b = b + 0.5*q3;
    a = (0.45 + 0.55*min(q1 + q7*0.5, 1))*below(u, 0.97);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.965, 0.95) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.35;
    c *= 0.6 + 0.9*min(q1 + q7*0.3, 1.0);
    c += float3(0.02, 0.022, 0.01);
""" + final(1.6, 0.4) + "\n}"
    return p


PRESETS = [espejo_de_musgo, tunel_sereno, plasma_tibio, espirografo_crema,
           moire_de_lino, vetas_tibias, caleidoscopio_verde, remolino_lento]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
