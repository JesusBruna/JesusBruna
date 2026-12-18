#!/usr/bin/env python3
"""Ficha de UNA estación para WhatsApp, con el sistema de diseño Lumen (columna de 428 px), desde el Excel de concesionarios.

Uso: python3 ficha_estacion.py <concesionarios.xlsx> <archivo.html> --cc 30180104 --dia 15 [--cierre] [--divisional ROS]
Luego: node render_png.js <archivo.html> <archivo.png>
--cc es el CC de la estación (columna "Dep nueva" de la hoja Metas / "CC" de Base).
"""
import argparse, calendar, html, sys, os
from collections import defaultdict
import openpyxl
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analizar import DIVS, MESES, ABR, fix, lindo
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', 'lumen'))  # <repo>/lumen
from lumen import page, ficha, kpi, sec, chart, pct, E, num as fmt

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
act = st[mes]; pct_v = act / meta if meta else 0; proy = round(act * dias / dia)
prev6 = meses[-7:-1]; prom = sum(st[p] for p in prev6) / 6
# puesto entre estaciones con meta de la divisional, por % de avance
ranking = sorted(metas, key=lambda c: -(por_cc.get(c, 0) / metas[c] if metas[c] else 0))
puesto = ranking.index(a.cc) + 1 if a.cc in ranking else None
cierre = dia == dias
if meta and act >= meta: estado = ('Completo', 'ok')
elif act == 0: estado = ('Sin altas', 'danger')
elif cierre: estado = ('No llegó', 'warn')
elif proy >= meta: estado = ('En curso', 'info')
else: estado = ('Atención', 'warn')
prom_t = f'{prom:.1f}'.replace('.', ',')
if meta and act >= meta: msg = f'Meta cumplida: lleva {act} de {meta}' + ('' if cierre else f' y al ritmo actual cerraría en ~{proy}') + '. Es referencia para la Divisional.'
elif act == 0 and prom >= 3: msg = f'Este mes todavía no tiene altas, cuando suele hacer {prom_t} por mes. Hay que recuperar el ritmo.'
elif cierre: msg = f'Cerró {meta - act} por debajo de la meta.'
elif proy >= meta: msg = f'Va bien: al ritmo actual llega a la meta (~{proy}).'
else: msg = f'Faltan {meta - act} en {dias - dia} días para la meta.'
fecha = f'{dia:02d}/{m:02d}/{y}'
k1 = kpi('Altas', fmt(act), f'de {meta} de meta')
k2 = kpi('Cierre' if cierre else 'Proyección', fmt(act) if cierre else f'~{proy}', 'del mes' if cierre else 'al ritmo actual')
k3 = kpi('Puesto', f'{puesto}°' if puesto else '–', f'de {len(metas)} en la Divisional')
cab = ficha(f'SE4-{a.cc}', estado, nombre, conc.title(), 'Avance de la meta', pct_v, [k1, k2, k3], fecha)
evo = chart([st[x] for x in meses], [ABR[int(x[5:]) - 1].lower() for x in meses], meta=meta)
vend = sorted(emp.items(), key=lambda kv: (-kv[1][mes], -sum(kv[1][p] for p in prev6)))
vend = [(n, d) for n, d in vend if d[mes] or sum(d[p] for p in prev6)][:8]
cols = prev6[-5:] + [mes]
cab_t = ''.join(f'<th class="label{" now" if p == mes else ""}">{ABR[int(p[5:]) - 1].lower()}</th>' for p in cols)
filas = ''.join(f'<tr><td class="body-sm">{E(n)}</td>' + ''.join(f'<td class="body-sm{" now" if p == mes else ""}">{d[p] or "·"}</td>' for p in cols) + '</tr>' for n, d in vend)
vt = f'<table><tr><th class="label">vendedor</th>{cab_t}</tr>{filas}</table>' if vend else '<p class="body muted">Sin vendedores con altas en los últimos 6 meses.</p>'
body = [cab,
        sec('Situación', f'<p class="body">{E(msg)}</p><p class="body-sm muted">Promedio de los últimos 6 meses: {prom_t} por mes.' + ('' if cierre else f' Pasó el {pct(dia / dias)} del mes.') + '</p>'),
        sec('Altas por mes', evo, 'La línea punteada es la meta del mes actual.'),
        sec('Vendedores', vt),
        f'<p class="nota body-sm muted">Fuente: informe Somos Equipo IV de Gestión Operativa al {fecha}. El puesto es por % de avance de la meta entre las estaciones con meta de la Divisional.</p>']
open(a.out, 'w').write(page(f'{nombre} – Somos Equipo IV', ''.join(body)))
print(nombre, act, meta, puesto)
