"""CSS del sistema de diseño Lumen (https://claude.ai/artifact/PatuoAk98PzxQTrovyS5k4) a partir de la copia de
tokens.json y bundle.css en ../lumen/. Si Lumen cambia, volvé a copiar esos dos archivos."""
import json, os, re
D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','lumen')
T=json.load(open(os.path.join(D,'tokens.json')))
def _val(v,theme='light'):
    return v if isinstance(v,str) else v.get(theme) or next(iter(v.values()))
def css(theme='light'):
    col={t['name']:_val(t['value'],theme) for t in T['color']['tokens']}
    def res(v):
        m=re.fullmatch(r'\{(.+)\}',v); return res(col[m.group(1)]) if m else v
    out=[':root{']
    for n,v in col.items(): out.append(f'--{n}:{res(v)};')
    for fam in ('spacing','radius','shadow'):
        for t in T.get(fam,{}).get('tokens',[]): out.append(f"--{t['name']}:{_val(t['value'],theme)};")
    for k,v in T['type']['families'].items(): out.append(f'--font-{k}:{v};')
    out.append('}')
    for g in T['type']['groups']:
        for s in g['styles']:
            fam=s.get('family',g['family'])
            out.append(f".{s['name']}{{font-family:var(--font-{fam});font-size:{s['fontSize']};line-height:{s['lineHeight']};font-weight:{s['fontWeight']};"+(f"letter-spacing:{s['letterSpacing']};" if s.get('letterSpacing') else '')+'}')
    b=open(os.path.join(D,'bundle.css')).read()
    imports=re.findall(r'@import\s+url\([^)]*\)\s*;',b)   # @import tiene que ir al principio de la hoja
    for i in imports: b=b.replace(i,'')
    return ''.join(imports)+'\n'+''.join(out)+'\n'+b
