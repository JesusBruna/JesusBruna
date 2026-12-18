"""rk_fichas.py <modelo.json> <out_dir> [--fecha dd/mm/aaaa]
Fichas del ranking de Socios y Seguros con el sistema de diseño Lumen:
una por oficina (para los jefes, solo con datos de esa oficina) y una de la Divisional (para el gerente).
Cada ficha es una columna de 428 px: arriba la FichaProyecto (código y estado, título, responsable,
avance, hasta tres KPIs, fecha) y debajo las secciones de detalle."""
import sys, os, json, re, html, unicodedata, datetime, argparse
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', 'lumen'))  # <repo>/lumen
from lumen import css as lumen_css

ap = argparse.ArgumentParser(); ap.add_argument('modelo'); ap.add_argument('out'); ap.add_argument('--fecha')
A = ap.parse_args()
M = json.load(open(A.modelo)); OUT = A.out; os.makedirs(OUT, exist_ok=True)
FECHA = A.fecha or datetime.date.today().strftime('%d/%m/%Y')
K = M['corte']; MESES = M['meses']; ULT = M['ult']; DIVN = M['divisional_nombre']
AB = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic']
def ab(k): return AB[int(k[5:]) - 1]
PREV = MESES[MESES.index(K) - 1] if MESES.index(K) > 0 else None
S = M['productos']['socios']; G = M['productos']['seguros']
OF = M['oficinas']; EM = M['empleados']
CODIGO = f"RSS-{K[:4]}-{K[5:]}"
e = html.escape

def slug(s): return re.sub(r'[^A-Za-z0-9]+', '_', ''.join(c for c in unicodedata.normalize('NFD', s) if unicodedata.category(c) != 'Mn')).strip('_')
def p(n): return f'{n}°' if n else '–'
def num(n): return f'{n:,}'.replace(',', '.')
def pct(x, d=0): return (f'{x*100:.{d}f}%').replace('.', ',')
def dif(a, b):
    if b is None: return ''
    d = a - b
    return f'+{d}' if d > 0 else ('0' if d == 0 else f'−{-d}')

PAGE_CSS = """
html,body{margin:0;background:var(--surface-100);color:var(--ink)}
body{width:428px;font-family:var(--font-sans)}
.pg{padding:var(--space-5);display:flex;flex-direction:column;gap:var(--space-6)}
.lm-ficha{max-width:380px}
.lm-ficha__kpis{grid-template-columns:repeat(3,1fr)}
.sec{background:var(--surface-200);border:1px solid var(--border);border-radius:var(--radius-lg);box-shadow:var(--shadow-sm);padding:var(--space-5);display:flex;flex-direction:column;gap:var(--space-4);max-width:380px;box-sizing:border-box}
.sec h2{margin:0;color:var(--ink)}
.muted{color:var(--ink-muted)}
.strong{color:var(--brand-strong)}
.info{color:var(--accent-strong)}
.lbl{color:var(--ink-muted)}
.row{display:flex;justify-content:space-between;align-items:baseline;gap:var(--space-3)}
.list{display:flex;flex-direction:column}
.it{display:flex;flex-direction:column;gap:var(--space-1);padding:var(--space-3) 0;border-top:1px solid var(--border)}
.it:first-child{border-top:0;padding-top:0}
.pair{display:grid;grid-template-columns:1fr 1fr;gap:var(--space-3)}
.cell{background:var(--surface-300);border-radius:var(--radius-md);padding:var(--space-2) var(--space-3)}
table{width:100%;border-collapse:collapse}
th{color:var(--ink-muted);text-align:right;padding:0 0 var(--space-2) var(--space-2);font-weight:600}
td{text-align:right;padding:var(--space-1) 0 var(--space-1) var(--space-2);border-top:1px solid var(--border);color:var(--ink)}
th:first-child,td:first-child{text-align:left}
td.now,th.now{color:var(--brand-strong);font-weight:600}
.lm-bar.acc .lm-bar__fill{background:var(--accent-strong)}
.chart text{font-family:var(--font-sans)}
"""

