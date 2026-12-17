"""Genera los presets projectK de Drone (drone, ambient oscuro, doom lento, minimalismo sostenido).

Uso: python gen_drone.py   -> regenera todo en presets_projectK/Drone

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos. Nada figurativo.
El genero se nota en la paleta (gris carbon, ambar oscuro, azul profundo), en un movimiento
sostenido, casi estatico, con cambios extremadamente lentos, y en texturas que vibran:
- graves (q1)   -> pulso de escala/zoom y brillo (caidas largas, como un tono que se apaga);
- medios (q2)   -> giro y torsion muy lentos;
- agudos (q3)   -> vibracion fina de la textura y destellos minimos.

Las 8 tecnicas:
1. Moire Sostenido      - moire de anillos concentricos de dos centros que derivan.
2. Plasma de Carbon     - plasma de capas senoidales muy lento con rampa carbon/ambar/azul.
3. Tunel Profundo       - tunel de feedback: anillos que se hunden con zoom por pixel.
4. Caleidoscopio Ambar  - simetria radial de 6 sectores sobre una curva con estelas.
5. Espirografo Latente  - hipotrocoide de petalos que cambia casi imperceptiblemente.
6. Grano Vibrante       - campo de ruido que hace temblar la imagen previa (textura viva).
7. Bandas Estacionarias - interferencia de lineas horizontales en ondas estacionarias.
8. Vortice Dormido      - remolino lento por pixel que enrosca chispas en espiral.

Aspecto: en shaders (uv - 0.5)/aspect.yx; en olas un circulo de radio R va con R*q19.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Drone")
GENERO = "Drone"
DOSPI = 6.2832


def ritmo(kb=0.90, km=0.93, kt=0.85):
    """Bloque per_frame comun (drone: caidas largas). q1 graves, q2 medios, q3 agudos,
    q8/q9 aspecto de figuras, q19 aspecto de olas, q18 factor de ancho. Variable dt (60/fps)."""
    return f"""
    dt = 60/max(fps, 15);
    eb = max(bass - max(1.05, bass_att*0.9), 0);
    em = max(mid - max(1.0, mid_att*0.9), 0);
    et = max(treb - max(1.0, treb_att*0.9), 0);
    vb = max(vb*pow({kb}, dt), min(eb*2.4, 1.2));
    vm = max(vm*pow({km}, dt), min(em*2.2, 1.2));
    vt = max(vt*pow({kt}, dt), min(et*2.2, 1.2));
    q1 = vb; q2 = vm; q3 = vt;
    q8 = min(1/max(aspecty, 0.1), 1);
    q9 = min(1/max(aspectx, 0.1), 1);
    q19 = q8*q9;
    q18 = min(max(0.5625/max(q19, 0.05), 0.8), 2.0);
    """


def acota(var, periodo):
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def final(ganancia=1.4, pulso=0.4):
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# rampa comun: carbon -> azul profundo -> ambar oscuro segun l (0..1)
RAMPA = """
    float3 carbon = float3(0.16, 0.16, 0.18);
    float3 azul = float3(0.05, 0.12, 0.42);
    float3 ambar = float3(0.75, 0.40, 0.08);
"""


def moire_sostenido():
    p = nuevo("Moire Sostenido")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.0015 + 0.006*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    zoom = 1.0 + 0.03*q1;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=False, por_punto="""
    t = sample*6.2832;
    rr = 0.18 + 0.08*q1 + value1*0.02;
    x = 0.5 + rr*cos(t)*q19;
    y = 0.5 + rr*sin(t)*q19;
    r = 0.8; g = 0.45; b = 0.1; a = 0.3 + 0.5*q1;
    """))
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float2 c1 = float2(0.18*sin(q4), 0.08*cos(q4*0.7));
    float2 c2 = -c1;
    float k = 48.0 - 6.0*q1;
    float v = sin(length(d - c1)*k + q3*0.6)*sin(length(d - c2)*k);
    float m = smoothstep(0.2, 0.9, v);
""" + RAMPA + """
    float3 c = lerp(carbon*0.6, lerp(azul, ambar, 0.5 + 0.5*sin(q4*0.5)), m)*0.8;
    c += tex2D(sampler_main, uv).xyz*0.8 + GetBlur1(uv)*0.3;
""" + final(1.3) + "\n}"
    return p


