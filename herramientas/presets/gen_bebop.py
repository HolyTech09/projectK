"""Genera los presets projectK de Bebop (jazz rapido: bebop, hard bop).

Uso: python gen_bebop.py   -> regenera todo en presets_projectK/Bebop

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos. Nada figurativo.
El genero se nota en la paleta (negro, mostaza, azul, crema), en el movimiento (veloz, lineas
rapidas y angulosas que cambian de direccion en seco) y en el ritmo:
- graves (q1) -> pulso de escala/zoom y brillo;  medios (q2) -> giro y forma;
- agudos (q3) -> destello fino;  q20 -> "ride": un tic constante que nunca se apaga + agudos.

Tecnicas (una por preset):
1. Linea Quebrada      - zigzag angular en espejo (Rorschach) con estelas.
2. Tunel Cuadrado      - tunel de feedback con poligono de 4 lados que gira y se aleja.
3. Moire de Ride       - interferencia de dos rejillas giratorias (moire) en el comp.
4. Espirografo Anguloso- espirografo de pocos puntos: lazos hechos de segmentos rectos.
5. Caleidoscopio Veloz - simetria de 6 gajos sobre trazos rapidos con feedback.
6. Plasma Mostaza      - plasma de ondas cruzadas con crestas finas.
7. Corriente Rapida    - campo de flujo veloz que estira chispas en vetas.
8. Poligonos en Fuga   - figuras instanciadas que orbitan y dejan estelas giratorias.

Aspecto: shaders (uv - 0.5)/aspect.yx; olas R*q19 en ambos ejes; figuras x*q8, y*q9.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Bebop")
GENERO = "Bebop"
DOSPI = 6.2832


def ritmo(kb=0.80, km=0.84, kt=0.72, refr=0.12, umbral=1.22):
    """Bloque per_frame comun. q1 graves, q2 medios, q3 agudos, q6 cuenta de golpes,
    q7 envolvente del golpe, q8/q9/q19 aspecto, q18 ancho, q20 ride (tic constante + agudos)."""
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
    rd = time*4.6 - int(time*4.6);
    q20 = min(0.35*pow(1 - rd, 3) + 0.8*vt, 1.2);
    """


def quiebre():
    """Direccion que cambia en seco cada dos golpes (lineas angulosas). Deja 'sent' (-1/1)."""
    return """
    sent = if(int(cuenta/2) % 2, -1, 1);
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
def linea_quebrada():
    p = nuevo("Linea Quebrada")
    p.base.update(decay=0.86, wave_alpha=0.0)
    p.frame = ritmo() + quiebre() + f"""
    fa = fa + (0.006 + 0.05*q2 + 0.04*q1)*dt*sent;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    zoom = 1.008 + 0.1*q1; rot = 0;
    """
    p.pixel = """
    dy = -0.002 - 0.012*q1;
    dx = 0.01*sin(y*8 + q4)*(x - 0.5);
    """
    zig = """
    k = int(sample*{n});
    u = sample*{n} - k;
    s0 = if(k % 2, 1, -1);
    zz = s0*(1 - 2*u);
    w = (zz*({amp} + 0.3*q1) + 0.05*value1)*q19;
    x = 0.5 + (sample - 0.5)*0.9*q18*q19*1.6;
    y = 0.5 + w*cos(q4*{f}) + 0.12*sin(sample*6.28 + q4)*q19;
    r = {r}; g = {g}; b = {b}; a = 0.35 + 0.65*min(q1 + 0.3*q20, 1);
    """
    p.olas.append(Ola(samples=240, smoothing=0.0, grueso=False,
                      por_punto=zig.format(n="14", amp="0.18", f="1", r="1", g="0.72", b="0.12")))
    p.olas.append(Ola(samples=240, smoothing=0.0, grueso=False,
                      por_punto=zig.format(n="22", amp="0.12", f="-1.3", r="0.2", g="0.4", b="1")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.9, 0.96) - 0.02;
}"""
    p.comp = """shader_body
{
    float2 m = float2(0.5 + abs(uv.x - 0.5), uv.y);
    float2 m2 = float2(0.5 - abs(uv.x - 0.5), uv.y);
    float3 c = max(tex2D(sampler_main, m).xyz, tex2D(sampler_main, m2).xyz);
    c += GetBlur1(m)*float3(0.3, 0.25, 0.35);
""" + final(1.3, 0.7) + "\n}"
    return p


