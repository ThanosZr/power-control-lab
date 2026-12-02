"""Circuits from code, with a feel of MATLAB (5.1.8, ROADMAP §104 step 2, §102 foundation 2). Experimental.

    from pcl.compose import *            # ready in the command line of the app (GUIDE §66)
    V1 = VDC(12)                         # a part by its type; the name of the variable becomes its id
    R1 = R('100 Ω')                      # values with their unit, checked: R('10 µF') is an error
    C1 = C('10 µF')
    gnd >> V1 >> R1 >> C1 >> gnd         # in series, pin to pin; in parallel: R2 | C2; one pin: T1.p1
    y = sim('5 ms')
    y.V.C1(5e-3)                         # the voltage of C1 at 5 ms (y.V.C1 is the waveform)
    R1.R = [100, 220, 470]               # several values: one run per value
    plot(sim('5 ms').V.C1)               # one curve per value
    draw()                               # the circuit on the screen of the app, with undo

Every step is checked the moment it is written (the type, the pin, the parameter and its unit), by the same code as in
JavaScript (web/studio/compose.js, reached like the solver: the worker of the page, or Node here). Underneath are the
methods of Circuit: add, connect, disconnect, remove, set, check, free; a Circuit is a pcl.Project, so run, sweep,
channels and save work as before.
"""
import atexit
import itertools
import math
import sys

from . import core as _c
from .core import PclError, Project, Result
from .partlist import TYPES

__all__ = ['Circuit', 'Part', 'Pin', 'Wave', 'Run', 'Runs', 'circuit', 'current_circuit', 'gnd', 'sim', 'draw', 'check',
           'connect', 'remove', 'parts', 'describe', 'plot'] + sorted(TYPES)

_SESSION = None
_CUR = None
_LOG = []               # what the commands changed, for the echo of the command line (pcl/console.py)
_draw_hook = None       # set by the command line and by the worker of «Σενάρια»: puts a project on the screen


def _close():
    global _SESSION
    if _SESSION is not None:
        _SESSION.close()
        _SESSION = None


def _js(q):
    """One request to web/studio/compose.js: in the app through its worker, here through one Node process kept open."""
    global _SESSION
    if _c._backend is not None:
        return _c._backend(q)
    if _SESSION is None:
        _SESSION = _c._Session()
        atexit.register(_close)
    return _SESSION(q)


def _num(v, unit):
    """'5 ms' → 0.005 with the unit checked (the parser of compose.js)."""
    if isinstance(v, (int, float)):
        return float(v)
    r = _js({'action': 'compose', 'op': 'num', 'args': [v, unit]})
    return r['value']


