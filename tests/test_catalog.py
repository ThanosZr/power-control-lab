"""5.1.8 (ROADMAP §104 step 1): the catalogue that describes everything (tools/catalog.py → web/studio/catalog.json and
pcl/partlist.py, from the code and from the sentences of web/studio/catalog_text.js).

It is up to date (as the CI checks); it has every visible part, tutorial, card or window, every section of the GUIDE; what
«Άνοιγμα» and «Δείξε μου» point to exists (the tutorial, the panel, the id in the page, the heading of the document, the
parts a task names); the sentences name only parameters and pins of their part; the search finds in Greek and in English,
with or without accents; the documents the catalogue opens are the ones the server gives."""
import json
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HAVE_NODE = shutil.which('node') is not None


def node(code):
    src = ("global.window=globalThis;const W='./web/studio/';global.Expr=require(W+'expr.js');global.Parts=require(W+'parts.js');"
           "global.NetLib=require(W+'netlib.js');require(W+'tutorials.js');const X=require(W+'catalog_text.js');let out=null;" + code +
           ";process.stdout.write(JSON.stringify(out));")
    r = subprocess.run(['node', '-e', src], cwd=ROOT, capture_output=True, text=True, encoding='utf-8', timeout=120)
    if r.returncode:
        raise AssertionError(r.stderr)
    return json.loads(r.stdout)