def page(title, body):
    return (f'<!doctype html><html lang="es" data-theme="light"><head><meta charset="utf-8"><title>{e(title)}</title>'
            f'<style>{lumen_css()}{PAGE_CSS}</style></head><body><div class="pg">{body}</div></body></html>')

def badge(label, tone):
    return f'<span class="lm-badge lm-badge--{tone}"><span class="lm-badge__dot" aria-hidden="true"></span>{e(label)}</span>'

def kpi(label, value, delta=''):
    return (f'<div class="lm-kpi"><span class="lm-kpi__label body-sm">{e(label)}</span>'
            f'<span class="lm-kpi__value metric-sm">{value}</span>'
            + (f'<span class="lm-kpi__delta body-sm">{delta}</span>' if delta else '') + '</div>')

def bar(frac, acc=False, label=None):
    w = max(0, min(100, round(frac * 100)))
    return (f'<div class="lm-bar{" acc" if acc else ""}" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow="{w}"'
            + (f' aria-label="{e(label)}"' if label else '') + f'><div class="lm-bar__fill" style="width:{w}%"></div></div>')

def ficha(estado, titulo, responsable, avance_label, avance, kpis, destacada=True):
    w = max(0, min(100, round(avance * 100)))
    return (f'<article class="lm-ficha{" lm-ficha--destacada" if destacada else ""}">'
            f'<header class="lm-ficha__head"><span class="lm-ficha__code code">{CODIGO}</span>{badge(*estado)}</header>'
            f'<h3 class="lm-ficha__title title">{e(titulo)}</h3>'
            f'<p class="lm-ficha__owner body-sm">{e(responsable)}</p>'
            f'<div class="lm-ficha__progress"><div class="lm-ficha__progress-row body-sm"><span>{e(avance_label)}</span><strong>{pct(avance)}</strong></div>'
            f'{bar(avance, label=avance_label)}</div>'
            f'<div class="lm-ficha__kpis">{"".join(kpis[:3])}</div>'
            f'<footer class="lm-ficha__foot body-sm">Actualizado {FECHA}</footer></article>')

def sec(titulo, cuerpo, nota=''):
    return (f'<section class="sec"><h2 class="title">{e(titulo)}</h2>{cuerpo}'
            + (f'<p class="body-sm muted" style="margin:0">{nota}</p>' if nota else '') + '</section>')

def chart(vals, sub, fill, fill_now, w=332, h=120):
    """barras por mes; el último mes en el tono fuerte; debajo, mes y puesto"""
    n = len(vals); mx = max(vals + [1]); bw = w / n; o = [f'<svg class="chart" width="{w}" height="{h+40}" viewBox="0 0 {w} {h+40}" role="img">']
    for i, v in enumerate(vals):
        bh = (v / mx) * (h - 20); x = i * bw + bw * 0.18; y = h - bh; now = i == n - 1
        o.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw*0.64:.1f}" height="{max(bh,0):.1f}" rx="4" fill="var(--{fill_now if now else fill})"/>')
        o.append(f'<text x="{x+bw*0.32:.1f}" y="{y-5:.1f}" font-size="12" font-weight="600" text-anchor="middle" fill="var(--ink)">{num(v)}</text>')
        o.append(f'<text x="{x+bw*0.32:.1f}" y="{h+16}" font-size="12" text-anchor="middle" fill="var(--ink-muted)">{ab(MESES[i])}</text>')
        if sub: o.append(f'<text x="{x+bw*0.32:.1f}" y="{h+33}" font-size="12" font-weight="{600 if now else 400}" text-anchor="middle" fill="var(--{"brand-strong" if now else "ink-muted"})">{sub[i]}</text>')
    o.append('</svg>'); return ''.join(o)

def tabla_meses(filas, meses=ULT):
    """filas: (etiqueta, [valores por mes])"""
    th = ''.join(f'<th class="label{" now" if k == K else ""}">{ab(k)}</th>' for k in meses)
    tr = ''.join(f'<tr><td class="body-sm">{et}</td>' + ''.join(f'<td class="body-sm{" now" if k == K else ""}">{v}</td>' for k, v in zip(meses, vals)) + '</tr>' for et, vals in filas)
    return f'<table><tr><th class="label"></th>{th}</tr>{tr}</table>'

