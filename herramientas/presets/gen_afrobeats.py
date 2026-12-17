"""Genera los presets projectK de Afrobeats.

Uso: python gen_afrobeats.py   -> regenera todo en presets_projectK/Afrobeats

Estilo ABSTRACTO y PSICODELICO (feedback, estelas, simetrias, remolinos). Nada figurativo.
El genero se nota en la paleta (naranja, verde, amarillo, morado), en un balanceo relajado
(vaiven lento de centro y giro) y en la polirritmia 3 contra 2 (fases q21 y q22 que avanzan
con los golpes de bajo; q23 marca el acento donde coinciden).
- graves (q1) -> pulso de escala/zoom/brillo; medios (q2) -> giro y forma; agudos (q3) -> chispas.

Tecnicas:
1. Caleidoscopio Tres Dos: espejo de 6 gajos en el comp sobre curvas con estela.
2. Moire Polirritmico: dos familias de anillos que interfieren.
3. Tunel de Vaiven: tunel de zoom por pixel con el centro balanceandose.
4. Espirografo Hemiola: epitrocoides 3:2 con eco de video invertido.
5. Plasma de Sol Morado: plasma senoidal en shader con rampa de paleta.
6. Remolino Verde: liquido de feedback con remolinos y realce de bordes.
7. Ondas Entrelazadas: tres ondas horizontales con estela ondulada (warp por pixel).
8. Chispas en Espiral: particulas arrastradas por dos vortices que se columpian.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Afrobeats")
GENERO = "Afrobeats"
DOSPI = 6.2832


def ritmo(kb=0.86, km=0.88, kt=0.78, refr=0.16, umbral=1.2):
    """Bloque per_frame comun (caidas medias, groove relajado).

    q1 graves, q2 medios, q3 agudos, q6 contador de golpes, q7 envolvente del golpe,
    q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de ancho,
    q20 balanceo (-1..1, lento), q21/q22 fases 3 y 2 (0..1), q23 acento del cruce 3:2.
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
    bal = bal + (0.012 + 0.02*vm)*dt;
    bal = bal - int(bal/{DOSPI*10:.4f})*{DOSPI*10:.4f};
    f6 = cuenta % 6;
    ac = if(golpe*equal(f6, 0), 1, ac*pow(0.9, dt));
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    q20 = sin(bal);
    q21 = (cuenta % 3)/3; q22 = (cuenta % 2)/2;
    q23 = ac;
    """


def acota(var, periodo):
    return f"{var} = {var} - int({var}/{periodo:.4f})*{periodo:.4f};"


def final(ganancia=1.4, pulso=0.18):
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def caleidoscopio():
    p = nuevo("Caleidoscopio Tres Dos")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.008 + 0.04*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    q5 = 0.15*q20 + 0.3*q23;
    zoom = 1.01 + 0.05*q1; rot = 0.01*q20;
    """
    p.pixel = "dy = 0.003*sin(x*8 + q4);"
    for (fa, fb, r, g, b) in (("3", "2", "1", "0.5", "0.05"), ("2", "3", "0.3", "1", "0.2")):
        p.olas.append(Ola(samples=400, aditiva=True, grueso=False, smoothing=0.2, por_punto=f"""
    t = sample*6.2832;
    rr = (0.18 + 0.12*sin(t*{fa} + q4) + 0.05*q1 + value1*0.05);
    x = 0.5 + rr*cos(t*{fb} - q4*0.5)*q19*1.4;
    y = 0.5 + rr*sin(t*{fa})*q19*1.4;
    r = {r}; g = {g} + 0.2*q3; b = {b} + 0.3*q3; a = 0.8;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.96, 0.93, 0.9) - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x) + q5;
    float s = 1.0472;
    a = abs(a - s*floor(a/s + 0.5));
    float2 m = 0.5 + float2(cos(a), sin(a))*r*aspect.yx*0.9;
    float3 c = tex2D(sampler_main, m).xyz + GetBlur1(m)*float3(0.35, 0.2, 0.4);
    c += float3(0.04, 0.0, 0.05);
""" + final(1.4) + "\n}"
    return p


def moire():
    p = nuevo("Moire Polirritmico")
    p.base.update(decay=0.85, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.01 + 0.04*q2)*dt;
    {acota("fa", DOSPI*10)}
    fb = fb + (0.02 + 0.12*q1)*dt;
    {acota("fb", DOSPI*10)}
    q4 = fa; q5 = fb;
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=200, aditiva=True, grueso=True, puntos=True, por_punto="""
    x = rand(1000)*0.001; y = rand(1000)*0.001;
    r = 1; g = 1; b = 0.5; a = 0.6*q3;
    """))
    p.warp = """shader_body
{
    ret = tex2D(sampler_main, uv).xyz*0.8 - 0.02;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float2 c1 = float2(0.35*cos(q4), 0.2*sin(q4*1.5));
    float2 c2 = float2(-0.35*cos(q4*0.66), -0.2*sin(q4));
    float v1 = sin(length(d - c1)*60.0 - q5*3.0);
    float v2 = sin(length(d - c2)*40.0 - q5*2.0);
    float m = 0.5 + 0.5*v1*v2;
    float k = 0.5 + 0.5*sin(d.x*3.0 + q4);
    float3 pal = lerp(float3(1.0, 0.45, 0.0), float3(0.55, 0.1, 0.8), k);
    pal = lerp(pal, float3(0.2, 0.9, 0.2), 0.5 + 0.5*sin(d.y*4.0 - q4*0.7));
    float3 c = pal*(0.08 + 0.7*pow(m, 3.0)) + tex2D(sampler_main, uv).xyz;
""" + final(1.3, 0.25) + "\n}"
    return p


