#!/usr/bin/env python3
"""Ranking de Y-CX por región (gestor de calidad) y por divisional de toda la red ACA.

Uso:
  python3 ranking_regiones.py <Comentarios CX red ACA.xlsx> <salida.json>

Lee references/gestores.csv (apies, cr, divisional, gestor, estacion) y la base de comentarios de YPF.
Calcula, para cada gestor y cada divisional: Y-CX acumulado, Y-CX últimos 30 días, comentarios y
estaciones con 80% o más. Agrega una fila "Región Bruna (Bruna + Cortés)" con las 25 estaciones de
references/estaciones.json. Avisa si hay APIES con comentarios que no están en gestores.csv.
"""
import json, sys
from pathlib import Path
import pandas as pd

AQUI = Path(__file__).resolve().parent
REF = AQUI.parent / "references"
OBJ = json.load(open(REF / "estaciones.json", encoding="utf-8")).get("objetivo_ycx", 80)
MIAS = {int(k) for k in json.load(open(REF / "estaciones.json", encoding="utf-8"))["estaciones"]}


def ycx(s):
    return round(((s == "positivo").sum() - (s == "negativo").sum()) / len(s) * 100, 2) if len(s) else None


def grupo(d, est, fin):
    s30 = d[d.Fecha > fin - pd.Timedelta(days=30)].Sentimiento
    por_est = d.groupby("Apies").Sentimiento.apply(ycx)
    return {"estaciones": int(len(est)), "ycx_acum": ycx(d.Sentimiento), "ycx_30d": ycx(s30),
            "comentarios": int(len(d)), "en_objetivo": int((por_est >= OBJ).sum())}


def main():
    xlsx, salida = sys.argv[1], sys.argv[2]
    g = pd.read_csv(REF / "gestores.csv", dtype={"apies": int})
    df = pd.read_excel(xlsx, sheet_name="DatosCX", usecols=["Apies", "Fecha", "Sentimiento"])
    df["Fecha"] = pd.to_datetime(df.Fecha)
    df["Sentimiento"] = df.Sentimiento.str.lower().str.strip()
    fin = df.Fecha.max()
    sin = sorted(set(df.Apies) - set(g.apies))
    d = df.merge(g, left_on="Apies", right_on="apies", how="inner")
    gest = []
    for k, x in d.groupby("gestor"):
        e = g[g.gestor == k]
        gest.append({"gestor": k, "divisional": e.divisional.mode()[0], **grupo(x, e, fin)})
    e = g[g.apies.isin(MIAS)]
    gest.append({"gestor": "Región Bruna (Bruna + Cortés)", "divisional": "ROSARIO", "combinada": True,
                 **grupo(d[d.Apies.isin(MIAS)], e, fin)})
    gest.sort(key=lambda r: -(r["ycx_acum"] or 0))
    divs = []
    for k, x in d.groupby("divisional"):
        divs.append({"divisional": k, **grupo(x, g[g.divisional == k], fin)})
    divs.sort(key=lambda r: -(r["ycx_acum"] or 0))
    res = {"fecha_datos": fin.strftime("%Y-%m-%d"), "red": grupo(df, g, fin), "gestores": gest,
           "divisionales": divs, "apies_sin_gestor": [int(a) for a in sin]}
    json.dump(res, open(salida, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    p = 0
    for r in gest:
        if not r.get("combinada"):
            p += 1
        print(f"{'' if r.get('combinada') else p:>2} {r['gestor']:<32} {r['divisional']:<9} {r['estaciones']:>3} "
              f"{r['ycx_acum']:6.2f} 30d {r['ycx_30d']:6.2f} obj {r['en_objetivo']}")
    for r in divs:
        print(f"   {r['divisional']:<9} {r['estaciones']:>3} {r['ycx_acum']:6.2f} 30d {r['ycx_30d']:6.2f}")
    print("Red", res["red"]["ycx_acum"], "| APIES sin gestor:", sin or "ninguno")


if __name__ == "__main__":
    main()