def estado_de(act, prev):
    if act == 0: return ('Sin ventas', 'danger')
    if prev is None or act == prev: return ('Estable', 'info')
    return ('En alza', 'ok') if act > prev else ('En baja', 'warn')

# ---------------- ficha de oficina ----------------
def ficha_oficina(o):
    nom = OF[o]['nombre']; xs = S['oficinas'][o][K]; xg = G['oficinas'][o][K]
    ps = S['oficinas'][o].get(PREV, {}).get('cant') if PREV else None
    pg = G['oficinas'][o].get(PREV, {}).get('cant') if PREV else None
    nO = len(OF)
    vs = f' vs {ab(PREV)}' if PREV else ''
    kp = [kpi('Socios', num(xs['cant']), f'{p(xs["rk_pais"]) + " país" if xs["rk_pais"] else "sin ventas"} · {dif(xs["cant"], ps)}{vs}'),
          kpi('Seguros', num(xg['cant']), f'{p(xg["rk_pais"]) + " país" if xg["rk_pais"] else "sin ventas"} · {dif(xg["cant"], pg)}{vs}'),
          kpi('Divisional', f'{p(xs["rk_div"])}', f'de {nO} · seguros {p(xg["rk_div"])}')]
    est = estado_de(xs['cant'] + xg['cant'], (ps or 0) + (pg or 0) if PREV else None)
    body = [ficha(est, nom, f'Divisional {DIVN} · ranking de {M["mes_nombre"].lower()} {M["anio"]}',
                  'Aporte a la Divisional en socios', xs['aporte'], kp)]
    # evolución
    ev = (f'<p class="label strong" style="margin:0">socios por mes y puesto en el país</p>'
          + chart([S['oficinas'][o][k]['cant'] for k in MESES], [p(S['oficinas'][o][k]['rk_pais']) for k in MESES], 'brand', 'brand-strong')
          + f'<p class="label info" style="margin:0">seguros por mes y puesto en el país</p>'
          + chart([G['oficinas'][o][k]['cant'] for k in MESES], [p(G['oficinas'][o][k]['rk_pais']) for k in MESES], 'accent', 'accent-strong'))
    body.append(sec(f'Evolución {M["anio"]}', ev))
    # vendedores
    mis = [x for x in EM if EM[x]['oficina'] == o and any(S['empleados'][x][k]['cant'] or G['empleados'][x][k]['cant'] for k in ULT)]
    if mis:
        mis.sort(key=lambda x: (-S['empleados'][x][K]['cant'], -G['empleados'][x][K]['cant']))
        items = ''
        for x in mis:
            s, g = S['empleados'][x][K], G['empleados'][x][K]
            def lado(R, d, cls, nombre):
                pos = f'{p(d["rk_pais"])} país · {p(d["rk_div"])} div.' if d['cant'] else 'sin ventas'
                serie = ' '.join(str(R['empleados'][x][k]['cant']) for k in ULT)
                return (f'<div class="cell"><div class="row"><span class="label {cls}">{nombre}</span><span class="metric-sm">{d["cant"]}</span></div>'
                        f'<div class="body-sm muted">{pos}</div><div class="body-sm muted">{ab(ULT[0])}–{ab(ULT[-1])}: {serie}</div></div>')
            items += (f'<div class="it"><span class="body" style="font-weight:600">{e(EM[x]["nombre"])}</span>'
                      f'<div class="pair">{lado(S, s, "strong", "socios")}{lado(G, g, "info", "seguros")}</div></div>')
        body.append(sec('Vendedores de la oficina', f'<div class="list">{items}</div>',
                        'Vendedores que tienen a esta oficina como oficina habitual. Cada venta cuenta para la oficina donde se hizo, por eso la suma puede no coincidir con el total.'))
    # divisional en el país y aporte
    filas = [('Socios', [num(S['divisional'][k]['cant']) for k in ULT]),
             ('Puesto en el país', [p(S['divisional'][k]['rk']) for k in ULT]),
             (f'Aporte oficina', [pct(S['oficinas'][o][k]['aporte']) for k in ULT]),
             ('Seguros', [num(G['divisional'][k]['cant']) for k in ULT]),
             ('Puesto en el país', [p(G['divisional'][k]['rk']) for k in ULT]),
             (f'Aporte oficina', [pct(G['oficinas'][o][k]['aporte']) for k in ULT])]
    body.append(sec(f'La Divisional {DIVN} en el país', tabla_meses(filas),
                    f'Socios y seguros de toda la Divisional, su puesto entre {S["divisional"][K]["n"]} divisionales en socios y {G["divisional"][K]["n"]} en seguros, y cuánto aportó {e(nom)}.'))
    body.append(f'<p class="body-sm muted" style="margin:0;max-width:380px">Fuente: ranking de socios y seguros genuinos comisionables {M["anio"]} de Gerencia. El puesto en el país es entre las oficinas que vendieron en el mes.</p>')
    return page(f'{nom} – ranking {M["mes_nombre"].lower()}', ''.join(body))

