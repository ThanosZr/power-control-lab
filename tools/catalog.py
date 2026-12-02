"""Generate the catalogue that describes everything (ROADMAP §104 step 1, §102 foundation 1), and the list of parts of
pcl.compose (step 2), from the code:

    python tools/catalog.py            # write web/studio/catalog.json and pcl/partlist.py
    python tools/catalog.py --check    # exit 1 if either is out of date, or if the texts miss or name something (CI)

What comes from where:
  * parts: web/studio/parts.js (name, group, pins and their kind, parameters with label, unit, kind, default, options,
    whether it has an explanation), the tutorials that use each part, and the sentence, English name and words of
    web/studio/catalog_text.js (hand-written);
  * tutorials: web/studio/tutorials.js (title, group, first sentence of the description, options, the parts of the
    default build, and the tasks as the steps of «Δείξε μου», with the parts each task names);
  * cards, panes and windows: the Panels.register calls of web/studio/app.js, with the sentences of catalog_text.js;
  * buttons and fields: web/index.html (every button, list, field and fold with an id, by its tooltip or its text, and
    the card it is in);
  * sections: the «## » headings of docs/GUIDE.md (with the first sentence) and of docs/THEORY.md.
Every entry: id, kind, title, en, text (one sentence), keys {el, en}, open (what «Άνοιγμα» does), show (the steps of
«Δείξε μου»). The checks (also with --check): every visible part and every panel has its sentence; the texts name only
parts and panels that exist; a name written as `x` in the sentence of a part is a parameter or a pin of that part.
"""
import json
import re
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_JSON = ROOT / 'web' / 'studio' / 'catalog.json'
OUT_PY = ROOT / 'pcl' / 'partlist.py'

NODE = r"""
global.window=globalThis;const W='./web/studio/';
global.Expr=require(W+'expr.js');global.Parts=require(W+'parts.js');global.NetLib=require(W+'netlib.js');require(W+'tutorials.js');
const P=global.Parts,T=window.Tutorials,X=require(W+'catalog_text.js');
const plain=v=>(typeof v==='number'&&Number.isFinite(v))||typeof v==='string'||typeof v==='boolean'?v:null;
const parts={};
for(const [k,d] of Object.entries(P.PARTS)){const c={type:k,params:{}},pins={};
 for(const n of Object.keys(P.elPins(c)))pins[n]='el';for(const [n,s] of Object.entries(P.sigPins(c)))pins[n]=s.dir;
 const m=d.value?String(d.value).match(/^\(?p\)?\s*=>\s*p\.(\w+)$/):null;
 parts[k]={name:d.name,group:d.group||'',hidden:!!d.hidden,prefix:d.prefix||k,pins,main:m?m[1]:null,
  params:(d.params||[]).map(q=>({k:q.k,label:q.label||q.k,type:q.type,unit:q.unit||'',def:plain(q.def),
   ...(q.options?{options:q.options.map(o=>String(Array.isArray(o)?o[0]:o))}:{}),...(q.hint?{hint:true}:{})}))};}
const tuts=T.list.map(t=>{const o={};for(const op of t.options)o[op.k]=op.def;let comps=[];
 try{const pr=t.build(o);comps=(pr.components||[]).filter(c=>c.type!=='JUNC').map(c=>[c.id,c.type]);}catch(e){comps=null;}
 return {id:t.id,group:t.group||'',title:t.title,desc:String(t.desc||''),tasks:(t.tasks||[]).map(String),
  options:t.options.map(op=>({k:op.k,label:op.label,def:op.def,values:(op.options||[]).map(c=>String(Array.isArray(c)?c[0]:c))})),comps};});
process.stdout.write(JSON.stringify({parts,tuts,texts:X}));
"""


