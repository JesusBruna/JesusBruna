"""Lectura de los Excel 'Ranking Socios/Seguros genuinos comisionables'."""
import openpyxl, re, unicodedata, collections
MESES=['Ene','Feb','Mar','Abr','May','Jun','Jul','Ago','Sep','Oct','Nov','Dic']

def sin_acentos(s):
    s=str(s).replace('Ð','Ñ')
    return ''.join(c for c in unicodedata.normalize('NFD',s) if unicodedata.category(c)!='Mn')

SUF=['-ESTACION/MOTEL','-ESTACION','-CTRO. SERVICIAL','-CTRO. SERV.','-UNIDAD SERVICIAL','-OFICINA','-OFIC. PLAN ACA','-CAMINERA',' (EX PINASCO)']
def clave_of(s):
    s=sin_acentos(s).upper().strip()
    for x in SUF:
        if s.endswith(x): s=s[:-len(x)]
    return re.sub(r'[^A-Z]','',s)

def clave_emp(s):
    return re.sub(r'[^A-Z]','',sin_acentos(s).upper())

def hojas_mes(wb):
    out=[]
    for ws in wb.worksheets:
        m=re.fullmatch(r'([A-Z][a-z]{2})(\d{4})',ws.title)
        if m and m.group(1) in MESES and ws.sheet_state=='visible':
            out.append((int(m.group(2)),MESES.index(m.group(1))+1,ws))
    return sorted(out,key=lambda t:(t[0],t[1]))

def _bloques(h):
    bl=[];cur=[]
    for i,c in enumerate(h):
        if c is None or str(c).strip()=='':
            if cur: bl.append(cur);cur=[]
        else: cur.append(i)
    if cur: bl.append(cur)
    return bl

def _es_cant(x):
    x=sin_acentos(x).lower()
    return any(k in x for k in ['cant','socios','seguros','cuenta'])

def leer_mes(ws):
    """-> (personas [(nombre,cant,div|None)], oficinas [(oficina,cant,div|None)])"""
    rows=[list(r) for r in ws.iter_rows(values_only=True)]
    hi=next((i for i,r in enumerate(rows) if any(str(c).strip()=='RK' for c in r if c is not None)),None)
    if hi is None: return None
    h=rows[hi]; bl=_bloques(h)
    def leer(b,ncol):
        hc=[str(h[i]) for i in b]
        ci=next(b[k] for k in range(len(b)) if b[k]!=ncol and _es_cant(hc[k]))
        di=next((b[k] for k in range(len(b)) if 'divisional' in hc[k].lower() and b[k]!=ncol),None)
        out=[]
        for r in rows[hi+1:]:
            n=r[ncol] if ncol<len(r) else None
            if n is None or str(n).strip()=='' : 
                continue
            if 'total' in str(n).lower(): break
            c=r[ci]
            if not isinstance(c,(int,float)): continue
            out.append((str(n).strip(),int(c),(str(r[di]).strip() if di is not None and r[di] else None)))
        return out
    pb=bl[0]; per=leer(pb,pb[1])
    ob=bl[1]; ofi=leer(ob,ob[0])
    return per,ofi

def consolidado(wb):
    """{divisional: {(anio,mes): cant}} desde la hoja Consolidado (bloques por año)."""
    ws=wb['Consolidado']; res=collections.defaultdict(dict); anio=None; cols=None
    for r in ws.iter_rows(values_only=True):
        v=[c for c in r]
        txt=' '.join(str(c) for c in v if c is not None)
        m=re.search(r'(20\d\d)',txt)
        if m and not any(isinstance(c,(int,float)) and c<10000 for c in v if c is not None and not str(c).isdigit()):
            pass
        if m and 'Divisional' not in txt and not any(isinstance(c,int) for c in v): anio=int(m.group(1)); continue
        if v and any(str(c).strip()=='Divisional' for c in v if c is not None):
            cols={}
            for i,c in enumerate(v):
                if c is None: continue
                k=sin_acentos(c)[:3].title()
                if k in MESES: cols[i]=MESES.index(k)+1
            if anio is None: anio=None
            continue
        if cols and v:
            nombre=next((c for c in v if isinstance(c,str)),None)
            if not nombre or nombre.upper().startswith('TOTAL'): continue
            for i,mm in cols.items():
                if isinstance(v[i],(int,float)): res[nombre][(anio,mm)]=int(v[i])
    return res

DIV_KEYS={'ROS':'ROSARIO','CAP':'CAP','COR':'CORDOBA','MDP':'MAR DEL PLATA','NQN':'NEUQUEN','TRW':'TRELEW','TUC':'TUCUMAN'}
def es_div(nombre,cod):
    n=sin_acentos(nombre).upper()
    k=DIV_KEYS[cod]
    return k in n

def mapas(wbS,wbG):
    """empleado->oficina (mayoritaria) y oficina->divisional, desde las hojas de detalle ocultas."""
    emp=collections.defaultdict(collections.Counter); ofdiv={}; ofnom={}
    for wb in (wbS,wbG):
        for ws in wb.worksheets:
            if ws.sheet_state=='visible': continue
            it=ws.iter_rows(values_only=True); h=[str(x).strip() if x else '' for x in next(it)]
            def col(*c):
                for x in c:
                    if x in h: return h.index(x)
            iE=col('Nombre2','NomEmpl','vendedor'); iO=col('Dependencia','NombreDep','Nombre Divi','oficina'); iD=col('Divisional','DIVISIONAL')
            if None in (iE,iO,iD): continue
            for r in it:
                if not r[iE] or not r[iO]: continue
                e=clave_emp(r[iE]); o=clave_of(r[iO])
                emp[e][o]+=1; ofdiv[o]=str(r[iD]); ofnom.setdefault(o,str(r[iO]).strip())
    return {e:c.most_common(1)[0][0] for e,c in emp.items()}, ofdiv, ofnom