# ---------------------------------------------------------------- the circuit
class Circuit(Project):
    """A circuit made from code: a pcl.Project with add, connect, disconnect, remove, set (checked), check and free."""

    def __init__(self, data=None, name='κύκλωμα'):
        super().__init__(data or {'version': 4, 'components': [], 'wires': []}, name)
        self.sweeps = {}            # '<id>.<parameter>' → the values of a parameter with several values
        self._handles = {}          # id → Part

    def _op(self, op, *args, quiet=False, full=False):
        r = _js({'action': 'compose', 'op': op, 'project': self.data, 'args': list(args)})
        if r.get('project') is not None:
            self.data = r['project']
        if not quiet:
            for e in r.get('log') or []:
                _LOG.append((self, e))
        return r if full else r.get('value')

    def __repr__(self):
        n = sum(1 for c in self.data.get('components', []) if c.get('type') not in ('JUNC', 'GND'))
        w = len(self.data.get('wires', []))
        free = self.free()
        return (f'<Circuit «{self.name}»: {n} στοιχεία, {w} σύρματα' + (f', ελεύθεροι ακροδέκτες: {", ".join(free)}' if free else '') +
                (f', πολλές τιμές: {", ".join(self.sweeps)}' if self.sweeps else '') + '>')

    # ------------------------------------------------------------ the methods (the API of §104)
    def add(self, type, id=None, at=None, **params):          # noqa: A002 - the API's words
        """A part of `type` ('R', 'VDC', 'PIB', … see parts()), with its id (None: the next free one, R1, R2, …), its place
        at=(x, y) or {'x', 'y', 'rot'} (None: the next free cell of the grid) and its parameters, checked: R='4,7k',
        C='10 µF', ctl='sig'. Returns the Part."""
        pos = {'x': at[0], 'y': at[1]} if isinstance(at, (tuple, list)) else at
        cid = self._op('add', type, id, {k: _plain(v) for k, v in params.items()}, pos)
        return self.part(cid, auto=id is None)

    def connect(self, a, b):
        """A wire between two pins: 'R1.b', a Pin (R1.b), or 'gnd' for a ground at the other pin. Checked: the pins exist,
        electrical with electrical, a signal output to inputs, the same width of a bus."""
        return self._op('connect', _pin(a), _pin(b))

    def disconnect(self, a, b):
        """Removes the wires between the two pins."""
        return self._op('disconnect', _pin(a), _pin(b))

    def remove(self, what):
        """A part (its id or its Part) with its wires and a ground left alone, or a wire by its id."""
        cid = what.id if isinstance(what, Part) else str(what)
        self._handles.pop(cid, None)
        for k in [k for k in self.sweeps if k.split('.')[0] == cid]:
            del self.sweeps[k]
        return self._op('remove', cid)

    def set(self, key, value):
        """'<id>.<parameter>' with the value checked (the parameter exists, its kind, its unit); 'solve.…', 'sim.…' and the
        inputs of the circuit as in pcl.Project.set. A list gives one run per value (sim)."""
        head = str(key).partition('.')[0]
        if head in ('solve', 'sim') or '.' not in str(key) or '/' in head:
            return super().set(key, value)
        if _is_list(value):
            vals, texts = [], []
            for v in value:
                r = self._op('set', key, _plain(v), quiet=True, full=True)
                vals.append(r['value'])
                texts.append(next((e.get('text') for e in r.get('log') or [] if e.get('op') == 'set'), str(r['value'])))
            if not vals:
                raise PclError(f'{key}: η λίστα των τιμών είναι άδεια.')
            self._op('set', key, vals[0], quiet=True)
            self.sweeps[key] = vals
            self.changes[key] = vals
            _LOG.append((self, {'op': 'values', 'key': key, 'n': len(vals), 'texts': texts}))
            return self
        v = self._op('set', key, _plain(value))
        self.sweeps.pop(key, None)
        self.changes[key] = v
        return self

    def get(self, key):
        """The value of '<id>.<parameter>' (its default when it was not set)."""
        head = str(key).partition('.')[0]
        if head in ('solve', 'sim') or '/' in head:
            return super().get(key)
        return self._op('get', key)

    def check(self):
        """What the solver says of the whole circuit: {'ok', 'error', 'warnings', 'free'} (free: the pins nothing is
        connected to, electrical and signal inputs)."""
        return self._op('check')

    def free(self):
        """The pins nothing is connected to."""
        if not self.data.get('components'):
            return []
        return self._op('free')

    def part(self, cid, auto=False):
        """The Part of an id."""
        p = self._handles.get(cid)
        if p is None:
            self.comp(cid)
            p = Part(self, cid, auto)
            self._handles[cid] = p
        return p

    def parts(self):
        """The Parts of the circuit (not the grounds)."""
        return [self.part(c['id']) for c in self.data['components'] if c.get('type') not in ('JUNC', 'GND')]

    def rename(self, old, new, quiet=False):
        """A new id for a part: its wires and the references to it follow."""
        nid = self._op('rename', old, new, quiet=quiet)
        h = self._handles.pop(old, None)
        if h is not None:
            object.__setattr__(h, '_id', nid)
            self._handles[nid] = h
        for k in [k for k in self.sweeps if k.split('.')[0] == old]:
            self.sweeps[nid + k[len(old):]] = self.sweeps.pop(k)
        return nid

    # ------------------------------------------------------------ the names of the variables
    def adopt(self, names):
        """Gives a part made without an id the name of the one variable that holds it (R1 = R(100) → id R1; Rload = R(10) →
        id Rload). A variable name that is already the id of a part that no variable holds any more takes that part's
        place: its wires stay on the pins the new part also has (rerunning a line changes the part, as in MATLAB)."""
        held = {}
        for k, v in list(names.items()):
            if isinstance(v, Part) and v._cir is self and not k.startswith('_'):
                held.setdefault(id(v), []).append(k)
        alive = {v._id for k, v in names.items() if isinstance(v, Part) and v._cir is self}
        for h in list(self._handles.values()):
            ks = held.get(id(h), [])
            if not h._auto or len(ks) != 1 or ks[0] == h._id:
                if len(ks) == 1 and ks[0] == h._id:
                    object.__setattr__(h, '_auto', False)
                continue
            name = ks[0]
            if not name.isidentifier() or not name[0].isalpha() or not name.isascii():
                continue
            if any(c.get('id') == name for c in self.data['components']):
                old = self._handles.get(name)
                if name in alive or old is None or old._auto or old is h:
                    _LOG.append((self, {'op': 'kept', 'id': h._id, 'name': name}))
                    object.__setattr__(h, '_auto', False)
                    continue
                self._replace(name, h)
            else:
                self.rename(h._id, name)
            object.__setattr__(h, '_auto', False)

    def _replace(self, old, h):
        """The part `old` (held by no variable) gives its place and its wires to the new part h."""
        oc = self.comp(old)
        nc = self.comp(h._id)
        pins = set(self._op('info', h._id)['pins'])
        keep = []
        for w in self.data['wires']:
            for end in ('a', 'b'):
                if w[end]['c'] == old:
                    keep.append((w[end]['p'], w['b'] if end == 'a' else w['a']))
        nc['x'], nc['y'], nc['rot'] = oc['x'], oc['y'], oc.get('rot', 0)
        self._handles.pop(old, None)
        for k in [k for k in self.sweeps if k.split('.')[0] == old]:
            del self.sweeps[k]
        self._op('remove', old, quiet=True)
        born = h._id
        self.rename(h._id, old, quiet=True)
        _LOG.append((self, {'op': 'rename', 'from': born, 'to': old}))
        n = 0
        for pin, other in keep:
            if pin in pins and any(c.get('id') == other['c'] for c in self.data['components']):
                self._op('connect', f'{old}.{pin}', f'{other["c"]}.{other["p"]}', quiet=True)
                n += 1
        _LOG.append((self, {'op': 'replaced', 'id': old, 'wires': n}))

    # ------------------------------------------------------------ running
    def sim(self, t_end=None, **kw):
        """A run (pcl.Project.run) after check(): a Run, or Runs when a parameter has several values (one run per
        combination). t_end in s or with its unit: '5 ms'."""
        ck = self.check()
        if not ck['ok']:
            raise PclError('Το κύκλωμα δεν λύνεται: ' + str(ck['error']))
        if t_end is not None and not isinstance(t_end, (int, float)):
            t_end = _num(t_end, 's')
        if not self.sweeps:
            return Run._of(self.run(t_end, **kw), self)
        keys = list(self.sweeps)
        out = Runs()
        for combo in itertools.product(*(self.sweeps[k] for k in keys)):
            q = Project(self.data, self.name)
            label = []
            for k, v in zip(keys, combo):
                q.set(k, v)
                label.append(f'{k}={_short_num(v)}')
            r = Run._of(q.run(t_end, **kw), self)
            r.label = ', '.join(label)
            r.point = dict(zip(keys, combo))
            out.append(r)
        return out

    def draw(self, app=None):
        """The circuit on the screen of the app (with undo, Ctrl+Z): from the command line and «Σενάρια» by themselves,
        from a program on this computer with draw(app=pcl.link.connect())."""
        if app is not None:
            return app.load(self.data)
        if _draw_hook is None:
            raise PclError('Το draw() δείχνει το κύκλωμα μέσα στην εφαρμογή (γραμμή εντολών, «Σενάρια»). Από εδώ: '
                           'c.save("κύκλωμα.pcl.json") και άνοιγμα, ή draw(app=pcl.link.connect()) με την εφαρμογή ανοιχτή.')
        _draw_hook(self.data, self.name)
        return self


