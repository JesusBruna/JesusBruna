#!/usr/bin/env python3
"""Ficha por estación: Y-CX (año, 30 días, puestos, canales, tópicos) + capacitación +YPF
con las personas que tienen cursos pendientes.

Uso:
  python3 fichas_estaciones.py <resumen.json> <entrenamiento.json> <carpeta_salida>

Genera, por estación, un PDF y una PNG sueltos (1080x1350, para mandar por WhatsApp) en pdf/ y png/,
y además "Fichas estaciones dd-mm.pdf" con todas juntas. Incluye nombres de empleados (no de clientes): es para uso
interno del gestor y los entrenadores, no para grupos amplios.
"""
import json, sys, subprocess, os, re
from pathlib import Path
from html import escape as e

res = json.load(open(sys.argv[1], encoding="utf-8"))
ent = json.load(open(sys.argv[2], encoding="utf-8"))
out = Path(sys.argv[3]); out.mkdir(parents=True, exist_ok=True)

OBJ = res.get("objetivo", 80)
fd = res["fecha_datos"]
dd = "/".join(fd.split("-")[::-1][:2])
f = lambda x, n=1: (f"{x:.{n}f}").replace(".", ",")
E = res["estaciones"]
N = len(E)


def nombre(n):
    n = n.replace("ACA ", "").title().replace("(E.R)", "(E.R.)").replace("(E.r)", "(E.R.)")
    for a, b in [("Curuzu Cuatia", "Curuzú Cuatiá"), ("Ita Ibate", "Itá Ibaté"), ("Gualeguaychu", "Gualeguaychú"),
                 ("Obera", "Oberá"), ("Saenz", "Sáenz"), ("Juarez", "Juárez"), ("Iguazu", "Iguazú"),
                 ("Colon", "Colón"), ("Paso De Los", "Paso de los"), ("Bernardo De", "Bernardo de")]:
        n = n.replace(a, b)
    return n


def curso(c):
    c = re.sub(r"\s+", " ", c.replace("\xa0", " ")).strip()
    return c[:1] + c[1:].lower() if c.isupper() else c


CSS = """
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:'Lato','Helvetica Neue',Arial,sans-serif;background:#fff;color:#111}
.page{width:1080px;height:1350px;position:relative;overflow:hidden;page-break-after:always;background:#fff}
.bar{position:absolute;left:0;top:0;width:18px;height:100%;background:#17c34d}
.in{padding:56px 64px 0 82px}
.kick{font-size:22px;font-weight:700;letter-spacing:.12em;color:#0c7a2b;text-transform:uppercase}
h1{font-size:58px;font-weight:800;letter-spacing:-.01em;margin:8px 0 4px}
.sub{font-size:22px;color:#5b625d}
.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:16px;margin-top:34px}
.k{background:#f1f3f1;border-radius:16px;padding:20px 20px 18px}
.k .l{font-size:18px;color:#5b625d}
.k .v{font-size:46px;font-weight:800;margin-top:6px;letter-spacing:-.02em}
.k .s{font-size:17px;color:#5b625d;margin-top:4px}
.ok{color:#0c7a2b}.bad{color:#c0392b}.warn{color:#b26a00}
.sec{font-size:19px;font-weight:700;letter-spacing:.1em;color:#0c7a2b;text-transform:uppercase;margin:34px 0 12px}
.two{display:grid;grid-template-columns:1fr 1fr;gap:40px}
.row{display:flex;justify-content:space-between;align-items:baseline;font-size:24px;padding:9px 0;border-bottom:2px solid #e4e8e4}
.row b{font-weight:800}
.row .m{font-size:18px;color:#5b625d;margin-left:8px;font-weight:400}
.cap{margin-top:6px}
.p{display:flex;justify-content:space-between;gap:20px;padding:10px 0;border-bottom:2px solid #e4e8e4}
.p .n{font-size:22px;font-weight:700;min-width:330px}
.p .r{font-size:16px;color:#5b625d;font-weight:400;display:block;margin-top:2px}
.p .c{font-size:19px;text-align:right;line-height:1.35}
.done{font-size:26px;font-weight:700;color:#0c7a2b;padding:16px 0}
.more{font-size:18px;color:#5b625d;padding-top:10px}
.foot{position:absolute;left:82px;right:64px;bottom:34px;font-size:16px;color:#7a817c;display:flex;justify-content:space-between}
"""

