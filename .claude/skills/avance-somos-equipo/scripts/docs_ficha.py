#!/usr/bin/env python3
"""Arma los documentos de la ficha (dashboard) a partir de los CSV ya subidos con upload_asset.

Uso:
  python3 docs_ficha.py <carpeta_salida_de_analizar> <carpeta_docs> \
      --estaciones /_blob/... --mensual /_blob/... --divisionales /_blob/... --corte /_blob/...

Escribe en <carpeta_docs> (que debe estar dentro del directorio de trabajo, no en /tmp):
  meta.json, ds_estaciones.json, ds_mensual.json, ds_divisionales.json, ds_corte.json, index.json
Cada uno es el documento a escribir con db_write_files (op set):
  dash/meta, datasets/estaciones, datasets/mensual, datasets/divisionales, datasets/corte, files/index.html
"""
import argparse, csv, datetime, json, os
AQUI = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser()
ap.add_argument('analisis'); ap.add_argument('docs')
for k in ('estaciones', 'mensual', 'divisionales', 'corte'): ap.add_argument('--' + k, required=True)
a = ap.parse_args()
os.makedirs(a.docs, exist_ok=True)
c = next(csv.DictReader(open(os.path.join(a.analisis, 'corte.csv'))))
fuente = f'Excel «SOMOS EQUIPO IV – Informe concesionarios» al {c["fecha_corte"]}, enviado por Gestión Operativa.'
up = {'at': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), 'by': 'Claude, desde el mail de Somos Equipo IV'}
ds = {
    'estaciones': ('Estaciones con meta', f'Meta del mes, altas del mes y de los 6 meses previos de cada estación de la Divisional {c["divisional"]} con meta, hojas Metas y Base. '),
    'mensual': ('Altas por mes: divisional y país', f'Altas mensuales de concesionarios de la Divisional {c["divisional"]} y del total país, hoja Base. '),
    'divisionales': ('Altas por divisional', 'Altas del mes y acumulado del año de cada divisional, hoja Base. '),
    'corte': ('Fecha de corte', 'Divisional, día de corte y días del mes, meses previos, altas sin meta y empleados, según el mismo Excel. '),
}
def w(name, obj): json.dump(obj, open(os.path.join(a.docs, name), 'w'), ensure_ascii=False)
w('meta.json', {'title': f'Somos Equipo IV · Divisional {c["divisional"]}', 'lang': 'es'})
for k, (t, d) in ds.items():
    w(f'ds_{k}.json', {'title': t, 'description': d + fuente, 'updated': up, 'fixed': True,
                       'source': {'kind': 'file', 'url': getattr(a, k), 'name': f'{k}.csv', 'format': 'csv'}})
w('index.json', {'text': open(os.path.join(AQUI, '..', 'ficha', 'index.html')).read()})
print('Documentos listos en', a.docs)
