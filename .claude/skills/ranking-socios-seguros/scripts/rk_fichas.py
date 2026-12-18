"""rk_fichas.py <modelo.json> <out_dir>
Genera una ficha HTML por oficina (para los jefes) y una para el gerente de la divisional (flavio.html)."""
import sys, os, json, re, html, unicodedata
M=json.load(open(sys.argv[1])); OUT=sys.argv[2]; os.makedirs(OUT,exist_ok=True)
K=M['corte']; MESES=M['meses']; ULT=M['ult']; DIVN=M['divisional_nombre']
AB=['Ene','Feb','Mar','Abr','May','Jun','Jul','Ago','Sep','Oct','Nov','Dic']
def ab(k): return AB[int(k[5:])-1]
PREV=MESES[MESES.index(K)-1] if MESES.index(K)>0 else None
S=M['productos']['socios']; G=M['productos']['seguros']
OF=M['oficinas']; EM=M['empleados']
e=html.escape
def slug(s): return re.sub(r'[^A-Za-z0-9]+','_',''.join(c for c in unicodedata.normalize('NFD',s) if unicodedata.category(c)!='Mn')).strip('_')
def p(n): return f'{n}°' if n else '–'
def pct(x): return f'{x*100:.0f}%'
def delta(a,b):
    if b is None: return ''
    d=a-b
    if d>0: return f'<span class="up">▲ {d}</span>'
    if d<0: return f'<span class="dn">▼ {-d}</span>'
    return '<span class="eq">= </span>'
COL={'socios':'#1d5fa8','seguros':'#0f8a6a'}

CSS="""
*{box-sizing:border-box;margin:0;padding:0}
body{width:1080px;font-family:'Segoe UI',Roboto,Helvetica,Arial,sans-serif;color:#1c2430;background:#fff}
.hd{background:#0d2c54;color:#fff;padding:38px 48px 30px}
.hd .k{font-size:22px;letter-spacing:.5px;opacity:.8;text-transform:uppercase}
.hd h1{font-size:54px;line-height:1.1;margin:8px 0 4px}
.hd .s{font-size:24px;opacity:.85}
.sec{padding:26px 48px 8px}
.sec h2{font-size:26px;color:#0d2c54;margin-bottom:14px;border-bottom:3px solid #e3e8ef;padding-bottom:8px}
.sec .nota{font-size:16px;color:#6b7684;margin-top:8px}
.kpis{display:grid;grid-template-columns:1fr 1fr;gap:22px}
.kp{border-radius:16px;padding:22px 26px;background:#f4f7fb;border-left:10px solid}
.kp .t{font-size:22px;font-weight:700;text-transform:uppercase;letter-spacing:.5px}
.kp .n{font-size:84px;font-weight:800;line-height:1;margin:6px 0}
.kp .n small{font-size:26px;font-weight:600;color:#4a5563;margin-left:8px}
.kp ul{list-style:none;font-size:22px;line-height:1.55}
.kp b{font-size:24px}
.up{color:#0f8a3a;font-weight:700}.dn{color:#c0392b;font-weight:700}.eq{color:#6b7684}
table{width:100%;border-collapse:collapse;font-size:20px}
th{font-size:16px;text-transform:uppercase;color:#6b7684;text-align:right;padding:6px 8px;border-bottom:2px solid #d5dce5}
th:first-child,td:first-child{text-align:left}
td{padding:7px 8px;text-align:right;border-bottom:1px solid #edf0f4}
tr.me td{background:#fff4cc;font-weight:700}
td.l{text-align:left}
.sm{font-size:15px;color:#6b7684}
td.sm{white-space:nowrap}
.chart{display:grid;grid-template-columns:1fr 1fr;gap:26px}
.chart h3{font-size:20px;margin-bottom:4px}
.msg{background:#eef4fb;border-radius:14px;padding:18px 22px;font-size:22px;line-height:1.45;margin-top:6px}
.two{display:grid;grid-template-columns:1fr 1fr;gap:26px}
.foot{padding:20px 48px 34px;font-size:15px;color:#7a8594}
.bar{display:flex;height:46px;border-radius:10px;overflow:hidden;margin:6px 0 4px}
.bar div{color:#fff;font-size:15px;font-weight:700;display:flex;align-items:center;justify-content:center;white-space:nowrap;overflow:hidden;border-right:2px solid #fff}
.leg{font-size:16px;color:#4a5563;line-height:1.6}
"""
def page(title,body):
    return f'<!doctype html><html lang="es"><head><meta charset="utf-8"><title>{e(title)}</title><style>{CSS}</style></head><body>{body}</body></html>'