def tunel_cuadrado():
    p = nuevo("Tunel Cuadrado")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + quiebre() + f"""
    gi = gi + (0.02 + 0.06*q2)*dt*sent;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 0.94 - 0.05*q1 + 0.03*rad;
    rot = 0.03*sin(q4*0.5);
    """
    cuad = """
    t = sample*4;
    k = int(t);
    u = t - k;
    a0 = k*1.5708 + q4{o};
    a1 = a0 + 1.5708;
    rr = ({rr} + 0.05*q1 + value1*0.02);
    x = 0.5 + rr*(cos(a0)*(1 - u) + cos(a1)*u)*q19;
    y = 0.5 + rr*(sin(a0)*(1 - u) + sin(a1)*u)*q19;
    r = {r}; g = {g}; b = {b}; a = 0.8 + 0.2*q20;
    """
    p.olas.append(Ola(samples=200, smoothing=0.0, grueso=True,
                      por_punto=cuad.format(o="", rr="0.52", r="1", g="0.75", b="0.15")))
    p.olas.append(Ola(samples=200, smoothing=0.0, grueso=False,
                      por_punto=cuad.format(o="*-1.5 + 0.785", rr="0.36", r="0.25", g="0.45", b="1")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.985, 0.96, 0.975) - 0.004;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.35, 0.3, 0.4) + GetBlur2(uv)*float3(0.1, 0.12, 0.25);
    float2 d = (uv - 0.5)/aspect.yx;
    c += float3(0.9, 0.85, 0.7)*0.12*q20*smoothstep(0.08, 0.0, length(d));
""" + final(1.3) + "\n}"
    return p


def moire_de_ride():
    p = nuevo("Moire de Ride")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + quiebre() + f"""
    ga = ga + (0.006 + 0.03*q2)*dt*sent;
    {acota("ga", DOSPI*10)}
    gb = gb - (0.004 + 0.02*q2)*dt;
    {acota("gb", DOSPI*10)}
    q4 = ga; q5 = gb;
    q10 = 40 + 12*q1;
    zoom = 1.0 + 0.02*q1;
    """
    p.olas.append(Ola(samples=256, grueso=False, por_punto="""
    t = sample*6.2832;
    rr = 0.25 + 0.06*q1 + value1*0.05;
    x = 0.5 + rr*cos(t)*q19;
    y = 0.5 + rr*sin(t)*q19;
    r = 1; g = 0.9; b = 0.7; a = 0.3 + 0.5*q20;
    """))
    p.warp = """shader_body
{
    float2 d = uv - 0.5;
    float3 c = tex2D(sampler_main, 0.5 + d*0.98).xyz;
    ret = c*0.9 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float2 a = float2(d.x*cos(q4) - d.y*sin(q4), d.x*sin(q4) + d.y*cos(q4));
    float2 b = float2(d.x*cos(q5) - d.y*sin(q5), d.x*sin(q5) + d.y*cos(q5));
    float g1 = pow(abs(sin(a.x*q10)), 6.0);
    float g2 = pow(abs(sin(b.x*q10*1.07 + length(d)*8.0)), 6.0);
    float m = g1*g2;
    float3 c = float3(1.0, 0.72, 0.12)*g1*0.18 + float3(0.15, 0.3, 1.0)*g2*0.18;
    c += float3(1.0, 0.92, 0.72)*m*(0.6 + 0.6*q20);
    c += tex2D(sampler_main, uv).xyz;
""" + final(1.4, 0.3) + "\n}"
    return p


def espirografo_anguloso():
    p = nuevo("Espirografo Anguloso")
    p.base.update(decay=0.93, wave_alpha=0.0)
    p.frame = ritmo() + quiebre() + f"""
    fa = fa + (0.015 + 0.07*q2)*dt*sent;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    k = int(cuenta/4) % 3;
    q10 = if(equal(k,0), 3, if(equal(k,1), 5, 7));
    zoom = 1.0 + 0.04*q1;
    rot = 0.01*sent;
    """
    p.pixel = "zoom = zoom - 0.015*rad;"
    esp = """
    t = sample*6.2832*{v};
    px = cos(t) + {d}*cos(t*q10 + q4*{s});
    py = sin(t) - {d}*sin(t*q10 - q4*{s});
    sc = (0.38 + 0.06*q1 + 0.02*value1)/(1 + {d});
    x = 0.5 + px*sc*q19*1.5*q18;
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g}; b = {b}; a = 0.7 + 0.3*q20;
    """
    p.olas.append(Ola(samples=41, smoothing=0.0, grueso=False,
                      por_punto=esp.format(v="2", d="0.9", s="1", r="1", g="0.72", b="0.15")))
    p.olas.append(Ola(samples=33, smoothing=0.0, grueso=False,
                      por_punto=esp.format(v="1", d="0.6", s="-1.4", r="0.2", g="0.4", b="1")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.96, 0.93, 0.97) - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.25 + GetBlur3(uv)*float3(0.05, 0.06, 0.12);
""" + final(1.2) + "\n}"
    return p


