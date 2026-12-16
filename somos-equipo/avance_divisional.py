import openpyxl,sys,json,html
from collections import defaultdict
src,out=sys.argv[1],sys.argv[2]
wb=openpyxl.load_workbook(src,read_only=True,data_only=True)
rows=[r for r in wb['Base'].iter_rows(min_row=2,values_only=True) if r[0]]
fix=lambda s:(s or '').encode('latin-1','ignore').decode('utf-8','ignore') if 'Ã' in (s or '') else (s or '')
def mk(r): return r[7].strftime('%Y-%m')
M6=['2026-06','2026-07','2026-08','2026-09','2026-10','2026-11']
LBL={'2026-06':'Jun','2026-07':'Jul','2026-08':'Ago','2026-09':'Sep','2026-10':'Oct','2026-11':'Nov','2026-12':'Dic*'}
DAY,DAYS=15,31
cc=defaultdict(lambda: defaultdict(int)); info={}
tot=defaultdict(lambda: defaultdict(int))
for r in rows:
    tot[r[1]][mk(r)]+=r[6]
    if r[1]==3: cc[r[0]][mk(r)]+=r[6]; info[r[0]]=(fix(r[2]).replace('Â¥','Ñ'),fix(r[3]))
metas=[r for r in wb['Metas'].iter_rows(min_row=4,values_only=True) if r[0]=='ROS']
st=[]
for r in metas:
    c=r[1]; meta=r[16]; v=cc[c].get('2026-12',0)
    hist=[cc[c].get(m,0) for m in M6]; prom=sum(hist)/6
    proy=round(v*DAYS/DAY)
    st.append(dict(cc=c,dep=r[2].title(),conc=info.get(c,('',''))[1],meta=meta,v=v,proy=proy,falta=max(meta-v,0),hist=hist,prom=prom,pct=v/meta if meta else 0))
st.sort(key=lambda s:(-s['pct'],-s['v']))
sinmeta=[(c,info[c],cc[c].get('2026-12',0)) for c in cc if c not in {s['cc'] for s in st} and cc[c].get('2026-12',0)>0]
ros=tot[3]; dic=ros['2026-12']; meta_t=sum(s['meta'] for s in st)
proy_t=round(dic*DAYS/DAY)
rank={1:'Tucumán',2:'Trelew',3:'Rosario',4:'Córdoba',5:'Neuquén',6:'Capital y GBA',7:'Mar del Plata',65:'AM (Cap y GBA)'}
rk=sorted(((rank[d],tot[d]['2026-12']) for d in rank),key=lambda x:-x[1])
ytd=sorted(((rank[d],sum(v for k,v in tot[d].items() if k.startswith('2026'))) for d in rank),key=lambda x:-x[1])
nat={m:sum(tot[d][m] for d in tot) for m in M6+['2026-12']}
data=dict(dic=dic,meta=meta_t,proy=proy_t,ros=dict(ros),st=st,sinmeta=sinmeta,rk=rk,ytd=ytd,nat=nat)
cumplen=[s for s in st if s['v']>=s['meta']]
cero=[s for s in st if s['v']==0]
cero_fuertes=sorted([s for s in cero if s['prom']>=3],key=lambda s:-s['prom'])
# ---------- HTML (email-safe, inline styles)
E=html.escape
th='style="background:#1f3864;color:#fff;padding:6px 8px;font-size:12px;text-align:center;border:1px solid #d0d7e2"'
td='style="padding:5px 8px;font-size:12px;border:1px solid #d0d7e2;text-align:center"'
tdl='style="padding:5px 8px;font-size:12px;border:1px solid #d0d7e2;text-align:left"'
def sem(p):
    return '#2e7d32' if p>=1 else ('#f9a825' if p>=0.5 else '#c62828')
