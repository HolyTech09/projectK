"""Genera los presets projectK de Minimalismo (musica minimalista, patrones repetidos, phasing).

Uso: python gen_minimalismo.py   -> regenera todo en presets_projectK/Minimalismo

Estilo: ABSTRACTO y PSICODELICO, como los MilkDrop clasicos. Nada figurativo.
Paleta: blanco, negro y un solo color de acento que cambia muy lento (q20..q22).
Movimiento: patrones repetidos que se desfasan poco a poco, hipnotico.
- graves (q1) -> escala/zoom y brillo; medios (q2) -> giro y forma; agudos (q3) -> detalle fino.

Tecnicas (una por preset):
1. Anillos en Fase      - moire de dos familias de anillos concentricos con frecuencias casi iguales.
2. Lissajous Desfasado  - curva de Lissajous cuya fase avanza lenta, con estelas por feedback.
3. Cuadros que Avanzan  - tunel por recursion de zoom alimentado por cuadrados de contorno.
4. Rejilla Desfasada    - interferencia de dos rejillas de lineas casi paralelas.
5. Ocho Espejos         - caleidoscopio de ocho sectores sobre puntos que giran.
6. Eco Circular         - anillo que se contrae en feedback; las copias viejas toman el color.
7. Fase Escalonada      - columnas que pulsan con frecuencias apenas distintas (phasing).
8. Remolino Lento       - remolino por pixel que enrosca un diametro giratorio en espirales.

Aspecto: en shaders (uv - 0.5)/aspect.yx; en olas R*q19 en los dos ejes; en figuras x*q8, y*q9.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from milk import Preset, Ola, Figura  # noqa: E402

CARPETA = os.path.join(RAIZ, "presets_projectK", "Minimalismo")
GENERO = "Minimalismo"
DOSPI = 6.2832


def acota(var, periodo):
    return f"{var} = {var} - int({var}/{periodo})*{periodo};"


def ritmo(kb=0.86, km=0.9, kt=0.8, refr=0.18, umbral=1.22):
    """Bloque per_frame comun: q1/q2/q3 envolventes, q6 contador de golpes, q7 ultimo golpe,
    q8/q9/q19/q18 aspecto, q20..q22 color de acento que cambia lento."""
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
    hu = hu + 0.0009*dt;
    {acota("hu", DOSPI)}
    q20 = 0.5 + 0.5*cos(hu);
    q21 = 0.5 + 0.5*cos(hu + 2.094);
    q22 = 0.5 + 0.5*cos(hu + 4.189);
    """


def final(ganancia=1.4, pulso=0.3):
    base = 1.0 - pulso*0.5
    return f"""    c *= {base:.3f} + {pulso:.3f}*min(q1, 1.0);
    ret = 1.0 - exp(-c*{ganancia});"""


ACENTO = "float3 ac = saturate(float3(q20, q21, q22)*1.4 - 0.2);"


def nuevo(titulo):
    return Preset(nombre=f"projectK - {GENERO} - {titulo}")