def _plain(v):
    if hasattr(v, 'tolist'):
        v = v.tolist()
    if isinstance(v, Part):
        return v.id
    return v


def _is_list(v):
    if isinstance(v, str):
        return False
    return isinstance(v, (list, tuple, range)) or (hasattr(v, 'tolist') and getattr(v, 'ndim', 0) == 1)


def _short_num(v):
    return f'{v:.4g}' if isinstance(v, float) else str(v)


def _pin(x):
    if isinstance(x, Pin):
        return f'{x.part.id}.{x.name}'
    if x is gnd:
        return 'gnd'
    if isinstance(x, Part):
        return x.id
    return str(x)


# ---------------------------------------------------------------- parts, pins, chains
class Part:
    """A part of a Circuit: R1.a is a pin, R1.R a parameter (R1.R = 220 changes it, checked; R1['R'] too); R1 >> C1 in
    series, R1 | C1 in parallel. Its id follows the variable that holds it (Circuit.adopt)."""
    __slots__ = ('_cir', '_id', '_auto')

    def __init__(self, cir, cid, auto=False):
        object.__setattr__(self, '_cir', cir)
        object.__setattr__(self, '_id', cid)
        object.__setattr__(self, '_auto', auto)

    @property
    def id(self):
        return self._id

    @property
    def type(self):         # noqa: A003
        return self._cir.comp(self._id)['type']

    def info(self):
        """{'id', 'type', 'name', 'params' (all, with the defaults), 'set' (those given), 'pins': {name: {kind, w, to}}}."""
        return self._cir._op('info', self._id)

    def pin(self, name):
        if name not in self.info()['pins']:
            raise PclError(f'Το {self._id} δεν έχει ακροδέκτη «{name}»· έχει: {", ".join(self.info()["pins"])}.')
        return Pin(self, name)

    def remove(self):
        self._cir.remove(self._id)

    def __getattr__(self, name):
        if name.startswith('_'):
            raise AttributeError(name)
        i = self._cir._op('info', self._id)
        if name in i['pins']:
            return Pin(self, name)
        if name in i['params']:
            key = f'{self._id}.{name}'
            return self._cir.sweeps.get(key, i['params'][name])
        try:
            self._cir._op('get', f'{self._id}.{name}')      # the message of compose.js, with «Μήπως εννοείς…;»
        except PclError as e:
            raise AttributeError(str(e)) from None
        raise AttributeError(name)

    def __setattr__(self, name, value):
        if name.startswith('_'):
            raise AttributeError(name)
        self._cir.set(f'{self._id}.{name}', value)

    def __getitem__(self, name):
        key = f'{self._id}.{name}'
        return self._cir.sweeps.get(key, self._cir.get(key))

    def __setitem__(self, name, value):
        self._cir.set(f'{self._id}.{name}', value)

    def __rshift__(self, other):
        return _chain(self, other)

    def __rrshift__(self, other):
        return _chain(other, self)

    def __or__(self, other):
        return _parallel(self, other)

    def __repr__(self):
        try:
            i = self.info()
        except PclError:
            return f'<{self._id}: σβησμένο>'
        sw = self._cir.sweeps
        vals = ', '.join(f'{k} = ' + (f'[{len(sw[f"{self._id}.{k}"])} τιμές]' if f'{self._id}.{k}' in sw else i['shown'][k]) for k in i['set'])
        pins = ', '.join(f'{k}→{"/".join(q["to"]) if q["to"] else "—"}' for k, q in i['pins'].items())
        return f'{self._id}: {i["name"]}' + (f' · {vals}' if vals else '') + (f' · {pins}' if pins else '')


