"""Genera los presets projectK de Fado.

Uso: python gen_fado.py   -> regenera todo en presets_projectK/Fado

Estilo: ABSTRACTO y PSICODELICO (feedback, estelas, simetria, remolinos, espirografos, plasma,
moire, tuneles, interferencia). Nada figurativo. El genero se nota en la paleta (negro, azul
azulejo, ocre), en el movimiento lento y doliente (caidas largas, giros pausados) y en el ritmo:
graves (q1) -> pulso de escala/zoom/brillo; medios (q2) -> giro y forma; agudos (q3) -> destellos
finos, como los trinos de la guitarra portuguesa.

Tecnicas:
1. Espejo de Saudade   - curvas finas en simetria Rorschach con estelas que suben.
2. Tunel Doliente      - tunel en espiral por feedback de zoom con rayos azul/ocre.
3. Plasma Nocturno     - plasma de interferencia de senos cruzados en el comp.
4. Moire de Azulejo    - moire de dos familias de anillos concentricos que se desplazan.
5. Espirografo Lento   - hipotrocoides abiertos con eco de video invertido.
6. Caleidoscopio Ocre  - plegado angular de seis sectores sobre feedback que gira.
7. Remolino de Bruma   - campo de flujo de remolinos con rampa de color por intensidad.
8. Recursion Menguante - poligonos anidados en recursion de zoom hacia el centro.

Aspecto: en shaders (uv - 0.5)/aspect.yx; en olas radio R*q19 en ambos ejes; figuras x*q8, y*q9.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Fado")
GENERO = "Fado"
DOSPI = 6.2832


def ritmo(kb=0.88, km=0.90, kt=0.78, refr=0.25, umbral=1.22):
    """Bloque per_frame comun (fado: caidas lentas, tempo pausado). q1/q2/q3 graves/medios/agudos,
    q6 contador de golpes, q7 envolvente del golpe, q8/q9/q19 aspecto, q18 factor de ancho."""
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


def final(ganancia=1.4, pulso=0.2):
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def espejo_de_saudade():
    p = nuevo("Espejo de Saudade")
    p.base.update(decay=0.85, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    tor = tor + (0.003 + 0.03*q2)*dt;
    {acota("tor", DOSPI*10)}
    ab = ab + (0.002 + 0.012*q3)*dt;
    {acota("ab", DOSPI*10)}
    q4 = tor; q5 = ab;
    zoom = 1.008 + 0.04*q1;
    """
    p.pixel = """
    sx2 = x - 0.5;
    dx = 0.015*sin(y*7 + q5*2)*sx2;
    dy = -0.003 - 0.005*q1*cos(sx2*6);
    """
    curva = """
    t = sample*6.2832;
    u = sin(t*{a} + q4)*cos(t*{b} - q5*0.7);
    w = sin(t*{c} - q4*0.6) + 0.3*sin(t*5 + q5) + 0.02*q3*sin(t*60);
    s = 0.85 + 0.3*q1 + 0.05*value1;
    x = 0.5 + u*{ex}*q18*s*q19;
    y = 0.5 + w*{ey}*s*q19;
    r = {r}; g = {g}; b = {bb};
    a = 0.85;
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto=curva.format(a="2", b="1", c="3", ex="0.75", ey="0.32",
                                             r="0.15", g="0.4", bb="1")))
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto=curva.format(a="3", b="2", c="1", ex="0.55", ey="0.38",
                                             r="0.95", g="0.62", bb="0.18")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.86, 0.9, 0.96) - 0.02;
}"""
    p.comp = """shader_body
{
    float2 m = float2(0.5 + abs(uv.x - 0.5), uv.y);
    float2 m2 = float2(0.5 - abs(uv.x - 0.5), uv.y);
    float3 c = max(tex2D(sampler_main, m).xyz, tex2D(sampler_main, m2).xyz);
    c += GetBlur1(m)*float3(0.1, 0.2, 0.45) + GetBlur2(m)*float3(0.06, 0.04, 0.02);
""" + final(1.3) + "\n}"
    return p


def tunel_doliente():
    p = nuevo("Tunel Doliente")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.005 + 0.025*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q10 = 0.7 + 0.3*sin(time*0.05);
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.025 + 0.05*q1 - 0.02*rad;
    rot = (0.05 + 0.06*q2)*q10*(1.2 - rad*1.2);
    """
    p.olas.append(Ola(samples=600, aditiva=True, grueso=False, smoothing=0.0, por_punto="""
    k = int(sample*8);
    u = sample*8 - k;
    an = k*0.7854 + q4;
    rr = 0.02 + u*(0.45 + 0.1*q1)/q19 + value1*0.01;
    x = 0.5 + rr*cos(an)*q19;
    y = 0.5 + rr*sin(an)*q19;
    r = if(k % 2, 0.12, 0.9); g = if(k % 2, 0.35, 0.58); b = if(k % 2, 0.95, 0.15);
    a = (1 - u*0.6)*0.9*below(u, 0.98);
    """))
    p.olas.append(Ola(samples=256, aditiva=True, grueso=False, puntos=True, por_punto="""
    t = sample*6.2832;
    rr = 0.05 + 0.04*q3 + value2*0.03;
    x = 0.5 + rr*cos(t*3 - q4)*q19;
    y = 0.5 + rr*sin(t*3 - q4)*q19;
    r = 0.8; g = 0.85; b = 1; a = 0.25 + 0.75*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.96, 0.985) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.05, 0.1, 0.2);
    c += float3(0.0, 0.005, 0.02);
