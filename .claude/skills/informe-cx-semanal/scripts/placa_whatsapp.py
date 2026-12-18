#!/usr/bin/env python3
"""Placa para WhatsApp (grupo de entrenadores) con la info de cada estación de la divisional.

Uso:
  python3 placa_whatsapp.py <resumen.json> <entrenamiento.json> <carpeta_salida> [--regiones regiones.json]

Genera placa.html y "Placa CX Divisional Rosario dd-mm.png/.jpg" (1080 px de ancho).
Sin nombres de empleados ni datos de clientes: solo números por estación.
"""
import json, sys, subprocess, os
from pathlib import Path
from html import escape as e

res = json.load(open(sys.argv[1], encoding="utf-8"))
ent = json.load(open(sys.argv[2], encoding="utf-8"))
out = Path(sys.argv[3]); out.mkdir(parents=True, exist_ok=True)
rg = None
if "--regiones" in sys.argv:
    rg = json.load(open(sys.argv[sys.argv.index("--regiones") + 1], encoding="utf-8"))

OBJ = res.get("objetivo", 80)
fd = res["fecha_datos"]  # AAAA-MM-DD
dd = "/".join(fd.split("-")[::-1][:2])
f = lambda x, n=1: (f"{x:.{n}f}").replace(".", ",")


def nombre(n):
    n = n.replace("ACA ", "").title().replace("(E.R)", "(E.R.)").replace("(E.r)", "(E.R.)")
    for a, b in [("Curuzu Cuatia", "Curuzú Cuatiá"), ("Ita Ibate", "Itá Ibaté"), ("Gualeguaychu", "Gualeguaychú"),
                 ("Obera", "Oberá"), ("Peña", "Peña"), ("Saenz", "Sáenz"), ("Juarez", "Juárez"), ("Iguazu", "Iguazú"),
                 ("Colon", "Colón"), ("Paso De Los", "Paso de los"), ("Bernardo De", "Bernardo de")]:
        n = n.replace(a, b)
    return n


E = res["estaciones"]
filas = []
for i, (ap, m) in enumerate(sorted(E.items(), key=lambda kv: -kv[1]["ycx_acum"]), 1):
    t = ent["estaciones"].get(ap, {})
    a, d30, ant = m["ycx_acum"], m["ycx_30d"], m.get("ycx_30d_anterior")
    if ant is None or m.get("comentarios_30d", 0) == 0:
        flecha = ""
    elif d30 - ant >= 3:
        flecha = '<span class="up">▲</span>'
    elif ant - d30 >= 3:
        flecha = '<span class="dn">▼</span>'
    else:
        flecha = '<span class="eq">=</span>'
    cap = t.get("pct")
    filas.append(
        f'<tr><td class="pos">{i}</td><td class="est">{e(nombre(m["nombre"]))}</td>'
        f'<td class="n {"ok" if a >= OBJ else "bad"}">{f(a)}%</td>'
        f'<td class="n">{f(d30)}% {flecha}</td>'
        f'<td class="n muted">{m.get("ranking_red", "")}</td>'
        f'<td class="n {"ok" if (cap or 0) >= 100 else ("warn" if (cap or 0) >= 90 else "bad")}">{"" if cap is None else f(cap)+"%"}</td></tr>')

R, RED = res["region"], res["red"]
en_obj = sum(1 for m in E.values() if m["ycx_acum"] >= OBJ)
cap_reg = ent["region"]["pct"]
cap_red = ent["red"]["pct"]
puesto_div = ""
if rg:
    divs = rg["divisionales"]
    for k, x in enumerate(divs, 1):
        if x["divisional"].upper() == "ROSARIO":
            puesto_div = f"{k}.º de {len(divs)} divisionales"