class Pin:
    """One pin of a Part: R1.b. In a chain it is a node: X >> T1.p1 >> Y connects X and Y to T1.p1."""
    __slots__ = ('part', 'name')

    def __init__(self, part, name):
        self.part = part
        self.name = name

    def __rshift__(self, other):
        return _chain(self, other)

    def __rrshift__(self, other):
        return _chain(other, self)

    def __repr__(self):
        return f'{self.part.id}.{self.name}'


class _Ground:
    """The ground: gnd >> V1 connects the first pin of V1 to a new ground symbol, C1 >> gnd the last one of C1."""
    _pcl_given = True

    def __rshift__(self, other):
        return _chain(self, other)

    def __rrshift__(self, other):
        return _chain(other, self)

    def __repr__(self):
        return 'gnd'


gnd = _Ground()


class _Chain:
    """What a >> b gives: the first pin of a and the last of b, for the next >>."""
    __slots__ = ('cir', 'head', 'tail', 'path')

    def __init__(self, cir, head, tail, path):
        self.cir, self.head, self.tail, self.path = cir, head, tail, path

    def __rshift__(self, other):
        return _chain(self, other)

    def __rrshift__(self, other):
        return _chain(other, self)

    def __or__(self, other):
        return _parallel(self, other)

    def __repr__(self):
        return 'σε σειρά: ' + ' → '.join(self.path)


