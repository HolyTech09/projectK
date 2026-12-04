"""Genera los presets projectK de Reggae (reggae, roots, dub, one drop).

Uso: python gen_reggae.py   -> regenera todo en presets_projectK/Reggae

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos. Nada figurativo. El genero se nota
en la paleta (rojo, amarillo, verde sobre negro), en el caracter relajado del movimiento (giros
lentos, caidas largas) y en el ritmo one drop:
- graves (q1) -> pulso de escala/zoom y brillo; el golpe en el tercer tiempo (q20) pesa mas;
- medios (q2) -> giro y forma;
- agudos (q3) -> destellos finos; el skank en contratiempo alterna de lado (q21 = -1..1).

Las 8 tecnicas:
 1. Caleidoscopio Tricolor   - caleidoscopio de 6 gajos en el comp sobre curvas con estela.
 2. Tunel Sin Prisa          - tunel en espiral por feedback (zoom por pixel) con rayos.
 3. Plasma de Contratiempo   - plasma de interferencia senoidal en el comp.
 4. Moire del Tercer Tiempo  - moire de dos familias de anillos concentricos desplazados.
 5. Espirografo Lento        - dos hipotrocoides abiertos con eco de video espejado.
 6. Espejo Dub               - Rorschach: curvas en espejo izquierda/derecha con estela ascendente.
 7. Corriente Lenta          - campo de flujo que arrastra chispas y forma venas de luz.
 8. Remolinos Gemelos        - dos vortices que se turnan con el skank y enroscan la luz.

Aspecto: igual que gen_salsa (q8/q9 figuras, q19 olas, q18 ancho, (uv-0.5)/aspect.yx en shaders).
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Reggae")
GENERO = "Reggae"
DOSPI = 6.2832


def ritmo(kb=0.88, km=0.9, kt=0.82, refr=0.22, umbral=1.2):
    """Bloque per_frame comun (reggae: caidas largas, tempo lento).

    q1 graves, q2 medios, q3 agudos (con caida), q6 contador de golpes de bajo, q7 envolvente del
    ultimo golpe, q20 envolvente del golpe en el tercer tiempo (one drop), q21 lado del skank
    (-1..1, alterna con cada golpe de agudos), q22 envolvente del skank.
    q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de ancho. Variables: dt, golpe, sent.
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
    drop = golpe*equal(cuenta % 4, 2);
    vd = if(drop, 1, vd*pow(0.9, dt));
    skk = above(treb, max(1.15, treb_att*1.2))*above(time, ts + 0.18);
    ts = if(skk, time, ts);
    lado = if(skk, 1 - lado, lado);
    vs = if(skk, 1, vs*pow(0.85, dt));
    sent = sent + ((lado*2 - 1) - sent)*min(0.06*dt, 1);
    q1 = min(vb + 0.4*vd, 1.4); q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg; q20 = vd; q21 = sent; q22 = vs;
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
def caleidoscopio_tricolor():
    p = nuevo("Caleidoscopio Tricolor")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.003 + 0.02*q2)*dt*q21;
    {acota("gi", DOSPI*10)}
    fa = fa + (0.006 + 0.02*q3)*dt;
    {acota("fa", DOSPI*10)}
    q4 = gi; q5 = fa;
    zoom = 1.01 + 0.05*q1; rot = 0.004;
    """
    curva = """
    t = sample*6.2832;
    rr = (0.18 + 0.1*sin(t*{k} + q5) + 0.08*q1 + value1*0.04);
    x = 0.5 + rr*cos(t + q4)*q19*{e};
    y = 0.5 + rr*sin(t*{m} - q4)*q19;
    r = {r}; g = {g}; b = {b}; a = 0.8;
    """
    p.olas.append(Ola(samples=400, aditiva=True, grueso=False, por_punto=curva.format(
        k="3", m="2", e="1.6", r="1", g="0.12", b="0.04")))
    p.olas.append(Ola(samples=400, aditiva=True, grueso=False, por_punto=curva.format(
        k="5", m="1", e="1.2", r="0.1", g="0.85", b="0.2")))
    p.olas.append(Ola(samples=300, aditiva=True, grueso=False, por_punto=curva.format(
        k="4", m="3", e="1.0", r="1", g="0.85", b="0.1")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.95 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x) + q4*0.3;
    float s = 1.0472;
    a = abs(frac(a/s + 0.5) - 0.5)*s;
    float2 k = 0.5 + float2(cos(a), sin(a))*r*aspect.yx;
    float3 c = tex2D(sampler_main, k).xyz + GetBlur1(k)*0.35;
""" + final(1.3, 0.4) + "\n}"
    return p


