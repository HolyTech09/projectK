"""Genera los presets projectK de Gospel (coro, gospel contemporaneo, spirituals).

Uso: python gen_gospel.py   -> regenera todo en presets_projectK/Gospel

Estilo: ABSTRACTO y PSICODELICO (feedback, estelas, simetrias, espirografos, plasma, tuneles).
Nada figurativo. El genero se nota en la paleta (blanco calido, dorado, azul cielo), en el
caracter jubiloso y ascendente del movimiento, y en el ritmo:
- graves (q1)  -> pulso de escala/zoom y brillo;
- medios (q2)  -> el coro: giro y oleadas que suben (q20 = oleada lenta de los medios);
- agudos (q3)  -> destellos finos;
- palmas en 2 y 4: q7 es la envolvente de los golpes pares (contrapulso).

Tecnicas (una por preset):
1. Mandala Jubiloso      - caleidoscopio polar de 8 gajos sobre feedback
2. Tunel Ascendente      - tunel en espiral por zoom/rot por pixel con anillos
3. Espirografo de Gloria - dos hipotrocoides abiertos con eco invertido
4. Moire Celeste         - plasma/moire de interferencia en el comp
5. Oleadas de Coro       - estelas que suben con deformacion senoidal y espejo
6. Anillos en Fuga       - figuras en anillo (instancias) que se dispersan en feedback giratorio
7. Marea Dorada          - campo de flujo liquido con rampa de color por intensidad
8. Vortices Gemelos      - dos vortices opuestos que enroscan chispas
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Gospel")
GENERO = "Gospel"
DOSPI = 6.2832


def ritmo(kb=0.84, km=0.90, kt=0.76, refr=0.2, umbral=1.2):
    """Bloque per_frame comun. q1/q2/q3 graves/medios/agudos con caida; q6 cuenta de golpes;
    q7 envolvente de palmas (golpes pares = 2 y 4); q20 oleada lenta del coro (medios);
    q8/q9 aspecto de figuras, q19 de olas, q18 factor de ancho. Variables: dt, golpe."""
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
    palma = golpe*equal(cuenta % 2, 0);
    vp = if(palma, 1, vp*pow(0.86, dt));
    ola = ola + (min(mid_att, 2) - ola)*min(0.03*dt, 1);
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vp;
    q20 = min(max(ola - 0.7, 0)*1.2, 1);
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


def acota(var, periodo):
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def final(ganancia=1.4, pulso=0.2):
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1 + q7*0.5, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def mandala_jubiloso():
    p = nuevo("Mandala Jubiloso")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.004 + 0.03*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    zoom = 1.01 + 0.09*q1 + 0.03*q7;
    rot = 0.01 + 0.04*q2;
    """
    p.pixel = "zoom = zoom + 0.02*sin(rad*12 - q4*3)*(0.3 + q20);"
    p.olas.append(Ola(samples=360, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.12 + 0.06*sin(t*5 + q4*2) + 0.05*q1 + value1*0.04;
    x = 0.5 + rr*cos(t + q4)*q19*1.4;
    y = 0.5 + rr*sin(t*2 - q4)*q19*1.4;
    r = 1; g = 0.8 + 0.2*q3; b = 0.35 + 0.5*q3; a = 0.8;
    """))
    p.olas.append(Ola(samples=200, aditiva=True, grueso=False, por_punto="""
    t = sample*6.2832;
    rr = 0.3 + 0.08*q7;
    x = 0.5 + rr*cos(t*3 - q4)*q19;
    y = 0.5 + rr*sin(t*2 + q4)*q19;
    r = 0.45; g = 0.75; b = 1; a = 0.6;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.96, 0.95, 0.97) - 0.012;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x) + q4*0.2;
    float s = 0.7854;
    a = abs(frac(a/s + 0.5) - 0.5)*s;
    float2 m = 0.5 + float2(cos(a), sin(a))*r*aspect.yx;
    float3 c = tex2D(sampler_main, m).xyz + GetBlur1(m)*float3(0.35, 0.3, 0.2);
    c += float3(0.02, 0.025, 0.04);
