"""Genera los presets projectK de Grime (grime de Londres, 140 BPM).

Uso: python gen_grime.py   -> regenera todo en presets_projectK/Grime

Estilo: ABSTRACTO y PSICODELICO como los MilkDrop clasicos. El genero se nota solo en la paleta
(verde fosforo sobre negro, con grises frios), en el movimiento (frio, crudo, en escalones como
un bajo de onda cuadrada) y en los cortes secos: caidas rapidas y cambios bruscos en cada golpe.
- graves (q1)  -> pulso de escala/zoom y brillo;  medios (q2) -> giro y forma;
- agudos (q3)  -> destellos y detalle fino;  q6 cuenta golpes y decide los saltos.

Las 8 tecnicas:
1. Osciloscopio Cuadrado      - lissajous de onda cuadrada con espejo en cuatro cuadrantes.
2. Tunel de Fosforo           - tunel polar de bandas cuadradas cruzadas (shader comp).
3. Moire Seco                 - interferencia de dos familias de anillos cuyos centros saltan.
4. Caleidoscopio Escalonado   - feedback plegado en seis sectores con giro que salta de a 45 grados.
5. Espirografo Frio           - hipotrocoides verde y gris con petalos que cambian a golpes.
6. Plasma Cuantizado          - plasma senoidal posterizado en escalones con bordes de fosforo.
7. Cortes Secos               - feedback cortado en franjas que se desplazan en sentidos opuestos.
8. Vortice de Graves          - dipolo de remolinos que arrastra chispas, rampa de fosforo.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Grime")
GENERO = "Grime"
DOSPI = 6.2832


def ritmo(kb=0.72, km=0.80, kt=0.68, refr=0.18, umbral=1.22):
    """Bloque per_frame comun (grime: caidas secas). q1/q2/q3 graves/medios/agudos con caida,
    q6 contador de golpes (0..239), q7 envolvente del golpe, q8/q9 aspecto de figuras,
    q19 aspecto de olas, q18 factor de ancho. Variables: dt, golpe, cuenta."""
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
def osciloscopio_cuadrado():
    p = nuevo("Osciloscopio Cuadrado")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.008 + 0.04*q2)*dt;
    {acota("fa", DOSPI*10)}
    fb = fb + (0.005 + 0.02*q3)*dt;
    {acota("fb", DOSPI*10)}
    q4 = fa; q5 = fb;
    q10 = 1 + (cuenta % 4);
    zoom = 1.01 + 0.06*q1;
    rot = 0.01*sin(time*0.3) + 0.03*q2;
    """
    p.pixel = "zoom = zoom + 0.02*rad*q1;"
    curva = """
    t = sample*6.2832;
    u = sin(t*{a} + q4); u = u/(abs(u) + 0.12);
    w = sin(t*{b} + q4*0.7 + q5); w = w/(abs(w) + 0.12);
    s = 0.38 + 0.12*q1 + 0.04*value1;
    x = 0.5 + u*s*q19*q18*{ex};
    y = 0.5 + w*s*q19*{ey};
    r = {r}; g = {g}; b = {bb} + 0.3*q3; a = 0.85;
    """
    p.olas.append(Ola(samples=400, smoothing=0.0, grueso=False,
                      por_punto=curva.format(a="q10", b="3", ex="1.0", ey="0.8",
                                             r="0.25", g="1", bb="0.35")))
    p.olas.append(Ola(samples=400, smoothing=0.0, grueso=False,
                      por_punto=curva.format(a="2", b="q10 + 1", ex="0.7", ey="0.55",
                                             r="0.55", g="0.6", bb="0.58")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.85, 0.95, 0.88) - 0.02;
}"""
    p.comp = """shader_body
{
    float2 m = float2(0.5 + abs(uv.x - 0.5), 0.5 + abs(uv.y - 0.5));
    float3 c = max(tex2D(sampler_main, uv).xyz, tex2D(sampler_main, m).xyz*0.7);
    c += GetBlur1(uv)*float3(0.1, 0.4, 0.15);
""" + final(1.3) + "\n}"
    return p


def tunel_de_fosforo():
    p = nuevo("Tunel de Fosforo")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    av = av + (0.006 + 0.02*q1)*dt + 0.12*golpe;
    {acota("av", 40)}
    gi = gi + (0.002 + 0.01*q2)*dt;
    {acota("gi", 40)}
    q4 = av; q5 = gi;
    q10 = 6 + 2*(int(cuenta/8) % 3);
    zoom = 1.0;
    """
    p.olas.append(Ola(samples=200, grueso=False, smoothing=0.2, por_punto="""
    t = sample*6.2832;
    rr = 0.06 + 0.03*q3 + value1*0.03;
    x = 0.5 + rr*cos(t)*q19; y = 0.5 + rr*sin(t)*q19;
    r = 0.6; g = 1; b = 0.6; a = 0.3 + 0.6*q3;
    """))
    p.warp = """shader_body
{
    float2 d = uv - 0.5;
    ret = tex2D(sampler_main, 0.5 + d*0.96).xyz*0.9 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d) + 0.001;
    float a = atan2(d.y, d.x);
    float z = 0.35/(r + 0.04) + q4;
    float anillo = saturate(sin(z*6.2832)*4.0)*0.5 + 0.5;
    float rayo = saturate(sin(a*q10 + q5*3.0 + z*0.4)*4.0)*0.5 + 0.5;
    float x = abs(anillo - rayo);
    float f = smoothstep(0.02, 0.3, r);
    float3 c = lerp(float3(0.12, 0.13, 0.13), float3(0.2, 1.0, 0.35), x)*x*f*(0.35 + 0.5*q1);
    c += float3(0.05, 0.06, 0.06)*(1.0 - x)*f;
    c += tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.1, 0.3, 0.12)*q3;
""" + final(1.3) + "\n}"
    return p


def moire_seco():
    p = nuevo("Moire Seco")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    k = cuenta % 8;
    ox = 0.18*sin(k*2.4); oy = 0.12*cos(k*1.7);
    px = px + (ox - px)*min(0.5*dt, 1);
    py = py + (oy - py)*min(0.5*dt, 1);
    fl = fl + (0.006 + 0.03*q2)*dt;
    {acota("fl", DOSPI*10)}
    q10 = px + 0.06*sin(fl); q11 = py + 0.05*cos(fl*1.3);
    q12 = -px*0.8 + 0.05*cos(fl*0.7); q13 = -py*0.8 + 0.04*sin(fl);
    q14 = 46 + 14*q1;
    q4 = fl;
    zoom = 1.0;
    """
    p.warp = """shader_body
{
    ret = tex2D(sampler_main, uv).xyz*0.86 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r1 = length(d - float2(q10, q11));
    float r2 = length(d - float2(q12, q13));
    float v = sin(r1*q14 - q4*3.0)*sin(r2*q14 + q4*2.0);
    float verde = saturate(v*3.0);
    float gris = saturate(-v*3.0);
    float3 c = float3(0.18, 0.95, 0.32)*verde*(0.4 + 0.4*q1) + float3(0.16, 0.17, 0.17)*gris;
    c += float3(0.6, 1.0, 0.7)*pow(saturate(v), 8.0)*q3*0.6;
""" + final(1.3) + "\n}"
    return p


def caleidoscopio_escalonado():
    p = nuevo("Caleidoscopio Escalonado")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    obj = (cuenta % 8)*0.7854;
    gr = gr + (obj - gr)*min(0.45*dt, 1);
    q10 = gr;
    fa = fa + (0.01 + 0.05*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    zoom = 0.985 - 0.05*q1;
    rot = 0.01 + 0.03*q2;
    """
    p.olas.append(Ola(samples=300, grueso=False, smoothing=0.0, por_punto="""
    t = sample;
    x = 0.5 + (t - 0.5)*0.9*q19*1.6;
    y = 0.5 + (0.12*sign(sin(t*18 + q4)) + value1*0.12)*q19;
    r = 0.3; g = 1; b = 0.4; a = 0.7 + 0.3*q1;
    """))
    p.olas.append(Ola(samples=200, grueso=True, puntos=True, por_punto="""
    x = 0.3 + rand(400)*0.001; y = 0.3 + rand(400)*0.001;
    r = 0.7; g = 0.75; b = 0.75; a = q3;
    """))
    p.warp = """shader_body
{
    ret = tex2D(sampler_main, uv).xyz*float3(0.93, 0.985, 0.95) - 0.006;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x) + q10;
    float s = 1.0472;
    a = abs(a - s*floor(a/s) - s*0.5);
    float2 m = 0.5 + float2(cos(a), sin(a))*r*aspect.yx;
    float3 c = tex2D(sampler_main, m).xyz + GetBlur1(m)*float3(0.1, 0.35, 0.15);
    c = float3(c.r*0.7 + c.b*0.2, c.g, c.b*0.8 + c.r*0.2);
""" + final(1.4) + "\n}"
    return p


def espirografo_frio():
    p = nuevo("Espirografo Frio")
    p.base.update(decay=0.92, wave_alpha=0.0, echo_zoom=1.0, echo_alpha=0.35, echo_orient=1)
    p.frame = ritmo() + f"""
    k = int(cuenta/4) % 4;
    q10 = if(equal(k,0), 3, if(equal(k,1), 5, if(equal(k,2), 7, 4)));
    fa = fa + (0.012 + 0.06*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    zoom = 1.0 + 0.05*q1;
    rot = 0.01 + 0.02*q2;
    """
    p.pixel = "zoom = zoom - 0.015*rad;"
    epi = """
    t = sample*6.2832*{v};
    kk = q10 + {dk};
    dd = 0.7 + 0.25*sin(q4*0.4) + 0.3*q3;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t) - dd*sin(t*kk + q4*{s});
    sc = (0.36 + 0.06*q1 + 0.02*value1)/(1 + dd);
    x = 0.5 + px*sc*q19*{ex}*q18;
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g}; b = {b}; a = 0.6 + 0.3*q1;
    """
    p.olas.append(Ola(samples=480, grueso=False, smoothing=0.0,
                      por_punto=epi.format(v="1", dk="0", s="1", ex="1.4",
                                           r="0.2", g="1", b="0.35")))
    p.olas.append(Ola(samples=480, grueso=False, smoothing=0.0,
                      por_punto=epi.format(v="2", dk="0.5", s="-1", ex="1.8",
                                           r="0.5", g="0.55", b="0.55")))
    p.warp = """shader_body
{
    ret = tex2D(sampler_main, uv).xyz*float3(0.92, 0.97, 0.93) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.08, 0.25, 0.1) + GetBlur3(uv)*0.06;
""" + final(1.2) + "\n}"
    return p


def plasma_cuantizado():
    p = nuevo("Plasma Cuantizado")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.01 + 0.04*q2)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + 0.6*golpe + (0.004 + 0.01*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    zoom = 1.0 + 0.02*q1;
    """
    p.warp = """shader_body
{
    ret = tex2D(sampler_main, uv).xyz*0.85 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float v = sin(d.x*6.0 + q4) + sin(d.y*7.0 - q4*0.8 + q5)
            + sin(length(d)*12.0 - q5*1.5) + sin((d.x - d.y)*5.0 + q4*1.2);
    float e = v*1.2 + 4.0;
    float n = floor(e);
    float f = e - n;
    float borde = smoothstep(0.85, 1.0, f) + smoothstep(0.15, 0.0, f);
    float nivel = n/9.6;
    float3 c = float3(0.1, 0.11, 0.11)*nivel + float3(0.18, 0.95, 0.3)*borde*(0.25 + 0.6*q1)*nivel;
    c += float3(0.4, 0.8, 0.5)*borde*q3*0.4;
    c += tex2D(sampler_main, uv).xyz*0.3;
""" + final(1.4) + "\n}"
    return p


def cortes_secos():
    p = nuevo("Cortes Secos")
    p.base.update(decay=0.97, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    q10 = 0.004 + 0.03*q7;
    q11 = 8 + 6*(cuenta % 4);
    fa = fa + (0.01 + 0.05*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    q12 = (cuenta % 7)*0.9;
    zoom = 1.0 + 0.03*q1;
    """
    p.pixel = """
    dx = q10*sign(sin(y*q11*3.1416 + q12));
    dy = 0.002*sign(sin(x*7 + q4));
    """
    p.olas.append(Ola(samples=300, grueso=True, smoothing=0.0, por_punto="""
    t = sample*6.2832;
    rr = 0.18 + 0.08*q1 + value1*0.08;
    x = 0.5 + rr*cos(t + q4)*q19;
    y = 0.5 + rr*sin(t + q4)*q19;
    r = 0.25; g = 1; b = 0.4; a = 0.8;
    """))
    p.olas.append(Ola(samples=160, grueso=False, smoothing=0.0, por_punto="""
    x = sample;
    y = 0.5 + 0.3*sign(sin(sample*25 + q4*3))*q19 + value1*0.1;
    r = 0.6; g = 0.65; b = 0.65; a = 0.3 + 0.6*q2;
    """))
    p.warp = """shader_body
{
    ret = tex2D(sampler_main, uv).xyz*float3(0.94, 0.975, 0.95) - 0.01;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.06, 0.25, 0.1);
""" + final(1.3) + "\n}"
    return p


def vortice_de_graves():
    p = nuevo("Vortice de Graves")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    orb = orb + (0.004 + 0.02*q2)*dt;
    {acota("orb", DOSPI)}
    q4 = orb;
    q10 = 0.5 + 0.2*cos(orb)*q8; q11 = 0.5 + 0.2*sin(orb)*q9;
    q12 = 1 - q10; q13 = 1 - q11;
    q14 = 0.004 + 0.006*q1 + 0.004*q7;
    zoom = 1.0;
    """
    p.pixel = """
    ax = x - q10; ay = y - q11; d1 = ax*ax + ay*ay + 0.008;
    bx = x - q12; by = y - q13; d2 = bx*bx + by*by + 0.008;
    dx = q14*(-ay/d1 + by/d2);
    dy = q14*(ax/d1 - bx/d2);
    zoom = 1.003 + 0.02*q1 - 0.01*rad;
    """
    p.olas.append(Ola(samples=480, grueso=True, puntos=True, por_punto="""
    k = int(sample*8);
    u = sample*8 - k;
    an = k*0.7854 + q4*2;
    rr = 0.05 + u*0.4 + value1*0.02;
    x = 0.5 + rr*cos(an)*q19*1.7;
    y = 0.5 + rr*sin(an)*q19;
    r = 0.8; g = 1; b = 0.8; a = (0.35 + 0.6*min(q1 + q7*0.4, 1))*below(u, 0.97);
    """))
    p.warp = """shader_body
{
    ret = tex2D(sampler_main, uv).xyz*0.975 - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.3;
    float l = saturate(dot(c, float3(0.3, 0.5, 0.2))*1.3);
    float3 col = float3(0.12, 0.13, 0.13)*smoothstep(0.0, 0.25, l)
               + float3(0.15, 0.9, 0.3)*smoothstep(0.15, 0.6, l)
               + float3(0.4, 0.3, 0.4)*smoothstep(0.7, 1.0, l)*(0.5 + q3);
    c = col;
""" + final(1.4) + "\n}"
    return p


PRESETS = [osciloscopio_cuadrado, tunel_de_fosforo, moire_seco, caleidoscopio_escalonado,
           espirografo_frio, plasma_cuantizado, cortes_secos, vortice_de_graves]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