def _circuit_of(*xs):
    for x in xs:
        if isinstance(x, Part):
            return x._cir
        if isinstance(x, Pin):
            return x.part._cir
        if isinstance(x, _Chain):
            return x.cir
    return current_circuit()


def _ends(x, cir):
    """(first pin, last pin) of something in a chain: 'R1.a', 'gnd', or None (a source of a signal has no input)."""
    if x is gnd:
        return 'gnd', 'gnd', 'gnd'
    if isinstance(x, Pin):
        s = f'{x.part.id}.{x.name}'
        return s, s, s
    if isinstance(x, _Chain):
        return x.head, x.tail, ' → '.join(x.path)
    if isinstance(x, Part):
        a, b = cir._op('ends', x.id)
        return (f'{x.id}.{a}' if a else None), (f'{x.id}.{b}' if b else None), x.id
    raise PclError(f'«{x!r}» δεν μπαίνει σε σειρά: γράψε ένα στοιχείο, έναν ακροδέκτη (R1.a) ή το gnd.')


def _chain(a, b):
    cir = _circuit_of(a, b)
    ha, ta, pa = _ends(a, cir)
    hb, tb, pb = _ends(b, cir)
    if ta is None:
        raise PclError(f'Το {pa} δεν έχει έξοδο για να συνεχίσει η σειρά.')
    if hb is None:
        raise PclError(f'Το {pb} δεν έχει είσοδο για να μπει σε σειρά.')
    cir.connect(ta, hb)
    path = (a.path if isinstance(a, _Chain) else [pa]) + (b.path if isinstance(b, _Chain) else [pb])
    return _Chain(cir, ha, tb, path)


def _parallel(a, b):
    cir = _circuit_of(a, b)
    ha, ta, pa = _ends(a, cir)
    hb, tb, pb = _ends(b, cir)
    if None in (ha, ta, hb, tb) or 'gnd' in (ha, hb):
        raise PclError('Παράλληλα μπαίνουν στοιχεία με δύο άκρα (R2 | C2).')
    cir.connect(ha, hb)
    cir.connect(ta, tb)
    return _Chain(cir, ha, ta, [f'({pa} ∥ {pb})'])