""" + final(1.3, 0.5) + "\n}"
    return p


def tunel_ascendente():
    p = nuevo("Tunel Ascendente")
    p.base.update(decay=0.94, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.01 + 0.04*q2)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.03 + 0.07*q1 + 0.03*q7 - 0.03*rad;
    rot = (0.06 + 0.1*q2 + 0.04*q20)*(1.2 - rad);
    dy = -0.003*q20;
    """
    p.olas.append(Ola(samples=320, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = 0.06 + 0.02*sin(t*8 + q4*3) + 0.04*q1 + value1*0.02;
    x = 0.5 + rr*cos(t)*q19;
    y = 0.5 + rr*sin(t)*q19;
    r = 1; g = 0.85; b = 0.45 + 0.4*q3; a = 0.9;
    """))
    p.olas.append(Ola(samples=6, aditiva=True, grueso=True, puntos=True, por_punto="""
    an = sample*6.2832 + q4*2;
    rr = 0.1 + 0.05*q3;
    x = 0.5 + rr*cos(an)*q19;
    y = 0.5 + rr*sin(an)*q19;
    r = 0.5; g = 0.8; b = 1; a = 0.4 + 0.6*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.96, 0.985) - 0.01;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.2, 0.2, 0.25);
    c += float3(0.015, 0.02, 0.04);
""" + final(1.3) + "\n}"
    return p


def espirografo_de_gloria():
    p = nuevo("Espirografo de Gloria")
    p.base.update(decay=0.94, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.4, echo_orient=3)
    p.frame = ritmo() + f"""
    k = int(cuenta/4) % 3;
    obj = if(equal(k,0), 5, if(equal(k,1), 7, 3));
    nk = nk + (obj - nk)*min(0.06*dt, 1);
    q10 = nk;
    fa = fa + (0.008 + 0.05*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 1.0 + 0.04*q1;
    rot = 0.01 + 0.02*q20;
    """
    p.pixel = "zoom = zoom - 0.02*rad; dy = -0.002*q20;"
    hipo = """
    t = sample*6.2832*2;
    kk = q10 + {dk};
    dd = 0.7 + 0.3*sin(q4*0.3) + 0.2*q3 + 0.2*q7;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t) - dd*sin(t*kk - q4*{s});
    sc = (0.38 + 0.05*q1 + 0.02*value1)/(1 + dd);
    x = 0.5 + px*sc*1.6*q18*q19;
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g}; b = {b}; a = 0.55 + 0.2*q1;
    """
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=hipo.format(s="1", dk="0.5", r="1", g="0.78", b="0.25")))
    p.olas.append(Ola(samples=420, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=hipo.format(s="-1", dk="1.25", r="0.45", g="0.72", b="1")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.95, 0.96) - 0.007;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.25 + GetBlur3(uv)*0.08;
    c += float3(0.015, 0.015, 0.03);
""" + final(1.15) + "\n}"
    return p