def tunel_sin_prisa():
    p = nuevo("Tunel Sin Prisa")
    p.base.update(decay=0.94, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.006 + 0.02*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl; q10 = q21;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.025 + 0.06*q1 - 0.02*rad;
    rot = (0.05 + 0.06*q2)*(0.4 + 0.6*q10)*(1.2 - rad*1.2);
    """
    p.olas.append(Ola(samples=600, aditiva=True, grueso=False, smoothing=0.0, por_punto="""
    k = int(sample*6);
    u = sample*6 - k;
    an = k*1.0472 + q4;
    rr = 0.02 + u*(0.45 + 0.1*q1)/q19 + value1*0.01;
    x = 0.5 + rr*cos(an)*q19;
    y = 0.5 + rr*sin(an)*q19;
    m = k % 3;
    r = if(equal(m, 2), 0.05, 1); g = if(equal(m, 0), 0.1, 0.8); b = 0.05;
    a = (1 - u*0.6)*0.9*below(u, 0.98);
    """))
    p.olas.append(Ola(samples=256, aditiva=True, grueso=False, por_punto="""
    t = sample*6.2832;
    rr = 0.04 + 0.04*q22 + value2*0.03;
    x = 0.5 + rr*cos(t - q4)*q19;
    y = 0.5 + rr*sin(t - q4)*q19;
    r = 1; g = 0.9; b = 0.2; a = 0.4 + 0.6*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.96, 0.95, 0.9) - 0.01;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.12, 0.1, 0.03);
""" + final(1.3, 0.4) + "\n}"
    return p


def plasma_de_contratiempo():
    p = nuevo("Plasma de Contratiempo")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.008 + 0.03*q2)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.012 + 0.1*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    zoom = 1.0 + 0.02*q1; rot = 0;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    x = 0.5 + 0.42*sin(t*2 + q4)*q19*1.8;
    y = 0.5 + (0.35*sin(t*3 - q4) + value1*0.08)*q19;
    r = 1; g = 0.85; b = 0.15; a = 0.2 + 0.4*q3;
    """))
    p.warp = """shader_body
{
    float2 d = uv - 0.5;
    float3 c = tex2D(sampler_main, 0.5 + d*0.985).xyz;
    ret = c*0.9 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float v = sin(d.x*6.0 + q4) + sin(d.y*8.0 - q4*0.7) + sin(r*12.0 - q5*2.0)
            + sin((d.x - d.y)*5.0 + q4*1.2 + q21);
    float fino = pow(abs(sin(v*2.0)), 10.0);
    float h = 0.5 + 0.5*sin(v*1.1 + q4*0.4);
    float3 pal = lerp(float3(0.9, 0.05, 0.02), float3(1.0, 0.85, 0.05), saturate(h*2.0));
    pal = lerp(pal, float3(0.05, 0.75, 0.15), saturate(h*2.0 - 1.0));
    float3 c = pal*(0.08 + 0.8*fino*(0.6 + 0.6*q22 + 0.5*q1));
    c += tex2D(sampler_main, uv).xyz*0.8 + GetBlur1(uv)*float3(0.2, 0.2, 0.05);
""" + final(1.2) + "\n}"
    return p


