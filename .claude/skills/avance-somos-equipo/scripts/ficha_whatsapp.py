#!/usr/bin/env python3
"""Arma la ficha para WhatsApp (HTML 1080 px de ancho) desde la salida de analizar.py.

Uso:  python3 ficha_whatsapp.py <carpeta_salida_de_analizar> <archivo.html>
Luego: node render_png.js <archivo.html> <archivo.png>
"""
import csv, html, json, os, sys
src, out = sys.argv[1], sys.argv[2]
r = json.load(open(os.path.join(src, 'resumen.json')))
c = next(csv.DictReader(open(os.path.join(src, 'corte.csv'))))
est = list(csv.DictReader(open(os.path.join(src, 'estaciones.csv'))))
E = html.escape
cierre = c['cierre'] == 'si'
for e in est:
    e['meta'] = int(e['meta']); e['actual'] = int(e['actual'])
    e['pct'] = e['actual'] / e['meta'] if e['meta'] else 0
    e['col'] = 'var(--ok)' if e['pct'] >= 1 else ('var(--warn)' if e['pct'] >= .5 else 'var(--danger)')
est.sort(key=lambda e: (-e['pct'], -e['actual'], e['estacion']))
pct = r['avance']; pmes = r['dia'] / r['dias']
filas = ''.join(f'<div class="st"><i style="background:{e["col"]}"></i><span class="n">{E(e["estacion"])}</span>'
                f'<span class="v"><b>{e["actual"]}</b>/{e["meta"]}</span></div>' for e in est)
foco = ', '.join(E(n) for n, _ in r['cero_fuertes'][:6]) or '—'
ok = ', '.join(E(n) for n in r['cumplen']) or 'ninguna todavía'
if cierre:
    k3 = ('Cierre del mes', f'{pct:.0%}', 'de la meta')
    k4 = ('Faltaron', str(r['falta']), 'para la meta')
else:
    k3 = ('Proyección', f'~{r["proyeccion"]}', 'al ritmo actual')
    k4 = ('Faltan', str(r['falta']), f'~{r["por_dia"]} por día')
