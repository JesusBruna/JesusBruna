#!/usr/bin/env python3
"""Ficha de UNA estación para WhatsApp (HTML 1080 px), desde el Excel de concesionarios.

Uso: python3 ficha_estacion.py <concesionarios.xlsx> <archivo.html> --cc 30180104 --dia 15 [--cierre] [--divisional ROS]
Luego: node render_png.js <archivo.html> <archivo.png>
--cc es el CC de la estación (columna "Dep nueva" de la hoja Metas / "CC" de Base).
"""
import argparse, calendar, html, sys, os
from collections import defaultdict
import openpyxl
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analizar import DIVS, MESES, ABR, fix, lindo

ap = argparse.ArgumentParser()
ap.add_argument('xlsx'); ap.add_argument('out'); ap.add_argument('--cc', type=int, required=True)
ap.add_argument('--dia', type=int); ap.add_argument('--cierre', action='store_true'); ap.add_argument('--divisional', default='ROS')
a = ap.parse_args()
num = next(n for n, (c, _) in DIVS.items() if c == a.divisional.upper())
cod, divnom = DIVS[num]
wb = openpyxl.load_workbook(a.xlsx, read_only=True, data_only=True)
base = [r for r in wb['Base'].iter_rows(min_row=2, values_only=True) if r[0] and r[7]]
mk = lambda r: r[7].strftime('%Y-%m')
mes = max(mk(r) for r in base); y, m = map(int, mes.split('-'))
dias = calendar.monthrange(y, m)[1]; dia = dias if a.cierre or not a.dia else min(a.dia, dias)
meses = []; yy, mm = y, m
for _ in range(12):
    meses.insert(0, f'{yy}-{mm:02d}'); mm -= 1
    if mm == 0: yy, mm = yy - 1, 12
st = defaultdict(int); emp = defaultdict(lambda: defaultdict(int)); por_cc = defaultdict(int); dep = conc = ''
for r in base:
    if r[1] == num and mk(r) == mes: por_cc[r[0]] += r[6]
    if r[0] == a.cc:
        st[mk(r)] += r[6]; emp[fix(r[5]).title()][mk(r)] += r[6]; dep, conc = fix(r[2]), fix(r[3])