def moire_celeste():
    p = nuevo("Moire Celeste")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.01 + 0.05*q2)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.02 + 0.12*q1 + 0.06*q7)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    zoom = 1.0 + 0.02*q1; rot = 0;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    x = 0.5 + 0.4*sin(t*3 + q4)*q19*1.8;
    y = 0.5 + (0.33*sin(t*2 - q4) + value1*0.06)*q19;
    r = 1; g = 0.9; b = 0.6; a = 0.2 + 0.5*q3;
    """))
    p.warp = """shader_body
{
    float2 d = uv - 0.5;
    float3 c = tex2D(sampler_main, 0.5 + d*0.985 + float2(0.0, 0.002)).xyz;
    ret = c*0.92 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float2 o1 = d - float2(0.25*sin(q4*0.7), 0.15*cos(q4*0.5));
    float2 o2 = d + float2(0.25*sin(q4*0.6), 0.15*cos(q4*0.8));
    float v = sin(length(o1)*40.0 - q5*2.0) + sin(length(o2)*40.0 - q5*2.0);
    float fino = pow(abs(v*0.5), 6.0);
    float suave = 0.5 + 0.5*sin(d.y*3.0 + q4 + q20*2.0);
    float3 pal = lerp(float3(0.35, 0.6, 1.0), float3(1.0, 0.8, 0.35), suave);
    float3 c = pal*(0.08 + 0.55*fino*(0.6 + 0.5*q3 + 0.4*q1));
    c += tex2D(sampler_main, uv).xyz*0.8 + GetBlur1(uv)*float3(0.2, 0.18, 0.15);
""" + final(1.2) + "\n}"
    return p


def oleadas_de_coro():
    p = nuevo("Oleadas de Coro")
    p.base.update(decay=0.82, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    tor = tor + (0.006 + 0.05*q2)*dt;
    {acota("tor", DOSPI*10)}
    ab = ab + (0.004 + 0.012*q3)*dt;
    {acota("ab", DOSPI*10)}
    q4 = tor; q5 = ab;
    zoom = 1.008 + 0.04*q1;
    rot = 0;
    """
    p.pixel = """
    sx2 = x - 0.5;
    dx = 0.015*sin(y*8 + q5*2)*sx2;
    dy = -0.005 - 0.008*q20 - 0.004*q7;
    """
    curva = """
    t = sample;
    u = (t*2 - 1);
    w = sin(t*{f}*6.2832 + q4) * (0.2 + 0.25*q20) + value1*0.08;
    x = 0.5 + u*0.48*q18*q19*1.7;
    y = {y0} + w*q19;
    r = {r}; g = {g}; b = {b}; a = 0.75 + 0.2*q1;
    """
    p.olas.append(Ola(samples=400, aditiva=True, grueso=True, smoothing=0.4,
                      por_punto=curva.format(f="2", y0="0.4", r="1", g="0.82", b="0.4")))
    p.olas.append(Ola(samples=400, aditiva=True, grueso=False, smoothing=0.4,
                      por_punto=curva.format(f="3", y0="0.32", r="0.5", g="0.75", b="1")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.94, 0.97) - 0.02;
}"""
    p.comp = """shader_body
{
    float2 m = float2(0.5 - abs(uv.x - 0.5), uv.y);
    float3 c = max(tex2D(sampler_main, uv).xyz, tex2D(sampler_main, m).xyz);
    c += GetBlur1(uv)*float3(0.4, 0.35, 0.3) + GetBlur2(uv)*float3(0.1, 0.12, 0.18);
""" + final(1.25) + "\n}"
    return p


def anillos_en_fuga():
    p = nuevo("Anillos en Fuga")
    p.base.update(decay=0.96, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.006 + 0.04*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    zoom = 1.025 + 0.06*q1;
    rot = 0.015 + 0.04*q2;
    """
    p.pixel = "rot = rot + 0.03*sin(rad*8 - q4*2)*q20;"
    p.figuras.append(Figura(lados=40, instancias=12, aditiva=True, rad=0.04, r=1, g=0.85, b=0.45,
                            a=0.8, r2=1, g2=0.6, b2=0.1, a2=0.0, borde_a=0.0, por_cuadro="""
    an = instance/num_inst*6.2832 + q4;
    rr = 0.24 + 0.1*q7 + 0.06*sin(q4*2 + instance);
    x = 0.5 + rr*cos(an)*q8;
    y = 0.5 + rr*sin(an)*q9;
    rad = 0.05 + 0.05*q1;
    """))
    p.figuras.append(Figura(lados=40, instancias=6, aditiva=True, rad=0.02, r=0.5, g=0.78, b=1,
                            a=0.9, r2=0.2, g2=0.4, b2=1, a2=0.0, por_cuadro="""
    an = instance/num_inst*6.2832 - q4*1.5;
    rr = 0.1 + 0.04*q3;
    x = 0.5 + rr*cos(an)*q8;
    y = 0.5 + rr*sin(an)*q9;
    rad = 0.03 + 0.03*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.975, 0.97, 0.985) - 0.005;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.6 + GetBlur3(uv)*float3(0.2, 0.25, 0.4);
    c += float3(0.03, 0.035, 0.06);
""" + final(1.5) + "\n}"
    return p


def marea_dorada():
    p = nuevo("Marea Dorada")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.006 + 0.03*q2)*dt;
    {acota("fl", DOSPI*10)}
    hu = hu + (0.002 + 0.01*q3)*dt;
    {acota("hu", DOSPI)}
    q4 = fl; q5 = hu;
    q11 = 1 + 2*min(q1, 1);
    zoom = 1.0 + 0.02*q1;
    """
    p.pixel = """
    dx = (0.005*sin(y*6.0 + q4*1.2) + 0.003*sin(rad*12 - q4*2))*q11;
    dy = (0.005*cos(x*7.0 - q4) + 0.003*cos(ang*2 + q4))*q11 - 0.003*q20;
    """
    p.olas.append(Ola(samples=200, aditiva=True, grueso=True, puntos=True, por_punto="""
    t = sample*6.2832;
    rr = 0.2 + 0.15*sin(t*3 + q4) + value1*0.1;
    x = 0.5 + rr*cos(t*2 + q4)*q19*1.6*q18;
    y = 0.5 + rr*sin(t*3 - q4)*q19;
    r = 1; g = 0.8; b = 0.5; a = 0.2 + 0.6*min(q1 + q7*0.5, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float3 b = GetBlur2(uv);
    c += (c - b)*0.04;
    c = saturate(c);
    float2 n = uv_orig*texsize.xy*texsize_noise_lq.zw*0.5 + rand_frame.xy;
    c += (tex2D(sampler_noise_lq, n).xyz - 0.5)*0.02;
    float luz = 0.5 + 0.5*sin(uv.x*11.0 + q4*2.0)*sin(uv.y*8.0 - q4);
    c += float3(0.025, 0.02, 0.012)*luz*(0.6 + q1);
    ret = c*0.965 - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = saturate(dot(c, float3(0.4, 0.4, 0.2))*1.15);
    float3 cielo = float3(0.15, 0.35, 0.7)*saturate(l*3.0);
    float3 oro = float3(1.0, 0.75, 0.3)*saturate(l*2.0 - 0.4);
    float3 blanco = float3(1.0, 0.95, 0.85)*saturate(l*3.0 - 2.2);
    float banda = pow(abs(sin(l*8.0 + q5*2.0)), 8.0);
    c = cielo + oro + blanco + float3(0.5, 0.7, 1.0)*banda*l*0.5;
""" + final(1.3) + "\n}"
    return p


def vortices_gemelos():
    p = nuevo("Vortices Gemelos")
    p.base.update(decay=0.98, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.004 + 0.02*q2)*dt;
    {acota("orb", DOSPI)}
    q4 = orb;
    q10 = 0.5 + 0.2*cos(orb)*q8;   q11 = 0.5 + 0.2*sin(orb)*q9;
    q12 = 0.5 - 0.2*cos(orb)*q8;   q13 = 0.5 - 0.2*sin(orb)*q9;
    q16 = 0.004 + 0.005*q1 + 0.003*q2;
    zoom = 1.0;
    """
    p.pixel = """
    ax = x - q10; ay = y - q11; d1 = ax*ax + ay*ay + 0.006;
    bx = x - q12; by = y - q13; d2 = bx*bx + by*by + 0.006;
    dx = q16*(-ay/d1 + by/d2);
    dy = q16*(ax/d1 - bx/d2) - 0.002*q20;
    zoom = 1.004 + 0.03*q1 + 0.01*q7 - 0.015*rad;
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=True, puntos=True, por_punto="""
    k = int(sample*8);
    u = sample*8 - k;
    an = k*0.7854 + q4*2;
    rr = 0.04 + u*0.42 + value1*0.02;
    x = 0.5 + rr*cos(an)*q19*1.7;
    y = 0.5 + rr*sin(an)*q19;
    r = if(k % 2, 1, 0.5); g = if(k % 2, 0.8, 0.75); b = if(k % 2, 0.35, 1);
    a = (0.45 + 0.55*min(q1 + q7*0.5, 1))*below(u, 0.97);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.965, 0.98) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.4;
    c += float3(0.03, 0.03, 0.06);
""" + final(1.4) + "\n}"
    return p


PRESETS = [mandala_jubiloso, tunel_ascendente, espirografo_de_gloria, moire_celeste,
           oleadas_de_coro, anillos_en_fuga, marea_dorada, vortices_gemelos]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
