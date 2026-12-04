"""Genera los presets projectK de Cumbia Rebajada (cumbia rebajada de Monterrey).

Uso: python gen_cumbia_rebajada.py   -> regenera todo en presets_projectK/Cumbia Rebajada

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos. Nada figurativo.
El genero se nota en la paleta (morado, verde neon, azul), en el movimiento (todo en camara
lenta, giros pesados, estelas muy largas) y en la respuesta al ritmo: graves arrastrados que
empujan zoom/escala/brillo con caidas lentas; medios -> giro y forma; agudos -> chispa fina.

Tecnicas (una por preset):
1. Espejo Arrastrado   - curvas rorschach reflejadas con estelas que suben.
2. Tunel Profundo      - tunel en espiral por zoom/rot por pixel.
3. Plasma Espeso       - plasma de interferencia senoidal en el comp.
4. Espirografo Lento   - hipotrocoides con eco de video invertido.
5. Moire Morado        - dos familias de anillos concentricos que interfieren.
6. Caleidoscopio Denso - pliegue angular de 6 sectores sobre el feedback.
7. Humo Neon           - campo de flujo que arrastra chispas en vetas.
8. Ondas Hundidas      - anillos que nacen en el borde y se hunden al centro (zoom < 1).

Aspecto: en shaders (uv - 0.5)/aspect.yx; en olas radio*q19; q18 estira al formato ancho.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola  # noqa: E402

GENERO = "Cumbia Rebajada"
CARPETA = os.path.join(RAIZ, "presets_projectK", GENERO)
DOSPI = 6.2832


def ritmo(kb=0.90, km=0.92, kt=0.80, refr=0.30, umbral=1.2):
    """per_frame comun (caidas lentas: graves arrastrados). q1 graves, q2 medios, q3 agudos,
    q6 contador de golpes, q7 envolvente del golpe, q8/q9/q19 aspecto, q18 factor de ancho."""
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
def espejo_arrastrado():
    p = nuevo("Espejo Arrastrado")
    p.base.update(decay=0.90, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    tor = tor + (0.003 + 0.02*q2)*dt;
    {acota("tor", DOSPI*10)}
    ab = ab + (0.002 + 0.006*q3)*dt;
    {acota("ab", DOSPI*10)}
    q4 = tor; q5 = ab;
    zoom = 1.006 + 0.03*q1;
    """
    p.pixel = """
    sx2 = x - 0.5;
    dx = 0.012*sin(y*6 + q5*2)*sx2;
    dy = -0.003 - 0.004*q1*cos(sx2*5);
    """
    curva = """
    t = sample*6.2832;
    u = sin(t*{a} + q4) * cos(t*{b} - q5*0.7);
    w = sin(t*{c} - q4*0.6) + 0.3*sin(t*4 + q5);
    s = 0.85 + 0.35*q1 + 0.05*value1;
    x = 0.5 + u*{ex}*q18*s*q19;
    y = 0.5 + w*{ey}*s*q19;
    r = {r}; g = {g}; b = {bb} + 0.2*q3;
    a = 0.85;
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.4,
                      por_punto=curva.format(a="2", b="1", c="3", ex="0.75", ey="0.32",
                                             r="0.7", g="0.1", bb="1")))
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.4,
                      por_punto=curva.format(a="3", b="2", c="1", ex="0.55", ey="0.38",
                                             r="0.2", g="1", bb="0.4")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.96, 0.98) - 0.012;
}"""
    p.comp = """shader_body
{
    float2 m = float2(0.5 + abs(uv.x - 0.5), uv.y);
    float2 m2 = float2(0.5 - abs(uv.x - 0.5), uv.y);
    float3 c = max(tex2D(sampler_main, m).xyz, tex2D(sampler_main, m2).xyz);
    c += GetBlur1(m)*float3(0.3, 0.15, 0.4) + GetBlur2(m)*float3(0.1, 0.05, 0.15);
""" + final(1.3) + "\n}"
    return p