def plasma_de_carbon():
    p = nuevo("Plasma de Carbon")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.001 + 0.004*q2)*dt;
    {acota("fa", DOSPI*10)}
    fb = fb + (0.0006 + 0.01*q1)*dt;
    {acota("fb", DOSPI*10)}
    q4 = fa; q5 = fb;
    zoom = 1.0;
    """
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float v = sin(d.x*3.0 + q4) + sin(d.y*4.0 - q4*0.7) + sin(length(d)*6.0 - q5*2.0)
            + sin((d.x - d.y)*2.5 + q4*1.3);
    float l = 0.5 + 0.25*v;
    float vib = (tex2D(sampler_noise_lq, uv*3.0 + rand_frame.xy).x - 0.5)*0.06*(0.3 + q3);
    l = saturate(l + vib);
""" + RAMPA + """
    float3 c = lerp(carbon, azul, smoothstep(0.2, 0.55, l));
    c = lerp(c, ambar, smoothstep(0.55, 0.95, l));
    c *= 0.55 + 0.35*q1;
""" + final(1.2, 0.3) + "\n}"
    return p


def tunel_profundo():
    p = nuevo("Tunel Profundo")
    p.base.update(decay=0.97, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.001 + 0.004*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 0.985 - 0.03*q1 + 0.01*rad;
    rot = 0.004*sin(q4) + 0.01*q2;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, por_punto="""
    t = sample*6.2832;
    rr = (0.55 + 0.03*sin(t*5 + q4*3) + value1*0.03)/q19*0.9;
    x = 0.5 + rr*cos(t)*q19*q18;
    y = 0.5 + rr*sin(t)*q19;
    r = 0.75; g = 0.42 + 0.2*q3; b = 0.1 + 0.3*sin(q4); a = 0.5 + 0.5*q1;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.94, 0.95, 0.99) - 0.004;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*float3(0.1, 0.15, 0.35);
    c += float3(0.03, 0.03, 0.04);
""" + final(1.4) + "\n}"
    return p


def caleidoscopio_ambar():
    p = nuevo("Caleidoscopio Ambar")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.002 + 0.01*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    zoom = 1.006 + 0.04*q1;
    rot = 0.002 + 0.01*q2;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=False, smoothing=0.3, por_punto="""
    t = sample*6.2832;
    rr = 0.12 + 0.1*sin(t*3 + q4) + value1*0.04;
    x = 0.5 + (0.12 + rr*cos(t*2 - q4))*q19;
    y = 0.5 + rr*sin(t*1 + q4)*q19;
    r = 0.85; g = 0.45 + 0.2*q3; b = 0.1; a = 0.6;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.96, 0.95, 0.985) - 0.005;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float an = atan2(d.y, d.x) + q4*0.2;
    float r = length(d);
    float s = 1.0472;
    float a2 = abs(an - s*floor(an/s) - s*0.5);
    float2 m = 0.5 + float2(cos(a2), sin(a2))*r*aspect.yx;
    float3 c = tex2D(sampler_main, m).xyz + GetBlur1(m)*float3(0.1, 0.12, 0.4);
    c += float3(0.03, 0.03, 0.045);
""" + final(1.4) + "\n}"
    return p


def espirografo_latente():
    p = nuevo("Espirografo Latente")
    p.base.update(decay=0.96, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.002 + 0.008*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = fa;
    q10 = 5 + 2*sin(time*0.01);
    zoom = 1.0 + 0.03*q1;
    """
    hipo = """
    t = sample*6.2832*3;
    kk = q10 + {dk};
    dd = 0.7 + 0.15*sin(q4*0.3) + 0.1*q3;
    px = cos(t) + dd*cos(t*kk + q4*{s});
    py = sin(t) - dd*sin(t*kk + q4*{s});
    sc = (0.40 + 0.08*q1 + 0.01*value1)/(1 + dd);
    x = 0.5 + px*sc*q19*{ex};
    y = 0.5 + py*sc*q19;
    r = {r}; g = {g}; b = {b}; a = 0.35 + 0.3*q1;
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=hipo.format(dk="0.0", s="1", ex="1.6", r="0.8", g="0.45", b="0.1")))
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=hipo.format(dk="1.5", s="-1", ex="1.2", r="0.15", g="0.3", b="0.9")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.975 - 0.004;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.3 + GetBlur3(uv)*float3(0.05, 0.06, 0.12);
    c += float3(0.03, 0.03, 0.035);
