"""5.1.8 (ROADMAP §104 step 2, GUIDE §66): circuits from code, pcl.compose over web/studio/compose.js.

The same circuit written as data runs to the same numbers; every step is checked when it is written (the type, the pin, the
parameter and its unit), with the messages of compose.js in Python too; the chains (>>, |), the names of the variables as
ids, a line run again in place of the part, several values of a parameter as several runs; and the command line: its echo,
«;», whos, draw()."""
import json
import math
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HAVE_NODE = shutil.which('node') is not None


def js(code):
    """A few lines of Node with parts.js, mna.js and compose.js loaded; the value of `out` as JSON."""
    src = ("global.window=globalThis;const W='./web/studio/';global.Expr=require(W+'expr.js');global.Parts=require(W+'parts.js');"
           "global.MNA=require(W+'mna.js');const CO=require(W+'compose.js');let out=null;" + code + ";process.stdout.write(JSON.stringify(out));")
    r = subprocess.run(['node', '-e', src], cwd=ROOT, capture_output=True, text=True, encoding='utf-8', timeout=120)
    if r.returncode:
        raise AssertionError(r.stderr)
    return json.loads(r.stdout)


@unittest.skipUnless(HAVE_NODE, 'θέλει το Node.js')
class TestCompose(unittest.TestCase):
    def setUp(self):
        from pcl import compose
        self.K = compose
        compose._LOG.clear()
        self.c = compose.circuit('δοκιμή')

    def rc(self, Rv='1 kΩ', Cv='10 µF'):
        K = self.K
        V1, R1, C1 = K.VDC(12), K.R(Rv), K.C(Cv)
        K.gnd >> V1 >> R1 >> C1 >> K.gnd
        return V1, R1, C1

    def test_an_rc_from_code_is_the_rc_written_as_data(self):
        from pcl.core import Project
        self.rc()
        comps = {c['id']: c for c in self.c.data['components']}
        self.assertEqual({k: (c['type'], c['params']) for k, c in comps.items() if c['type'] != 'GND'},
                         {'V1': ('VDC', {'V': 12}), 'R1': ('R', {'R': 1000}), 'C1': ('C', {'C': 1e-05})})
        wires = sorted(tuple(sorted((f"{w['a']['c']}.{w['a']['p']}", f"{w['b']['c']}.{w['b']['p']}"))) for w in self.c.data['wires'])
        self.assertEqual(wires, [('C1.n', 'G2.g'), ('C1.p', 'R1.b'), ('G1.g', 'V1.n'), ('R1.a', 'V1.p')])
        y = self.c.sim(0.03)
        hand = {'version': 4, 'components': [
            {'id': 'V1', 'type': 'VDC', 'x': 0, 'y': 0, 'params': {'V': 12}}, {'id': 'R1', 'type': 'R', 'x': 100, 'y': 0, 'params': {'R': 1000}},
            {'id': 'C1', 'type': 'C', 'x': 200, 'y': 0, 'params': {'C': 1e-05}}, {'id': 'G1', 'type': 'GND', 'x': 0, 'y': 100, 'params': {}}],
            'wires': [{'id': 'w1', 'a': {'c': 'V1', 'p': 'n'}, 'b': {'c': 'G1', 'p': 'g'}}, {'id': 'w2', 'a': {'c': 'V1', 'p': 'p'}, 'b': {'c': 'R1', 'p': 'a'}},
                      {'id': 'w3', 'a': {'c': 'R1', 'p': 'b'}, 'b': {'c': 'C1', 'p': 'p'}}, {'id': 'w4', 'a': {'c': 'C1', 'p': 'n'}, 'b': {'c': 'G1', 'p': 'g'}}]}
        r = Project(hand).run(0.03, channels=['V:C1'])
        self.assertEqual(list(y['V:C1']), list(r['V:C1']))          # the same netlist: the same numbers
        v = y.V.C1(0.01)                                              # 12·(1 − e⁻¹) with RC = 10 ms, within the step of the trapezoid
        self.assertAlmostEqual(v, 12 * (1 - math.exp(-1)), delta=1e-3)
        self.assertEqual(y.V.C1.end, y['V:C1'][-1])

    def test_values_with_their_unit(self):
        K = self.K
        self.assertEqual(K.R('4,7k')['R'], 4700)
        self.assertEqual(K.R('10 kOhm')['R'], 10000)
        self.assertEqual(K.C('50u')['C'], 5e-05)                     # through the exponent: exactly 5e-05
        self.assertEqual(K._num('5 ms', 's'), 0.005)
        for make, v, why in ((K.R, '10 µF', 'θέλει Ω, όχι µF'), (K.C, '10uH', 'θέλει F, όχι uH'), (K.L, 'πολύ', 'δεν είναι αριθμός')):
            with self.assertRaises(Exception) as e:
                make(v)
            self.assertIn(why, str(e.exception))
        self.assertEqual(js("out=[CO.parseNum('2 MW','kW'),CO.parseNum('500 W','kW'),CO.parseNum('5mm','m'),CO.parseNum('5m','m')]"),
                         [{'x': 2000}, {'x': 0.5}, {'x': 0.005}, {'x': 5}])

    def test_every_step_is_checked_with_the_same_words_as_in_javascript(self):
        from pcl.core import PclError
        K = self.K
        V1, R1, C1 = self.rc()
        cases = [(lambda: self.c.add('Rr'), "c.add('Rr')", 'Μήπως εννοείς «R»'),
                 (lambda: self.c.connect('R1.x', 'C1.p'), "c.connect('R1.x','C1.p')", 'δεν έχει ακροδέκτη «x»'),
                 (lambda: self.c.set('R1.RR', 3), "c.set('R1.RR',3)", 'Μήπως εννοείς «R»'),
                 (lambda: self.c.add('VDC', ctl='sgn'), "c.add('VDC',null,{ctl:'sgn'})", 'δεν είναι μία από τις επιλογές'),
                 (lambda: self.c.add('R', 'R1'), "c.add('R','R1')", 'υπάρχει ήδη')]
        for py, jscall, why in cases:
            with self.assertRaises(PclError) as e:
                py()
            self.assertIn(why, str(e.exception))
            other = js("const c=new CO.Circuit(" + json.dumps(self.c.data) + ");try{" + jscall + ";}catch(e){out=e.message;}")
            self.assertEqual(str(e.exception), other)
        G, K1 = K.GAIN(5), K.CONST(1)
        with self.assertRaises(PclError) as e:
            G >> C1
        self.assertIn('ένα σύρμα ενώνει ηλεκτρικό με ηλεκτρικό, σήμα με σήμα', str(e.exception))
        with self.assertRaises(PclError) as e:
            self.c.connect(f'{K1.id}.y', f'{G.id}.y')
        self.assertIn('και οι δύο έξοδοι σήματος', str(e.exception))
        V3 = K.VAC3(conn='bus')                                          # the three phases on one pin, abc
        with self.assertRaises(PclError) as e:
            V3.abc >> R1
        self.assertIn('δίαυλος 3 γραμμών', str(e.exception))
        with self.assertRaises(PclError) as e:
            K.XFMR(2) >> R1
        self.assertIn('σε σειρά γράψε ποιον', str(e.exception))

    def test_chains_and_parallels(self):
        K = self.K
        V1, R1, C1 = self.rc()
        self.assertEqual(self.c._op('ends', 'V1'), ['n', 'p'])          # a source from n to p
        self.assertEqual(self.c._op('ends', 'C1'), ['p', 'n'])
        R2, C2 = K.R(10), K.C('1 µF')
        V1.p >> (R2 | C2) >> K.gnd
        ws = {tuple(sorted((f"{w['a']['c']}.{w['a']['p']}", f"{w['b']['c']}.{w['b']['p']}"))) for w in self.c.data['wires']}
        self.assertTrue({('C2.p', 'R2.a'), ('C2.n', 'R2.b'), ('R2.a', 'V1.p')} <= ws)
        K1, G = K.CONST(2), K.GAIN(5)
        K1 >> G                                                          # a source of a signal into a block: output → input
        ws = {tuple(sorted((f"{w['a']['c']}.{w['a']['p']}", f"{w['b']['c']}.{w['b']['p']}"))) for w in self.c.data['wires']}
        self.assertIn(tuple(sorted((f'{K1.id}.y', f'{G.id}.u'))), ws)
        ck = self.c.check()
        self.assertTrue(ck['ok'])
        self.assertEqual(ck['free'], [])                                 # an output with nothing on it is not a free pin
        n = len(self.c.data['components'])
        R2.remove()                                                      # with its wires, and a ground left alone
        self.assertEqual(len(self.c.data['components']), n - 2)

    def test_the_names_of_the_variables_and_a_line_run_again(self):
        K = self.K
        ns = {}
        exec('V1 = VDC(12); Rload = R(470); C1 = C("1 µF"); gnd >> V1 >> Rload >> C1 >> gnd', vars(K) | {'__builtins__': __builtins__}, ns)
        self.c.adopt(ns)
        self.assertEqual(ns['Rload'].id, 'Rload')
        self.assertEqual(self.c.part('Rload').info()['pins']['a']['to'], ['V1.p'])
        old = ns['Rload']
        exec('Rload = R(220)', vars(K) | {'__builtins__': __builtins__}, ns)
        self.assertIsNot(ns['Rload'], old)
        self.c.adopt(ns)
        i = self.c.part('Rload').info()
        self.assertEqual((i['params']['R'], i['pins']['a']['to'], i['pins']['b']['to']), (220, ['V1.p'], ['C1.p']))
        self.assertEqual(sum(1 for c in self.c.data['components'] if c['type'] == 'R'), 1)
        exec('G1 = GAIN(3)', vars(K) | {'__builtins__': __builtins__}, ns)   # G1 is a ground: it stays, the gain keeps its own id
        self.c.adopt(ns)
        self.assertNotEqual(ns['G1'].id, 'G1')
        self.assertTrue(any(e.get('op') == 'kept' for _, e in K._LOG))

    def test_several_values_are_several_runs(self):
        V1, R1, C1 = self.rc()
        R1.R = [470, 1000, 2200]
        self.assertEqual(self.c.sweeps, {'R1.R': [470, 1000, 2200]})
        ys = self.c.sim('60 ms')
        self.assertEqual([y.point['R1.R'] for y in ys], [470, 1000, 2200])
        self.assertEqual(len(ys.V.C1), 3)
        for y in ys:                                                     # the time to 63 % is RC, within one step
            v = y.V.C1
            t63 = next(t for t, x in zip(v.t, v.y) if x >= 12 * (1 - math.exp(-1)))
            h = v.t[1] - v.t[0]
            self.assertLessEqual(abs(t63 - y.point['R1.R'] * 1e-5), h)
        R1.R = 1000
        self.assertEqual(self.c.sweeps, {})

    def test_the_waves(self):
        from pcl.compose import Wave
        w = Wave([0, 1, 2, 3], [0, 2, 4, 6], 'V:X')
        self.assertEqual((w(1.5), w(-1), w(9), w.end, w.max(), w.pp()), (3.0, 0.0, 6.0, 6.0, 6.0, 6.0))
        self.assertEqual(w[1.0:2.0].y, [2.0, 4.0])
        self.assertEqual(w.mean(), 3.0)
        self.assertAlmostEqual(w.rms(), math.sqrt(12.0))                 # exact on straight segments, as Result.measure
        from pcl.compose import _plot_data
        x, ys, xl, yl = _plot_data([w, Wave([0, 2], [1, 1], 'V:X', 'b')])
        self.assertEqual((x, ys['V:X'], ys['b'], xl), ([0.0, 1.0, 2.0, 3.0], [0.0, 2.0, 4.0, 6.0], [1.0, 1.0, 1.0, 1.0], 't (s)'))

    def test_the_javascript_of_the_guide(self):
        """GUIDE §66: the JavaScript example runs as written (Compose.Circuit in Node), and its circuit passes check()."""
        text = (ROOT / 'docs' / 'GUIDE.md').read_text(encoding='utf-8')
        sec = [q for q in text.split('\n## ') if q.startswith('66. ')][0]
        code = sec.split('```js\n', 1)[1].split('```', 1)[0]
        out = js('const Compose=CO;' + code + ';out={ck:c.check(),n:c.project().components.length}')
        self.assertEqual(out, {'ck': {'ok': True, 'error': None, 'warnings': [], 'free': []}, 'n': 5})

    def test_named_values_and_a_place(self):
        K = self.K
        P1 = K.PIB(Kp=0.1, Ki=50)
        self.assertEqual(P1.info()['set'], ['Kp', 'Ki'])
        R9 = K.R(10, at=(300, 200))
        c = self.c.comp(R9.id)
        self.assertEqual((c['x'], c['y']), (300, 200))

    def test_describe_and_parts(self):
        K = self.K
        d = K.describe('VDC')
        self.assertEqual((d['type'], d['ends'], d['pins']['p']['kind']), ('VDC', ['n', 'p'], 'el'))
        self.assertIn('V', [q['k'] for q in d['params']])
        self.assertIn(('VDC', 'Πηγή DC / μπαταρία', 'DC source / battery', 'Πηγές'), K.parts('Πηγές'))
        self.assertEqual(len(K.parts()), len(K.TYPES))