h=[]
h.append('<div style="font-family:Calibri,Arial,sans-serif;color:#222;font-size:14px;max-width:900px">')
h.append('<p>Buenas tardes,</p><p>Comparto el avance de <b>Somos Equipo IV – Divisional Rosario</b> con los ingresos informados al <b>15/12/2026</b> (fuente: informe de Gestión Operativa).</p>')
# KPIs
k=[('Asociaciones dic (al 15/12)',str(dic)),('Meta diciembre',str(meta_t)),('Avance vs meta',f'{dic/meta_t:.0%}'),('Proyección cierre (ritmo actual)',f'~{proy_t}'),('Ranking país dic',f'{[n for n,_ in rk].index("Rosario")+1}° de {len(rk)}')]
h.append('<table style="border-collapse:collapse;margin:8px 0 14px"><tr>'+''.join(f'<td style="padding:10px 14px;border:1px solid #d0d7e2;background:#f4f7fb;text-align:center"><div style="font-size:11px;color:#555">{E(a)}</div><div style="font-size:22px;font-weight:bold;color:#1f3864">{E(b)}</div></td>' for a,b in k)+'</tr></table>')
need=meta_t-dic; dias=DAYS-DAY
h.append('<h3 style="color:#1f3864;margin:16px 0 6px">1. Situación general</h3><ul>')
h.append(f'<li>Llevamos <b>{dic}</b> asociaciones en la primera quincena: <b>{dic/meta_t:.0%}</b> de la meta de {meta_t} con el <b>{DAY/DAYS:.0%}</b> del mes transcurrido.</li>')
h.append(f'<li>Al ritmo actual (~{dic/DAY:.1f} por día) cerraríamos en <b>~{proy_t}</b>, por debajo de octubre ({ros["2026-10"]}) y similar a noviembre ({ros["2026-11"]}). Para llegar a la meta necesitamos <b>{need} más en {dias} días</b> (~{need/dias:.0f} por día).</li>')
h.append(f'<li>Solo <b>{len(cumplen)} de {len(st)}</b> estaciones ya cumplieron la meta del mes: {", ".join(E(s["dep"]) for s in cumplen)}. <b>{len(cero)}</b> estaciones todavía no registran altas en diciembre.</li>')
ytd26=sum(v for k2,v in ros.items() if k2.startswith('2026'))
mn26=sum(v for k2,v in ros.items() if '2026-03'<=k2<='2026-11'); mn25=sum(v for k2,v in ros.items() if '2025-03'<=k2<='2025-11')
h.append(f'<li>Acumulado 2026: <b>{ytd26}</b> asociaciones. Marzo–noviembre 2026 vs mismo período 2025: <b>{mn26}</b> vs {mn25} (<b>{mn26/mn25-1:+.0%}</b>).</li></ul>')
# evolution table
ms=M6+['2026-12']
h.append('<h3 style="color:#1f3864;margin:16px 0 6px">2. Evolución mensual de la Divisional</h3>')
h.append('<table style="border-collapse:collapse"><tr><th '+th+'></th>'+''.join(f'<th {th}>{LBL[m]}</th>' for m in ms)+'</tr>')
h.append(f'<tr><td {tdl}><b>Rosario</b></td>'+''.join(f'<td {td}>{ros[m]}</td>' for m in ms)+'</tr>')
h.append(f'<tr><td {tdl}>Total país</td>'+''.join(f'<td {td}>{nat[m]}</td>' for m in ms)+'</tr>')
h.append(f'<tr><td {tdl}>Participación</td>'+''.join(f'<td {td}>{ros[m]/nat[m]:.1%}</td>' for m in ms)+'</tr></table>')
h.append('<p style="font-size:11px;color:#666">* Diciembre parcial al 15/12.</p>')
h.append('<p>El mejor tramo del año fue agosto–octubre (124 a 130 por mes, 8–9% del país). En noviembre bajamos a 79 y diciembre viene con un ritmo parecido.</p>')
# ranking
h.append('<h3 style="color:#1f3864;margin:16px 0 6px">3. Ranking de Divisionales (concesionarios)</h3><table style="border-collapse:collapse"><tr>'+f'<th {th}>#</th><th {th}>Diciembre parcial</th><th {th}>Cant.</th><th {th}>Acumulado 2026</th><th {th}>Cant.</th></tr>')
for i,((a,b),(c,d)) in enumerate(zip(rk,ytd),1):
    bs=lambda n:'font-weight:bold;background:#fff4d6;' if n=='Rosario' else ''
    h.append(f'<tr><td {td}>{i}</td><td style="padding:5px 8px;font-size:12px;border:1px solid #d0d7e2;{bs(a)}">{a}</td><td {td}>{b}</td><td style="padding:5px 8px;font-size:12px;border:1px solid #d0d7e2;{bs(c)}">{c}</td><td {td}>{d}</td></tr>')