""" + final(1.3) + "\n}"
    return p


def plasma_nocturno():
    p = nuevo("Plasma Nocturno")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.006 + 0.03*q2)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.01 + 0.08*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    zoom = 1.0 + 0.015*q1;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 0.95; g = 0.8; b = 0.5; a = 0.6*q3;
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
    float v = sin(d.x*5.0 + q4) + sin(d.y*7.0 - q4*0.7) + sin(r*12.0 - q5*1.5)
            + sin((d.x - d.y)*4.0 + q4*1.1);
    float fino = pow(abs(sin(v*2.0)), 8.0);
    float suave = 0.5 + 0.5*sin(v*0.9 + q4*0.4);
    float3 pal = lerp(float3(0.05, 0.2, 0.75), float3(0.85, 0.55, 0.12), suave*suave);
    float3 c = pal*(0.12 + 0.75*fino*(0.7 + 0.5*q1 + 0.3*q2));
    c += tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.3, 0.25, 0.15);
""" + final(1.2) + "\n}"
    return p


def moire_de_azulejo():
    p = nuevo("Moire de Azulejo")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    or1 = or1 + (0.003 + 0.02*q2)*dt;
    {acota("or1", DOSPI*10)}
    q4 = or1;
    q10 = 0.18*cos(or1);       q11 = 0.12*sin(or1*1.3);
    q12 = -0.18*cos(or1*0.8);  q13 = -0.12*sin(or1*1.1);
    q5 = 38.0 + 8.0*sin(time*0.07) - 6.0*q1;
    zoom = 1.0;
    """
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.8;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r1 = length(d - float2(q10, q11));
    float r2 = length(d - float2(q12, q13));
    float a1 = step(0.5, frac(r1*q5));
    float a2 = step(0.5, frac(r2*q5));
    float m = abs(a1 - a2);
    float envol = 0.5 + 0.5*sin((r1 - r2)*6.0 + q4*2.0);
    float3 c = lerp(float3(0.06, 0.22, 0.7), float3(0.8, 0.5, 0.12), envol)*m*(0.55 + 0.4*q1);
    c += float3(0.9, 0.9, 1.0)*q3*0.25*a1*a2;
    c += tex2D(sampler_main, uv).xyz*0.2;
""" + final(1.2) + "\n}"
    return p


def espirografo_lento():
    p = nuevo("Espirografo Lento")
    p.base.update(decay=0.95, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.35, echo_orient=3)
    p.frame = ritmo() + f"""
    k = int(cuenta/8) % 3;
    obj = if(equal(k,0), 3, if(equal(k,1), 5, 7));
    nk = nk + (obj - nk)*min(0.03*dt, 1);
    q10 = nk;
    fa = fa + (0.005 + 0.03*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 1.0 + 0.03*q1;
    rot = 0.004 + 0.01*q2;
    """
    p.pixel = "zoom = zoom - 0.015*rad;"
    epi = """
    t = sample*6.2832*2;
    kk = q10 + {dk};
    dd = 0.8 + 0.3*sin(q4*0.3) + 0.15*q3;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t*{fy}) - dd*sin(t*kk - q4*{s});
    sc = (0.40 + 0.06*q1 + 0.02*value1)/(1 + dd);
    x = 0.5 + px*sc*1.8*q18*q19;
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g}; b = {b}; a = 0.45 + 0.25*q1;
    """
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="1", dk="0.5", fy="1", r="0.9", g="0.6", b="0.15")))
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="-1", dk="1.25", fy="2", r="0.15", g="0.4", b="1")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.96, 0.985) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.2 + GetBlur3(uv)*0.08;
""" + final(1.1) + "\n}"
    return p


def caleidoscopio_ocre():
    p = nuevo("Caleidoscopio Ocre")
    p.base.update(decay=0.96, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.002 + 0.015*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    zoom = 1.01 + 0.04*q1;
    rot = 0.006 + 0.02*q2;
    """
    p.pixel = "dx = 0.004*sin(y*8 + q4*2); dy = 0.004*cos(x*7 - q4*1.5);"
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.2 + 0.08*q1 + value1*0.08 + 0.07*sin(t*5 + q4*3);
    x = 0.5 + (0.15*cos(q4) + rr*cos(t))*q19;
    y = 0.5 + (0.15*sin(q4*1.3) + rr*sin(t))*q19;
    r = 0.9; g = 0.6 + 0.2*q3; b = 0.15 + 0.6*q3; a = 0.8;
    """))
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, puntos=True, por_punto="""
    t = sample*6.2832;
    rr = 0.3 + value2*0.1;
    x = 0.5 + rr*cos(t*7 + q4)*q19;
    y = 0.5 + rr*sin(t*5 - q4)*q19;
    r = 0.2; g = 0.45; b = 1; a = 0.3 + 0.7*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.975, 0.97, 0.985) - 0.003;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x) + q4;
    float s = 1.0472;
    a = abs(frac(a/s + 0.5) - 0.5)*s;
    float2 m = 0.5 + float2(cos(a), sin(a))*r*aspect.yx;
    float3 c = tex2D(sampler_main, m).xyz*1.3 + GetBlur1(m)*float3(0.3, 0.4, 0.8) + GetBlur2(m)*float3(0.2, 0.15, 0.1);
    c += float3(0.0, 0.01, 0.03);