@unittest.skipUnless(HAVE_NODE, 'θέλει το Node.js')
class TestCatalog(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cat = json.loads((ROOT / 'web' / 'studio' / 'catalog.json').read_text(encoding='utf-8'))
        cls.by = {e['id']: e for e in cls.cat['entries']}

    def test_up_to_date_and_without_errors(self):
        r = subprocess.run([sys.executable, 'tools/catalog.py', '--check'], cwd=ROOT, capture_output=True, text=True, encoding='utf-8', timeout=300)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_everything_is_there(self):
        info = node("const P=Parts;out={parts:Object.keys(P.PARTS).filter(k=>!P.PARTS[k].hidden),tuts:window.Tutorials.list.map(t=>t.id),"
                    "texts:Object.keys(X.PARTS)}")
        self.assertEqual(sorted(k[5:] for k in self.by if k.startswith('part:')), sorted(info['parts']))
        self.assertEqual(sorted(info['texts']), sorted(info['parts']))
        self.assertEqual(sorted(k[4:] for k in self.by if k.startswith('tut:')), sorted(info['tuts']))
        guide = re.findall(r'^## (\d+)\. ', (ROOT / 'docs' / 'GUIDE.md').read_text(encoding='utf-8'), re.M)
        self.assertEqual(sorted(k[6:] for k in self.by if k.startswith('guide:')), sorted(guide))
        for e in self.cat['entries']:
            self.assertTrue(e['title'], e['id'])
            if e['kind'] in ('part', 'panel'):
                self.assertTrue(e['text'] and e['en'], e['id'])          # every part and panel: a sentence and an English name
        self.assertEqual(self.cat['counts'], {k: sum(1 for e in self.cat['entries'] if e['kind'] == k) for k in self.cat['counts']})

    def test_the_sentences_name_what_the_part_has(self):
        for e in self.cat['entries']:
            if e['kind'] != 'part':
                continue
            names = {q['k'] for q in e['params']} | set(e['pins'])
            for x in re.findall(r'`([^`]+)`', e['text']):
                self.assertIn(x, names, f'{e["id"]}: «{x}»')

    def test_open_and_show_point_to_what_exists(self):
        html = (ROOT / 'web' / 'index.html').read_text(encoding='utf-8')
        app = (ROOT / 'web' / 'studio' / 'app.js').read_text(encoding='utf-8')
        js_all = ''.join(f.read_text(encoding='utf-8') for f in sorted((ROOT / 'web' / 'studio').glob('*.js')))
        docs = {d: (ROOT / 'docs' / f'{d}.md').read_text(encoding='utf-8').split('\n') for d in ('GUIDE', 'THEORY')}
        tut_ids = node("out=Object.fromEntries(window.Tutorials.list.map(t=>{const o={};for(const op of t.options)o[op.k]=op.def;"
                       "return [t.id,t.build(o).components.map(c=>c.id)];}))")
        for e in self.cat['entries']:
            o = e['open']
            if 'tutorial' in o:
                self.assertIn(o['tutorial'], tut_ids)
                for s in e['show']:
                    for cid in s['comps']:
                        self.assertIn(cid, tut_ids[o['tutorial']], e['id'])
            if 'panel' in o and o['panel']:
                self.assertRegex(app, r"register\(\{id:'" + re.escape(o['panel']) + "'|\\['" + re.escape(o['panel']) + "','", e['id'])
            if 'focus' in o:
                self.assertTrue(f'id="{o["focus"][1:]}"' in html, e['id'])
            if 'doc' in o:
                line = docs[o['doc']][o['line'] - 1]
                self.assertTrue(line.startswith(f'## {o["section"]}'), (e['id'], line))
            if 'part' in o:
                self.assertEqual(o['part'], e['id'][5:])
            for s in e['show']:
                t = s.get('target')
                if t:                                                    # in the page, or made by the code of the page
                    name = t[1:] if t[0] in '#.' else t
                    self.assertTrue(f'id="{name}"' in html or f"'{t}'" in js_all or name in js_all, (e['id'], t))

    def test_the_list_of_parts_of_pcl_compose(self):
        from pcl.partlist import TYPES
        parts = {e['type']: e for e in self.cat['entries'] if e['kind'] == 'part'}
        self.assertEqual(set(TYPES), set(parts))
        for k, (name, en, group, main, unit) in TYPES.items():
            self.assertEqual((name, en, group), (parts[k]['title'], parts[k]['en'], parts[k]['group']))
            if main:
                self.assertIn(main, [q['k'] for q in parts[k]['params']])
        self.assertEqual(TYPES['R'][3:], ('R', 'Ω'))
        self.assertEqual(TYPES['GAIN'][3], 'K')                          # from catalog_text.js (MAIN): the drawing shows none

    def test_the_search(self):
        out = node("const C=require(W+'catalog.js'),E=JSON.parse(require('fs').readFileSync(W+'catalog.json','utf8')).entries;"
                   "out=Object.fromEntries(['buck','grid forming','αναιρεση','Αναίρεση','πυκνωτης','capacitor','pll','γραμμη εντολων'].map(q=>[q,C.search(E,q).slice(0,3).map(e=>e.id)]));"
                   "out.kind=C.search(E,'scope','panel').map(e=>e.id);out.none=C.search(E,'ξξξξ').length")
        self.assertEqual(out['buck'][0], 'tut:buck')
        self.assertEqual(out['grid forming'][0], 'part:GFMC')
        self.assertEqual(out['αναιρεση'], out['Αναίρεση'])               # accents and capitals do not matter
        self.assertEqual(out['αναιρεση'][0], 'ui:undo')
        self.assertEqual(out['πυκνωτης'][0], 'part:C')
        self.assertEqual(out['capacitor'][0], 'part:C')                  # English words too
        self.assertEqual(out['pll'][:2], ['part:PLL', 'part:SPLL'])
        self.assertIn('guide:46', out['γραμμη εντολων'])
        self.assertEqual(out['kind'][0], 'panel:scope')
        self.assertEqual(out['none'], 0)

    def test_the_documents_the_server_gives(self):
        sys.path.insert(0, str(ROOT))
        import run
        self.assertEqual(set(run.DOCS), {'GUIDE.md', 'THEORY.md', 'API.md', 'ADDONS.md', 'TERMS.md'})
        for d in run.DOCS:
            self.assertTrue((ROOT / 'docs' / d).is_file(), d)
        src = (ROOT / 'run.py').read_text(encoding='utf-8')
        self.assertIn("if name not in DOCS", src)                        # only these: not the ROADMAP, not a path


if __name__ == '__main__':
    unittest.main()