def node_data():
    r = subprocess.run(['node', '-e', NODE], cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
    if r.returncode:
        raise SystemExit('catalog.py: ' + (r.stderr.strip() or 'node failed'))
    return json.loads(r.stdout)


# ---------------------------------------------------------------- words
STOP = set('και η ο οι το τα τη της την τον των του τους τις στο στη στην στον στα σε για με από ως ή ένα μια ενός μιας'
           ' the a an of and or to in on with for by as'.split())


def words(*texts):
    out = []
    for t in texts:
        for w in re.findall(r'[\w′″+-]+', str(t or '').lower()):
            w = w.strip('-')
            if len(w) > 2 and w not in STOP and w not in out and not w.isdigit() and w != 'roadmap':
                out.append(w)
    return out


def split_lang(ws):
    el = [w for w in ws if re.search(r'[α-ωά-ώ]', w)]
    return el, [w for w in ws if w not in el]


def first_sentence(text):
    t = re.sub(r'\s+', ' ', re.sub(r'[*`]', '', text or '')).strip()
    for s in re.split(r'(?<=[.;·!])\s+(?=[Α-ΩA-Z«(])', t):
        s = s.strip()
        if s and not s.startswith('ROADMAP'):
            return s
    return ''


# ---------------------------------------------------------------- the page
def panels():
    src = (ROOT / 'web' / 'studio' / 'app.js').read_text(encoding='utf-8')
    out = []
    for m in re.finditer(r"\['([a-z]+)','([^']+)','(#[\w-]+)'", src):
        out.append({'id': m.group(1), 'title': m.group(2), 'sel': m.group(3), 'group': 'card'})
    for m in re.finditer(r"register\(\{id:'([\w-]+)',title:'([^']+)'(.*?)\}\)", src, re.S):
        g = re.search(r"group:'(\w+)'", m.group(3))
        sel = re.search(r"sel:'([^']+)'", m.group(3))
        out.append({'id': m.group(1), 'title': m.group(2), 'sel': sel.group(1) if sel else '', 'group': g.group(1) if g else 'window'})
    seen, uniq = set(), []
    for p in out:
        if p['id'] not in seen:
            seen.add(p['id'])
            uniq.append(p)
    return uniq


class _Controls(HTMLParser):
    TAGS = ('button', 'select', 'input', 'details', 'textarea')
    VOID = {'input', 'br', 'img', 'hr', 'meta', 'link', 'source', 'wbr', 'area', 'col', 'embed', 'param', 'track'}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows, self.stack, self.open = [], [], []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag not in self.VOID:
            self.stack.append((tag, a.get('id')))
        if tag == 'summary' and self.stack:
            for row in reversed(self.open):
                if row['tag'] == 'details' and not row['text']:
                    row['summary'] = True
                    break
        if a.get('id') and tag in self.TAGS:
            row = {'tag': tag, 'id': a['id'], 'tip': a.get('title') or a.get('aria-label') or '', 'text': '', 'hidden': 'hidden' in a,
                   'in': [i for _, i in self.stack[:-1] if i]}
            self.rows.append(row)
            if tag not in self.VOID:
                self.open.append(row)

    def handle_endtag(self, tag):
        if tag in self.VOID:
            return
        while self.stack:
            t, i = self.stack.pop()
            if t == tag:
                break
        if self.open and self.open[-1]['tag'] == tag and tag != 'details':
            self.open.pop()
        elif tag == 'details':
            for k in range(len(self.open) - 1, -1, -1):
                if self.open[k]['tag'] == 'details':
                    self.open.pop(k)
                    break

    def handle_data(self, data):
        for row in self.open:
            if row['tag'] == 'details' and not row.get('summary'):
                continue
            if row['tag'] == 'details' and len(row['text']) > 60:
                continue
            if row['tag'] in ('button', 'details'):
                row['text'] = (row['text'] + ' ' + data).strip()


def controls(pans):
    h = _Controls()
    h.feed((ROOT / 'web' / 'index.html').read_text(encoding='utf-8'))
    by_sel = {p['sel'].lstrip('#'): p['id'] for p in pans if p['sel'].startswith('#')}
    out = []
    for r in h.rows:
        label = re.sub(r'\s+', ' ', r['text']).strip()
        tip = re.sub(r'\s+', ' ', r['tip']).strip()
        if not (label or tip):
            continue
        panel = next((by_sel[i] for i in reversed(r['in']) if i in by_sel), '')
        out.append({'id': r['id'], 'tag': r['tag'], 'label': label[:80], 'tip': tip, 'panel': panel})
    return out


# ---------------------------------------------------------------- the documents
def sections(path, prefix, with_text):
    lines = path.read_text(encoding='utf-8').split('\n')
    out = []
    for i, ln in enumerate(lines):
        m = re.match(r'^## (\S+?)\.? (.+)$', ln)
        if not m:
            continue
        num, title = m.group(1).rstrip('.'), m.group(2).strip()
        text = ''
        if with_text:
            para = []
            for nx in lines[i + 1:]:
                if nx.startswith('#'):
                    break
                if not nx.strip():
                    if para:
                        break
                    continue
                para.append(nx.strip())
            text = first_sentence(' '.join(para))
        out.append({'num': num, 'title': title, 'text': text, 'line': i + 1, 'doc': prefix})
    return out


# ---------------------------------------------------------------- the catalogue
def build():
    D = node_data()
    parts, tuts, texts = D['parts'], D['tuts'], D['texts']
    pans = panels()
    errors = []
    visible = [k for k, p in parts.items() if not p['hidden']]
    for k in visible:
        if k not in texts['PARTS']:
            errors.append(f'catalog_text.js: λείπει η πρόταση του στοιχείου {k} ({parts[k]["name"]})')
    for k in texts['PARTS']:
        if k not in parts or parts[k]['hidden']:
            errors.append(f'catalog_text.js: δεν υπάρχει ορατό στοιχείο {k}')
            continue
        names = {q['k'] for q in parts[k]['params']} | set(parts[k]['pins'])
        for x in re.findall(r'`([^`]+)`', texts['PARTS'][k][1]):
            if x not in names:
                errors.append(f'catalog_text.js: το {k} δεν έχει παράμετρο ή ακροδέκτη «{x}»')
    pids = [p['id'] for p in pans]
    for k, m in texts.get('MAIN', {}).items():
        if k not in parts or m not in {q['k'] for q in parts[k]['params']} or parts[k]['main']:
            errors.append(f'catalog_text.js: MAIN: το {k} δεν έχει παράμετρο «{m}», ή έχει ήδη κύρια από το parts.js')
    for p in pids:
        if p not in texts['PANELS']:
            errors.append(f'catalog_text.js: λείπει η πρόταση της κάρτας ή του παραθύρου «{p}»')
    for p in texts['PANELS']:
        if p not in pids:
            errors.append(f'catalog_text.js: δεν υπάρχει κάρτα ή παράθυρο «{p}»')

    used = {}
    for t in tuts:
        for _, ty in t['comps'] or []:
            used.setdefault(ty, [])
            if t['id'] not in used[ty]:
                used[ty].append(t['id'])
    entries = []
    for k in visible:
        p, tx = parts[k], texts['PARTS'].get(k, ['', '', ''])
        el, en = split_lang(words(p['name'], p['group'], tx[0], tx[2]))
        entries.append({'id': 'part:' + k, 'kind': 'part', 'title': p['name'], 'en': tx[0], 'text': tx[1],
                        'keys': {'el': el, 'en': [k.lower()] + [w for w in en if w != k.lower()]},
                        'open': {'part': k}, 'show': [{'part': k}],
                        'type': k, 'group': p['group'], 'pins': p['pins'], 'main': p['main'], 'params': p['params'],
                        'tutorials': used.get(k, [])})
    en_name = {k: texts['PARTS'][k][0] for k in texts['PARTS']}
    for t in tuts:
        ids = [c[0] for c in t['comps'] or []]
        types = sorted({c[1] for c in t['comps'] or []} - {'GND', 'NOTE'})
        steps = []
        for task in t['tasks']:
            named = [i for i in ids if re.search(r'(?<![\w/])' + re.escape(i) + r'(?![\w])', task)]
            steps.append({'text': task, 'comps': named})
        el, en = split_lang(words(t['title'], t['group'], *[en_name.get(x, '') for x in types]))
        en = [w for w in en if w not in ('source', 'battery', 'element', 'single', 'phase', 'three')]
        entries.append({'id': 'tut:' + t['id'], 'kind': 'tutorial', 'title': t['title'], 'en': '', 'text': first_sentence(t['desc']),
                        'keys': {'el': el, 'en': en + [x.lower() for x in types if len(x) > 2 and x.lower() not in en]},
                        'open': {'tutorial': t['id']}, 'show': steps, 'group': t['group'], 'parts': types,
                        'options': t['options']})
    for p in pans:
        tx = texts['PANELS'].get(p['id'], ['', '', ''])
        el, en = split_lang(words(p['title'], tx[0], tx[2]))
        entries.append({'id': 'panel:' + p['id'], 'kind': 'panel', 'title': p['title'], 'en': tx[0], 'text': tx[1],
                        'keys': {'el': el, 'en': en}, 'open': {'panel': p['id']},
                        'show': [{'target': p['sel'], 'text': tx[1]}] if p['sel'] else [], 'group': p['group']})
    for c in controls(pans):
        title = c['label'] if re.search(r'[^\W\d_]{2}', c['label']) else (c['tip'] or c['label'])
        el, en = split_lang(words(c['label'], c['tip']))
        entries.append({'id': 'ui:' + c['id'], 'kind': 'control', 'title': title, 'en': '', 'text': c['tip'] if c['label'] else '',
                        'keys': {'el': el, 'en': en}, 'open': {'focus': '#' + c['id'], 'panel': c['panel']},
                        'show': [{'target': '#' + c['id'], 'text': c['tip'] or c['label'], 'panel': c['panel']}],
                        'tag': c['tag'], 'panel': c['panel']})
    for s in sections(ROOT / 'docs' / 'GUIDE.md', 'GUIDE', True):
        el, en = split_lang(words(s['title']))
        entries.append({'id': 'guide:' + s['num'], 'kind': 'guide', 'title': f'GUIDE §{s["num"]}. {s["title"]}', 'en': '', 'text': s['text'],
                        'keys': {'el': el, 'en': en}, 'open': {'doc': 'GUIDE', 'section': s['num'], 'line': s['line']}, 'show': []})
    for s in sections(ROOT / 'docs' / 'THEORY.md', 'THEORY', False):
        el, en = split_lang(words(s['title']))
        entries.append({'id': 'theory:' + s['num'], 'kind': 'theory', 'title': f'THEORY §{s["num"]}. {s["title"]}', 'en': '', 'text': '',
                        'keys': {'el': el, 'en': en}, 'open': {'doc': 'THEORY', 'section': s['num'], 'line': s['line']}, 'show': []})
    kinds = {}
    for e in entries:
        kinds[e['kind']] = kinds.get(e['kind'], 0) + 1

    rows = []
    for k in visible:
        tx = texts['PARTS'].get(k, ['', '', ''])
        main = parts[k]['main'] or texts.get('MAIN', {}).get(k)
        unit = next((q['unit'] for q in parts[k]['params'] if q['k'] == main), '') if main else ''
        rows.append(f'    {k!r}: ({parts[k]["name"]!r}, {tx[0]!r}, {parts[k]["group"]!r}, {main!r}, {unit!r}),')
    py = ('"""The parts that pcl.compose makes (5.1.8, ROADMAP §104 step 2): type → (name, English name, group, main parameter,\n'
          'its unit). The main parameter is the one a constructor takes without its name: R(100) is R = 100 Ω.\n\n'
          'Made by tools/catalog.py from web/studio/parts.js and web/studio/catalog_text.js; do not change it by hand\n'
          '(the CI checks it with --check)."""\n\nTYPES = {\n' + '\n'.join(rows) + '\n}\n')
    one = lambda x: json.dumps(x, ensure_ascii=False, separators=(',', ':'))
    js = ('{"catalog":1,"made_by":"tools/catalog.py","counts":' + one(kinds) + ',"entries":[\n'
          + ',\n'.join(one(e) for e in entries) + '\n]}\n')
    return js, py, errors


def main():
    js, py, errors = build()
    check = '--check' in sys.argv
    stale = []
    for path, text in ((OUT_JSON, js), (OUT_PY, py)):
        old = path.read_text(encoding='utf-8') if path.exists() else None
        if old != text:
            if check:
                stale.append(str(path.relative_to(ROOT)))
            else:
                path.write_text(text, encoding='utf-8')
                print(f'{path.relative_to(ROOT)}: ενημερωμένο.')
    for e in errors:
        print(e)
    if stale:
        print('Δεν είναι ενημερωμένα (python tools/catalog.py): ' + ', '.join(stale))
    if errors or stale:
        sys.exit(1)
    if check:
        print('Ο κατάλογος είναι ενημερωμένος.')


if __name__ == '__main__':
    main()