def barras(vals,labels,sub,color,w=470,h=230,resaltar=None):
    n=len(vals); mx=max(vals+[1]); bw=w/n; out=[f'<svg width="{w}" height="{h+44}" viewBox="0 0 {w} {h+44}">']
    for i,v in enumerate(vals):
        bh=(v/mx)*(h-36); x=i*bw+bw*0.15; y=h-bh
        op='1' if (resaltar is None or i==resaltar) else '0.45'
        out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw*0.7:.1f}" height="{bh:.1f}" rx="4" fill="{color}" opacity="{op}"/>')
        out.append(f'<text x="{x+bw*0.35:.1f}" y="{y-6:.1f}" font-size="17" font-weight="700" text-anchor="middle" fill="#1c2430">{v}</text>')
        out.append(f'<text x="{x+bw*0.35:.1f}" y="{h+18}" font-size="15" text-anchor="middle" fill="#4a5563">{labels[i]}</text>')
        if sub: out.append(f'<text x="{x+bw*0.35:.1f}" y="{h+38}" font-size="15" font-weight="700" text-anchor="middle" fill="{color}">{sub[i]}</text>')
    out.append('</svg>'); return ''.join(out)

def kpi(prod,R,cant,lines,color):
    return f'<div class="kp" style="border-color:{color}"><div class="t" style="color:{color}">{prod}</div><div class="n">{cant}<small>en {M["mes_nombre"].lower()}</small></div><ul>{"".join(f"<li>{l}</li>" for l in lines)}</ul></div>'

def emp_rows(lista,prod_R,cuales):
    pass