# ---------------- ficha de la Divisional ----------------
def ficha_gerente():
    ds, dg = S['divisional'][K], G['divisional'][K]
    def arriba(d):
        rn = d['ranking']; i = [n for n, _ in rn].index(DIVN)
        return (rn[i-1][0], rn[i-1][1] - d['cant']) if i > 0 else (None, 0)
    ns, fs = arriba(ds); ng, fg = arriba(dg)
    pS = S['divisional'][PREV] if PREV else None; pG = G['divisional'][PREV] if PREV else None
    vs = f' vs {ab(PREV)}' if PREV else ''
    kp = [kpi('Socios', num(ds['cant']), f'{p(ds["rk"])} de {ds["n"]} · {dif(ds["cant"], pS["cant"] if pS else None)}{vs}'),
          kpi('Seguros', num(dg['cant']), f'{p(dg["rk"])} de {dg["n"]} · {dif(dg["cant"], pG["cant"] if pG else None)}{vs}'),
          kpi('Faltaron', f'{fs}' if ns else '–', (f'socios para el {p(ds["rk"]-1)}' if ns else 'primeros en socios') + (f' · {fg} seguros' if ng else ''))]
    if pS and ds['rk'] > pS['rk']: est = ('Atención', 'warn')
    elif pS and ds['rk'] < pS['rk']: est = ('En alza', 'ok')
    else: est = ('Estable', 'info')
    body = [ficha(est, f'Divisional {DIVN}', f'Gerencia divisional · ranking de {M["mes_nombre"].lower()} {M["anio"]}',
                  'Participación en los socios del país', ds['cant'] / (ds['total_pais'] or 1), kp)]
    ev = (f'<p class="label strong" style="margin:0">socios por mes y puesto entre divisionales</p>'
          + chart([S['divisional'][k]['cant'] for k in MESES], [p(S['divisional'][k]['rk']) for k in MESES], 'brand', 'brand-strong')
          + f'<p class="label info" style="margin:0">seguros por mes y puesto entre divisionales</p>'
          + chart([G['divisional'][k]['cant'] for k in MESES], [p(G['divisional'][k]['rk']) for k in MESES], 'accent', 'accent-strong'))
    body.append(sec(f'Evolución {M["anio"]}', ev))
    # ranking de oficinas con aporte
    orden = sorted(OF, key=lambda x: (-S['oficinas'][x][K]['cant'], -G['oficinas'][x][K]['cant'], OF[x]['nombre']))
    acS = {x: sum(S['oficinas'][x][k]['cant'] for k in MESES) for x in OF}; acG = {x: sum(G['oficinas'][x][k]['cant'] for k in MESES) for x in OF}
    tS = sum(acS.values()) or 1; tG = sum(acG.values()) or 1
    items = ''
    for x in orden:
        s, g = S['oficinas'][x][K], G['oficinas'][x][K]
        def lado(d, acc, nombre, cls):
            return (f'<div><div class="row"><span class="label {cls}">{nombre}</span><span class="body-sm"><b>{d["cant"]}</b> · {pct(d["aporte"])} · <span class="muted">{p(d["rk_pais"]) if d["rk_pais"] else "–"}</span></span></div>'
                    f'{bar(d["aporte"], acc)}</div>')
        items += (f'<div class="it"><div class="row"><span class="body" style="font-weight:600">{s["rk_div"]}. {e(OF[x]["nombre"])}</span>'
                  f'<span class="body-sm muted">año: {num(acS[x])} · {num(acG[x])}</span></div>'
                  f'<div class="pair">{lado(s, False, "socios", "strong")}{lado(g, True, "seguros", "info")}</div></div>')
    body.append(sec(f'Oficinas y su aporte · {M["mes_nombre"].lower()}', f'<div class="list">{items}</div>',
                    f'Cantidad del mes, porcentaje que aporta a la Divisional (la barra) y puesto en el país. “Año” es el acumulado {ab(MESES[0])}–{ab(K)} de socios y de seguros.'))
    # evolución por oficina
    def evo(R):
        filas = [(e(OF[x]['nombre']), [R['oficinas'][x][k]['cant'] or '·' for k in ULT]) for x in sorted(OF, key=lambda x: -R['oficinas'][x][K]['cant'])]
        filas.append(('<b>Divisional</b>', [f'<b>{num(R["divisional"][k]["cant"])}</b>' for k in ULT]))
        filas.append(('Puesto', [p(R['divisional'][k]['rk']) for k in ULT]))
        return tabla_meses(filas)
    body.append(sec('Evolución por oficina · socios', evo(S)))
    body.append(sec('Evolución por oficina · seguros', evo(G)))
    # colaboradores
    xs = [x for x in EM if any(S['empleados'][x][k]['cant'] or G['empleados'][x][k]['cant'] for k in MESES)]
    xs.sort(key=lambda x: (-(S['empleados'][x][K]['cant'] + G['empleados'][x][K]['cant']), -S['empleados'][x][K]['cant'], EM[x]['nombre']))
    def c(R, x):
        d = R['empleados'][x][K]
        return f'<b>{d["cant"]}</b><br><span class="muted">{p(d["rk_pais"]) if d["cant"] else "–"}</span>'
    tr = ''.join(f'<tr><td class="body-sm"><b>{e(EM[x]["nombre"])}</b><br><span class="muted">{e(OF[EM[x]["oficina"]]["nombre"]) if EM[x]["oficina"] else ""}</span></td>'
                 f'<td class="body-sm">{c(S, x)}</td><td class="body-sm">{c(G, x)}</td>'
                 f'<td class="body-sm muted">{num(sum(S["empleados"][x][k]["cant"] for k in MESES))}<br>{num(sum(G["empleados"][x][k]["cant"] for k in MESES))}</td></tr>' for x in xs)
    tabla = f'<table><tr><th class="label">colaborador</th><th class="label strong">socios</th><th class="label info">seguros</th><th class="label">año s/s</th></tr>{tr}</table>'
    body.append(sec(f'Colaboradores · {M["mes_nombre"].lower()}', tabla,
                    'Ordenados por socios más seguros del mes. Debajo de cada cantidad, el puesto en el ranking nacional de vendedores; “año s/s” es el acumulado de socios y de seguros. La oficina de cada colaborador es donde hace la mayoría de sus ventas.'))
    body.append(f'<p class="body-sm muted" style="margin:0;max-width:380px">Fuente: ranking de socios y seguros genuinos comisionables {M["anio"]} de Gerencia.</p>')
    return page(f'Divisional {DIVN} – ranking {M["mes_nombre"].lower()}', ''.join(body))

open(os.path.join(OUT, f'00_Divisional_{slug(DIVN)}.html'), 'w').write(ficha_gerente())
orden = sorted(OF, key=lambda x: (-S['oficinas'][x][K]['cant'], -G['oficinas'][x][K]['cant'], OF[x]['nombre']))
for i, o in enumerate(orden, 1):
    open(os.path.join(OUT, f'{i:02d}_{slug(OF[o]["nombre"])}.html'), 'w').write(ficha_oficina(o))
print(len(orden) + 1, 'fichas en', OUT)