""" + final(1.3) + "\n}"
    return p


def grano_vibrante():
    p = nuevo("Grano Vibrante")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.001 + 0.004*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    zoom = 1.0 + 0.02*q1;
    """
    p.olas.append(Ola(samples=400, aditiva=True, grueso=False, puntos=True, por_punto="""
    x = 0.5 + (rand(1000)*0.001 - 0.5)*0.9;
    y = 0.5 + (rand(1000)*0.001 - 0.5)*0.9;
    r = 0.7; g = 0.38; b = 0.08 + 0.4*q3; a = 0.3 + 0.5*q1;
    """))
    p.warp = """shader_body
{
    float2 n = uv_orig*texsize.xy*texsize_noise_lq.zw*0.25 + rand_frame.xy;
    float2 j = (tex2D(sampler_noise_lq, n).xy - 0.5)*texsize.zw*(1.5 + 3.0*q3);
    float2 f = float2(sin(uv.y*5.0 + q4), cos(uv.x*4.0 - q4))*0.0012;
    float3 c = tex2D(sampler_main, uv + j + f).xyz;
    float3 b = GetBlur1(uv);
    c = lerp(c, b, 0.15);
    ret = c*float3(0.975, 0.975, 0.99) - 0.002;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = saturate(dot(c, float3(0.4, 0.4, 0.2))*1.6);
""" + RAMPA + """
    float3 col = lerp(carbon, azul, smoothstep(0.0, 0.35, l));
    col = lerp(col, ambar, smoothstep(0.35, 0.9, l));
    c = col*(0.4 + l);
""" + final(1.3) + "\n}"
    return p


def bandas_estacionarias():
    p = nuevo("Bandas Estacionarias")
    p.base.update(decay=0.92, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.002 + 0.008*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    zoom = 1.0;
    """
    p.pixel = """
    dy = 0.002*sin(x*6 + q4)*(0.5 + q1);
    sy = 1.0 + 0.02*q1;
    """
    p.olas.append(Ola(samples=640, aditiva=True, grueso=False, smoothing=0.0, por_punto="""
    k = int(sample*8);
    u = sample*8 - k;
    yy = (k + 0.5)/8;
    amp = 0.03 + 0.05*q1;
    x = u;
    y = yy + amp*sin(u*6.2832*(1 + k%3) + q4*(1 + k*0.2))*cos(q4*0.7 + k) + value1*0.005;
    r = if(k%2, 0.15, 0.8); g = if(k%2, 0.3, 0.45); b = if(k%2, 0.85, 0.1);
    a = 0.5*below(u, 0.995)*above(u, 0.005);
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.955 - 0.004;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    float3 c2 = tex2D(sampler_main, float2(uv.x, 1.0 - uv.y)).xyz;
    c = max(c, c2*0.7) + GetBlur1(uv)*0.35 + float3(0.035, 0.035, 0.04);
""" + final(1.3) + "\n}"
    return p


def vortice_dormido():
    p = nuevo("Vortice Dormido")
    p.base.update(decay=0.98, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.002 + 0.006*q2)*dt;
    {acota("fa", DOSPI*10)}
    q4 = fa;
    zoom = 1.0;
    """
    p.pixel = """
    rot = (0.04 + 0.06*q2)*(1 - rad);
    zoom = 0.995 - 0.03*q1 + 0.01*rad;
    """
    p.olas.append(Ola(samples=800, aditiva=True, grueso=True, puntos=True, por_punto="""
    k = int(sample*5);
    u = sample*5 - k;
    an = k*1.2566 + q4;
    rr = 0.06 + u*0.62 + value1*0.04;
    x = 0.5 + rr*cos(an)*q19*q18;
    y = 0.5 + rr*sin(an)*q19;
    r = if(k%2, 0.15, 0.8); g = if(k%2, 0.28, 0.45); b = if(k%2, 0.8, 0.1);
    a = 0.6 + 0.4*q1 + 0.2*q3;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*float3(0.975, 0.97, 0.985) - 0.003;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.7 + GetBlur2(uv)*float3(0.3, 0.2, 0.4);
    c += float3(0.06, 0.05, 0.08);
""" + final(1.8) + "\n}"
    return p


PRESETS = [moire_sostenido, plasma_de_carbon, tunel_profundo, caleidoscopio_ambar,
           espirografo_latente, grano_vibrante, bandas_estacionarias, vortice_dormido]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