# ---------- ficha de oficina ----------
def ficha_oficina(o):
    nom=OF[o]['nombre']; xs=S['oficinas'][o][K]; xg=G['oficinas'][o][K]
    ps=S['oficinas'][o].get(PREV,{}).get('cant') if PREV else None; pg=G['oficinas'][o].get(PREV,{}).get('cant') if PREV else None
    nO=len(OF)
    def lines(x,R,prev):
        l=[f'<b>{p(x["rk_pais"])}</b> de {R["n_oficinas"][K]} oficinas del país' if x['rk_pais'] else f'Sin altas en el mes ({R["n_oficinas"][K]} oficinas vendieron)',
           f'<b>{p(x["rk_div"])}</b> de {nO} en la Divisional',
           f'Aporta el <b>{pct(x["aporte"])}</b> de la Divisional']
        if prev is not None: l.append(f'{ab(PREV)}: {prev} {delta(x["cant"],prev)}')
        return l
    body=[f'<div class="hd"><div class="k">Ranking Socios y Seguros comisionables · {M["mes_nombre"]} {M["anio"]}</div><h1>{e(nom)}</h1><div class="s">Divisional {DIVN}</div></div>']
    body.append('<div class="sec"><div class="kpis">'+kpi('Socios',S,xs['cant'],lines(xs,S,ps),COL['socios'])+kpi('Seguros',G,xg['cant'],lines(xg,G,pg),COL['seguros'])+'</div></div>')
    # evolución
    vs=[S['oficinas'][o][k]['cant'] for k in MESES]; vg=[G['oficinas'][o][k]['cant'] for k in MESES]
    ss=[p(S['oficinas'][o][k]['rk_pais']) for k in MESES]; sg=[p(G['oficinas'][o][k]['rk_pais']) for k in MESES]
    lab=[ab(k) for k in MESES]
    body.append(f'<div class="sec"><h2>Evolución {M["anio"]} de la oficina</h2><div class="chart"><div><h3 style="color:{COL["socios"]}">Socios</h3>{barras(vs,lab,ss,COL["socios"],resaltar=len(vs)-1)}</div><div><h3 style="color:{COL["seguros"]}">Seguros</h3>{barras(vg,lab,sg,COL["seguros"],resaltar=len(vg)-1)}</div></div><div class="nota">Debajo de cada mes, el puesto de la oficina en el país.</div></div>')
    # vendedores de la oficina
    mis=[x for x in EM if EM[x]['oficina']==o]
    mis=[x for x in mis if any(S['empleados'][x][k]['cant'] or G['empleados'][x][k]['cant'] for k in ULT)]
    if mis:
        mis.sort(key=lambda x:(-S['empleados'][x][K]['cant'],-G['empleados'][x][K]['cant']))
        rows=''.join(f'<tr><td class="l">{e(EM[x]["nombre"])}</td><td><b>{S["empleados"][x][K]["cant"]}</b> <span class="sm">{p(S["empleados"][x][K]["rk_pais"])} país</span></td><td><b>{G["empleados"][x][K]["cant"]}</b> <span class="sm">{p(G["empleados"][x][K]["rk_pais"])} país</span></td><td class="sm">{" · ".join(str(S["empleados"][x][k]["cant"]) for k in ULT)}</td><td class="sm">{" · ".join(str(G["empleados"][x][k]["cant"]) for k in ULT)}</td></tr>' for x in mis)
        body.append(f'<div class="sec"><h2>Vendedores de la oficina</h2><table><tr><th>Vendedor</th><th>Socios {ab(K)}</th><th>Seguros {ab(K)}</th><th>Socios {ab(ULT[0])}–{ab(ULT[-1])}</th><th>Seguros {ab(ULT[0])}–{ab(ULT[-1])}</th></tr>{rows}</table><div class="nota">Vendedores que tienen a esta oficina como oficina habitual. Una venta cuenta para la oficina donde se hizo, por eso la suma puede no coincidir con el total de la oficina.</div></div>')
    # ranking de oficinas de la divisional
    orden=sorted(OF,key=lambda x:(-S['oficinas'][x][K]['cant'],-G['oficinas'][x][K]['cant'],OF[x]['nombre']))
    rows=''.join(f'<tr class="{"me" if x==o else ""}"><td class="l">{S["oficinas"][x][K]["rk_div"]}. {e(OF[x]["nombre"])}</td><td>{S["oficinas"][x][K]["cant"]}</td><td class="sm">{p(S["oficinas"][x][K]["rk_pais"])}</td><td>{G["oficinas"][x][K]["cant"]}</td><td class="sm">{p(G["oficinas"][x][K]["rk_pais"])}</td><td class="sm">{G["oficinas"][x][K]["rk_div"]}°</td></tr>' for x in orden)
    body.append(f'<div class="sec"><h2>Ranking de oficinas de la Divisional · {M["mes_nombre"]}</h2><table><tr><th>Oficina (puesto en socios)</th><th>Socios</th><th>Puesto país</th><th>Seguros</th><th>Puesto país</th><th>Puesto div.</th></tr>{rows}</table></div>')
    # ranking de empleados de la divisional
    def lista(R):
        xs=[x for x in EM if R['empleados'][x][K]['cant']>0]; xs.sort(key=lambda x:(-R['empleados'][x][K]['cant'],EM[x]['nombre']))
        return ''.join(f'<tr class="{"me" if EM[x]["oficina"]==o else ""}"><td class="l">{R["empleados"][x][K]["rk_div"]}. {e(EM[x]["nombre"])}<br><span class="sm">{e(OF[EM[x]["oficina"]]["nombre"]) if EM[x]["oficina"] else ""}</span></td><td><b>{R["empleados"][x][K]["cant"]}</b><br><span class="sm">{p(R["empleados"][x][K]["rk_pais"])} país</span></td></tr>' for x in xs)
    body.append(f'<div class="sec"><h2>Ranking de vendedores de la Divisional · {M["mes_nombre"]}</h2><div class="two"><div><h3 style="color:{COL["socios"]};font-size:20px">Socios</h3><table>{lista(S)}</table></div><div><h3 style="color:{COL["seguros"]};font-size:20px">Seguros</h3><table>{lista(G)}</table></div></div></div>')
    # divisional por mes y aporte de la oficina
    rows=''.join(f'<tr class="{"me" if k==K else ""}"><td class="l">{ab(k)}</td><td>{S["divisional"][k]["cant"]}</td><td><b>{p(S["divisional"][k]["rk"])}</b> <span class="sm">de {S["divisional"][k]["n"]}</span></td><td>{pct(S["oficinas"][o][k]["aporte"])}</td><td>{G["divisional"][k]["cant"]}</td><td><b>{p(G["divisional"][k]["rk"])}</b> <span class="sm">de {G["divisional"][k]["n"]}</span></td><td>{pct(G["oficinas"][o][k]["aporte"])}</td></tr>' for k in MESES)
    body.append(f'<div class="sec"><h2>La Divisional {DIVN} en el país y el aporte de {e(nom)}</h2><table><tr><th>Mes</th><th>Socios div.</th><th>Puesto</th><th>Aporte oficina</th><th>Seguros div.</th><th>Puesto</th><th>Aporte oficina</th></tr>{rows}</table></div>')
    body.append(f'<div class="foot">Fuente: Ranking Socios y Seguros genuinos comisionables {M["anio"]} (Gerencia). Puesto en el país entre las oficinas con al menos una venta en el mes.</div>')
    return page(f'{nom} – Ranking {M["mes_nombre"]}',''.join(body))