# ---------------------------------------------------------------- results
class Wave:
    """One channel of a run: w.t, w.y; w(0.005) the value at a time; w[0.004:0.005] the part between two times;
    w.mean(), w.rms(), w.min(), w.max(), w.pp(), w.end."""

    def __init__(self, t, y, name, label=''):
        self.t = [float(v) for v in t]
        self.y = [float('nan') if v is None else float(v) for v in y]
        self.name = name
        self.label = label

    def __len__(self):
        return len(self.y)

    def __iter__(self):
        return iter(self.y)

    def __call__(self, at):
        t, y = self.t, self.y
        at = float(at)
        if not t:
            return float('nan')
        if at <= t[0]:
            return y[0]
        if at >= t[-1]:
            return y[-1]
        lo, hi = 0, len(t) - 1
        while hi - lo > 1:
            m = (lo + hi) // 2
            if t[m] <= at:
                lo = m
            else:
                hi = m
        return y[lo] + (y[hi] - y[lo]) * (at - t[lo]) / (t[hi] - t[lo]) if t[hi] > t[lo] else y[hi]

    def __getitem__(self, k):
        if isinstance(k, slice) and (isinstance(k.start, float) or isinstance(k.stop, float)):
            a = -math.inf if k.start is None else float(k.start)
            b = math.inf if k.stop is None else float(k.stop)
            idx = [i for i, tv in enumerate(self.t) if a <= tv <= b]
            return Wave([self.t[i] for i in idx], [self.y[i] for i in idx], self.name, self.label)
        return self.y[k]

    def _trap(self, f):
        t, y = self.t, self.y
        s = d = 0.0
        for i in range(1, len(t)):
            h = t[i] - t[i - 1]
            s += h * (f(y[i - 1]) + f(y[i])) / 2
            d += h
        return s / d if d > 0 else (f(y[-1]) if y else float('nan'))

    def mean(self):
        return self._trap(lambda v: v)

    def rms(self):
        t, y = self.t, self.y                     # exact on straight segments: (y0² + y0·y1 + y1²)/3, as Result.measure
        q = d = 0.0
        for i in range(1, len(t)):
            h = t[i] - t[i - 1]
            q += h * (y[i - 1] ** 2 + y[i - 1] * y[i] + y[i] ** 2) / 3
            d += h
        return math.sqrt(max(0.0, q / d)) if d > 0 else (abs(y[-1]) if y else float('nan'))

    def min(self):
        return min(self.y)

    def max(self):
        return max(self.y)

    def pp(self):
        return max(self.y) - min(self.y)

    @property
    def end(self):
        return self.y[-1] if self.y else float('nan')

    def __repr__(self):
        if not self.t:
            return f'<{self.name}: κενό>'
        return (f'<{self.name}{" (" + self.label + ")" if self.label else ""}: {len(self.t)} σημεία, '
                f't {self.t[0]:.4g}–{self.t[-1]:.4g} s, από {self.min():.4g} ως {self.max():.4g}, τέλος {self.end:.4g}>')


class _Kind:
    def __init__(self, src, kind):
        self._src, self._kind = src, kind

    def __getattr__(self, cid):
        if cid.startswith('_'):
            raise AttributeError(cid)
        return self[cid]

    def __getitem__(self, cid):
        return self._src._wave(f'{self._kind}:{cid}')

    def __dir__(self):
        return sorted({k.split(':', 1)[1] for k in self._src._keys() if k.startswith(self._kind + ':')})


