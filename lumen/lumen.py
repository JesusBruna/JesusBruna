"""CSS del sistema de diseño Lumen (https://claude.ai/artifact/PatuoAk98PzxQTrovyS5k4) a partir de la copia de
tokens.json y bundle.css en ../lumen/. Si Lumen cambia, volvé a copiar esos dos archivos."""
import json, os, re
D=os.path.dirname(os.path.abspath(__file__))
T=json.load(open(os.path.join(D,'tokens.json')))
def _val(v,theme='light'):
    return v if isinstance(v,str) else v.get(theme) or next(iter(v.values()))
def css(theme='light'):
    col={t['name']:_val(t['value'],theme) for t in T['color']['tokens']}
    def res(v):
        m=re.fullmatch(r'\{(.+)\}',v); return res(col[m.group(1)]) if m else v
    out=[':root{']
    for n,v in col.items(): out.append(f'--{n}:{res(v)};')
    for fam in ('spacing','radius','shadow'):
        for t in T.get(fam,{}).get('tokens',[]): out.append(f"--{t['name']}:{_val(t['value'],theme)};")
    for k,v in T['type']['families'].items(): out.append(f'--font-{k}:{v};')
    out.append('}')
    for g in T['type']['groups']:
        for s in g['styles']:
            fam=s.get('family',g['family'])
            out.append(f".{s['name']}{{font-family:var(--font-{fam});font-size:{s['fontSize']};line-height:{s['lineHeight']};font-weight:{s['fontWeight']};"+(f"letter-spacing:{s['letterSpacing']};" if s.get('letterSpacing') else '')+'}')
    b=open(os.path.join(D,'bundle.css')).read()
    imports=re.findall(r'@import\s+url\([^)]*\)\s*;',b)   # @import tiene que ir al principio de la hoja
    for i in imports: b=b.replace(i,'')
    return ''.join(imports)+'\n'+''.join(out)+'\n'+b


# ---------- componentes para fichas estáticas (HTML a PDF/JPG) ----------
# Replican el marcado de bundle.css (lm-ficha, lm-kpi, lm-badge, lm-bar). Cada ficha es una columna de 428 px:
# arriba la FichaProyecto en su orden fijo y debajo secciones de detalle (paneles surface-200).
import html as _html
E = _html.escape
PAGE_CSS = """
html,body{margin:0;background:var(--surface-100);color:var(--ink)}
body{width:428px;font-family:var(--font-sans)}
.pg{padding:var(--space-5);display:flex;flex-direction:column;gap:var(--space-6)}
.lm-ficha{max-width:380px}
.lm-ficha__kpis{grid-template-columns:repeat(3,1fr)}
.sec{background:var(--surface-200);border:1px solid var(--border);border-radius:var(--radius-lg);box-shadow:var(--shadow-sm);padding:var(--space-5);display:flex;flex-direction:column;gap:var(--space-4);max-width:380px;box-sizing:border-box}
.sec h2{margin:0;color:var(--ink)}
.sec p{margin:0}
.muted{color:var(--ink-muted)}
.strong{color:var(--brand-strong)}
.info{color:var(--accent-strong)}
.ok{color:var(--status-ok)}.warn{color:var(--status-warn)}.danger{color:var(--status-danger)}
.row{display:flex;justify-content:space-between;align-items:baseline;gap:var(--space-3)}
.list{display:flex;flex-direction:column}
.it{display:flex;flex-direction:column;gap:var(--space-1);padding:var(--space-3) 0;border-top:1px solid var(--border)}
.it:first-child{border-top:0;padding-top:0}
.pair{display:grid;grid-template-columns:1fr 1fr;gap:var(--space-3)}
.cell{background:var(--surface-300);border-radius:var(--radius-md);padding:var(--space-2) var(--space-3)}
table{width:100%;border-collapse:collapse}
th{color:var(--ink-muted);text-align:right;padding:0 0 var(--space-2) var(--space-2);font-weight:600}
td{text-align:right;padding:var(--space-1) 0 var(--space-1) var(--space-2);border-top:1px solid var(--border);color:var(--ink)}
th:first-child,td:first-child{text-align:left;padding-left:0}
td.now,th.now{color:var(--brand-strong);font-weight:600}
.lm-bar.acc .lm-bar__fill{background:var(--accent-strong)}
.chart text{font-family:var(--font-sans)}
.nota{max-width:380px;margin:0}
"""