def tunel():
    p = nuevo("Tunel de Vaiven")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.01 + 0.05*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    cx = 0.5 + 0.12*q20*q8; cy = 0.5 + 0.06*sin(bal*1.5)*q9;
    q10 = cx; q11 = cy;
    """
    p.pixel = """
    zoom = 1.04 + 0.08*q1 - 0.03*rad;
    rot = 0.03*q20 + 0.04*q2;
    """
    p.olas.append(Ola(samples=360, aditiva=True, grueso=True, smoothing=0.0, por_punto="""
    t = sample*6.2832;
    k = int(sample*4);
    rr = 0.05 + 0.02*q1 + value1*0.02;
    x = q10 + rr*cos(t*5 + q4)*q19;
    y = (1 - q11) + rr*sin(t*5 + q4)*q19;
    r = if(k % 2, 1, 0.5); g = if(k % 2, 0.55, 0.1); b = if(k % 2, 0.0, 0.85); a = 0.9;
    """))
    p.olas.append(Ola(samples=128, aditiva=True, grueso=False, puntos=True, por_punto="""
    t = sample*6.2832;
    x = q10 + 0.12*cos(t*7 - q4)*q19; y = (1 - q11) + 0.12*sin(t*7 - q4)*q19;
    r = 0.6; g = 1; b = 0.2; a = 0.3 + 0.7*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.95, 0.93) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.25, 0.2, 0.3);
    c += float3(0.03, 0.01, 0.04);
""" + final(1.3) + "\n}"
    return p


def espirografo():
    p = nuevo("Espirografo Hemiola")
    p.base.update(decay=0.93, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.4, echo_orient=1)
    p.frame = ritmo() + f"""
    fa = fa + (0.01 + 0.05*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    nk = nk + ((3 + 2*q22 + 3*q21) - nk)*min(0.06*dt, 1);
    q10 = nk;
    zoom = 1.0 + 0.03*q1; rot = 0.01*q20;
    """
    epi = """
    t = sample*6.2832*2;
    kk = q10 + {dk};
    dd = 0.9 + 0.2*sin(q4*0.4) + 0.2*q3;
    px = cos(t*{a}) + dd*cos(t*kk + q4*{s});
    py = sin(t*{b}) - dd*sin(t*kk - q4*{s});
    sc = (0.38 + 0.06*q1 + 0.02*value1)/(1 + dd);
    x = 0.5 + (0.1*q20 + px*sc*1.7*q18)*q19;
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g}; b = {bb}; a = 0.55 + 0.2*q1;
    """
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(a="3", b="2", s="1", dk="0.5", r="1", g="0.85", bb="0.1")))
    p.olas.append(Ola(samples=480, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(a="2", b="3", s="-1", dk="1.5", r="0.6", g="0.15", bb="1")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.97, 0.93) - 0.007;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.15, 0.3, 0.1) + GetBlur3(uv)*0.08;
    c += float3(0.02, 0.01, 0.03);
""" + final(1.2) + "\n}"
    return p