h.append('</table>')
# station table
h.append('<h3 style="color:#1f3864;margin:16px 0 6px">4. Avance por estación vs meta de diciembre</h3>')
h.append('<table style="border-collapse:collapse"><tr>'+''.join(f'<th {th}>{x}</th>' for x in ['Estación','Concesionario','Meta dic','Dic al 15/12','% avance','Falta','Proyección','Prom. jun–nov','Jun','Jul','Ago','Sep','Oct','Nov'])+'</tr>')
for s in st:
    c=sem(s['pct'])
    h.append(f'<tr><td {tdl}>{E(s["dep"])}</td><td {tdl}>{E(s["conc"].title())}</td><td {td}>{s["meta"]}</td><td {td}><b>{s["v"]}</b></td>'
             f'<td style="padding:5px 8px;font-size:12px;border:1px solid #d0d7e2;text-align:center;color:#fff;background:{c};font-weight:bold">{s["pct"]:.0%}</td>'
             f'<td {td}>{s["falta"] or "✔"}</td><td {td}>{s["proy"]}</td><td {td}>{s["prom"]:.1f}</td>'+''.join(f'<td {td}>{x}</td>' for x in s['hist'])+'</tr>')
h.append(f'<tr><td {tdl} colspan="2"><b>Total con meta</b></td><td {td}><b>{meta_t}</b></td><td {td}><b>{sum(s["v"] for s in st)}</b></td><td {td}><b>{sum(s["v"] for s in st)/meta_t:.0%}</b></td><td {td}><b>{sum(s["falta"] for s in st)}</b></td><td {td}></td><td {td}></td>'+''.join(f'<td {td}><b>{sum(s["hist"][i] for s in st)}</b></td>' for i in range(6))+'</tr></table>')
if sinmeta:
    h.append('<p style="font-size:12px;color:#555">Además suman en diciembre, sin meta asignada en la planilla: '+'; '.join(f'{E(i[0].title())} – {E(i[1].title())} ({v})' for c,i,v in sinmeta)+f'. Por eso el total de la Divisional es {dic} y el de estaciones con meta {sum(s["v"] for s in st)}.</p>')
h.append('<p style="font-size:11px;color:#666">Verde: meta cumplida · Amarillo: 50% o más · Rojo: menos del 50%. La proyección extiende el ritmo de la primera quincena a los 31 días.</p>')
# focos
h.append('<h3 style="color:#1f3864;margin:16px 0 6px">5. Dónde poner el foco</h3><ul>')
h.append('<li><b>Estaciones que históricamente venden y en diciembre están en cero:</b> '+', '.join(f'{E(s["dep"].title())} (prom. {s["prom"]:.1f}/mes, meta {s["meta"]})' for s in cero_fuertes)+'. Recuperar estas bocas es lo que más mueve el número de la Divisional.</li>')
cerob=[s for s in cero if s['prom']<3]
h.append('<li><b>Estaciones con baja actividad sostenida y sin altas en diciembre:</b> '+', '.join(E(s['dep'].title()) for s in cerob)+'. Conviene un contacto directo con el concesionario para entender qué está frenando las altas.</li>')
best=[s for s in st if s['pct']>=1]
h.append('<li><b>Reconocimiento:</b> '+'; '.join(f'{E(s["dep"].title())} ({s["v"]} de {s["meta"]})' for s in best)+'. Su forma de trabajo puede servir de referencia para el resto.</li>')
h.append('<li><b>Empleados ACA de la Divisional:</b> no registran asociaciones en noviembre ni en diciembre (32 en total desde marzo 2025).</li></ul>')
h.append('<p>Quedo a disposición para cualquier consulta.</p><p>Saludos,</p></div>')
open(out,'w').write('\n'.join(h))
json.dump(dict(cumplen=[s['dep'] for s in cumplen],cero=[(s['dep'],round(s['prom'],1)) for s in cero],sinmeta=[(i[0],v) for c,i,v in sinmeta]),sys.stdout,ensure_ascii=False,indent=0)