@unittest.skipUnless(HAVE_NODE, 'θέλει το Node.js')
class TestComposeInTheCommandLine(unittest.TestCase):
    def test_echo_semicolon_whos_and_draw(self):
        from pcl.console import Console
        pages = []
        c = Console(page=lambda op, data=None: pages.append({'op': op, **(data or {})}))

        def run(line):
            r = c.push(line)
            return r['out'] + r['error']
        self.assertIn('+ V1: Πηγή DC / μπαταρία · V = 12 V', run('V1 = VDC(12)'))
        self.assertIn('+ Rload: Αντίσταση · R = 4,7 kΩ', run('Rload = R("4,7k")'))
        self.assertEqual(run('C1 = C("1 µF");'), '')                     # «;»: no line, as in MATLAB
        out = run('gnd >> V1 >> Rload >> C1 >> gnd')
        self.assertIn('V1.p — Rload.a', out)
        self.assertNotIn('σε σειρά:', out)                                # the chain has its echo, not its value
        self.assertIn('Rload.R = 1 kΩ, 4,7 kΩ (2 τιμές', run('Rload.R = [1000, 4700]'))
        self.assertIn("δεν έχει παράμετρο «x»", run('Rload.x'))
        rows = {r['name']: r for r in c.handle({'op': 'whos'})['whos']}
        self.assertEqual(rows['Rload']['type'], 'Part R')
        self.assertNotIn('VDC', rows)                                     # the names it gives stay out of whos
        self.assertNotIn('gnd', rows)
        run('draw()')
        self.assertEqual([p['op'] for p in pages], ['circuit'])
        self.assertEqual(sorted(x['id'] for x in pages[0]['project']['components']), ['C1', 'G1', 'G2', 'Rload', 'V1'])
        self.assertIn('Σβήστηκαν', run('clear'))
        self.assertIn('VDC', c.ns)                                        # clear leaves the given names


if __name__ == '__main__':
    unittest.main()