# ---------------------------------------------------------------------------
def anillos_en_fase():
    """Moire de anillos: dos centros que orbitan despacio; sus anillos casi iguales se desfasan."""
    p = nuevo("Anillos en Fase")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.01 + 0.03*q2)*dt;
    {acota("fa", DOSPI*20)}
    ob = ob + (0.002 + 0.006*q2)*dt;
    {acota("ob", DOSPI)}
    q4 = fa; q5 = ob;
    zoom = 1.0; rot = 0;
    """
    p.comp = """shader_body
{
    """ + ACENTO + """
    float2 d = (uv - 0.5)/aspect.yx;
    float2 o = float2(cos(q5), sin(q5*1.3))*0.12;
    float f = 38.0*(1.0 - 0.12*q1);
    float v1 = sin(length(d - o)*f - q4);
    float v2 = sin(length(d + o)*f*1.03 - q4*1.02);
    float m = v1*v2;
    float blanco = smoothstep(0.2, 0.7, m);
    float color = smoothstep(0.3, 0.9, -m);
    float3 c = float3(0.9, 0.9, 0.9)*blanco*0.5 + ac*color*0.55;
    c += float3(1.0, 1.0, 1.0)*0.25*q3*pow(abs(v1), 30.0);
""" + final(1.3) + "\n}"
    return p


def lissajous_desfasado():
    """Lissajous 3:4 cuya fase relativa se corre lento; las estelas dejan el rastro del desfase."""
    p = nuevo("Lissajous Desfasado")
    p.base.update(decay=0.93, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    ph = ph + (0.004 + 0.02*q2)*dt;
    {acota("ph", DOSPI*12)}
    q4 = ph;
    zoom = 1.0 + 0.05*q1;
    rot = 0.004*sin(time*0.11) + 0.01*q2;
    """
    curva = """
    t = sample*6.2832;
    s = 0.36 + 0.06*q1 + 0.01*value1;
    x = 0.5 + sin(t*3 + q4*{k})*s*q19*q18*1.4;
    y = 0.5 + sin(t*4)*s*q19;
    r = {r}; g = {g}; b = {b}; a = 0.8;
    """
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=curva.format(k="1", r="1", g="1", b="1")))
    p.olas.append(Ola(samples=512, aditiva=True, grueso=False, smoothing=0.0,
                      por_punto=curva.format(k="1.05", r="q20", g="q21", b="q22")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.96 - 0.008;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.3;
""" + final(1.3) + "\n}"
    return p


def cuadros_que_avanzan():
    """Tunel: un cuadrado de contorno en el centro, el zoom lo repite hacia afuera sin fin."""
    p = nuevo("Cuadros que Avanzan")
    p.base.update(decay=0.96, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.002 + 0.015*q2)*dt;
    {acota("gi", DOSPI)}
    q4 = gi;
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 1.025 + 0.07*q1;
    rot = 0.004 + 0.01*q2;
    """
    cuadro = """
    x = 0.5; y = 0.5;
    rad = 0.06 + 0.03*q1;
    ang = q4*{k};
    a = 0; a2 = 0;
    border_r = {r}; border_g = {g}; border_b = {b};
    border_a = {al};
    """
    p.figuras.append(Figura(lados=4, aditiva=True, borde_grueso=True, a=0.0,
                            por_cuadro=cuadro.format(k="1", r="1", g="1", b="1", al="0.9")))
    p.figuras.append(Figura(lados=4, aditiva=True, borde_grueso=False, a=0.0,
                            por_cuadro=cuadro.format(k="-1.3", r="q20", g="q21", b="q22",
                                                     al="0.7 + 0.3*q3")))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.975 - 0.006;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.25;
""" + final(1.4) + "\n}"
    return p


def rejilla_desfasada():
    """Dos rejillas de lineas casi paralelas: el angulo entre ellas oscila y nace el moire."""
    p = nuevo("Rejilla Desfasada")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    an = an + (0.002 + 0.01*q2)*dt;
    {acota("an", DOSPI*10)}
    fa = fa + (0.01 + 0.02*q2)*dt;
    {acota("fa", DOSPI*20)}
    q4 = 0.06*sin(an) + 0.02; q5 = fa; q10 = an*0.3;
    zoom = 1.0; rot = 0;
    """
    p.comp = """shader_body
{
    """ + ACENTO + """
    float2 d = (uv - 0.5)/aspect.yx;
    float f = 70.0*(1.0 - 0.15*q1);
    float a1 = q10;
    float a2 = q10 + q4;
    float g1 = sin(dot(d, float2(cos(a1), sin(a1)))*f + q5);
    float g2 = sin(dot(d, float2(cos(a2), sin(a2)))*f - q5*0.5);
    float m = 0.5 + 0.5*g1*g2;
    float lento = 0.5 + 0.5*cos(dot(d, float2(cos(a1), sin(a1)))*f*q4*0.5);
    float3 c = lerp(ac*0.6, float3(0.85, 0.85, 0.85), smoothstep(0.3, 0.8, lento))*pow(m, 3.0)*0.6;
    c += float3(1.0, 1.0, 1.0)*0.15*q3*step(0.97, m);
""" + final(1.3) + "\n}"
    return p


def ocho_espejos():
    """Caleidoscopio de ocho sectores: un punteado que gira se refleja en espejos polares."""
    p = nuevo("Ocho Espejos")
    p.base.update(decay=0.95, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.004 + 0.03*q2)*dt;
    {acota("gi", DOSPI)}
    q4 = gi;
    zoom = 1.01 + 0.05*q1;
    rot = 0.01 + 0.02*q2;
    """
    p.olas.append(Ola(samples=400, aditiva=True, grueso=True, smoothing=0.0, por_punto="""
    t = sample*6.2832;
    rr = 0.08 + (0.3 + 0.08*q1)*abs(sin(t*3 + q4)) + 0.02*value1;
    an = t + q4*0.5;
    x = 0.5 + rr*cos(an)*q19;
    y = 0.5 + rr*sin(an)*q19;
    k = int(sample*6);
    r = if(k % 2, q20, 1); g = if(k % 2, q21, 1); b = if(k % 2, q22, 1);
    a = 0.7 + 0.3*q1;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.975 - 0.005;
}"""
    p.comp = """shader_body
{
    float2 d = (uv - 0.5)/aspect.yx;
    float r = length(d);
    float a = atan2(d.y, d.x);
    float s = 0.7854;
    a = abs(frac(a/s + 0.5) - 0.5)*s;
    float2 m = 0.5 + float2(cos(a), sin(a))*r*aspect.yx;
    float3 c = tex2D(sampler_main, m).xyz*1.3 + GetBlur1(m)*0.6;
""" + final(1.3) + "\n}"
    return p


def eco_circular():
    """Un anillo blanco que late; el feedback lo encoge y las copias viejas toman el acento."""
    p = nuevo("Eco Circular")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + """
    zoom = 1.0;
    """
    p.pixel = """
    zoom = 0.965 - 0.03*q1;
    rot = 0.01*sin(time*0.07) + 0.02*q2;
    """
    p.olas.append(Ola(samples=256, aditiva=True, grueso=True, smoothing=0.3, por_punto="""
    t = sample*6.2832;
    rr = 0.44 + 0.02*value1 + 0.03*q3*sin(t*12);
    x = 0.5 + rr*cos(t)*q19*q18;
    y = 0.5 + rr*sin(t)*q19*1.1;
    r = 1; g = 1; b = 1; a = 0.5 + 0.5*q1;
    """))
    p.warp = """shader_body
{
    """ + ACENTO + """
    float3 c = tex2D(sampler_main, uv).xyz;
    float l = dot(c, float3(0.333, 0.333, 0.333));
    c = lerp(c, ac*l*1.2, 0.06);
    ret = c*0.955 - 0.004;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.2;
""" + final(1.4) + "\n}"
    return p


def fase_escalonada():
    """Columnas que pulsan con frecuencias apenas distintas: el patron se desarma y se rearma."""
    p = nuevo("Fase Escalonada")
    p.base.update(decay=0.9, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    fa = fa + (0.02 + 0.03*q2)*dt;
    {acota("fa", DOSPI*100)}
    q4 = fa;
    zoom = 1.0; rot = 0;
    """
    p.comp = """shader_body
{
    """ + ACENTO + """
    float2 d = (uv - 0.5)/aspect.yx;
    float n = 18.0;
    float k = floor(uv.x*n);
    float fx = frac(uv.x*n);
    float ph = q4*(1.0 + k*0.015);
    float onda = 0.5 + 0.5*sin(ph + d.y*(3.0 + 2.0*q1));
    float barra = smoothstep(0.08, 0.2, fx)*smoothstep(0.92, 0.8, fx);
    float alto = step(abs(d.y), 0.15 + 0.3*onda);
    float pico = pow(onda, 8.0);
    float3 c = lerp(float3(0.8, 0.8, 0.8), ac, pico)*barra*alto*(0.25 + 0.4*onda);
    c += float3(1.0, 1.0, 1.0)*0.2*q3*barra*step(0.96, frac(d.y*10.0 + ph));
""" + final(1.4) + "\n}"
    return p


def remolino_lento():
    """Un diametro que gira es enroscado por un remolino por pixel en espirales que se repiten."""
    p = nuevo("Remolino Lento")
    p.base.update(decay=1.0, wave_alpha=0.0)
    p.frame = ritmo() + f"""
    gi = gi + (0.006 + 0.03*q2)*dt;
    {acota("gi", DOSPI)}
    q4 = gi;
    zoom = 1.0;
    """
    p.pixel = """
    rot = (0.05 + 0.04*q2)*(1 - rad);
    zoom = 1.01 + 0.04*q1 - 0.01*rad;
    """
    p.olas.append(Ola(samples=300, aditiva=True, grueso=True, smoothing=0.0, por_punto="""
    u = sample*2 - 1;
    rr = u*0.7;
    x = 0.5 + rr*cos(q4)*q19*q18;
    y = 0.5 + rr*sin(q4)*q19*q18 + 0.01*value1;
    r = if(above(u, 0), 1, q20); g = if(above(u, 0), 0.45, q21); b = if(above(u, 0), 0.95, q22);
    a = 0.7 + 0.3*q1;
    """))
    p.warp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz;
    ret = c*0.982 - 0.005;
}"""
    p.comp = """shader_body
{
    float3 c = tex2D(sampler_main, uv).xyz + GetBlur1(uv)*0.4 + GetBlur2(uv)*0.25;
    c = c*float3(1.0, 0.62, 0.95);
""" + final(1.35) + "\n}"
    return p


PRESETS = [anillos_en_fase, lissajous_desfasado, cuadros_que_avanzan, rejilla_desfasada,
           ocho_espejos, eco_circular, fase_escalonada, remolino_lento]


def main():
    os.makedirs(CARPETA, exist_ok=True)
    for f in os.listdir(CARPETA):
        if f.startswith(f"projectK - {GENERO} - ") and f.endswith(".milk"):
            os.remove(os.path.join(CARPETA, f))
    for fabrica in PRESETS:
        print(fabrica().guardar(CARPETA))


if __name__ == "__main__":
    main()
