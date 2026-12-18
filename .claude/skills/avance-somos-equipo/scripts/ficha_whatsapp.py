#!/usr/bin/env python3
"""Ficha de la divisional para WhatsApp, con el sistema de diseño Lumen (columna de 428 px).

Uso:  python3 ficha_whatsapp.py <carpeta_salida_de_analizar> <archivo.html>
Luego: node render_png.js <archivo.html> <archivo.jpg|png>   (sale a 1284 px de ancho)
"""
import csv, json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', 'lumen'))  # <repo>/lumen
from lumen import page, ficha, kpi, sec, bar, chart, pct, num, E

src, out = sys.argv[1], sys.argv[2]
r = json.load(open(os.path.join(src, 'resumen.json')))
c = next(csv.DictReader(open(os.path.join(src, 'corte.csv'))))
est = list(csv.DictReader(open(os.path.join(src, 'estaciones.csv'))))
men = list(csv.DictReader(open(os.path.join(src, 'mensual.csv'))))
cierre = c['cierre'] == 'si'
AB = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic']
dia, dias = int(c['dia']), int(c['dias'])

def estado_est(act, meta):
    if meta and act >= meta: return ('Completo', 'ok')
    proy = round(act * dias / dia) if dia else act
    if act == 0: return ('Sin altas', 'danger')
    if cierre: return ('No llegó', 'warn')
    return ('En curso', 'info') if proy >= meta else ('Atención', 'warn')

for e in est:
    e['meta'] = int(e['meta']); e['actual'] = int(e['actual'])
    e['pct'] = e['actual'] / e['meta'] if e['meta'] else 0
est.sort(key=lambda e: (-e['pct'], -e['actual'], e['estacion']))

avance = r['avance']
if r['actual'] >= r['meta']: estado = ('Completo', 'ok')
elif cierre: estado = ('No llegó', 'warn')
elif r['proyeccion'] >= r['meta']: estado = ('En curso', 'info')
else: estado = ('Atención', 'warn')
k1 = kpi('Altas', num(r['actual']), f'de {num(r["meta"])} de meta')
k2 = (kpi('Faltaron', num(r['falta']), 'para la meta') if cierre
      else kpi('Proyección', f'~{num(r["proyeccion"])}', f'faltan {num(r["falta"])}, ~{r["por_dia"]} por día'))
k3 = kpi('Ranking', f'{r["ranking"]}°', 'de 8 divisionales')
fecha = c['fecha_corte']
cab = ficha(f'SE4-{c["codigo"]}-{c["mes"]}', estado, f'Divisional {c["divisional"]}',
            f'Somos Equipo IV · nuevas asociaciones de {c["mes_nombre"]}' + ('' if cierre else f' al {fecha[:5]}'),
            'Avance de la meta', avance, [k1, k2, k3], fecha)

ok = ', '.join(E(n) for n in r['cumplen']) or 'ninguna todavía'
foco = ', '.join(f'{E(n)} ({str(p).replace(".", ",")})' for n, p in r['cero_fuertes'][:6]) or 'ninguna'
donde = (f'<p class="body">{"Mes cerrado." if cierre else f"Pasó el {pct(dia / dias)} del mes y llevamos el {pct(avance)} de la meta."}</p>'
         f'<div class="it"><span class="label ok">cumplieron</span><span class="body">{ok}</span></div>'
         f'<div class="it"><span class="label danger">foco</span><span class="body">Venden habitualmente y {"cerraron" if cierre else "están"} en cero: {foco}.</span>'
         f'<span class="body-sm muted">Entre paréntesis, su promedio mensual de los últimos 6 meses.</span></div>'
         f'<div class="it"><span class="label muted">meses anteriores</span><span class="body">{num(r["mes_anterior"])} el mes pasado, {num(r["dos_meses_antes"])} hace dos meses.</span></div>')

# evolución: últimos 7 meses de la divisional
ult = men[-7:]
evo = chart([int(x['divisional']) for x in ult], [AB[int(x['mes'][5:]) - 1] for x in ult])
nota_evo = 'El último mes está en curso.' if not cierre else ''

items = ''
for e in est:
    lab, tone = estado_est(e['actual'], e['meta'])
    items += (f'<div class="it"><div class="row"><span class="body" style="font-weight:600">{E(e["estacion"])}</span>'
              f'<span class="body-sm"><b>{e["actual"]}</b> de {e["meta"]}</span></div>'
              f'{bar(e["pct"], label=e["estacion"])}'
              f'<div class="row"><span class="body-sm {tone}">{lab}</span><span class="body-sm muted">{pct(e["pct"])}</span></div></div>')
sin_meta = ''
if r['sin_meta']:
    sin_meta = 'Suman además, sin meta asignada: ' + '; '.join(f'{E(a)} – {E(b)} ({n})' for a, b, n in r['sin_meta']) + '.'

body = [cab,
        sec('Dónde estamos', donde),
        sec('Altas por mes', evo, nota_evo),
        sec('Estaciones', f'<div class="list">{items}</div>', sin_meta),
        f'<p class="nota body-sm muted">Fuente: informe Somos Equipo IV de Gestión Operativa al {E(fecha)}.'
        + ('' if cierre else ' La proyección supone que se mantiene el ritmo de lo que va del mes.') + '</p>']
open(out, 'w').write(page(f'Somos Equipo IV – {c["divisional"]}', ''.join(body)))