def page(title, body, extra_css=''):
    return (f'<!doctype html><html lang="es" data-theme="light"><head><meta charset="utf-8"><title>{E(title)}</title>'
            f'<style>{css()}{PAGE_CSS}{extra_css}</style></head><body><div class="pg">{body}</div></body></html>')

def badge(label, tone):
    return f'<span class="lm-badge lm-badge--{tone}"><span class="lm-badge__dot" aria-hidden="true"></span>{E(label)}</span>'

def kpi(label, value, delta=''):
    return (f'<div class="lm-kpi"><span class="lm-kpi__label body-sm">{E(label)}</span>'
            f'<span class="lm-kpi__value metric-sm">{value}</span>'
            + (f'<span class="lm-kpi__delta body-sm">{delta}</span>' if delta else '') + '</div>')

def bar(frac, acc=False, label=None):
    w = max(0, min(100, round(frac * 100)))
    return (f'<div class="lm-bar{" acc" if acc else ""}" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow="{w}"'
            + (f' aria-label="{E(label)}"' if label else '') + f'><div class="lm-bar__fill" style="width:{w}%"></div></div>')

def pct(x, d=0):
    return (f'{x*100:.{d}f}%').replace('.', ',')

def num(n):
    return f'{n:,}'.replace(',', '.')

def ficha(codigo, estado, titulo, responsable, avance_label, avance, kpis, actualizado, destacada=True):
    """FichaProyecto: código y estado, título, responsable, avance, hasta tres KPIs, fecha."""
    return (f'<article class="lm-ficha{" lm-ficha--destacada" if destacada else ""}">'
            f'<header class="lm-ficha__head"><span class="lm-ficha__code code">{E(codigo)}</span>{badge(*estado)}</header>'
            f'<h3 class="lm-ficha__title title">{E(titulo)}</h3>'
            f'<p class="lm-ficha__owner body-sm">{E(responsable)}</p>'
            f'<div class="lm-ficha__progress"><div class="lm-ficha__progress-row body-sm"><span>{E(avance_label)}</span><strong>{pct(avance)}</strong></div>'
            f'{bar(avance, label=avance_label)}</div>'
            f'<div class="lm-ficha__kpis">{"".join(kpis[:3])}</div>'
            f'<footer class="lm-ficha__foot body-sm">Actualizado {E(actualizado)}</footer></article>')

def sec(titulo, cuerpo, nota=''):
    return (f'<section class="sec"><h2 class="title">{E(titulo)}</h2>{cuerpo}'
            + (f'<p class="body-sm muted">{nota}</p>' if nota else '') + '</section>')

def chart(vals, labels, sub=None, fill='brand', fill_now='brand-strong', meta=None, w=332, h=120):
    """Barras por mes; la última en el tono fuerte; opcional línea de meta (border-strong) y fila de subtítulos."""
    n = len(vals); mx = max(list(vals) + [meta or 0, 1]); bw = w / n; H = h + (40 if sub else 24)
    o = [f'<svg class="chart" width="{w}" height="{H}" viewBox="0 0 {w} {H}" role="img">']
    for i, v in enumerate(vals):
        bh = (v / mx) * (h - 20); x = i * bw + bw * 0.18; y = h - bh; now = i == n - 1
        o.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw*0.64:.1f}" height="{max(bh,0):.1f}" rx="4" fill="var(--{fill_now if now else fill})"/>')
        o.append(f'<text x="{x+bw*0.32:.1f}" y="{y-5:.1f}" font-size="12" font-weight="600" text-anchor="middle" fill="var(--ink)">{num(v)}</text>')
        o.append(f'<text x="{x+bw*0.32:.1f}" y="{h+16}" font-size="12" text-anchor="middle" fill="var(--ink-muted)">{labels[i]}</text>')
        if sub: o.append(f'<text x="{x+bw*0.32:.1f}" y="{h+33}" font-size="12" font-weight="{600 if now else 400}" text-anchor="middle" fill="var(--{"brand-strong" if now else "ink-muted"})">{sub[i]}</text>')
    if meta:
        y = h - (meta / mx) * (h - 20)
        o.append(f'<line x1="0" x2="{w}" y1="{y:.1f}" y2="{y:.1f}" stroke="var(--border-strong)" stroke-width="1.5" stroke-dasharray="4 4"/>')
        o.append(f'<text x="0" y="{y-4:.1f}" font-size="12" fill="var(--ink-muted)">meta {num(meta)}</text>')
    o.append('</svg>'); return ''.join(o)