class Run(Result):
    """A pcl.Result with the channels by kind: y.V.C1 is the Wave of 'V:C1', y.I.L1 of 'I:L1' (y['V:C1'] the list)."""
    label = ''

    @classmethod
    def _of(cls, r, cir):
        r.__class__ = cls
        return r

    def _keys(self):
        return self.keys

    def _wave(self, key):
        if key not in self.ch:
            raise PclError(f'Το τρέξιμο δεν έχει το κανάλι «{key}». Έχει: {", ".join(self.keys[:20])}' + (' …' if len(self.keys) > 20 else '') +
                           '. Άλλα κανάλια: sim(..., channels=[...]).')
        return Wave(self.t, self.ch[key], key, self.label)

    def __getattr__(self, name):
        if len(name) <= 2 and name[:1].isupper() and any(k.startswith(name + ':') for k in self.__dict__.get('keys', [])):
            return _Kind(self, name)
        raise AttributeError(name)

    def __repr__(self):
        kinds = sorted({k.split(':')[0] for k in self.keys if ':' in k})
        return (f'<Run{" " + self.label if self.label else ""}: {len(self.t)} σημεία ως {self.t[-1]:.4g} s, {len(self.keys)} κανάλια'
                + (f' (y.{kinds[0]}.<id>, …: {", ".join(kinds)})' if kinds else '') + '>')


class Runs(list):
    """The runs of a parameter with several values (one per combination): ys.V.C1 is a list of Waves, one per run."""

    def __repr__(self):
        return f'<{len(self)} τρεξίματα: ' + '; '.join(r.label for r in self) + '>'

    def __getattr__(self, name):
        if self and len(name) <= 2 and name[:1].isupper():
            return _KindMany(self, name)
        raise AttributeError(name)


class _KindMany:
    def __init__(self, runs, kind):
        self._runs, self._kind = runs, kind

    def __getattr__(self, cid):
        if cid.startswith('_'):
            raise AttributeError(cid)
        return [r._wave(f'{self._kind}:{cid}') for r in self._runs]

    __getitem__ = __getattr__


def _plot_data(waves):
    """(x, {label: y}, xlabel, ylabel) of a Wave or a list of Waves (on the times of the first), or None."""
    ws = [waves] if isinstance(waves, Wave) else list(waves) if isinstance(waves, (list, tuple)) and waves and all(isinstance(w, Wave) for w in waves) else None
    if not ws:
        return None
    x = ws[0].t
    ys = {}
    for w in ws:
        name = (w.label or w.name)
        ys[name] = list(w.y) if w.t == x else [w(t) for t in x]
    return x, ys, 't (s)', ws[0].name if len(ws) > 1 else ''


def plot(*args, title=None, xlabel='', ylabel=''):
    """plot(y.V.C1), plot(ys.V.C1) for several runs, or as the plot of the command line (plot(x, y), plot(r, 'V:C1'))."""
    from .console import plot_data as _pd
    x, ys, xl, yl = _pd(*args, title=title, xlabel=xlabel, ylabel=ylabel)
    return _c.plot(x, ys, title, xl, yl)


# ---------------------------------------------------------------- the current circuit and the commands
def circuit(name='κύκλωμα'):
    """A new empty circuit, which becomes the current one (the constructors R(…), VDC(…) add to it)."""
    global _CUR
    _CUR = Circuit(name=name)
    return _CUR


def current_circuit():
    """The current circuit (a new one if there is none yet)."""
    global _CUR
    if _CUR is None:
        _CUR = Circuit()
    return _CUR


def _caller_names(depth=2):
    try:
        return sys._getframe(depth).f_globals
    except ValueError:
        return {}


def sim(t_end=None, **kw):
    """Runs the current circuit (after giving its parts the names of their variables): a Run, or Runs."""
    c = current_circuit()
    c.adopt(_caller_names())
    return c.sim(t_end, **kw)


def draw(app=None):
    """The current circuit on the screen of the app, with undo (Ctrl+Z)."""
    c = current_circuit()
    c.adopt(_caller_names())
    c.draw(app)


def check():
    """What the solver says of the current circuit, and its free pins."""
    c = current_circuit()
    c.adopt(_caller_names())
    return c.check()


def connect(a, b):
    """A wire between two pins of the current circuit (or 'gnd')."""
    return _circuit_of(a, b).connect(a, b)