def moire_tercer_tiempo():
    p = nuevo("Moire del Tercer Tiempo")
    p.base.update(decay=0.85, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.004 + 0.02*q2)*dt;
    {acota("fa", DOSPI*10)}
    fr = fr + (0.01 + 0.08*q1)*dt;
    {acota("fr", DOSPI*20)}
    q4 = fa; q5 = fr;
    q10 = 0.12*cos(fa) + 0.05*q21; q11 = 0.08*sin(fa*1.3);
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001; y = rand(1000)*0.001;
    r = 1; g = 0.9; b = 0.3; a = 0.6*q3 + 0.3*q22;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.85 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r1 = length(d - float2(q10, q11));
    float r2 = length(d + float2(q10, q11));
    float k = 34.0 + 6.0*q1;
    float a1 = 0.5 + 0.5*sin(r1*k - q5);
    float a2 = 0.5 + 0.5*sin(r2*k - q5);
    float m = a1*a2;
    float bat = 0.5 + 0.5*sin((r1 - r2)*k*0.5 + q4);
    float3 col = lerp(float3(0.85, 0.05, 0.02), float3(0.05, 0.7, 0.12), bat);
    col = lerp(col, float3(1.0, 0.85, 0.05), pow(m, 3.0));
    float3 c = col*m*(0.35 + 0.5*min(q1, 1.0) + 0.6*q20);
    c += tex2D(sampler_main, uv).xyz;
""" + final(1.3) + "\n}"
    return p


def espirografo_lento():
    p = nuevo("Espirografo Lento")
    p.base.update(decay=0.95, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.4, echo_orient=1)
    p.frame = ritmo() + f"""
    k = int(cuenta/4) % 3;
    obj = if(equal(k, 0), 3, if(equal(k, 1), 5, 4));
    nk = nk + (obj - nk)*min(0.04*dt, 1);
    q10 = nk;
    fa = fa + (0.006 + 0.03*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 1.0 + 0.04*q1;
    rot = 0.006*q21;
    """
    p.pixel = "zoom = zoom - 0.015*rad;"
    epi = """
    t = sample*6.2832*2;
    kk = q10 + {dk};
    dd = 0.8 + 0.3*sin(q4*0.3) + 0.2*q3;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t) - dd*sin(t*kk - q4*{s});
    sc = (0.40 + 0.06*q1 + 0.02*value1)/(1 + dd);
    x = 0.5 + px*sc*1.7*q18*q19;
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g}; b = {b}; a = 0.5 + 0.2*q1;
    """
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="1", dk="0.5", r="1", g="0.8", b="0.08")))
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=epi.format(s="-1", dk="1.25", r="0.08", g="0.8", b="0.2")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.98, 0.9, 0.8) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.3, 0.1, 0.03) + GetBlur3(uv)*0.06;
""" + final(1.1) + "\n}"
    return p