# ---------- ficha del gerente ----------
def puesto_sin(R,o,k):
    d=R['divisional'][k]; tot=dict(d['ranking']); mine=DIVN
    if mine not in tot: return None
    t=dict(tot); t[mine]=t[mine]-R['oficinas'][o][k]['cant']
    return 1+sum(1 for x,v in t.items() if v>t[mine] and x!=mine)

def ficha_gerente():
    body=[f'<div class="hd"><div class="k">Ranking Socios y Seguros comisionables · {M["mes_nombre"]} {M["anio"]}</div><h1>Divisional {DIVN}</h1><div class="s">Oficinas, vendedores y posicionamiento entre divisionales</div></div>']
    def lines(R):
        d=R['divisional'][K]; rk=d['rk']; rn=d['ranking']; idx=[n for n,_ in rn].index(DIVN)
        l=[f'<b>{p(rk)}</b> de {d["n"]} divisionales']
        if idx>0: l.append(f'Para el {p(rk-1)} ({rn[idx-1][0]}, {rn[idx-1][1]}) faltaron <b>{rn[idx-1][1]-d["cant"]}</b>')
        if idx<len(rn)-1: l.append(f'Ventaja sobre {rn[idx+1][0]}: <b>{d["cant"]-rn[idx+1][1]}</b>')
        if PREV: l.append(f'{ab(PREV)}: {R["divisional"][PREV]["cant"]} ({p(R["divisional"][PREV]["rk"])}) {delta(d["cant"],R["divisional"][PREV]["cant"])}')
        return l
    body.append('<div class="sec"><div class="kpis">'+kpi('Socios',S,S['divisional'][K]['cant'],lines(S),COL['socios'])+kpi('Seguros',G,G['divisional'][K]['cant'],lines(G),COL['seguros'])+'</div></div>')
    lab=[ab(k) for k in MESES]
    body.append(f'<div class="sec"><h2>Evolución {M["anio"]} de la Divisional</h2><div class="chart"><div><h3 style="color:{COL["socios"]}">Socios</h3>{barras([S["divisional"][k]["cant"] for k in MESES],lab,[p(S["divisional"][k]["rk"]) for k in MESES],COL["socios"],resaltar=len(MESES)-1)}</div><div><h3 style="color:{COL["seguros"]}">Seguros</h3>{barras([G["divisional"][k]["cant"] for k in MESES],lab,[p(G["divisional"][k]["rk"]) for k in MESES],COL["seguros"],resaltar=len(MESES)-1)}</div></div><div class="nota">Debajo de cada mes, el puesto de la Divisional entre las divisionales.</div></div>')
    # aporte por oficina (barra apilada)
    PAL=['#0d2c54','#1d5fa8','#3f86d1','#7fb0e6','#0f8a6a','#3fb391','#86d1b9','#e0a526','#c96f2b','#9aa5b1']
    def apilada(R):
        tot=R['divisional'][K]['cant'] or 1
        xs=sorted(OF,key=lambda x:-R['oficinas'][x][K]['cant']); top=[x for x in xs[:6] if R['oficinas'][x][K]['cant']>0]
        resto=tot-sum(R['oficinas'][x][K]['cant'] for x in top)
        seg=[(OF[x]['nombre'],R['oficinas'][x][K]['cant']) for x in top]+([('Resto',resto)] if resto>0 else [])
        bar=''.join(f'<div style="width:{v/tot*100:.2f}%;background:{PAL[i] if n!="Resto" else "#9aa5b1"}">{pct(v/tot) if v/tot>=.06 else ""}</div>' for i,(n,v) in enumerate(seg))
        leg=' · '.join(f'<span style="color:{PAL[i] if n!="Resto" else "#9aa5b1"}">■</span> {e(n)} {v} ({pct(v/tot)})' for i,(n,v) in enumerate(seg))
        return f'<div class="bar">{bar}</div><div class="leg">{leg}</div>'
    body.append(f'<div class="sec"><h2>Cuánto aporta cada oficina · {M["mes_nombre"]}</h2><h3 style="color:{COL["socios"]};font-size:20px">Socios ({S["divisional"][K]["cant"]})</h3>{apilada(S)}<h3 style="color:{COL["seguros"]};font-size:20px;margin-top:14px">Seguros ({G["divisional"][K]["cant"]})</h3>{apilada(G)}</div>')
    # ranking de oficinas
    orden=sorted(OF,key=lambda x:(-S['oficinas'][x][K]['cant'],-G['oficinas'][x][K]['cant']))
    acS={x:sum(S['oficinas'][x][k]['cant'] for k in MESES) for x in OF}; acG={x:sum(G['oficinas'][x][k]['cant'] for k in MESES) for x in OF}
    tS=sum(acS.values()) or 1; tG=sum(acG.values()) or 1
    def sin(R,x):
        q=puesto_sin(R,x,K); r=R['divisional'][K]['rk']
        return f'<span class="dn">{p(q)}</span>' if q and q>r else '<span class="sm">=</span>'
    rows=''.join(f'<tr><td class="l">{S["oficinas"][x][K]["rk_div"]}. {e(OF[x]["nombre"])}</td><td><b>{S["oficinas"][x][K]["cant"]}</b></td><td>{pct(S["oficinas"][x][K]["aporte"])}</td><td class="sm">{p(S["oficinas"][x][K]["rk_pais"])}</td><td>{sin(S,x)}</td><td><b>{G["oficinas"][x][K]["cant"]}</b></td><td>{pct(G["oficinas"][x][K]["aporte"])}</td><td class="sm">{p(G["oficinas"][x][K]["rk_pais"])}</td><td>{sin(G,x)}</td><td class="sm">{acS[x]} ({pct(acS[x]/tS)})</td><td class="sm">{acG[x]} ({pct(acG[x]/tG)})</td></tr>' for x in orden)
    body.append(f'<div class="sec"><h2>Ranking de oficinas · {M["mes_nombre"]}</h2><table style="font-size:18px"><tr><th>Oficina</th><th>Socios</th><th>% div.</th><th>País</th><th>Sin ella</th><th>Seguros</th><th>% div.</th><th>País</th><th>Sin ella</th><th>Socios año</th><th>Seguros año</th></tr>{rows}</table><div class="nota">“Sin ella”: puesto que habría tenido la Divisional entre las divisionales sin las ventas de esa oficina (en rojo si la Divisional habría bajado). “Año”: acumulado {ab(MESES[0])}–{ab(K)} y su peso en la Divisional.</div></div>')
    # evolución por oficina
    def evo(R,col):
        rows=''.join(f'<tr><td class="l">{e(OF[x]["nombre"])}</td>'+''.join(f'<td{" style=\"font-weight:700\"" if k==K else ""}>{R["oficinas"][x][k]["cant"] or "·"}</td>' for k in ULT)+'</tr>' for x in sorted(OF,key=lambda x:-R['oficinas'][x][K]['cant']))
        tot='<tr><td class="l"><b>Divisional</b></td>'+''.join(f'<td><b>{R["divisional"][k]["cant"]}</b></td>' for k in ULT)+'</tr><tr><td class="l sm">Puesto</td>'+''.join(f'<td class="sm">{p(R["divisional"][k]["rk"])}</td>' for k in ULT)+'</tr>'
        return f'<table style="font-size:17px"><tr><th style="color:{col}">Oficina</th>'+''.join(f'<th>{ab(k)}</th>' for k in ULT)+f'</tr>{rows}{tot}</table>'
    body.append(f'<div class="sec"><h2>Evolución por oficina · últimos {len(ULT)} meses</h2><div class="two"><div><h3 style="color:{COL["socios"]};font-size:20px">Socios</h3>{evo(S,COL["socios"])}</div><div><h3 style="color:{COL["seguros"]};font-size:20px">Seguros</h3>{evo(G,COL["seguros"])}</div></div></div>')
    # colaboradores
    xs=[x for x in EM if any(S['empleados'][x][k]['cant'] or G['empleados'][x][k]['cant'] for k in MESES)]
    xs.sort(key=lambda x:(-(S['empleados'][x][K]['cant']+G['empleados'][x][K]['cant']),-S['empleados'][x][K]['cant']))
    rows=''.join(f'<tr><td class="l">{e(EM[x]["nombre"])}<br><span class="sm">{e(OF[EM[x]["oficina"]]["nombre"]) if EM[x]["oficina"] else ""}</span></td><td><b>{S["empleados"][x][K]["cant"]}</b> <span class="sm">{p(S["empleados"][x][K]["rk_pais"])}</span></td><td><b>{G["empleados"][x][K]["cant"]}</b> <span class="sm">{p(G["empleados"][x][K]["rk_pais"])}</span></td><td class="sm">{" · ".join(str(S["empleados"][x][k]["cant"]) for k in ULT)}</td><td class="sm">{" · ".join(str(G["empleados"][x][k]["cant"]) for k in ULT)}</td><td>{sum(S["empleados"][x][k]["cant"] for k in MESES)}</td><td>{sum(G["empleados"][x][k]["cant"] for k in MESES)}</td></tr>' for x in xs)
    body.append(f'<div class="sec"><h2>Ranking de colaboradores · {M["mes_nombre"]}</h2><table style="font-size:18px"><tr><th>Colaborador</th><th>Socios (país)</th><th>Seguros (país)</th><th>Socios {ab(ULT[0])}–{ab(ULT[-1])}</th><th>Seguros {ab(ULT[0])}–{ab(ULT[-1])}</th><th>Socios año</th><th>Seguros año</th></tr>{rows}</table><div class="nota">Ordenado por socios + seguros del mes. Entre paréntesis, el puesto en el ranking nacional de vendedores.</div></div>')
    body.append(f'<div class="foot">Fuente: Ranking Socios y Seguros genuinos comisionables {M["anio"]} (Gerencia). La oficina de cada colaborador es donde hace la mayoría de sus ventas.</div>')
    return page(f'Divisional {DIVN} – Ranking {M["mes_nombre"]}',''.join(body))

open(os.path.join(OUT,f'00_Divisional_{slug(DIVN)}.html'),'w').write(ficha_gerente())
orden=sorted(OF,key=lambda x:(-S['oficinas'][x][K]['cant'],-G['oficinas'][x][K]['cant'],OF[x]['nombre']))
for i,o in enumerate(orden,1):
    open(os.path.join(OUT,f'{i:02d}_{slug(OF[o]["nombre"])}.html'),'w').write(ficha_oficina(o))
print(len(orden)+1,'fichas en',OUT)
