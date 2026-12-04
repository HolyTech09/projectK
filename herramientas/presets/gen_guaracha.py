"""Genera los presets projectK de Guaracha (aleteo / guaracha colombiana electronica).

Uso: python gen_guaracha.py   -> regenera todo en presets_projectK/Guaracha

Estilo ABSTRACTO y PSICODELICO (feedback, estelas, simetrias, remolinos, plasma, moire, tuneles).
El genero se nota en la paleta (verde, amarillo, rojo sobre negro), en el movimiento rapido y
nervioso (aleteo: el giro cambia de sentido con cada golpe del bombo) y en un barrido de
"sirena" abstracto (una fase que sube y baja como un glissando).
- graves (q1) -> pulso/escala/zoom/brillo; medios (q2) -> giro/forma; agudos (q3) -> chispa fina.
- q6 cuenta golpes, q7 envolvente del ultimo golpe, q10 aleteo (+1/-1 suavizado), q11 sirena.

Tecnicas de los 8:
1. Aleteo Espejo: curvas de Lissajous con espejo cuadruple en el comp.
2. Tunel de Sirena: tunel por zoom radial con anillos que corren al ritmo de la sirena.
3. Plasma Tribal: plasma de interferencia de senos en el comp.
4. Moire Acelerado: dos juegos de anillos concentricos desplazados (moire).
5. Espirografo Verde: hipotrocoides con eco de video invertido.
6. Corriente Ardiente: campo de flujo que arrastra chispas (estelas de feedback).
7. Mandala Percutido: poligonos instanciados en anillo con recursion de zoom/giro.
8. Barrido Radial: haz giratorio tipo radar con feedback en rotacion.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Guaracha")
GENERO = "Guaracha"
DOSPI = 6.2832


def ritmo(kb=0.76, km=0.82, kt=0.70, refr=0.11, umbral=1.2):
    """Bloque per_frame comun (guaracha: caidas muy rapidas, tempo alto).
    Deja q1 q2 q3 q6 q7 q8 q9 q18 q19 y ademas q10 (aleteo) y q11 (sirena 0..1)."""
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
    objal = if(cuenta % 2, 1, -1);
    alet = alet + (objal - alet)*min(0.3*dt, 1);
    sir = sir + (0.025 + 0.04*vm)*dt;
    sir = sir - int(sir/6.2832)*6.2832;
    q1 = vb; q2 = vm; q3 = vt;
    q6 = cuenta; q7 = vg;
    q10 = alet; q11 = 0.5 + 0.5*sin(sir);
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


def aleteo_espejo():
    p = nuevo("Aleteo Espejo")
    p.base.update(decay=0.82, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.01 + 0.06*q2)*dt*q10;
    {acota("fa", DOSPI*10)}
    fb = fb + (0.006 + 0.02*q3)*dt;
    {acota("fb", DOSPI*10)}
    q4 = fa; q5 = fb;
    zoom = 1.015 + 0.06*q1; rot = 0.01*q10;
    """
    p.pixel = "dy = -0.003 - 0.005*q1*cos((x-0.5)*8); dx = 0.01*sin(y*8 + q5)*(x-0.5);"
    curva = """
    t = sample*6.2832;
    s = 0.8 + 0.4*q1 + 0.05*value1;
    x = 0.5 + sin(t*{a} + q4)*0.4*s*q19*q18;
    y = 0.5 + sin(t*{b} - q5)*0.35*s*q19;
    r = {r}; g = {g}; b = 0.05 + 0.3*q3; a = 0.9;
    """
    p.olas.append(Ola(samples=480, aditiva=True, smoothing=0.3,
                      por_punto=curva.format(a="3", b="2", r="0.2", g="1")))
    p.olas.append(Ola(samples=480, aditiva=True, smoothing=0.3,
                      por_punto=curva.format(a="2", b="5", r="1", g="0.85")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.92, 0.9, 0.7) - 0.025;
}"""
    p.comp = """shader_body
{
    float2 m = float2(0.5 - abs(uv.x - 0.5), 0.5 - abs(uv.y - 0.5));
    float3 c = tex2D(sampler_main, m).xyz;
    c += GetBlur1(m)*float3(0.35, 0.3, 0.05) + GetBlur2(m)*float3(0.15, 0.02, 0.0);
""" + final(1.3) + "\n}"
    return p


def tunel_de_sirena():
    p = nuevo("Tunel de Sirena")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.01 + 0.04*q2)*dt;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.04 + 0.08*q1 - 0.035*rad;
    rot = (0.05 + 0.08*q2)*q10*(1 - rad);
    """
    p.olas.append(Ola(samples=360, aditiva=True, smoothing=0.0, por_punto="""
    t = sample*6.2832;
    k = 5 + int(q11*4);
    rr = 0.06 + 0.03*q1 + 0.02*sin(t*k + q4*3) + value1*0.01;
    x = 0.5 + rr*cos(t + q4)*q19;
    y = 0.5 + rr*sin(t + q4)*q19;
    r = q11; g = 1 - 0.5*q11; b = 0.05; a = 0.95;
    """))
    p.olas.append(Ola(samples=200, aditiva=True, puntos=True, por_punto="""
    t = sample*6.2832;
    rr = 0.02 + 0.02*q3;
    x = 0.5 + rr*cos(t*3 - q4)*q19;
    y = 0.5 + rr*sin(t*2 - q4)*q19;
    r = 1; g = 0.9; b = 0.2; a = 0.3 + 0.7*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.96, 0.97, 0.85) - 0.01;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.15, 0.12, 0.02);
""" + final(1.3) + "\n}"
    return p


def plasma_tribal():
    p = nuevo("Plasma Tribal")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.015 + 0.05*q2)*dt*(0.5 + 0.5*q10);
    {acota("fa", DOSPI*20)}
    fb = fb + (0.03 + 0.2*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    zoom = 1.0 + 0.02*q1; rot = 0;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    x = 0.5 + 0.42*sin(t*3 + q4)*q19*1.8;
    y = 0.5 + (0.32*sin(t*2 - q4) + value1*0.08)*q19;
    r = 1; g = 0.9; b = 0.1; a = 0.2 + 0.5*q3;
    """))
    p.warp = """shader_body
{
    float2 d = uv - 0.5;
    float3 c = tex2D(sampler_main, 0.5 + d*0.98).xyz;
    ret = c*float3(0.9, 0.92, 0.8) - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float v = sin(d.x*9.0 + q4) + sin(d.y*7.0 - q4*1.2) + sin(r*18.0 - q5*2.0)
            + sin((d.x - d.y)*8.0 + q4*0.7);
    float fino = pow(abs(sin(v*2.5)), 12.0);
    float suave = 0.5 + 0.5*sin(v*1.3 + q11*3.0);
    float3 pal = lerp(float3(0.0, 0.5, 0.1), float3(0.9, 0.05, 0.0), suave);
    float3 c = pal*(0.12 + 0.8*fino*(0.7 + 0.5*q3 + 0.5*q1));
    c += tex2D(sampler_main, uv).xyz*float3(1.0, 0.9, 0.3);
""" + final(1.2) + "\n}"
    return p


def moire_acelerado():
    p = nuevo("Moire Acelerado")
    p.base.update(decay=0.85, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    ob = ob + (0.008 + 0.03*q2)*dt*q10;
    {acota("ob", DOSPI*10)}
    fr = fr + (0.04 + 0.25*q1)*dt;
    {acota("fr", DOSPI*20)}
    q4 = ob; q5 = fr;
    zoom = 1.0; rot = 0;
    """
    p.olas.append(Ola(samples=300, aditiva=True, puntos=True, por_punto="""
    x = rand(1000)*0.001; y = rand(1000)*0.001;
    r = 1; g = 1; b = 0.4; a = q3*0.8;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.8 - 0.02;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float2 o = float2(cos(q4), sin(q4))*(0.12 + 0.06*q1);
    float k = 55.0 + 25.0*q11;
    float a1 = sin(length(d - o)*k - q5);
    float a2 = sin(length(d + o)*k + q5*0.5);
    float m = a1*a2;
    float3 c = float3(0.1, 0.9, 0.1)*saturate(m);
    c += float3(0.95, 0.1, 0.0)*saturate(-m)*0.8;
    c += float3(1.0, 0.85, 0.0)*pow(saturate(m), 6.0)*(0.3 + q1);
    c *= 0.45 + 0.4*saturate(1.2 - length(d));
    c += tex2D(sampler_main, uv).xyz;
""" + final(1.1) + "\n}"
    return p


def espirografo_verde():
    p = nuevo("Espirografo Verde")
    p.base.update(decay=0.94, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.4, echo_orient=3)
    p.frame = ritmo() + f"""
    k = int(cuenta/4) % 4;
    obj = if(equal(k,0), 3, if(equal(k,1), 5, if(equal(k,2), 7, 4)));
    nk = nk + (obj - nk)*min(0.1*dt, 1);
    q12 = nk;
    fa = fa + (0.015 + 0.07*q2)*dt*q10;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 1.0 + 0.05*q1;
    rot = 0.012*q10;
    """
    p.pixel = "zoom = zoom - 0.02*rad;"
    epi = """
    t = sample*6.2832*2;
    kk = q12 + {dk};
    dd = 0.9 + 0.3*sin(q4*0.3) + 0.2*q3;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t) - dd*sin(t*kk - q4*{s});
    sc = (0.4 + 0.06*q1 + 0.02*value1)/(1 + dd);
    x = 0.5 + px*sc*1.6*q18*q19;
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g}; b = 0.05; a = 0.55 + 0.2*q1;
    """
    p.olas.append(Ola(samples=420, aditiva=True, smoothing=0.0,
                      por_punto=epi.format(s="1", dk="0.5", r="0.15", g="1")))
    p.olas.append(Ola(samples=420, aditiva=True, smoothing=0.0,
                      por_punto=epi.format(s="-1", dk="1.25", r="1", g="0.8")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.9, 0.97, 0.8) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.2 + GetBlur3(uv)*float3(0.1, 0.02, 0.0);
""" + final(1.1) + "\n}"
    return p


def corriente_ardiente():
    p = nuevo("Corriente Ardiente")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fl = fl + (0.008 + 0.03*q2 + 0.04*q3)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q5 = 0.005 + 0.006*q3 + 0.005*q1;
    zoom = 1.0;
    """
    p.pixel = """
    a1 = x*7.0 + q4;
    b1 = y*5.0 - q4*0.8 + sin(x*3 + q4*0.5);
    dx = q5*(sin(a1)*cos(b1) + 0.4*cos(y*12 + q4*2)*q10);
    dy = q5*(-cos(a1)*sin(b1) + 0.4*sin(x*10 - q4*1.5));
    """
    p.olas.append(Ola(samples=420, aditiva=True, puntos=True, por_punto="""
    x = rand(1000)*0.001; y = rand(1000)*0.001;
    r = 0.6 + 0.4*q3; g = 1; b = 0.1;
    a = 0.4 + 0.4*min(q1, 1);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.98, 0.975, 0.95) - 0.0045;
}"""
    # rampa verde -> amarillo -> rojo en las concentraciones
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = pow(saturate(dot(c, float3(0.4, 0.45, 0.15))*1.5), 1.5)*1.6;
    float3 col = float3(saturate(l*2.5 - 0.5), saturate(l*3.0)*0.9 - saturate(l*2.0 - 1.4)*0.6, 0.0);
    c = col + GetBlur1(uv)*float3(0.05, 0.3, 0.02);
""" + final(1.6) + "\n}"
    return p


def mandala_percutido():
    p = nuevo("Mandala Percutido")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.01 + 0.05*q2)*dt*q10;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    zoom = 1.02 + 0.05*q1;
    rot = 0.02*q10;
    """
    p.pixel = "zoom = zoom + 0.02*sin(ang*6 + q4) - 0.02*rad;"
    p.figuras.append(Figura(lados=3, instancias=8, aditiva=True, rad=0.06, por_cuadro="""
    an = instance/num_inst*6.2832 + q4;
    rr = 0.25 + 0.06*q1;
    x = 0.5 + rr*cos(an)*q8;
    y = 0.5 + rr*sin(an)*q9;
    rad = 0.09 + 0.06*q1 + 0.02*q11;
    ang = an*2;
    sides = 3 + int(q11*3);
    k = instance % 3;
    r = if(equal(k,1), 0.1, 1); g = if(equal(k,2), 0.1, 0.9); b = 0;
    a = 0.9;
    r2 = r*0.5; g2 = g*0.5; b2 = 0; a2 = 0.5;
    border_r = 1; border_g = 1; border_b = 0.3; border_a = 0.3*q3;
    """))
    p.figuras.append(Figura(lados=6, instancias=1, aditiva=True, rad=0.05, por_cuadro="""
    x = 0.5; y = 0.5;
    rad = 0.08 + 0.08*q7;
    ang = q4*-2;
    r = 1; g = 0.1; b = 0; a = 0.7;
    r2 = 0.2; g2 = 0.8; b2 = 0; a2 = 0.2;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.97, 0.96, 0.8) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.2, 0.2, 0.02);
""" + final(1.2) + "\n}"
    return p


def barrido_radial():
    p = nuevo("Barrido Radial")
    p.base.update(decay=0.96, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    hz = hz + (0.04 + 0.1*q2 + 0.06*q11)*dt;
    {acota("hz", DOSPI*10)}
    q4 = hz;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.01 + 0.04*q1 - 0.01*rad;
    rot = 0.03*q10 + 0.02*sin(rad*8 - q4);
    """
    p.olas.append(Ola(samples=300, aditiva=True, smoothing=0.0, por_punto="""
    k = int(sample*2);
    u = sample*2 - k;
    an = q4 + k*3.1416;
    rr = u*0.55/q19;
    x = 0.5 + (rr*cos(an) + value1*0.02)*q19;
    y = 0.5 + (rr*sin(an) + value2*0.02)*q19;
    r = if(k, 1, 0.1); g = if(k, 0.15, 1); b = 0; a = 0.9*below(u, 0.98);
    """))
    p.olas.append(Ola(samples=240, aditiva=True, puntos=True, por_punto="""
    t = sample*6.2832;
    rr = 0.08 + sample*0.35;
    x = 0.5 + rr*cos(t*7 + q4)*q19*q18;
    y = 0.5 + rr*sin(t*7 + q4)*q19;
    r = 1; g = 0.9; b = 0.2; a = q3*0.9;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.96, 0.8) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur2(uv)*float3(0.2, 0.15, 0.0);
    c += float3(0.01, 0.015, 0.0);
""" + final(1.3) + "\n}"
    return p


PRESETS = [aleteo_espejo, tunel_de_sirena, plasma_tribal, moire_acelerado,
           espirografo_verde, corriente_ardiente, mandala_percutido, barrido_radial]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