def caleidoscopio_veloz():
    p = nuevo("Caleidoscopio Veloz")
    p.base.update(decay=0.92, wave_alpha=0.0)
    p.frame = ritmo() + quiebre() + f"""
    gi = gi + (0.01 + 0.05*q2)*dt*sent;
    {acota("gi", DOSPI*10)}
    q4 = gi;
    zoom = 1.02 + 0.05*q1; rot = 0.015*sent;
    """
    p.olas.append(Ola(samples=160, smoothing=0.0, grueso=True, por_punto="""
    k = int(sample*8);
    u = sample*8 - k;
    an = k*2.4 + q4*3;
    rr = 0.05 + u*0.35;
    x = 0.5 + (rr*cos(an) + value1*0.03)*q19;
    y = 0.5 + rr*sin(an + u*0.6)*q19;
    r = if(k % 2, 1, 0.2); g = if(k % 2, 0.72, 0.4); b = if(k % 2, 0.12, 1); a = 0.85*below(u, 0.97);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.95, 0.92, 0.97) - 0.012;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float an = atan2(d.y, d.x) + q4*0.5;
    float r = length(d);
    float s = 1.0472;
    float a2 = abs(an - s*floor(an/s) - s*0.5);
    float2 p = float2(cos(a2), sin(a2))*r*aspect.yx + 0.5;
    float3 c = tex2D(sampler_main, p).xyz + GetBlur1(p)*float3(0.25, 0.22, 0.3);
    c += float3(1.0, 0.92, 0.72)*0.25*q20*pow(abs(sin(r*40.0 - q4*6.0)), 30.0);
""" + final(1.3) + "\n}"
    return p


def plasma_mostaza():
    p = nuevo("Plasma Mostaza")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.02 + 0.06*q2)*dt;
    {acota("fa", DOSPI*20)}
    fb = fb + (0.03 + 0.18*q1)*dt;
    {acota("fb", DOSPI*20)}
    q4 = fa; q5 = fb;
    zoom = 1.0 + 0.02*q1;
    """
    p.olas.append(Ola(samples=200, smoothing=0.0, grueso=False, por_punto="""
    k = int(sample*10);
    u = sample*10 - k;
    x = 0.5 + (sample - 0.5)*0.9*q18*q19*1.6;
    y = 0.5 + (if(k % 2, u, 1 - u) - 0.5)*(0.3 + 0.2*q1)*q19 + value1*0.04;
    r = 1; g = 0.92; b = 0.72; a = 0.2 + 0.5*q20;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.9 - 0.01;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float v = sin(d.x*9.0 + q4) + sin(d.y*11.0 - q4*1.2) + sin(length(d)*18.0 - q5*2.0)
            + sin((d.x - d.y)*7.0 + q4*0.7);
    float fino = pow(abs(sin(v*2.0)), 12.0);
    float suave = 0.5 + 0.5*sin(v*1.2 + q4*0.4);
    float3 pal = lerp(float3(0.1, 0.22, 0.8), float3(1.0, 0.7, 0.1), suave);
    float3 c = pal*(0.12 + 0.75*fino*(0.7 + 0.5*q20 + 0.4*q1));
    c += tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.2;
""" + final(1.2) + "\n}"
    return p


def corriente_rapida():
    p = nuevo("Corriente Rapida")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + quiebre() + f"""
    fl = fl + (0.02 + 0.05*q2 + 0.04*q3)*dt;
    {acota("fl", DOSPI*10)}
    q4 = fl;
    q5 = 0.008 + 0.01*q1 + 0.004*q2;
    q10 = sent;
    zoom = 1.0;
    """
    p.pixel = """
    a1 = x*5.0 + q4;
    b1 = y*4.0 - q4*0.8;
    dx = q5*(q10 + 0.8*sin(a1)*cos(b1));
    dy = q5*(0.9*cos(a1*1.3)*sin(b1) + 0.4*sin(x*12 + q4*2));
    """
    p.olas.append(Ola(samples=400, grueso=False, puntos=True, por_punto="""
    x = rand(1000)*0.001;
    y = rand(1000)*0.001;
    c = rand(2);
    r = if(c, 1, 0.25); g = if(c, 0.75, 0.45); b = if(c, 0.15, 1);
    a = 0.45 + 0.35*min(q1, 1) + 0.2*q20;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.975, 0.97, 0.98) - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz*1.7 + GetBlur1(uv)*float3(0.45, 0.4, 0.5);
