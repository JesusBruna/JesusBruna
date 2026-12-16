#!/usr/bin/env python3
"""Analiza el Excel "SOMOS EQUIPO IV - Informe concesionarios" para una divisional.

Uso:
  python3 analizar.py <concesionarios.xlsx> <carpeta_salida> --divisional ROS --dia 15
       [--empleados <informe_empleados.xlsx>] [--cierre]

--dia     día del mes al que llegan los datos (el "al 15-12" del asunto).
--cierre  el mail es un cierre de mes: no se proyecta (día = días del mes).

Genera en la carpeta de salida:
  estaciones.csv    una fila por estación con meta: meta, altas del mes y 6 meses previos (h1..h6)
  mensual.csv       altas por mes de la divisional y del país
  divisionales.csv  altas del mes y acumulado del año por divisional
  corte.csv         una fila: divisional, fecha de corte, días, nombres de meses, altas sin meta, empleados
  resumen.json      cifras del resumen y listas para el mail
  mail.html         cuerpo del mail (HTML sin estilos, apto para borrador de Outlook)
"""
import argparse, calendar, csv, html, json, os, sys
from collections import defaultdict
import openpyxl

DIVS = {  # n° en la hoja Base -> (código en la hoja Metas, nombre)
    1: ('TUC', 'Tucumán'), 2: ('TRW', 'Trelew'), 3: ('ROS', 'Rosario'), 4: ('COR', 'Córdoba'),
    5: ('NQN', 'Neuquén'), 6: ('CAP', 'Capital y GBA'), 7: ('MDP', 'Mar del Plata'), 65: ('AM', 'AM (Cap y GBA)'),
}
MESES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre']
ABR = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic']

def fix(s):
    s = s or ''
    if 'Ã' in s or 'Â' in s:
        try: s = s.encode('latin-1').decode('utf-8')
        except Exception: s = s.encode('latin-1', 'ignore').decode('utf-8', 'ignore')
    return s.replace('Â¥', 'Ñ').replace('¥', 'Ñ').strip()

REEMPLAZOS = [('-Estacion', ''), ('- Estacion', ''), (' Estacion', ''), ('-Caminera', ' (Caminera)'), ('-Centro Servicial', ''),
              ('-Unidad Servicial', ''), ('Saenz Peña', 'Sáenz Peña'), ('Curuzu Cuatia', 'Curuzú Cuatiá'), ('Colon', 'Colón'),
              ('Obera', 'Oberá'), ('Gualeguaychu', 'Gualeguaychú'), ('Ingeniero Juarez', 'Ing. Juárez'), ('Ita Ibate', 'Itá Ibaté'),
              ('Puerto Iguazu', 'Puerto Iguazú'), ('Bernardo De Irigoyen', 'Bdo. de Irigoyen'), ('Paso De Los Libres', 'Paso de los Libres')]