def plasma():
    p = nuevo("Plasma de Sol Morado")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.01 + 0.05*q2)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.015 + 0.1*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    zoom = 1.0 + 0.02*q1; rot = 0;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    x = 0.5 + (0.4*sin(t*3 + q4) + 0.1*q20)*q19*1.8;
    y = 0.5 + (0.35*sin(t*2 - q4) + value1*0.06)*q19;
    r = 1; g = 0.95; b = 0.4; a = 0.2 + 0.5*q3;
    """))
    p.warp = """shader_body
{
    float2 d = uv - 0.5;
    ret = tex2D(sampler_main, 0.5 + d*0.98).xyz*0.92 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float v = sin(d.x*5.0 + q4) + sin(d.y*6.0 - q4*1.3 + q20) + sin(length(d)*10.0 - q5*2.0)
            + sin((d.x - d.y)*4.0 + q4*0.7);
    float s = 0.5 + 0.5*sin(v*1.6 + q4*0.3);
    float3 a1 = lerp(float3(0.35, 0.05, 0.55), float3(1.0, 0.5, 0.0), saturate(s*2.0));
    float3 pal = lerp(a1, float3(1.0, 0.9, 0.15), saturate(s*2.0 - 1.0));
    float cr = pow(abs(sin(v*3.0)), 12.0);
    float3 c = pal*(0.25 + 0.35*min(q1, 1.0)) + float3(0.2, 0.9, 0.3)*cr*(0.3 + 0.5*q3);
    c += tex2D(sampler_main, uv).xyz;
""" + final(1.2) + "\n}"
    return p


def remolino():
    p = nuevo("Remolino Verde")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.006 + 0.03*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q11 = 1 + 2*min(q1, 1);
    zoom = 1.012 + 0.02*q1;
    """
    p.pixel = """
    dx = (0.005*sin(y*6.0 + q4*1.2) + 0.003*sin(rad*12 - q4*2))*q11;
    dy = (0.005*cos(x*7.0 - q4) + 0.003*cos(ang*2 + q4))*q11;
    rot = 0.02*sin(rad*5 - q4)*(0.5 + q2)*q20;
    """
    p.olas.append(Ola(samples=360, aditiva=True, grueso=True, puntos=True, por_punto="""
    t = sample*6.2832;
    rr = 0.3 + 0.16*sin(t*3 + q4) + value1*0.12;
    x = 0.5 + rr*cos(t*2 + q4)*q19*1.6*q18;
    y = 0.5 + rr*sin(t*3 - q4)*q19;
    r = 0.4 + 0.6*q3; g = 1; b = 0.2; a = 0.45 + 0.55*q1;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float3 b = GetBlur2(uv);
    c += (c - b)*0.04;
    c = saturate(c);
    float h = 0.5 + 0.5*sin(uv.x*11.0 + q4*2.0)*sin(uv.y*8.0 - q4);
    c += float3(0.006, 0.02, 0.008)*h*(0.6 + q1);
    ret = c*0.972 - 0.004;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = saturate(dot(c, float3(0.3, 0.5, 0.2))*1.4);
    float3 col = lerp(float3(0.25, 0.02, 0.4)*l*2.0, float3(0.2, 0.95, 0.25), saturate(l*2.0 - 0.4));
    col = lerp(col, float3(1.0, 0.85, 0.2), saturate(l*2.5 - 1.6));
    float banda = pow(abs(sin(l*8.0 + q4)), 8.0);
    c = col + float3(1.0, 0.45, 0.0)*banda*l*0.6;
""" + final(1.5) + "\n}"
    return p


def ondas():
    p = nuevo("Ondas Entrelazadas")
    p.base.update(decay=0.96, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.008 + 0.04*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    zoom = 1.0;
    """
    p.pixel = """
    dx = 0.006*sin(y*12 + q4*2 + q20*2)*(0.6 + q1);
    dy = -0.004*cos(x*10 - q4*1.5)*(0.6 + q1);
    zoom = 1.01 + 0.03*q1;
    rot = 0.01*q20;
    """
    for (k, r, g, b, fy) in ((0, "1", "0.5", "0", "3"), (1, "0.55", "0.1", "0.95", "2"),
                             (2, "0.3", "1", "0.25", "5")):
        p.olas.append(Ola(samples=300, aditiva=True, grueso=True, smoothing=0.3, por_punto=f"""
    u = sample*2 - 1;
    x = 0.5 + u*0.5;
    y = 0.5 + ({k} - 1)*0.22*q19 + (0.08*sin(u*{fy}*3.14 + q4*{k + 1}) + value1*0.1*(0.5 + q1))*q19;
    r = {r}; g = {g} + 0.2*q3; b = {b}; a = 0.75;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.96, 0.95, 0.97) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.3, 0.25, 0.3);
    c += float3(0.03, 0.01, 0.04);
""" + final(1.3) + "\n}"
    return p


def chispas():
    p = nuevo("Chispas en Espiral")
    p.base.update(decay=0.98, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.004 + 0.02*q2)*dt;
    {acota("orb", DOSPI)}
    q4 = orb;
    q10 = 0.5 + (0.2 + 0.05*q20)*cos(orb)*q8;  q11 = 0.5 + 0.2*sin(orb)*q9;
    q12 = 1 - q10; q13 = 1 - q11;
    q16 = (0.004 + 0.005*q1 + 0.002*q2)*(0.6 + 0.4*q20);
    zoom = 1.0;
    """
    p.pixel = """
    ax = x - q10; ay = y - q11; d1 = ax*ax + ay*ay + 0.006;
    bx = x - q12; by = y - q13; d2 = bx*bx + by*by + 0.006;
    dx = q16*(-ay/d1 - by/d2);
    dy = q16*(ax/d1 + bx/d2);
    zoom = 1.004 + 0.07*q1 - 0.015*rad;
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=True, puntos=True, por_punto="""
    k = int(sample*8);
    u = sample*8 - k;
    an = k*0.7854 + q4*2;
    rr = 0.04 + u*0.42 + value1*0.02;
    x = 0.5 + rr*cos(an)*q19*1.7;
    y = 0.5 + rr*sin(an)*q19;
    r = if(k % 2, 1, 0.5); g = if(k % 2, 0.6, 0.15) + 0.3*q3; b = if(k % 2, 0.05, 0.9);
    a = (0.45 + 0.55*min(q1 + q7*0.5, 1))*below(u, 0.97);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.975, 0.95, 0.94) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.3, 0.4, 0.2);
    c += float3(0.04, 0.02, 0.05);
""" + final(1.5, 0.6) + "\n}"
    return p


PRESETS = [caleidoscopio, moire, tunel, espirografo, plasma, remolino, ondas, chispas]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