def tunel_profundo():
    p = nuevo("Tunel Profundo")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.004 + 0.015*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.02 + 0.05*q1 - 0.02*rad;
    rot = (0.05 + 0.06*q2)*(1.2 - rad*1.2);
    """
    p.olas.append(Ola(samples=600, aditiva=True, grueso=False, smoothing=0.0, por_punto="""
    k = int(sample*5);
    u = sample*5 - k;
    an = k*1.2566 + q4;
    rr = 0.02 + u*(0.45 + 0.1*q1)/q19 + value1*0.01;
    x = 0.5 + rr*cos(an)*q19;
    y = 0.5 + rr*sin(an)*q19;
    r = if(k % 2, 0.6, 0.1); g = if(k % 2, 0.1, 1); b = if(k % 2, 1, 0.5);
    a = (1 - u*0.6)*0.9*below(u, 0.98);
    """))
    p.olas.append(Ola(samples=256, aditiva=True, grueso=False, por_punto="""
    t = sample*6.2832;
    rr = 0.04 + 0.03*q3 + value2*0.03;
    x = 0.5 + rr*cos(t - q4)*q19;
    y = 0.5 + rr*sin(t - q4)*q19;
    r = 0.5; g = 1; b = 0.7; a = 0.4 + 0.6*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.96, 0.97, 0.99) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.1, 0.08, 0.16);
    c += float3(0.01, 0.0, 0.02);
""" + final(1.3) + "\n}"
    return p


def plasma_espeso():
    p = nuevo("Plasma Espeso")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.005 + 0.025*q2)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.008 + 0.06*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    zoom = 1.0 + 0.015*q1;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    x = 0.5 + 0.42*sin(t*2 + q4)*q19*1.8;
    y = 0.5 + (0.35*sin(t*3 - q4) + value1*0.08)*q19;
    r = 0.3; g = 1; b = 0.5; a = 0.2 + 0.4*q3;
    """))
    p.warp = """shader_body
{
    float2 d = uv - 0.5;
    float3 c = tex2D(sampler_main, 0.5 + d*0.99).xyz;
    ret = c*0.94 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float v = sin(d.x*5.0 + q4) + sin(d.y*6.0 - q4*0.8) + sin(r*10.0 - q5*1.5)
            + sin((d.x - d.y)*4.0 + q4*1.3);
    float fino = pow(abs(sin(v*1.8)), 8.0);
    float suave = 0.5 + 0.5*sin(v*0.9 + q4*0.5);
    float3 pal = lerp(float3(0.45, 0.0, 0.7), float3(0.0, 0.25, 0.9), suave);
    float3 c = pal*(0.14 + 0.6*suave*(0.5 + 0.5*q1)) + float3(0.2, 1.0, 0.4)*fino*(0.25 + 0.5*q3);
    c += tex2D(sampler_main, uv).xyz*0.6;
""" + final(1.2) + "\n}"
    return p


def espirografo_lento():
    p = nuevo("Espirografo Lento")
    p.base.update(decay=0.96, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.4, echo_orient=3)
    p.frame = ritmo() + f"""
    k = int(cuenta/8) % 3;
    obj = if(equal(k,0), 3, if(equal(k,1), 5, 7));
    nk = nk + (obj - nk)*min(0.02*dt, 1);
    q10 = nk;
    fa = fa + (0.004 + 0.02*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 1.0 + 0.03*q1;
    rot = 0.004 + 0.01*q2;
    """
    p.pixel = "zoom = zoom - 0.015*rad;"
    epi = """
    t = sample*6.2832*2;
    kk = q10 + {dk};
    dd = 0.8 + 0.3*sin(q4*0.3) + 0.2*q3;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t) - dd*sin(t*kk - q4*{s});
    sc = (0.40 + 0.06*q1 + 0.02*value1)/(1 + dd);
    x = 0.5 + px*sc*1.6*q18*q19;
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g}; b = {b}; a = 0.45 + 0.2*q1;
    """
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="1", dk="0.5", r="0.65", g="0.1", b="1")))
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="-1", dk="1.25", r="0.2", g="1", b="0.45")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.96, 0.97, 0.985) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.2 + GetBlur3(uv)*0.08;
    c += float3(0.01, 0.0, 0.02);