def remove(what):
    """A part (or a wire) of the current circuit."""
    c = what._cir if isinstance(what, Part) else current_circuit()
    return c.remove(what)


def parts(group=None):
    """The types of parts, [(type, name, English name, group)], or those of one group ('Πηγές', 'Σήματα', …)."""
    return [(k, v[0], v[1], v[2]) for k, v in TYPES.items() if group is None or v[2] == group]


def describe(type):             # noqa: A002
    """A type of part: its name, group, pins (kind, width), the two ends in a chain, and every parameter (label, unit,
    kind, default, options)."""
    return _js({'action': 'compose', 'op': 'describe', 'args': [type]})['value']


def _maker(T):
    name, en, group, main, unit = TYPES[T]

    def make(*value, id=None, at=None, **params):        # noqa: A002
        if value:
            if len(value) > 1 or main is None:
                raise PclError(f'{T}(…): ' + (f'μία μόνο τιμή χωρίς όνομα (η {main}), οι άλλες με το όνομά τους' if main else 'οι τιμές με το όνομά τους, π.χ. '
                                                + T + '(k=…)· οι παράμετροι: describe("' + T + '")'))
            params = {main: value[0], **params}
        return current_circuit().add(T, id, at, **params)
    make.__name__ = T
    make.__qualname__ = T
    make.__doc__ = (f'{name} ({en}, {group}): {T}(' + (f'{main}' + (f' [{unit}]' if unit else '') + ', ' if main else '') +
                    'id=None, at=None, **παράμετροι) στο τρέχον κύκλωμα. Οι παράμετροι και οι ακροδέκτες: describe("' + T + '").')
    make._pcl_given = True
    return make


for _T in TYPES:
    globals()[_T] = _maker(_T)
del _T
for _f in (circuit, current_circuit, sim, draw, check, connect, remove, parts, describe, plot):
    _f._pcl_given = True


# ---------------------------------------------------------------- the echo of the command line
def _echo_lines():
    """What the commands changed since the log was emptied, one line each, as MATLAB writes a line without ';' (the
    command line, pcl/console.py). The ids are those after Circuit.adopt."""
    names = {}
    for cir, e in _LOG:
        if e.get('op') == 'rename':
            for k, v in list(names.items()):
                if v == e['from']:
                    names[k] = e['to']
            names[e['from']] = e['to']

    def ren(x):
        cid, dot, pin = str(x).partition('.')
        return names.get(cid, cid) + dot + pin
    out = []
    for cir, e in _LOG:
        op = e.get('op')
        if op == 'add':
            vals = ', '.join(f'{k} = {v}' for k, v in (e.get('params') or {}).items())
            out.append(f'+ {ren(e["id"])}: {e.get("name", e.get("type"))}' + (f' · {vals}' if vals else ''))
        elif op == 'connect':
            out.append(f'  {ren(e["a"])} — {ren(e["b"])}')
        elif op == 'ground':
            out.append(f'  {ren(e["a"])} — γείωση')
        elif op == 'set':
            out.append(f'  {ren(e["id"])}.{e["k"]} = {e.get("text", e.get("v"))}')
        elif op == 'values':
            out.append(f'  {ren(e["key"])} = ' + ', '.join(e.get('texts') or []) + f' ({e["n"]} τιμές: μία προσομοίωση ανά τιμή)')
        elif op == 'remove':
            out.append(f'- {ren(e["id"])}' + (f' και {e["wires"]} σύρματα' if e.get('wires') else ''))
        elif op == 'disconnect':
            out.append(f'  ✕ {ren(e["a"])} — {ren(e["b"])}')
        elif op == 'kept':
            out.append(f'  (το id {e["name"]} υπάρχει ήδη· το νέο στοιχείο έμεινε {e["id"]})')
        elif op == 'replaced':
            out.append(f'  (στη θέση του παλιού {e["id"]}' + (f', με τα {e["wires"]} σύρματά του)' if e.get('wires') else ')'))
    return out