html_ = f'''<!doctype html><html><head><meta charset="utf-8"><style>
@import url("https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500&family=Plus+Jakarta+Sans:wght@400;500;600&family=Sora:wght@400;600&display=swap");:root{{--surface-100:#f4f8f6;--surface-200:#ffffff;--surface-300:#e8f1ed;--ink:#1c2421;--ink-muted:#4a5a54;--border:#d3e2db;--border-strong:#6f8a80;--brand:#5fd8b0;--on-brand:#0c1a15;--brand-strong:#0f7a5c;--brand-soft:#d9f4ea;--accent:#9ad7ee;--accent-strong:#1a6f8f;--ok:#0f7a5c;--ok-soft:#d9f4ea;--warn:#8a5a00;--warn-soft:#fdf0cc;--danger:#b3364a;--danger-soft:#fbe3e7}}
h1,h2,.big b,.k b{{font-family:"Sora",sans-serif}}
*{{box-sizing:border-box}}body{{margin:0;width:1080px;font-family:"Plus Jakarta Sans",sans-serif;background:var(--surface-100);color:var(--ink)}}
.top{{background:linear-gradient(130deg,var(--ink),var(--brand-strong));color:#fff;padding:56px 60px 48px;position:relative;overflow:hidden}}
.top:after{{content:"";position:absolute;right:-90px;top:-90px;width:380px;height:380px;border-radius:50%;background:rgba(255,255,255,.08)}}
.ey{{font-size:24px;letter-spacing:.12em;text-transform:uppercase;opacity:.85}}
h1{{font-size:58px;margin:10px 0 34px;font-weight:700;line-height:1.05}}
.big{{display:flex;align-items:baseline;gap:18px}}.big b{{font-size:150px;line-height:.9;font-weight:700}}.big span{{font-size:40px;opacity:.9}}
.bar{{position:relative;height:30px;border-radius:99px;background:rgba(255,255,255,.2);margin:34px 0 14px}}
.bar>div{{height:100%;border-radius:99px;background:var(--brand);width:{min(pct,1)*100:.1f}%}}
.bar>i{{position:absolute;left:{pmes*100:.1f}%;top:-9px;bottom:-9px;width:4px;background:#fff;border-radius:2px}}
.bl{{display:flex;justify-content:space-between;font-size:26px;opacity:.95}}
.kp{{display:grid;grid-template-columns:repeat(3,1fr);gap:22px;padding:34px 60px 0}}
.k{{background:#fff;border-radius:22px;padding:26px 28px;box-shadow:0 1px 2px rgba(28,36,33,.06),0 4px 14px rgba(28,36,33,.06)}}
.k small{{font-size:24px;color:var(--ink-muted)}}.k b{{display:block;font-size:64px;font-weight:700;margin:4px 0}}.k span{{font-size:22px;color:var(--ink-muted)}}
.box{{margin:26px 60px 0;background:#fff;border-radius:22px;padding:28px 32px;box-shadow:0 1px 2px rgba(28,36,33,.06),0 4px 14px rgba(28,36,33,.06)}}
.box h2{{margin:0 0 16px;font-size:30px}}.box p{{margin:8px 0;font-size:27px;line-height:1.35}}
.grid{{display:grid;grid-template-columns:1fr 1fr;gap:10px 34px}}
.st{{display:flex;align-items:center;gap:14px;font-size:26px;padding:6px 0;border-bottom:1px solid var(--surface-300)}}
.st i{{width:20px;height:20px;border-radius:50%;flex:none}}.st .n{{flex:1;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}.st .v{{color:var(--ink-muted)}}.st .v b{{color:var(--ink)}}
.lg{{display:flex;gap:28px;font-size:22px;color:var(--ink-muted);margin-top:16px}}.lg i{{display:inline-block;width:16px;height:16px;border-radius:50%;margin-right:8px;vertical-align:-1px}}
.ft{{padding:26px 60px 40px;font-size:21px;color:var(--ink-muted)}}
</style></head><body>
<div class="top"><div class="ey">Somos Equipo IV · Divisional {E(c["divisional"])}</div>
<h1>Nuevas asociaciones<br>{E(c["mes_nombre"].capitalize())} · al {E(c["fecha_corte"][:5])}</h1>
<div class="big"><b>{r["actual"]}</b><span>de {r["meta"]} de meta · {pct:.0%}</span></div>
<div class="bar"><div></div><i></i></div>
<div class="bl"><span>Avance vs meta {pct:.0%}</span><span>{"Mes cerrado" if cierre else f"Mes transcurrido {pmes:.0%}"}</span></div></div>
<div class="kp"><div class="k"><small>{k3[0]}</small><b>{k3[1]}</b><span>{k3[2]}</span></div>
<div class="k"><small>{k4[0]}</small><b>{k4[1]}</b><span>{k4[2]}</span></div>
<div class="k"><small>Ranking país</small><b>{r["ranking"]}°</b><span>de 8 divisionales</span></div></div>
<div class="box"><h2>Dónde estamos</h2>
<p>✅ <b>Cumplieron:</b> {ok}.</p>
<p>🎯 <b>Foco:</b> venden habitualmente y {"cerraron" if cierre else "están"} en cero: {foco}.</p>
<p>📊 Mes anterior: <b>{r["mes_anterior"]}</b> · hace dos meses: <b>{r["dos_meses_antes"]}</b>.</p></div>
<div class="box"><h2>Estaciones (altas / meta)</h2><div class="grid">{filas}</div>
<div class="lg"><span><i style="background:var(--ok)"></i>Meta cumplida</span><span><i style="background:var(--warn)"></i>50% o más</span><span><i style="background:var(--danger)"></i>Menos del 50%</span></div></div>
<div class="ft">Fuente: informe Somos Equipo IV de Gestión Operativa al {E(c["fecha_corte"])}.{" Proyección: ritmo de lo que va del mes hasta fin de mes." if not cierre else ""}</div>
</body></html>'''
open(out, 'w').write(html_)
