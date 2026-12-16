#!/usr/bin/env python3
"""Genera la ficha PNG de cada estación con meta de una divisional.

Uso: python3 fichas_estaciones.py <concesionarios.xlsx> <carpeta_png> --dia 15 [--cierre] [--divisional ROS]
Escribe <carpeta_png>/<NN>_<Estacion>.jpg (ordenadas por % de avance) y lista.json.
"""
import argparse, json, os, re, subprocess, sys, unicodedata
import openpyxl
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from analizar import lindo
ap = argparse.ArgumentParser(); ap.add_argument('xlsx'); ap.add_argument('out')
ap.add_argument('--dia', type=int); ap.add_argument('--cierre', action='store_true'); ap.add_argument('--divisional', default='ROS')
a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
ws = openpyxl.load_workbook(a.xlsx, read_only=True, data_only=True)['Metas']
ccs = [(r[1], lindo(r[2])) for r in ws.iter_rows(min_row=4, values_only=True) if r[0] == a.divisional.upper() and r[1]]
slug = lambda s: re.sub(r'[^A-Za-z0-9]+', '_', unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode()).strip('_')
pares, lista = [], []
for cc, nom in ccs:
    h = os.path.join(a.out, f'{cc}.html')
    cmd = [sys.executable, '-I', os.path.join(AQUI, 'ficha_estacion.py'), a.xlsx, h, '--cc', str(cc), '--divisional', a.divisional]
    cmd += ['--cierre'] if a.cierre else ['--dia', str(a.dia)]
    _, act, meta, puesto = subprocess.run(cmd, capture_output=True, text=True, check=True).stdout.strip().rsplit(' ', 3)
    lista.append(dict(cc=cc, estacion=nom, actual=int(act), meta=int(meta), puesto=int(puesto), html=h))
lista.sort(key=lambda e: e['puesto'])
for e in lista:
    e['png'] = os.path.join(a.out, f'{e["puesto"]:02d}_{slug(e["estacion"])}.jpg'); pares += [e['html'], e['png']]
subprocess.run(['node', os.path.join(AQUI, 'render_png.js')] + pares, check=True)
json.dump(lista, open(os.path.join(a.out, 'lista.json'), 'w'), ensure_ascii=False, indent=1)
print(len(lista), 'fichas en', a.out)