orden = sorted(E.items(), key=lambda kv: -kv[1]["ycx_acum"])
paginas = []
for pos, (ap, m) in enumerate(orden, 1):
    t = ent["estaciones"].get(ap, {})
    a, d30, ant = m["ycx_acum"], m["ycx_30d"], m.get("ycx_30d_anterior")
    sin30 = m.get("comentarios_30d", 0) == 0
    if sin30 or ant is None:
        tend = "sin comentarios en 30 días" if sin30 else ""
    else:
        dif = d30 - ant
        tend = ("▲ " if dif >= 3 else "▼ " if dif <= -3 else "= ") + f"vs {f(ant)}% el período anterior"
    falta = m.get("faltan_positivos_80", 0)
    cap = t.get("pct")
    capc = "ok" if (cap or 0) >= 100 else ("warn" if (cap or 0) >= 90 else "bad")

    canales = "".join(
        f'<div class="row"><span>{ {"GOOGLE": "Google", "APP": "App YPF", "NPS": "NPS", "QR": "QR"}.get(k, k)}'
        f'<span class="m">{c["comentarios"]} coment.</span></span>'
        f'<b class="{"ok" if c["ycx"] >= OBJ else "bad"}">{f(c["ycx"])}%</b></div>'
        for k, c in m.get("canales", {}).items() if c.get("comentarios"))
    tops = sorted(m.get("topicos_neg_acum", {}).items(), key=lambda kv: -kv[1])[:4]
    topicos = "".join(f'<div class="row"><span>{e(k)}</span><b>{v}</b></div>' for k, v in tops) \
        or '<div class="row"><span>Sin negativos en el año</span><b class="ok">0</b></div>'

    det = t.get("detalle", [])
    MAXP = 8
    if not det:
        personas = '<div class="done">✔ Cursada completa: todo el equipo al día.</div>'
    else:
        personas = "".join(
            f'<div class="p"><div class="n">{e(p["nombre"].title())}<span class="r">{e(p["rol"].capitalize())}</span></div>'
            f'<div class="c">{"<br>".join(e(curso(c)) for c in p["cursos"])}</div></div>' for p in det[:MAXP])
        if len(det) > MAXP:
            resto = det[MAXP:]
            personas += f'<div class="more">y {len(resto)} persona(s) más con {sum(len(p["cursos"]) for p in resto)} curso(s).</div>'

    capsub = (f'{t.get("completos", 0)} de {t.get("asignados", 0)} cursos'
              + (f' · faltan {t["pend_cursos"]}' if t.get("pend_cursos") else ""))
    paginas.append(f"""
<div class="page"><div class="bar"></div><div class="in">
<div class="kick">Experiencia del Cliente y Capacitación +YPF</div>
<h1>{e(nombre(m["nombre"]))}</h1>
<div class="sub">APIES {ap} · Divisional Rosario · datos al {dd}</div>
<div class="kpis">
 <div class="k"><div class="l">Y-CX del año</div><div class="v {"ok" if a >= OBJ else "bad"}">{f(a)}%</div>
  <div class="s">{"en objetivo" if a >= OBJ else f"faltan {falta} positivos para el 80%"}</div></div>
 <div class="k"><div class="l">Últimos 30 días</div><div class="v {"ok" if d30 >= OBJ else "bad"}">{"–" if sin30 else f(d30) + "%"}</div>
  <div class="s">{e(tend)}</div></div>
 <div class="k"><div class="l">Puesto</div><div class="v">{pos}° <span style="font-size:24px;color:#5b625d;font-weight:400">de {N}</span></div>
  <div class="s">en la red: {m.get("ranking_red", "–")}° de {m.get("ranking_total", 141)}</div></div>
 <div class="k"><div class="l">Cursada +YPF</div><div class="v {capc}">{"–" if cap is None else f(cap) + "%"}</div>
  <div class="s">{capsub}</div></div>
</div>
<div class="two">
 <div><div class="sec">Y-CX por canal (año)</div>{canales}</div>
 <div><div class="sec">Negativos por tema (año)</div>{topicos}</div>
</div>
<div class="sec">Cursos pendientes por persona</div>
<div class="cap">{personas}</div>
</div>
<div class="foot"><span>{m.get("comentarios", 0)} comentarios en el año · {m.get("negativos", 0)} negativos</span><span>Gestión de Calidad · Jesús Bruna</span></div>
</div>""")

fecha_arch = "-".join(fd.split("-")[::-1][:2])
html = out / "fichas.html"
html.write_text(f'<!doctype html><html lang="es"><head><meta charset="utf-8"><style>{CSS}</style></head>'
                f'<body>{"".join(paginas)}</body></html>', encoding="utf-8")
nombres = [nombre(m["nombre"]) for _, m in orden]
# una HTML por estación, para sacar un PDF y una PNG sueltos de cada una
hdir = out / "html"; hdir.mkdir(exist_ok=True)
items = []
for i, (pg, nm) in enumerate(zip(paginas, nombres), 1):
    base = f"{i:02d} Ficha {nm} {fecha_arch}"
    h = hdir / f"{i:02d}.html"
    h.write_text(f'<!doctype html><html lang="es"><head><meta charset="utf-8"><style>{CSS}</style></head>'
                 f'<body>{pg}</body></html>', encoding="utf-8")
    items.append([str(h.resolve()), base])
js = r"""
const {chromium}=require('playwright');(async()=>{
const [html,pdfdir,pngdir,pdf,items]=[process.argv[1],process.argv[2],process.argv[3],process.argv[4],JSON.parse(process.argv[5])];
const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1350},deviceScaleFactor:2});
const opt={width:'1080px',height:'1350px',printBackground:true,margin:{top:0,bottom:0,left:0,right:0}};
for(const [h,base] of items){await p.goto('file://'+h);await p.waitForTimeout(150);
  await p.pdf({...opt,path:pdfdir+'/'+base+'.pdf'});
  await p.screenshot({path:pngdir+'/'+base+'.png'});}
await p.goto('file://'+html);await p.waitForTimeout(300);await p.pdf({...opt,path:pdf});
await b.close();})();
"""
pdf_dir = out / "pdf"; pdf_dir.mkdir(exist_ok=True)
png_dir = out / "png"; png_dir.mkdir(exist_ok=True)
pdf = out / f"Fichas estaciones {fecha_arch}.pdf"
env = dict(os.environ, NODE_PATH=subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip())
subprocess.run(["node", "-e", js, str(html.resolve()), str(pdf_dir.resolve()), str(png_dir.resolve()), str(pdf.resolve()),
                json.dumps(items)], check=True, env=env)
print(pdf)
print(pdf_dir, png_dir, len(nombres), "fichas")
