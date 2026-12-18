"""rk_entrega.py <modelo.json> <fichas_dir> <entrega_dir>
Copia los PDF con nombres legibles: 'Ranking <Mes> <Año> - NN <Oficina>.pdf' y '... - Divisional <X> (Gerencia).pdf'."""
import sys, os, json, glob, shutil, re, unicodedata
M=json.load(open(sys.argv[1])); src=sys.argv[2]; dst=sys.argv[3]; os.makedirs(dst,exist_ok=True)
def k(s): return re.sub(r'[^A-Za-z]','',''.join(c for c in unicodedata.normalize('NFD',s) if unicodedata.category(c)!='Mn'))
nombres={k(v['nombre']):v['nombre'] for v in M['oficinas'].values()}
pre=f"Ranking {M['mes_nombre']} {M['anio']}"
for f in sorted(glob.glob(os.path.join(src,'*.pdf'))):
    b=os.path.basename(f)[:-4]
    if b.startswith('00_'): n=f"{pre} - Divisional {M['divisional_nombre']} (Gerencia).pdf"
    else: n=f"{pre} - {b[:2]} {nombres.get(k(b[3:]),b[3:].replace('_',' '))}.pdf"
    shutil.copy(f,os.path.join(dst,n)); print(os.path.join(dst,n))