""" + final(1.1) + "\n}"
    return p


def moire_morado():
    p = nuevo("Moire Morado")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.003 + 0.012*q2)*dt;
    {acota("fa", DOSPI*10)}
    fb = fb + (0.01 + 0.05*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    q10 = 0.18*cos(fa*1.3); q11 = 0.12*sin(fa);
    zoom = 1.0;
    """
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 0.4; g = 1; b = 0.6; a = 0.3*q3;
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
    float bat = 0.5 + 0.5*sin((r1 - r2)*30.0 + q4*2.0);
    float3 c = lerp(float3(0.35, 0.0, 0.6), float3(0.05, 0.2, 0.85), bat)*m*(1.1 + 0.8*q1) + float3(0.04, 0.0, 0.08);
    c += float3(0.1, 0.9, 0.4)*pow(m, 6.0)*(0.15 + 0.4*q3);
    c += tex2D(sampler_main, uv).xyz;
""" + final(1.3) + "\n}"
    return p


def caleidoscopio_denso():
    p = nuevo("Caleidoscopio Denso")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.002 + 0.012*q2)*dt;
    {acota("gi", DOSPI)}
    q4 = gi;
    zoom = 1.01 + 0.07*q1;
    rot = 0.003 + 0.008*q2;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.12 + 0.06*q1 + value1*0.05;
    x = 0.5 + (0.15*cos(q4*3) + rr*cos(t*2 + q4))*q19;
    y = 0.5 + (0.1*sin(q4*2) + rr*sin(t*3))*q19;
    r = 0.6 + 0.4*sin(t); g = 0.2 + 0.8*q3; b = 1; a = 0.8;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.97, 0.98) - 0.008;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x) + q4;
    float s = 1.0472;
    a = abs(a - s*floor(a/s + 0.5));
    float2 k = 0.5 + float2(cos(a), sin(a))*r*aspect.yx;
    float3 c = tex2D(sampler_main, k).xyz*1.2 + GetBlur1(k)*float3(0.25, 0.3, 0.4);
    c += float3(0.02, 0.0, 0.03);
""" + final(1.3, 0.6) + "\n}"
    return p


def humo_neon():
    p = nuevo("Humo Neon")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.003 + 0.012*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q5 = 0.003 + 0.004*q1 + 0.002*q3;
    zoom = 1.0;
    """
    p.pixel = """
    a1 = x*5.0 + q4;
    b1 = y*4.0 - q4*0.7 + 0.8*sin(x*2.0 + q4*0.4);
    dx = q5*(sin(a1)*cos(b1) + 0.4*cos(y*8 + q4*1.3));
    dy = q5*(-cos(a1)*sin(b1) + 0.4*sin(x*7 - q4));
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=True, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    k = rand(3);
    r = if(equal(k,0), 0.7, 0.1); g = if(equal(k,1), 1, 0.15); b = if(equal(k,0), 1, 0.6);
    a = 0.4 + 0.4*min(q1, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.994 - 0.0015;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*2.5 + GetBlur1(uv)*float3(0.8, 0.8, 1.2) + GetBlur2(uv)*float3(0.4, 0.3, 0.8);
    c += float3(0.04, 0.0, 0.08);
""" + final(1.6) + "\n}"
    return p


def ondas_hundidas():
    p = nuevo("Ondas Hundidas")
    p.base.update(decay=0.97, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.003 + 0.01*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 0.985 - 0.02*q1 + 0.006*sin(ang*4 + q4*2)*q2;
    rot = 0.004*sin(rad*6 - q4);
    """
    p.olas.append(Ola(samples=400, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.48 + 0.04*sin(t*6 + q4*3) + value1*0.04;
    x = 0.5 + rr*cos(t)*q19*q18*1.2;
    y = 0.5 + rr*sin(t)*q19;
    r = 0.6 + 0.4*sin(q4); g = 0.15 + 0.6*q3; b = 1; a = 0.7 + 0.3*q1;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.965, 0.99, 0.975) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = dot(c, float3(0.33, 0.33, 0.34));
    float3 col = lerp(float3(0.4, 0.0, 0.8), float3(0.1, 1.0, 0.5), saturate(l*1.6 - 0.4));
    c = col*l*1.6 + GetBlur2(uv)*float3(0.2, 0.1, 0.35) + float3(0.015, 0.0, 0.03);
""" + final(1.4) + "\n}"
    return p


PRESETS = [espejo_arrastrado, tunel_profundo, plasma_espeso, espirografo_lento,
           moire_morado, caleidoscopio_denso, humo_neon, ondas_hundidas]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