def lindo(s):
    s = fix(s).title()
    for a, b in REEMPLAZOS: s = s.replace(a, b)
    return s.strip(' -')

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('xlsx'); ap.add_argument('out')
    ap.add_argument('--divisional', default='ROS', help='código (ROS, COR, ...) o número de la hoja Base')
    ap.add_argument('--dia', type=int, default=None); ap.add_argument('--cierre', action='store_true')
    ap.add_argument('--empleados', default=None)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    num = next((n for n, (c, _) in DIVS.items() if c == a.divisional.upper() or str(n) == a.divisional), None)
    if num is None: sys.exit(f'Divisional desconocida: {a.divisional}')
    cod, nombre = DIVS[num]

    wb = openpyxl.load_workbook(a.xlsx, read_only=True, data_only=True)
    base = [r for r in wb['Base'].iter_rows(min_row=2, values_only=True) if r[0] and r[7]]
    mk = lambda r: r[7].strftime('%Y-%m')
    tot = defaultdict(lambda: defaultdict(int)); cc = defaultdict(lambda: defaultdict(int)); conc = {}
    for r in base:
        tot[r[1]][mk(r)] += r[6] or 0
        if r[1] == num: cc[r[0]][mk(r)] += r[6] or 0; conc[r[0]] = (fix(r[2]), fix(r[3]))
    mes = max(mk(r) for r in base)
    y, m = map(int, mes.split('-'))
    dias = calendar.monthrange(y, m)[1]
    dia = dias if a.cierre or a.dia is None else min(a.dia, dias)
    prev = []
    yy, mm = y, m
    for _ in range(6):
        mm -= 1
        if mm == 0: yy, mm = yy - 1, 12
        prev.insert(0, f'{yy}-{mm:02d}')

    # Metas: la columna de la meta del mes es la que está justo antes de "le falta o supera".
    ws = wb['Metas']
    hdr = [str(c or '').strip().lower() for c in next(ws.iter_rows(min_row=3, max_row=3, values_only=True))]
    i_falta = next(i for i, h in enumerate(hdr) if h.startswith('le falta'))
    i_meta = i_falta - 1
    print(f'Mes {mes}, día {dia}/{dias}. Meta tomada de la columna "{hdr[i_meta]}" de la hoja Metas.', file=sys.stderr)
    est = []
    for r in ws.iter_rows(min_row=4, values_only=True):
        if r[0] != cod or not r[1]: continue
        c = r[1]; meta = int(r[i_meta] or 0)
        est.append(dict(cc=c, estacion=lindo(r[2]), concesionario=conc.get(c, ('', ''))[1].title(), meta=meta,
                        actual=cc[c].get(mes, 0), hist=[cc[c].get(p, 0) for p in prev]))
    con_meta = {e['cc'] for e in est}
    sin_meta = [(lindo(conc[c][0]), conc[c][1].title(), cc[c][mes]) for c in cc if c not in con_meta and cc[c].get(mes, 0) > 0]

    emp_mes = emp_prev = None
    if a.empleados:
        we = openpyxl.load_workbook(a.empleados, read_only=True, data_only=True)
        er = [r for r in we['InformeEmpleados'].iter_rows(min_row=2, values_only=True) if r[0] == num and r[6]]
        emp_mes = sum(r[5] for r in er if r[6].strftime('%Y-%m') == mes)
        emp_prev = sum(r[5] for r in er if r[6].strftime('%Y-%m') == prev[-1])

    # ---- CSV
    with open(f'{a.out}/estaciones.csv', 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['estacion', 'concesionario', 'meta', 'actual', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6'])
        for e in est: w.writerow([e['estacion'], e['concesionario'], e['meta'], e['actual']] + e['hist'])
    with open(f'{a.out}/mensual.csv', 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['mes', 'divisional', 'pais'])
        for k in sorted(tot[num]): w.writerow([k, tot[num][k], sum(tot[d][k] for d in tot)])
    with open(f'{a.out}/divisionales.csv', 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['divisional', 'mes', 'acum_anio'])
        for n, (_, nm) in DIVS.items():
            w.writerow([nm, tot[n].get(mes, 0), sum(v for k, v in tot[n].items() if k.startswith(str(y)))])
    corte = dict(divisional=nombre, codigo=cod, mes=mes, mes_nombre=MESES[m - 1], fecha_corte=f'{dia:02d}/{m:02d}/{y}',
                 dia=dia, dias=dias, cierre='si' if dia == dias else 'no', meses_previos='|'.join(ABR[int(p[5:]) - 1] for p in prev),
                 sin_meta_detalle='; '.join(f'{a_} – {b} ({v})' for a_, b, v in sin_meta),
                 empleados_mes='' if emp_mes is None else emp_mes, empleados_mes_anterior='' if emp_prev is None else emp_prev)
    with open(f'{a.out}/corte.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(corte)); w.writeheader(); w.writerow(corte)

    # ---- resumen
    act = tot[num][mes]; meta_t = sum(e['meta'] for e in est); falta = max(meta_t - act, 0)
    proy = round(act * dias / dia) if dia else act
    rk = sorted(DIVS, key=lambda n: -tot[n].get(mes, 0)); pos = rk.index(num) + 1
    for e in est:
        e['prom'] = sum(e['hist']) / 6; e['pct'] = e['actual'] / e['meta'] if e['meta'] else 0
        e['proy'] = round(e['actual'] * dias / dia) if dia else e['actual']
    est.sort(key=lambda e: (-e['pct'], -e['actual']))
    cumplen = [e for e in est if e['actual'] >= e['meta']]
    cero = [e for e in est if e['actual'] == 0]
    cero_fuertes = sorted([e for e in cero if e['prom'] >= 3], key=lambda e: -e['prom'])
    res = dict(divisional=nombre, mes=mes, dia=dia, dias=dias, actual=act, meta=meta_t, avance=act / meta_t if meta_t else 0,
               proyeccion=proy, falta=falta, por_dia=round(falta / (dias - dia)) if dias > dia else None, ranking=pos,
               mes_anterior=tot[num].get(prev[-1], 0), dos_meses_antes=tot[num].get(prev[-2], 0),
               cumplen=[e['estacion'] for e in cumplen], en_cero=[e['estacion'] for e in cero],
               cero_fuertes=[(e['estacion'], round(e['prom'], 1)) for e in cero_fuertes], sin_meta=sin_meta,
               empleados_mes=emp_mes, empleados_mes_anterior=emp_prev)
    json.dump(res, open(f'{a.out}/resumen.json', 'w'), ensure_ascii=False, indent=1)

    # ---- mail (solo etiquetas permitidas por Outlook: sin style/class)
    E = html.escape; P = lambda x: f'{x:.0%}'
    mn = MESES[m - 1]; ab = [ABR[int(p[5:]) - 1].capitalize() for p in prev]
    sem = lambda p: '🟢' if p >= 1 else ('🟡' if p >= .5 else '🔴')
    h = ['<div><p>Buenas tardes,</p>',
         f'<p>Comparto el avance de <b>Somos Equipo IV – Divisional {E(nombre)}</b> con los ingresos informados al <b>{corte["fecha_corte"]}</b>.</p>',
         f'<ul><li><b>Asociaciones de {mn}: {act}</b></li><li><b>Meta: {meta_t}</b> ({P(res["avance"])})</li>']
    if dia < dias: h.append(f'<li><b>Proyección de cierre al ritmo actual: ~{proy}</b></li>')
    h.append(f'<li><b>Ranking país: {pos}° de {len(DIVS)}</b></li></ul><h3>Situación general</h3><ul>')
    if dia < dias:
        h.append(f'<li>Llevamos {act} con el {P(dia / dias)} del mes transcurrido. Para la meta faltan <b>{falta} en {dias - dia} días</b> (~{res["por_dia"]} por día).</li>')
    else:
        h.append(f'<li>Cerramos {mn} con {act} asociaciones, el {P(res["avance"])} de la meta.</li>')
    h.append(f'<li>Mes anterior: {res["mes_anterior"]}. Hace dos meses: {res["dos_meses_antes"]}.</li>')
    h.append(f'<li>Cumplieron la meta {len(cumplen)} de {len(est)} estaciones{": " + E(", ".join(res["cumplen"])) if cumplen else ""}. Sin altas: {len(cero)}.</li></ul>')
    h.append('<h3>Avance por estación</h3><table><tr><th>Estación</th><th>Meta</th><th>Altas</th><th>%</th><th>Falta</th>' +
             (f'<th>Proyección</th>' if dia < dias else '') + f'<th>Prom. {ab[0]}–{ab[-1]}</th></tr>')
    for e in est:
        h.append(f'<tr><td>{E(e["estacion"])}</td><td>{e["meta"]}</td><td><b>{e["actual"]}</b></td><td>{sem(e["pct"])} {P(e["pct"])}</td>'
                 f'<td>{max(e["meta"] - e["actual"], 0) or "✔"}</td>' + (f'<td>{e["proy"]}</td>' if dia < dias else '') + f'<td>{e["prom"]:.1f}</td></tr>')
    h.append('</table>')
    if sin_meta: h.append('<p>Suman además, sin meta asignada: ' + E('; '.join(f'{x} – {y_} ({v})' for x, y_, v in sin_meta)) + '.</p>')
    h.append('<h3>Dónde poner el foco</h3><ul>')
    if cero_fuertes: h.append('<li><b>Venden habitualmente y este mes están en cero:</b> ' + E(', '.join(f'{x} (prom. {p}/mes)' for x, p in res['cero_fuertes'])) + '.</li>')
    resto = [e['estacion'] for e in cero if e['prom'] < 3]
    if resto: h.append('<li><b>Baja actividad sostenida y sin altas:</b> ' + E(', '.join(resto)) + '.</li>')
    if cumplen: h.append('<li><b>Reconocimiento:</b> ' + E('; '.join(f'{e["estacion"]} ({e["actual"]} de {e["meta"]})' for e in cumplen)) + '.</li>')
    if emp_mes is not None: h.append(f'<li><b>Empleados ACA de la Divisional:</b> {emp_mes} este mes, {emp_prev} el mes anterior.</li>')
    h.append('</ul><p>Quedo a disposición.</p><p>Saludos,</p></div>')
    open(f'{a.out}/mail.html', 'w').write(''.join(h))
    print(json.dumps({k: res[k] for k in ('divisional', 'mes', 'dia', 'dias', 'actual', 'meta', 'proyeccion', 'ranking')}, ensure_ascii=False))

if __name__ == '__main__':
    main()