""" + final(1.8) + "\n}"
    return p


def poligonos_en_fuga():
    p = nuevo("Poligonos en Fuga")
    p.base.update(decay=0.94, wave_alpha=0.0)
    p.frame = ritmo() + quiebre() + f"""
    orb = orb + (0.02 + 0.06*q2)*dt*sent;
    {acota("orb", DOSPI*10)}
    q4 = orb;
    zoom = 1.01 + 0.04*q1; rot = 0.02*sent;
    """
    p.pixel = "zoom = zoom + 0.02*rad;"
    p.figuras.append(Figura(lados=3, instancias=6, aditiva=True, a=0.0, a2=0.0, borde_a=0.9,
                            por_cuadro="""
    an = instance*1.0472 + q4;
    rr = 0.25 + 0.05*sin(q4*2 + instance);
    x = 0.5 + rr*cos(an)*q8;
    y = 0.5 + rr*sin(an)*q9;
    rad = 0.09 + 0.07*q1;
    ang = -q4*2 + instance;
    sides = 3 + (instance % 2);
    border_r = if(instance % 2, 1, 0.25);
    border_g = if(instance % 2, 0.72, 0.45);
    border_b = if(instance % 2, 0.12, 1);
    border_a = 0.8 + 0.2*q20;
    """))
    p.figuras.append(Figura(lados=4, aditiva=True, a=0.0, a2=0.0, borde_a=0.6, por_cuadro="""
    rad = 0.08 + 0.05*q2;
    ang = q4*-3;
    border_r = 1; border_g = 0.92; border_b = 0.72;
    border_a = 0.3 + 0.6*q20;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.985, 0.96, 0.98) - 0.004;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.5 + GetBlur2(uv)*float3(0.1, 0.12, 0.3);
""" + final(1.5) + "\n}"
    return p


PRESETS = [linea_quebrada, tunel_cuadrado, moire_de_ride, espirografo_anguloso,
           caleidoscopio_veloz, plasma_mostaza, corriente_rapida, poligonos_en_fuga]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