def espejo_dub():
    p = nuevo("Espejo Dub")
    p.base.update(decay=0.82, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    tor = tor + (0.004 + 0.03*q2)*dt*q21;
    {acota("tor", DOSPI*10)}
    ab = ab + (0.003 + 0.01*q3)*dt;
    {acota("ab", DOSPI*10)}
    q4 = tor; q5 = ab;
    zoom = 1.01 + 0.05*q1; rot = 0;
    """
    p.pixel = """
    sx2 = x - 0.5;
    dx = 0.02*sin(y*7 + q5*2)*sx2;
    dy = -0.003 - 0.006*q1*cos(sx2*6);
    """
    curva = """
    t = sample*6.2832;
    u = sin(t*{a} + q4) * cos(t*{b} - q5*0.7);
    w = sin(t*{c} - q4*0.6) + 0.3*sin(t*5 + q5);
    s = 0.85 + 0.35*q1 + 0.05*value1;
    x = 0.5 + u*{ex}*q18*s*q19;
    y = 0.5 + w*{ey}*s*q19;
    r = {r}; g = {g}; b = {bb};
    a = 0.9;
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto=curva.format(a="2", b="1", c="3", ex="0.75", ey="0.32",
                                             r="1", g="0.1", bb="0.03")))
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.3,
                      por_punto=curva.format(a="3", b="2", c="1", ex="0.55", ey="0.38",
                                             r="0.1", g="0.85", bb="0.2")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.93, 0.9, 0.75) - 0.028;
}"""
    p.comp = """shader_body
{
    float2 m = float2(0.5 + abs(uv.x - 0.5), uv.y);
    float2 m2 = float2(0.5 - abs(uv.x - 0.5), uv.y);
    float3 c = max(tex2D(sampler_main, m).xyz, tex2D(sampler_main, m2).xyz);
    c += GetBlur1(m)*float3(0.35, 0.3, 0.05) + GetBlur2(m)*float3(0.1, 0.06, 0.01);
""" + final(1.25) + "\n}"
    return p


def corriente_lenta():
    p = nuevo("Corriente Lenta")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.004 + 0.02*q2 + 0.02*q3)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q5 = 0.004 + 0.005*q22 + 0.004*q1;
    q10 = q21;
    zoom = 1.0;
    """
    p.pixel = """
    a1 = x*5.0 + q4;
    b1 = y*4.0 - q4*0.7 + 0.9*sin(x*2.2 + q4*0.4);
    dx = q5*(sin(a1)*cos(b1) + 0.5*cos(y*10 + q4*1.5)*q10);
    dy = q5*(-cos(a1)*sin(b1) + 0.5*sin(x*8 - q4*1.2));
    """
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    r = 1; g = 1; b = 1;
    a = 0.25 + 0.6*min(q1, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.982 - 0.0045;
}"""
    # rampa por intensidad: verde -> amarillo -> rojo en los nucleos
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = dot(c, float3(0.33, 0.34, 0.33));
    l = pow(saturate(l*1.5), 1.5)*(0.9 + 1.2*min(q1, 1.0));
    float3 col = float3(0.05, 0.7, 0.15)*saturate(l*3.0);
    col = lerp(col, float3(1.0, 0.85, 0.05), saturate(l*2.5 - 0.8));
    col = lerp(col, float3(1.0, 0.1, 0.03), saturate(l*2.0 - 1.4));
    c = col + GetBlur1(uv)*float3(0.1, 0.25, 0.05);
""" + final(1.6, 0.5) + "\n}"
    return p


def remolinos_gemelos():
    p = nuevo("Remolinos Gemelos")
    p.base.update(decay=0.98, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.003 + 0.015*q2)*dt;
    {acota("orb", DOSPI)}
    q4 = orb;
    q10 = 0.5 + 0.25*cos(orb)*q8;  q11 = 0.5 + 0.18*sin(orb)*q9;
    q12 = 0.5 - 0.25*cos(orb)*q8;  q13 = 0.5 - 0.18*sin(orb)*q9;
    q14 = (0.003 + 0.004*q1 + 0.003*q22)*(0.5 + 0.5*q21);
    q15 = (0.003 + 0.004*q1 + 0.003*q22)*(0.5 - 0.5*q21);
    zoom = 1.0;
    """
    p.pixel = """
    ax = x - q10; ay = y - q11; d1 = ax*ax + ay*ay + 0.006;
    bx = x - q12; by = y - q13; d2 = bx*bx + by*by + 0.006;
    dx = -q14*ay/d1 + q15*by/d2 - 0.001*ay/d1;
    dy = q14*ax/d1 - q15*bx/d2 + 0.001*ax/d1;
    zoom = 1.004 + 0.03*q1 - 0.012*rad;
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=True, puntos=True, por_punto="""
    k = int(sample*9);
    u = sample*9 - k;
    an = k*0.6981 + q4*2;
    rr = 0.04 + u*0.42 + value1*0.02;
    x = 0.5 + rr*cos(an)*q19*1.7;
    y = 0.5 + rr*sin(an)*q19;
    m = k % 3;
    r = if(equal(m, 2), 0.05, 1); g = if(equal(m, 0), 0.1, 0.8); b = 0.05;
    a = (0.45 + 0.55*min(q1 + q7*0.5, 1))*below(u, 0.97);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.975, 0.96, 0.9) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.35;
""" + final(1.5) + "\n}"
    return p


PRESETS = [caleidoscopio_tricolor, tunel_sin_prisa, plasma_de_contratiempo, moire_tercer_tiempo,
           espirografo_lento, espejo_dub, corriente_lenta, remolinos_gemelos]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