""" + final(1.8) + "\n}"
    return p


def remolino_de_bruma():
    p = nuevo("Remolino de Bruma")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.004 + 0.02*q2)*dt;
    {acota("fl", DOSPI*10)}
    hu = hu + (0.002 + 0.008*q3)*dt;
    {acota("hu", DOSPI)}
    q4 = fl; q5 = hu;
    q11 = 1 + 1.5*min(q1, 1);
    zoom = 1.0 + 0.015*q1;
    """
    p.pixel = """
    dx = (0.004*sin(y*6.0 + q4*1.3) + 0.003*sin(rad*12 - q4*2))*q11;
    dy = (0.004*cos(x*5.0 - q4) + 0.003*cos(ang*3 + q4))*q11;
    rot = 0.015*sin(rad*5 - q4)*(0.5 + q2);
    """
    p.olas.append(Ola(samples=200, aditiva=True, grueso=True, puntos=True, por_punto="""
    t = sample*6.2832;
    rr = 0.2 + 0.15*sin(t*3 + q4) + value1*0.1;
    x = 0.5 + rr*cos(t*2 + q4)*q19*1.6*q18;
    y = 0.5 + rr*sin(t*3 - q4)*q19;
    r = 1; g = 1; b = 1; a = 0.2 + 0.5*q1 + 0.3*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float3 b = GetBlur2(uv);
    c += (c - b)*0.03;
    c = saturate(c);
    float ond = 0.5 + 0.5*sin(uv.x*11.0 + q4*2.0)*sin(uv.y*8.0 - q4);
    c += float3(0.012, 0.012, 0.012)*ond*(0.6 + q1);
    ret = c*0.965 - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = saturate(dot(c, float3(0.33, 0.33, 0.34))*1.2);
    float3 col = float3(0.03, 0.12, 0.5)*saturate(l*2.5) + float3(0.8, 0.45, 0.05)*saturate(l*2.2 - 0.9);
    float banda = pow(abs(sin(l*8.0 + q5*2.0)), 10.0);
    c = col + float3(0.25, 0.45, 1.0)*banda*l*0.6;
""" + final(1.4) + "\n}"
    return p


def recursion_menguante():
    p = nuevo("Recursion Menguante")
    p.base.update(decay=0.97, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.003 + 0.02*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    zoom = 0.975 - 0.02*q1;
    rot = 0.01 + 0.02*q2;
    """
    p.pixel = "zoom = zoom + 0.02*rad*sin(ang*4 + q4);"
    poli = """
    n = {n};
    t = sample*n;
    k = int(t);
    u = t - k;
    a0 = k*6.2832/n + q4*{s};
    a1 = (k + 1)*6.2832/n + q4*{s};
    rr = {rr} + 0.06*q1 + 0.01*value1;
    x = 0.5 + rr*(cos(a0)*(1 - u) + cos(a1)*u)*q19;
    y = 0.5 + rr*(sin(a0)*(1 - u) + sin(a1)*u)*q19;
    r = {r}; g = {g}; b = {b}; a = 0.9;
    """
    p.olas.append(Ola(samples=400, aditiva=True, grueso=True, smoothing=0.0,
                      por_punto=poli.format(n="4", s="1", rr="0.42", r="0.2", g="0.45", b="1")))
    p.olas.append(Ola(samples=400, aditiva=True, grueso=True, smoothing=0.0,
                      por_punto=poli.format(n="6", s="-1.3", rr="0.34", r="0.95", g="0.62", b="0.15")))
    p.olas.append(Ola(samples=180, aditiva=True, grueso=False, puntos=True, por_punto="""
    t = sample*6.2832;
    rr = 0.44 + value1*0.04;
    x = 0.5 + rr*cos(t*1 + q4*2)*q19*q18;
    y = 0.5 + rr*sin(t*1 + q4*2)*q19;
    r = 0.9; g = 0.9; b = 1; a = 0.8*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.975, 0.97, 0.985) - 0.003;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.2 + GetBlur1(uv)*float3(0.25, 0.3, 0.5) + GetBlur2(uv)*float3(0.15, 0.12, 0.08);
""" + final(1.6) + "\n}"
    return p


PRESETS = [espejo_de_saudade, tunel_doliente, plasma_nocturno, moire_de_azulejo,
           espirografo_lento, caleidoscopio_ocre, remolino_de_bruma, recursion_menguante]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