ws = wb['Metas']
hdr = [str(c or '').strip().lower() for c in next(ws.iter_rows(min_row=3, max_row=3, values_only=True))]
i_meta = next(i for i, h in enumerate(hdr) if h.startswith('le falta')) - 1
filas_m = [r for r in ws.iter_rows(min_row=4, values_only=True) if r[0] == cod and r[1]]
metas = {r[1]: int(r[i_meta] or 0) for r in filas_m}
nombres = {r[1]: r[2] for r in filas_m}
meta = metas.get(a.cc, 0); nombre = lindo(nombres.get(a.cc) or dep)
act = st[mes]; pct = act / meta if meta else 0; proy = round(act * dias / dia)
prev6 = meses[-7:-1]; prom = sum(st[p] for p in prev6) / 6
# puesto entre estaciones con meta de la divisional, por % de avance
ranking = sorted(metas, key=lambda c: -(por_cc.get(c, 0) / metas[c] if metas[c] else 0))
puesto = ranking.index(a.cc) + 1 if a.cc in ranking else None
col = 'var(--ok)' if pct >= 1 else ('var(--warn)' if pct >= .5 else 'var(--danger)')
cierre = dia == dias
if pct >= 1: msg = f'🏆 <b>¡Meta cumplida!</b> Lleva {act} de {meta}' + ('' if cierre else f' y al ritmo actual cerraría en ~{proy}') + '. Es referencia para la Divisional.'
elif act == 0 and prom >= 3: msg = f'🎯 <b>Este mes todavía sin altas</b>, cuando suele hacer {prom:.1f} por mes. Hay que recuperar el ritmo.'
elif cierre: msg = f'Cerró {meta - act} por debajo de la meta.'
elif proy >= meta: msg = f'👍 <b>Va bien:</b> al ritmo actual llega a la meta (~{proy}).'
else: msg = f'⚠️ <b>Faltan {meta - act}</b> en {dias - dia} días para la meta.'
E = html.escape
mx = max([st[x] for x in meses] + [meta, 1])
barras = ''.join(f'<div class="c"><span>{st[x]}</span><div style="height:{st[x] / mx * 230:.0f}px;background:{col if x == mes else "var(--accent)"}"></div><em>{ABR[int(x[5:]) - 1]}</em></div>' for x in meses)
ml = meta / mx * 230
vend = sorted(emp.items(), key=lambda kv: (-kv[1][mes], -sum(kv[1][p] for p in prev6)))
vend = [(n, d) for n, d in vend if d[mes] or sum(d[p] for p in prev6)][:8]
cab = ''.join(f'<th>{ABR[int(p[5:]) - 1]}</th>' for p in prev6[-5:]) + f'<th class="hl">{ABR[m - 1]}</th>'
filas = ''.join(f'<tr><td class="nm">{E(n)}</td>' + ''.join(f'<td>{d[p] or "·"}</td>' for p in prev6[-5:]) + f'<td class="hl"><b>{d[mes] or "·"}</b></td></tr>' for n, d in vend)
out = f'''<!doctype html><html><head><meta charset="utf-8"><style>
@import url("https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500&family=Plus+Jakarta+Sans:wght@400;500;600&family=Sora:wght@400;600&display=swap");:root{{--surface-100:#f4f8f6;--surface-200:#ffffff;--surface-300:#e8f1ed;--ink:#1c2421;--ink-muted:#4a5a54;--border:#d3e2db;--border-strong:#6f8a80;--brand:#5fd8b0;--on-brand:#0c1a15;--brand-strong:#0f7a5c;--brand-soft:#d9f4ea;--accent:#9ad7ee;--accent-strong:#1a6f8f;--ok:#0f7a5c;--ok-soft:#d9f4ea;--warn:#8a5a00;--warn-soft:#fdf0cc;--danger:#b3364a;--danger-soft:#fbe3e7}}
h1,h2,.big b,.k b{{font-family:"Sora",sans-serif}}
*{{box-sizing:border-box}}body{{margin:0;width:1080px;font-family:"Plus Jakarta Sans",sans-serif;background:var(--surface-100);color:var(--ink)}}
.top{{background:linear-gradient(130deg,var(--ink),var(--brand-strong));color:#fff;padding:52px 60px 44px;position:relative;overflow:hidden}}
.top:after{{content:"";position:absolute;right:-90px;top:-90px;width:380px;height:380px;border-radius:50%;background:rgba(255,255,255,.08)}}
.ey{{font-size:23px;letter-spacing:.12em;text-transform:uppercase;opacity:.85}}h1{{font-size:64px;margin:8px 0 4px;font-weight:700}}
.cn{{font-size:28px;opacity:.9;margin-bottom:30px}}
.big{{display:flex;align-items:baseline;gap:18px}}.big b{{font-size:150px;line-height:.9;font-weight:700}}.big span{{font-size:40px;opacity:.9}}
.pill{{display:inline-block;margin-left:auto;align-self:center;background:{col};padding:10px 26px;border-radius:99px;font-size:34px;font-weight:700}}
.bar{{position:relative;height:30px;border-radius:99px;background:rgba(255,255,255,.2);margin:30px 0 12px}}
.bar>div{{height:100%;border-radius:99px;background:var(--brand);width:{min(pct, 1) * 100:.1f}%}}
.bar>i{{position:absolute;left:{dia / dias * 100:.1f}%;top:-9px;bottom:-9px;width:4px;background:#fff;border-radius:2px}}
.bl{{display:flex;justify-content:space-between;font-size:25px;opacity:.95}}
.kp{{display:grid;grid-template-columns:repeat(3,1fr);gap:22px;padding:32px 60px 0}}
.k{{background:#fff;border-radius:22px;padding:24px 28px;box-shadow:0 1px 2px rgba(28,36,33,.06),0 4px 14px rgba(28,36,33,.06)}}
.k small{{font-size:23px;color:var(--ink-muted)}}.k b{{display:block;font-size:60px;font-weight:700;margin:4px 0}}.k span{{font-size:21px;color:var(--ink-muted)}}
.box{{margin:24px 60px 0;background:#fff;border-radius:22px;padding:28px 32px;box-shadow:0 1px 2px rgba(28,36,33,.06),0 4px 14px rgba(28,36,33,.06)}}
.box h2{{margin:0 0 18px;font-size:30px}}.msg{{font-size:29px;line-height:1.4;margin:0}}
.ch{{position:relative;display:flex;align-items:flex-end;gap:12px;height:300px;padding-top:20px}}
.c{{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:flex-end;height:100%}}
.c div{{width:100%;border-radius:8px 8px 0 0;min-height:3px}}.c span{{font-size:22px;font-weight:700;margin-bottom:6px}}.c em{{font-style:normal;font-size:20px;color:var(--ink-muted);margin-top:8px}}
.ml{{position:absolute;left:0;right:0;bottom:{ml + 36:.0f}px;border-top:3px dashed var(--border-strong)}}.ml b{{position:absolute;left:0;top:-34px;font-size:20px;color:var(--ink-muted);background:#fff;padding:0 6px}}
table{{width:100%;border-collapse:collapse;font-size:25px}}th{{font-weight:600;color:var(--ink-muted);font-size:21px;text-transform:uppercase;padding:6px 8px;text-align:center}}
td{{padding:10px 8px;text-align:center;border-top:1px solid var(--surface-300)}}td.nm{{text-align:left;white-space:nowrap;max-width:420px;overflow:hidden;text-overflow:ellipsis}}
.hl{{background:var(--brand-soft)}}.ft{{padding:24px 60px 38px;font-size:21px;color:var(--ink-muted)}}
</style></head><body>
<div class="top"><div class="ey">Somos Equipo IV · Divisional {E(divnom)} · al {dia:02d}/{m:02d}</div>
<h1>{E(nombre)}</h1><div class="cn">{E(conc.title())}</div>
<div class="big"><b>{act}</b><span>de {meta} de meta</span><div class="pill">{pct:.0%}</div></div>
<div class="bar"><div></div><i></i></div>
<div class="bl"><span>Altas de {MESES[m - 1]}</span><span>{"Mes cerrado" if cierre else f"Mes transcurrido {dia / dias:.0%}"}</span></div></div>
<div class="kp"><div class="k"><small>{"Cierre" if cierre else "Proyección"}</small><b>{act if cierre else "~" + str(proy)}</b><span>{"del mes" if cierre else "al ritmo actual"}</span></div>
<div class="k"><small>Promedio</small><b>{prom:.1f}</b><span>por mes, últimos 6</span></div>
<div class="k"><small>Puesto</small><b>{puesto}°</b><span>de {len(metas)} en la Divisional</span></div></div>
<div class="box"><p class="msg">{msg}</p></div>
<div class="box"><h2>Altas por mes</h2><div class="ch">{barras}<div class="ml"><b>meta {meta}</b></div></div></div>
<div class="box"><h2>Vendedores</h2><table><tr><th style="text-align:left">Empleado</th>{cab}</tr>{filas}</table></div>
<div class="ft">Fuente: informe Somos Equipo IV de Gestión Operativa al {dia:02d}/{m:02d}/{y}. Puesto según % de avance de la meta entre las estaciones con meta.</div>
</body></html>'''
open(a.out, 'w').write(out)
print(nombre, act, meta, puesto)