HTML = f"""<!doctype html><html lang="es"><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;800&display=swap" rel="stylesheet">
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{width:1080px;background:#f3f6fa;font-family:Inter,Arial,sans-serif;color:#13233a}}
.top{{background:#0b4f9c;color:#fff;padding:40px 48px 32px}}
.top h1{{font-size:44px;font-weight:800;letter-spacing:-.5px}}
.top p{{font-size:24px;opacity:.9;margin-top:6px}}
.kpis{{display:grid;grid-template-columns:repeat(4,1fr);gap:16px;padding:28px 48px 8px}}
.k{{background:#fff;border-radius:16px;padding:18px 20px;box-shadow:0 1px 3px rgba(0,0,0,.08)}}
.k b{{display:block;font-size:40px;font-weight:800;color:#0b4f9c}}
.k span{{font-size:18px;color:#5a6b80;line-height:1.3;display:block;margin-top:4px}}
table{{width:calc(100% - 96px);margin:20px 48px 0;border-collapse:collapse;background:#fff;border-radius:16px;overflow:hidden;box-shadow:0 1px 3px rgba(0,0,0,.08)}}
th{{background:#e6eef8;font-size:17px;text-align:right;padding:12px 14px;color:#33465e;font-weight:600}}
th.l{{text-align:left}}
td{{font-size:22px;padding:9px 14px;border-top:1px solid #edf1f6}}
td.n{{text-align:right;white-space:nowrap}}
td.pos{{color:#8a99ab;width:40px;text-align:right}}
td.est{{font-weight:600}}
.ok{{color:#13803a;font-weight:700}} .bad{{color:#c62828;font-weight:700}} .warn{{color:#b26a00;font-weight:700}}
.muted{{color:#6b7a8c}}
.up{{color:#13803a;font-size:16px}} .dn{{color:#c62828;font-size:16px}} .eq{{color:#8a99ab;font-size:16px}}
.foot{{padding:20px 48px 36px;font-size:18px;color:#5a6b80;line-height:1.45}}
.foot b{{color:#13233a}}
</style></head><body>
<div class="top"><h1>Experiencia del Cliente y Capacitación +YPF</h1>
<p>Divisional Rosario · 25 estaciones · datos al {dd}</p></div>
<div class="kpis">
<div class="k"><b>{f(R["ycx_acum"])}%</b><span>Y-CX acumulado<br>Red ACA {f(RED["ycx_acum"])}%</span></div>
<div class="k"><b>{f(R["ycx_30d"])}%</b><span>Y-CX últimos 30 días<br>Red ACA {f(RED["ycx_30d"])}%</span></div>
<div class="k"><b>{en_obj} de {len(E)}</b><span>estaciones en el<br>objetivo del {OBJ}%</span></div>
<div class="k"><b>{f(cap_reg)}%</b><span>cursada +YPF<br>Red ACA {f(cap_red)}%</span></div>
</div>
<table><tr><th></th><th class="l">Estación</th><th>Y-CX año</th><th>Últimos 30 días</th><th>Puesto país</th><th>Cursada +YPF</th></tr>
{''.join(filas)}</table>
<div class="foot"><b>Objetivo YPF: {OBJ}% de Y-CX.</b> Y-CX verde: en objetivo · rojo: debajo. Cursada: verde 100%, naranja 90% o más, rojo menos de 90%. ▲▼ = subió o bajó 3 puntos o más contra el mes anterior.
Puesto país: ranking YPF de las {next(iter(E.values())).get("ranking_total", 141)} estaciones ACA{(" · Rosario es " + puesto_div) if puesto_div else ""}.<br>
<b>Pidamos a cada cliente conforme que califique la carga en la App YPF.</b></div>
</body></html>"""

(out / "placa.html").write_text(HTML, encoding="utf-8")
base = out / f"Placa CX Divisional Rosario {dd.replace('/', '-')}"
js = f"""
const {{chromium}} = require('playwright');
(async () => {{
  const b = await chromium.launch(); const p = await b.newPage({{viewport:{{width:1080,height:800}}, deviceScaleFactor:1}});
  await p.goto('file://{(out / "placa.html").resolve()}'); await p.waitForTimeout(800);
  await p.screenshot({{path:'{base}.png', fullPage:true}});
  await p.screenshot({{path:'{base}.jpg', fullPage:true, type:'jpeg', quality:90}});
  await b.close();
}})();"""
subprocess.run(["node", "-e", js], check=True, env={**os.environ, "NODE_PATH": subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()})
print("OK ->", base.with_suffix(".jpg"))
