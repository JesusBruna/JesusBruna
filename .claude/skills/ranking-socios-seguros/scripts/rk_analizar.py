"""rk_analizar.py <socios.xlsx> <seguros.xlsx> <out.json> [--divisional ROS] [--meses 6]
Arma el modelo de datos del ranking de Socios y Seguros comisionables para una divisional."""
import sys, os, json, argparse, collections, re, openpyxl
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rk_lib import *

ap=argparse.ArgumentParser(); ap.add_argument('socios'); ap.add_argument('seguros'); ap.add_argument('out')
ap.add_argument('--divisional',default='ROS'); ap.add_argument('--config',default=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','config.json')); ap.add_argument('--meses',type=int,default=6)
A=ap.parse_args()
wbS=openpyxl.load_workbook(A.socios,read_only=True,data_only=True)
wbG=openpyxl.load_workbook(A.seguros,read_only=True,data_only=True)
e2o,o2d,ofnom=mapas(wbS,wbG)
COD=A.divisional
def en_div(d): return d is not None and es_div(d,COD)
mias={o for o,d in o2d.items() if en_div(d)}

ACC={'CONCEPCION':'Concepción','CURUZU':'Curuzú','CUATIA':'Cuatiá','GUALEGUAYCHU':'Gualeguaychú','OBERA':'Oberá','PARANA':'Paraná',
     'IGUAZU':'Iguazú','SAENZ':'Sáenz','CORDOBA':'Córdoba','NEUQUEN':'Neuquén','TUCUMAN':'Tucumán','PEÐA':'Peña','PENA':'Peña'}
MIN={'De','Del','Los','Las','La','Y'}
def lindo_of(s):
    s=str(s).strip().upper()
    for x in SUF:
        if s.endswith(x): s=s[:-len(x)]
    w=[]
    for i,t in enumerate(s.split()):
        t=ACC.get(t,t.title())
        if i>0 and t in MIN: t=t.lower()
        w.append(t)
    return ' '.join(w).replace('Bdo. de','Bdo. de')
def lindo_emp(s):
    w=[t.capitalize() for t in re.sub(r'\s+',' ',str(s).replace(',','')).strip().split(' ')]
    return ' '.join(w)
DIVN={'CAP':'Capital y GBA','COR':'Córdoba','MDP':'Mar del Plata','NQN':'Neuquén','ROS':'Rosario','TRW':'Trelew','TUC':'Tucumán'}
def lindo_div(s):
    for c in DIVN:
        if es_div(s,c): return DIVN[c]
    return 'Escuela Fangio' if 'FANGIO' in sin_acentos(s).upper() else str(s).title()

def rango(d):
    """competition rank: 1 + cuántos tienen más"""
    v=sorted(d.values(),reverse=True)
    return {k:1+sum(1 for x in v if x>c) for k,c in d.items()}

prod={}
avisos=[]
for P,wb in [('socios',wbS),('seguros',wbG)]:
    meses=[]; ofi={}; emp={}; empdiv={}
    for a,m,ws in hojas_mes(wb):
        x=leer_mes(ws)
        if not x: continue
        per,of=x; k=f'{a}-{m:02d}'; meses.append(k)
        ofi[k]=collections.Counter(); emp[k]=collections.Counter()
        for o,c,d in of:
            ko=clave_of(o); ofi[k][ko]+=c
            if d and ko not in o2d: o2d[ko]=d; ofnom.setdefault(ko,o)
        for n,c,d in per:
            ke=clave_emp(n); emp[k][ke]+=c; ofnom.setdefault('E:'+ke,n)
            if d: empdiv[ke]=d
    con=consolidado(wb)
    anio=int(meses[-1][:4])
    divs={}
    for dn,serie in con.items():
        divs[lindo_div(dn)]={(f'{a if a else anio}-{m:02d}'):v for (a,m),v in serie.items()}
    prod[P]=dict(meses=meses,ofi=ofi,emp=emp,divs=divs,empdiv=empdiv)

# mes de corte = último mes en ambos
corte=max(set(prod['socios']['meses'])&set(prod['seguros']['meses']))
anio=int(corte[:4])
del_anio=[k for k in prod['socios']['meses'] if k.startswith(str(anio)) and k<=corte]
ult=del_anio[-A.meses:]

# empleados de la divisional: oficina mayoritaria en la divisional, o divisional informada en la hoja
def of_de(ke):
    return e2o.get(ke)
mis_emp=set()
for P in prod:
    for k in del_anio:
        for ke,c in prod[P]['emp'].get(k,{}).items():
            o=of_de(ke)
            if (o in mias) or (o is None and en_div(prod[P]['empdiv'].get(ke))): mis_emp.add(ke)

# empleados a excluir de los reportes (config.json -> "excluir": ["APELLIDO NOMBRE", ...])
cfg=json.load(open(A.config)) if os.path.exists(A.config) else {}
excl={clave_emp(x) for x in cfg.get('excluir',[])}
mis_emp-=excl
out=dict(divisional=COD,divisional_nombre=DIVN.get(COD,COD),corte=corte,anio=anio,meses=del_anio,ult=ult,
         mes_nombre=['Enero','Febrero','Marzo','Abril','Mayo','Junio','Julio','Agosto','Septiembre','Octubre','Noviembre','Diciembre'][int(corte[5:])-1],
         productos={},oficinas={},empleados={})
for o in sorted(mias): out['oficinas'][o]=dict(nombre=lindo_of(ofnom.get(o,o)))
for ke in sorted(mis_emp):
    o=of_de(ke)
    out['empleados'][ke]=dict(nombre=lindo_emp(ofnom.get('E:'+ke,ke)),oficina=o if o in mias else None)

for P,d in prod.items():
    R=dict(divisional={},oficinas={},empleados={},n_oficinas={},n_empleados={},n_divs={},lider={})
    # divisionales
    for k in del_anio:
        tot={dn:s.get(k,0) for dn,s in d['divs'].items() if s.get(k)}
        rk=rango(tot); dn=DIVN.get(COD)
        ordenadas=sorted(tot.items(),key=lambda t:-t[1])
        R['divisional'][k]=dict(cant=tot.get(dn,0),rk=rk.get(dn),n=len(tot),total_pais=sum(tot.values()),ranking=ordenadas)
        R['n_divs'][k]=len(tot)
    # oficinas
    for k in del_anio:
        c=d['ofi'].get(k,{}); rkn=rango({o:v for o,v in c.items() if v>0})
        mio={o:c.get(o,0) for o in mias}; rkd=rango(mio)
        tot=sum(mio.values())
        R['n_oficinas'][k]=len(rkn)
        for o in mias:
            R['oficinas'].setdefault(o,{})[k]=dict(cant=mio[o],rk_pais=rkn.get(o) if mio[o] else None,rk_div=rkd[o],
                                                  aporte=(mio[o]/tot if tot else 0))
        # control: suma de oficinas vs consolidado
        cons=R['divisional'][k]['cant']
        if cons and tot!=cons: avisos.append(f'{P} {k}: oficinas suman {tot} y el consolidado dice {cons}')
    # empleados
    for k in del_anio:
        c=d['emp'].get(k,{}); rkn=rango({e:v for e,v in c.items() if v>0})
        R['n_empleados'][k]=len(rkn)
        mio={e:c.get(e,0) for e in mis_emp}; rkd=rango({e:v for e,v in mio.items() if v>0})
        for e in mis_emp:
            R['empleados'].setdefault(e,{})[k]=dict(cant=mio[e],rk_pais=rkn.get(e),rk_div=rkd.get(e))
        sin=[(ofnom.get('E:'+e,e),v) for e,v in c.items() if e not in e2o and not d['empdiv'].get(e)]
        if k==corte and sin: avisos.append(f'{P} {k}: {len(sin)} vendedores sin oficina conocida ({sum(v for _,v in sin)} altas): '+', '.join(f'{n} ({v})' for n,v in sin))
    out['productos'][P]=R
out['avisos']=avisos
json.dump(out,open(A.out,'w'),ensure_ascii=False,indent=1,default=list)
# resumen
for P in ('socios','seguros'):
    dv=out['productos'][P]['divisional'][corte]
    print(P,corte,'div',dv['cant'],f"{dv['rk']}° de {dv['n']}",'oficinas país',out['productos'][P]['n_oficinas'][corte])
print('oficinas',len(mias),'empleados',len(mis_emp))
for a in avisos: print('AVISO',a)
