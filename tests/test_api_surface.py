"""The public API written down (3.18, a base for 4.0): tools/api_surface.py reads it from the code, the committed copy is
up to date, and a removal or a lost parameter stops it."""
import json
import shutil
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import api_surface  # noqa: E402


@unittest.skipIf(shutil.which('node') is None, 'Node.js not installed (the parts catalog is read in Node).')
class ApiSurface(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.now = api_surface.current()

    def test_committed_copy_is_up_to_date(self):
        self.assertEqual(api_surface.main(['--check']), 0)

    def test_every_surface_is_read(self):
        n = {g: len(v) for g, v in self.now.items()}
        self.assertEqual(set(n), set(api_surface.GROUPS))
        self.assertTrue(all(v > 0 for v in n.values()), n)
        self.assertIn('t_end', self.now['pcl']['pcl.Project.run']['params'])
        self.assertIn('python -m pcl run', self.now['cli'])
        self.assertIn('/api/batch_sim', self.now['server'])
        self.assertEqual(self.now['link']['M.set']['perm'], 'project.write')
        self.assertIn('PclApp.setParam', self.now['matlab'])
        self.assertIn('action:run', self.now['scenario'])
        # the project file: a part's parameters and every pin it can have (3.18: the bus pin of the three-phase source)
        self.assertIn('conn', self.now['project']['part:VAC3']['params'])
        self.assertEqual(set(self.now['project']['part:VAC3']['pins']), {'a', 'b', 'c', 'n', 'abc'})
        self.assertIn('name', self.now['project']['file.wire']['params'])
        self.assertIn('version', self.now['project']['file']['params'])

    def test_a_removal_or_a_lost_parameter_breaks(self):
        old = json.loads(json.dumps(api_surface.merged({'groups': {}, 'removed': []}, self.now, '3.18')))
        old['groups']['pcl']['pcl.Project.run']['params'].append('gone')
        old['groups']['server']['/api/old'] = {'params': [], 'since': '3.0'}
        added, broken = api_surface.compare(old, self.now)
        self.assertEqual(sorted(b[1] for b in broken), ['/api/old', 'pcl.Project.run'])
        self.assertEqual(added, [])
        # adding a parameter or an entry never breaks
        new = {g: {k: dict(e) for k, e in v.items()} for g, v in self.now.items()}
        new['pcl']['pcl.Project.run'] = {'params': self.now['pcl']['pcl.Project.run']['params'] + ['extra']}
        new['server']['/api/new'] = {'params': []}
        added, broken = api_surface.compare(api_surface.merged({'groups': {}, 'removed': []}, self.now, '3.18'), new)
        self.assertEqual(broken, [])
        self.assertEqual(added, [('server', '/api/new')])


    def test_experimental_surface(self):
        # 3.19 (question 1 of 3.18): AI control and the workbench are listed but stay out of the rule of 4.x
        self.assertTrue(api_surface.experimental('pcl', 'pcl.control.InverseTrainer'))
        self.assertTrue(api_surface.experimental('pcl', 'pcl.workbench.prepare'))
        self.assertFalse(api_surface.experimental('pcl', 'pcl.Project.run'))
        snap = api_surface.merged({'groups': {}, 'removed': []}, self.now, '3.19')
        self.assertIn('pcl.control.', snap['experimental']['pcl'])
        self.assertIn('πειρ.', api_surface.report(snap))
        # the 3.19 additions: events from a run, the B1 blocks, units on a constant and a gain, the frame of a Mux
        self.assertIn('events', self.now['pcl']['pcl.Project.run']['params'])
        for t in ('F2', 'RLIM', 'RT', 'EDGE'):
            self.assertIn('part:' + t, self.now['project'])
        self.assertIn('unit', self.now['project']['part:CONST']['params'])
        self.assertIn('frame', self.now['project']['part:MUX']['params'])

    def test_the_surface_of_4_19_4(self):
        # the picture of a network, the network files and the RAW reader are experimental; what a study request can carry (a file, the
        # changes, the picture) and the label of a bus are stable additions
        for k in ('pcl.netview.view', 'pcl.netview.svg', 'pcl.netview.dxf', 'pcl.netfile.read', 'pcl.netfile.read_file', 'pcl.netfile.write', 'pcl.netfile.apply',
                  'pcl.netfile.describe', 'pcl.netfile.summary', 'pcl.psse.read', 'pcl.psse.write'):
            self.assertTrue(api_surface.experimental('pcl', k), k)
            self.assertIn(k, self.now['pcl'], k)
        for k in ('pcl.study.open_file', 'pcl.study.save_file', 'pcl.study.view', 'pcl.study.run', 'pcl.network.Network.bus'):
            self.assertFalse(api_surface.experimental('pcl', k), k)
            self.assertIn(k, self.now['pcl'], k)
        self.assertEqual(self.now['pcl']['pcl.network.Network.bus']['params'][-1], 'label')
        self.assertEqual(self.now['pcl']['pcl.netview.view']['params'], ['net', 'off'])
        import run
        for a in ('network_view', 'network_open', 'network_save'):
            self.assertIn(a, run.ACTIONS)
        # the optimal power flow with security: the module is experimental, the method of the network and the study are there
        for k in ('pcl.scopf.solve', 'pcl.scopf.screen'):
            self.assertTrue(api_surface.experimental('pcl', k), k)
            self.assertIn(k, self.now['pcl'], k)
        self.assertIn('pcl.network.Network.scopf', self.now['pcl'])
        self.assertEqual(self.now['pcl']['pcl.opf.solve']['params'][-2:], ['extra', 'acdc'])           # (4.21: the stations of the OPF AC/DC after it)
        from pcl import study
        self.assertIn('scopf', study.STUDIES)

    def test_the_surface_of_4_20_3(self):
        """4.20.3: the grid-forming control has the DC control (10) for every law (dcc, with the output idc), the current
        limitation through the power set-point (plim, ith, gp) and, for dVOC, the angle κ and the initial amplitude (kap, E0);
        no new point of the API."""
        g = self.now['project']['part:GFMC']
        for k in ('dcc', 'plim', 'ith', 'gp', 'kap', 'E0'):
            self.assertIn(k, g['params'])
        self.assertIn('idc', g['pins'])
        self.assertGreaterEqual(sum(len(v) for v in self.now.values()), 836)        # 836 then; 4.21 adds points

    def test_the_surface_of_4_20_2(self):
        """4.20.2: the grid-forming control has two more laws, dVOC and matching control, with the gains of the amplitude of the
        matching (kpm, kim, mu0), its DC losses (Gdc) and its output idc (the DC current reference); no new point of the API."""
        g = self.now['project']['part:GFMC']
        for k in ('kpm', 'kim', 'mu0', 'Gdc'):
            self.assertIn(k, g['params'])
        self.assertIn('idc', g['pins'])
        self.assertGreaterEqual(sum(len(v) for v in self.now.values()), 836)

    def test_the_surface_of_4_20_1(self):
        """4.20.1: the B4 data and its builder are experimental (in pcl.dcgrid); VSC2 has the DC voltage of its start (Vdc0)."""
        from pcl import network
        for f in ('cigre_b4', 'b4_line_data', 'b4_network'):
            self.assertIn('pcl.dcgrid.' + f, self.now['pcl'])
            self.assertTrue(api_surface.experimental('pcl', 'pcl.dcgrid.' + f))
        self.assertIn('Vdc0', self.now['project']['part:VSC2']['params'])
        # one more case among the ones that are not in CASES (it is the B4 of the book, not an IEEE network)
        self.assertEqual((network.MORE[:3], len(network.CASES)), (('harmonic14', 'mtdc5', 'b4'), 10))          # (4.21: case5_acdc after them)

    def test_the_surface_of_4_20(self):
        """4.20: the DC grids: the module pcl.dcgrid is experimental; the DC buses, lines and converters of a Network, its AC/DC
        load flow and the study 'acdc' are stable additions; every option of the routine is an option of the study."""
        from pcl import study
        self.assertTrue(api_surface.experimental('pcl', 'pcl.dcgrid.acdc_flow'))
        self.assertTrue(api_surface.experimental('pcl', 'pcl.dcgrid.DCGrid.flow'))
        for m in ('dc_bus', 'dc_line', 'vsc', 'dc_grid', 'acdc_flow'):
            self.assertIn('pcl.network.Network.' + m, self.now['pcl'])
            self.assertFalse(api_surface.experimental('pcl', 'pcl.network.Network.' + m))
        self.assertEqual(study.STUDIES[11], 'acdc')                       # (5.0.11: 'sc' after it)
        # (4.21: the modes of the study: the OPF AC/DC and N−1 AC/DC have their own options)
        self.assertEqual(set(study.OPTIONS['acdc']) - {'set', 'out', 'mode', 'flow_limits', 'start', 'outages'}, set(self.now['pcl']['pcl.network.Network.acdc_flow']['params']))

    def test_the_surface_of_4_21(self):
        """4.21: the DC/DC converter and the dispatcher, the OPF AC/DC and N−1 AC/DC are stable additions of the Network (their
        routines in pcl.dcgrid experimental, as the module); the phasors and the measurements from EMT of the state estimation and
        the spectrum from EMT of the harmonic load flow are experimental, as their modules; two parts, the DC/DC converter and
        the phasor measurement unit; the plain load flow has q_limits='side'."""
        from pcl import network, study
        for m in ('dcdc', 'dc_dispatcher', 'acdc_opf', 'acdc_contingency'):
            self.assertFalse(api_surface.experimental('pcl', 'pcl.network.Network.' + m), m)
        for k in ('pcl.dcgrid.DCGrid.dcdc', 'pcl.dcgrid.DCGrid.dispatcher', 'pcl.dcgrid.q_range', 'pcl.dcgrid.acdc_opf', 'pcl.dcgrid.acdc_contingency',
                  'pcl.se.from_emt', 'pcl.se.tve', 'pcl.se.pmu_start', 'pcl.harmonic.spectrum_from'):
            self.assertTrue(api_surface.experimental('pcl', k), k)
            self.assertIn(k, self.now['pcl'], k)
        for t in ('DCDC', 'PMU3'):
            self.assertIn('part:' + t, self.now['project'])
        self.assertEqual(set(self.now['project']['part:PMU3']['params']), {'f', 'np', 'ref', 'conn'})
        self.assertIn('limits', self.now['pcl']['pcl.network.Network.acdc_flow']['params'])
        for k in ('pmu', 'currents', 'emt'):
            self.assertIn(k, self.now['pcl']['pcl.se.run']['params'])
            self.assertIn(k, study.OPTIONS['se'])
        self.assertIn('spectra', study.OPTIONS['harmonic'])
        self.assertEqual(network.MORE[3], 'case5_acdc')                              # (5.1: two_area after it)
        self.assertGreaterEqual(sum(len(v) for v in self.now.values()), 851)        # 851 then; 4.22 adds points

    def test_the_surface_of_4_22(self):
        """4.22: the insulation co-ordination (pcl.insulation), the method of characteristics (pcl.surge) and the places on the
        earth (pcl.geo) are experimental, as new modules; the study 'insulation' and the formats of a request are stable
        additions; one part, the disconnector, and new parameters of the line, the gap and the tower."""
        from pcl import study
        for k in ('pcl.insulation.coordinate', 'pcl.insulation.protective_zone', 'pcl.surge.solve', 'pcl.surge.from_project', 'pcl.geo.to_geojson',
                  'pcl.geo.from_geojson', 'pcl.geo.project', 'pcl.geo.haversine'):
            self.assertTrue(api_surface.experimental('pcl', k), k)
            self.assertIn(k, self.now['pcl'], k)
        self.assertIn('insulation', study.STATION_STUDIES)
        self.assertEqual(set(self.now['project']['part:DS']['params']), {'op', 't0', 'Ts', 'Um', 'Rarc', 'ext', 'Iext', 'Roff'})
        for p in ('Dco', 'dco', 'erco', 'kv', 'v0'):
            self.assertIn(p, self.now['project']['part:TL']['params'])
        for p in ('model', 'Zt1', 'Zt2', 'gam', 'arms', 'h1', 'h2', 'h3', 'Kp', 'E0p', 'Kn', 'E0n'):
            self.assertIn(p, self.now['project']['part:TOWER']['params'])
        self.assertGreaterEqual(sum(len(v) for v in self.now.values()), 886)        # 886 then; 4.23 adds points

    def test_the_surface_of_4_23(self):
        """4.23: the numerical core of RMS dynamics and small-signal stability (pcl.rms) is experimental, as a new module; the
        four settings of the solver in time (the watched record, the base of a refactorization, the kernel) are stable
        additions of the file."""
        for k in ('pcl.rms.System', 'pcl.rms.System.simulate', 'pcl.rms.System.eigen', 'pcl.rms.System.cct', 'pcl.rms.System.batch',
                  'pcl.rms.System.reduced_y', 'pcl.rms.Classical', 'pcl.rms.TwoAxis'):
            self.assertTrue(api_surface.experimental('pcl', k), k)
            self.assertIn(k, self.now['pcl'], k)
        for k in ('rec', 'recKeys', 'refBase', 'kernel'):
            self.assertIn(k, self.now['project']['file.solve']['params'])

    def test_the_surface_of_4_24(self):
        """4.24: subnetworks at the lines and multirate: Project.split and its result, and the four settings of the file
        (split, groups, rates, rateMax, smooth), all stable additions."""
        self.assertIn('pcl.Project.split', self.now['pcl'])
        self.assertIn('pcl.SplitResult', self.now['pcl'])
        for k in ('split', 'groups', 'rates', 'rateMax', 'smooth'):
            self.assertIn(k, self.now['project']['file.solve']['params'])
        self.assertGreaterEqual(sum(len(v) for v in self.now.values()), 922)

    def test_the_surface_of_5_0(self):
        """5.0: the study folder. Project.run(folder=…) is a stable addition, the reader pcl.results is experimental (the
        format may grow with the infrastructure of the digital twins), and the server has /api/study and /api/study_data."""
        self.assertIn('folder', self.now['pcl']['pcl.Project.run']['params'])
        for k in ('pcl.results.open', 'pcl.results.runs', 'pcl.results.diff', 'pcl.results.Source', 'pcl.results.Source.read'):
            self.assertIn(k, self.now['pcl'], k)
            self.assertTrue(api_surface.experimental('pcl', k), k)
        for k in ('/api/study', '/api/study_data'):
            self.assertIn(k, self.now['server'])
        self.assertGreaterEqual(sum(len(v) for v in self.now.values()), 932)

    def test_the_surface_of_5_0_1(self):
        """5.0.1: the saturable core. One new part (LSAT, the nonlinear inductor) and new parameters of XFMR and XF3, only
        additions (the defaults give the netlist of 5.0)."""
        self.assertEqual(self.now['project']['part:LSAT']['params'], ['tab', 'Lair', 'init', 'psi0'])
        for k in ('mpos', 'sat', 'satTab', 'psiK', 'Lair', 'psi0'):
            self.assertIn(k, self.now['project']['part:XFMR']['params'], k)
        for k in ('sat', 'psiK', 'satTab', 'satRms', 'Xac', 'psiRa', 'psiRb', 'psiRc', 'mpos', 'xs1'):
            self.assertIn(k, self.now['project']['part:XF3']['params'], k)
        # decision 355: the line without distortion (TL) and the CP line from data per mode (TLM, src 'modal')
        self.assertIn('loss', self.now['project']['part:TL']['params'])
        for k in ('src', 'nph', 'lu', 'mlen', 'mspec', 'transp', 'mdata', 'mti', 'mloss'):
            self.assertIn(k, self.now['project']['part:TLM']['params'], k)
        self.assertGreaterEqual(sum(len(v) for v in self.now.values()), 933)

    def test_the_surface_of_5_0_2(self):
        """5.0.2: every window moves and grows, and the menu «Παράθυρα» (ROADMAP §94 point 6 and step α). All of it is of the
        page (winframe.js, panels.js): no new point of the API, of the file format or of the server."""
        self.assertGreaterEqual(sum(len(v) for v in self.now.values()), 933)

    def test_the_surface_of_5_0_3(self):
        """5.0.3: the equivalent of the rest of the network at the fundamental. pcl.equivalent is experimental (split,
        reduce, compare); Network.equivalent is a stable addition."""
        for k in ('pcl.equivalent.split', 'pcl.equivalent.reduce', 'pcl.equivalent.compare', 'pcl.equivalent.EquivalentError'):
            self.assertIn(k, self.now['pcl'], k)
            self.assertTrue(api_surface.experimental('pcl', k), k)
        self.assertEqual(self.now['pcl']['pcl.network.Network.equivalent']['params'], ['boundary', 'internal', 'kind', 'lf', 'slack', 'tol', 'mode'])
        self.assertFalse(api_surface.experimental('pcl', 'pcl.network.Network.equivalent'))
        self.assertGreaterEqual(sum(len(v) for v in self.now.values()), 938)        # 938 then; 5.0.4 adds points

    def test_the_surface_of_5_0_4(self):
        """5.0.4: the equivalent in EMT (CIGRE TB 39, Fig. 15). pcl.equivalent.emt_ports and to_emt are experimental; three
        options at the end of Network.to_emt and the part EQV3 are stable additions."""
        for k in ('pcl.equivalent.emt_ports', 'pcl.equivalent.to_emt'):
            self.assertIn(k, self.now['pcl'], k)
            self.assertTrue(api_surface.experimental('pcl', k), k)
        self.assertEqual(self.now['pcl']['pcl.network.Network.to_emt']['params'][:8], ['lf', 'machines', 'name', 't_end', 'hdiv', 'boundary', 'internal', 'fig'])   # (5.0.7 adds the keywords of the fit)
        self.assertFalse(api_surface.experimental('pcl', 'pcl.network.Network.to_emt'))
        self.assertIn('part:EQV3', self.now['project'])
        self.assertGreaterEqual(sum(len(v) for v in self.now.values()), 941)

    def test_the_surface_of_5_0_5(self):
        """5.0.5: the cards dock, float and go as tabs (dock.js), the scopes of a part in a submenu and a window with its
        pins, and run.py opens a window of its own (engine/appwin.py, --browser for a tab). All of it is of the page and of
        the start of the server: no new point of the API, of the file format or of the routes of the server."""
        self.assertGreaterEqual(sum(len(v) for v in self.now.values()), 941)
        self.assertNotIn('/api/dock', self.now['server'])

    def test_the_surface_of_5_0_6(self):
        """5.0.6: the study area chosen in the diagram (§94 step γ, §96 B.1): pcl.study.area and its route /api/network_area
        are stable additions, pcl.equivalent.area is experimental like the rest of the module. The diagram as a card, the
        lasso and two cards side by side are of the page: no point of the file format."""
        self.assertEqual(self.now['pcl']['pcl.study.area']['params'], ['data'])
        self.assertFalse(api_surface.experimental('pcl', 'pcl.study.area'))
        self.assertEqual(self.now['pcl']['pcl.equivalent.area']['params'], ['net', 'buses'])
        self.assertTrue(api_surface.experimental('pcl', 'pcl.equivalent.area'))
        self.assertIn('/api/network_area', self.now['server'])
        self.assertGreaterEqual(sum(len(v) for v in self.now.values()), 944)

    def test_the_surface_of_5_0_7(self):
        """5.0.7: the scan and the Foster circuit of Fig. 15a (§96 B.3): pcl.equivalent.scan, foster and foster_z are experimental
        like the rest of the module; emt_ports and to_emt take the keywords of the fit after their old ones; the page asks with
        the same route. In the file format, the EQV3 has the parameter F (its blocks) and the value '15a' of fig."""
        self.assertEqual(self.now['pcl']['pcl.equivalent.scan']['params'], ['net', 'boundary', 'internal', 'lf', 'machines', 'fmin', 'fmax', 'n', 'line', 'f', 'tol'])
        self.assertEqual(self.now['pcl']['pcl.equivalent.foster']['params'], ['f', 'Z1', 'Z0', 'f0', 'kmax', 'tol', 'pure', 'w0', 'ratio', 'nfev'])
        for k in ('scan', 'foster', 'foster_z'):
            self.assertTrue(api_surface.experimental('pcl', 'pcl.equivalent.' + k))
        self.assertEqual(self.now['pcl']['pcl.equivalent.emt_ports']['params'][:7], ['net', 'boundary', 'internal', 'lf', 'machines', 'fig', 'tol'])
        self.assertEqual(self.now['pcl']['pcl.equivalent.emt_ports']['params'][7:12], ['fmin', 'fmax', 'n', 'line', 'pure'])
        self.assertEqual(self.now['pcl']['pcl.network.Network.to_emt']['params'][8:], ['**foster_kw'])
        self.assertEqual([k for k in self.now['project']['part:EQV3']['params'] if k in ('F', 'conn')], ['F', 'conn'])
        self.assertGreaterEqual(sum(len(v) for v in self.now.values()), 947)

    def test_the_surface_of_5_0_8(self):
        """5.0.8: the command line (§98): pcl.console (the console of both kernels, and its commands for a script) and the
        route /api/console of the server are experimental; Project has a repr. No point of the file format."""
        self.assertEqual(self.now['pcl']['pcl.console.Console']['params'], ['page', 'names'])
        self.assertEqual(self.now['pcl']['pcl.console.Console.handle']['params'], ['req'])
        for k in ('Console', 'Console.push', 'plot', 'whos', 'save', 'load', 'show_data'):
            self.assertTrue(api_surface.experimental('pcl', 'pcl.console.' + k))
        self.assertIn('/api/console', self.now['server'])
        self.assertTrue(api_surface.experimental('server', '/api/console'))
        self.assertFalse(any(k.startswith('pcl.console._') for k in self.now['pcl']))
        self.assertGreaterEqual(sum(len(v) for v in self.now.values()), 978)

    def test_the_surface_of_5_0_9(self):
        """5.0.9: the FDNE of many ports (§96 B.3): pcl.equivalent.fdne, fdne_y and fdne_basis are experimental like the rest of
        the module; emt_ports takes passive after pure, and to_emt passes it on; the page asks with the same route. In the file
        format, the EQV3 has the parameter FD (its terms) and the value 'fdne' of fig."""
        self.assertEqual(self.now['pcl']['pcl.equivalent.fdne']['params'], ['f', 'Y1', 'Y0', 'f0', 'tol', 'mmax', 'w0', 'pure', 'passive', 'nfev'])
        self.assertEqual(self.now['pcl']['pcl.equivalent.fdne_y']['params'], ['sn', 'F'])
        for k in ('fdne', 'fdne_y', 'fdne_basis'):
            self.assertTrue(api_surface.experimental('pcl', 'pcl.equivalent.' + k))
        self.assertEqual(self.now['pcl']['pcl.equivalent.emt_ports']['params'][7:], ['fmin', 'fmax', 'n', 'line', 'pure', 'passive'])
        self.assertEqual(self.now['project']['part:EQV3']['params'][-3:], ['F', 'FD', 'conn'])
        self.assertGreaterEqual(sum(len(v) for v in self.now.values()), 981)

    def test_the_surface_of_5_0_10(self):
        """5.0.10: the badge of the GPU* beside «Engine» (decision 386): pcl.backend.status and the route /api/accel_info, both
        experimental like the GPU path. The layouts and the second screen (§94 δ–ε) are of the page only: no other point."""
        self.assertEqual(self.now['pcl']['pcl.backend.status']['params'], [])
        self.assertTrue(api_surface.experimental('pcl', 'pcl.backend.status'))
        self.assertIn('/api/accel_info', self.now['server'])
        self.assertTrue(api_surface.experimental('server', '/api/accel_info'))
        self.assertGreaterEqual(sum(len(v) for v in self.now.values()), 983)

    def test_the_surface_of_5_0_11(self):
        """5.0.11: the common model, step 1 (ROADMAP §70): the module pcl.model and Project.model, experimental; the request
        'model' of the scenarios; the rated cos φ of the GEN3 for IEC 60909-0 (cosr) in the file format."""
        for k in ('of', 'network', 'load_flow', 'short_circuit', 'faults_of', 'elements_of', 'ModelError'):
            self.assertTrue(api_surface.experimental('pcl', 'pcl.model.' + k), k)
        self.assertEqual(self.now['pcl']['pcl.model.network']['params'], ['m', 'study', 'fe', 'S_base'])
        self.assertTrue(api_surface.experimental('pcl', 'pcl.Project.model'))
        self.assertIn('action:model', self.now['scenario'])
        self.assertIn('cosr', self.now['project']['part:GEN3']['params'])
        self.assertFalse(any(k.startswith('pcl.model._') for k in self.now['pcl']))
        self.assertGreaterEqual(sum(len(v) for v in self.now.values()), 992)

    def test_the_surface_of_5_0_12(self):
        """5.0.12: the common model, step 2 (ROADMAP §70): the subcircuits, the TLM and the EQV3 go into the same pcl.model, with
        the model of the drawing at version 2 (experimental like the module): no new point."""
        from pcl import model
        self.assertGreaterEqual(model.VERSION, 2)                       # (5.0.13: 3, the controls of a GEN3)
        self.assertEqual(self.now['pcl']['pcl.model.network']['params'], ['m', 'study', 'fe', 'S_base'])
        self.assertFalse(any(k.startswith('pcl.model._') for k in self.now['pcl']))
        self.assertGreaterEqual(sum(len(v) for v in self.now.values()), 992)

    def test_the_surface_of_5_0_13(self):
        """5.0.13: the RMS dynamics of a network (ROADMAP §101 step 1): Network.dynamic, experimental like pcl.rms; the models of
        pcl.rms (Unit with its limits, ExpLoad, typical, System.quantities) and of a drawing (pcl.model.machines_of, events_of, dynamic), with
        the model of the drawing at version 3; the study 'rms' of pcl.study, a stable addition."""
        from pcl import model, study
        self.assertGreaterEqual(model.VERSION, 3)                                      # (4 from 5.0.16)
        for k in ('pcl.network.Network.dynamic', 'pcl.rms.Unit', 'pcl.rms.Unit.limits', 'pcl.rms.ExpLoad', 'pcl.rms.typical', 'pcl.rms.System.quantities',
                  'pcl.model.machines_of', 'pcl.model.events_of', 'pcl.model.dynamic'):
            self.assertIn(k, self.now['pcl'])
            self.assertTrue(api_surface.experimental('pcl', k), k)
        self.assertEqual(self.now['pcl']['pcl.network.Network.dynamic']['params'][:3], ['t_end', 'events', 'machines'])
        self.assertIn('rms', study.STUDIES)
        self.assertGreaterEqual(sum(len(v) for v in self.now.values()), 1006)        # 1006 then; 5.0.14 adds points

    def test_the_surface_of_5_0_14(self):
        """5.0.14: the converters in RMS (ROADMAP §101 step 2): Converter (grid-forming and grid-following, with storage), SVC and
        Statcom of pcl.rms, experimental like the module; the model of the drawing stays at version 3."""
        from pcl import model
        self.assertGreaterEqual(model.VERSION, 3)                                      # (4 from 5.0.16)
        for k in ('pcl.rms.Converter', 'pcl.rms.Converter.outputs', 'pcl.rms.SVC', 'pcl.rms.SVC.limits', 'pcl.rms.Statcom', 'pcl.rms.Statcom.outputs'):
            self.assertIn(k, self.now['pcl'])
            self.assertTrue(api_surface.experimental('pcl', k), k)
        self.assertEqual(self.now['pcl']['pcl.rms.Converter']['params'][:4], ['names', 'bus', 'p', 'kind'])
        self.assertGreaterEqual(sum(len(v) for v in self.now.values()), 1021)        # 1021 then; 5.0.15 adds points

    def test_the_surface_of_5_0_15(self):
        """5.0.15: HVDC and DC grids in RMS (ROADMAP §101 step 2): the device HVDC of pcl.rms and the DCS2 of b4dcs2 in pcl.dcgrid,
        experimental like the modules; the new parameters at the end of Network.dc_line (L, C) and Network.dynamic (stations), the
        control 'Vf' of Network.vsc (a value of an existing parameter), the control 'pi' of a grid-following converter (cc)."""
        for k in ('pcl.rms.HVDC', 'pcl.rms.HVDC.outputs', 'pcl.rms.HVDC.find', 'pcl.dcgrid.b4_dcs2_network', 'pcl.dcgrid.b4_dcs2_stations'):
            self.assertIn(k, self.now['pcl'])
            self.assertTrue(api_surface.experimental('pcl', k), k)
        self.assertEqual(self.now['pcl']['pcl.network.Network.dc_line']['params'][-2:], ['L', 'C'])
        ps = self.now['pcl']['pcl.network.Network.dynamic']['params']
        self.assertEqual(ps[ps.index('slow_after') + 1], 'stations')                 # the last then (5.1.2: modes after it)
        self.assertEqual(self.now['pcl']['pcl.rms.Converter']['params'][-1], 'cc')
        self.assertGreaterEqual(sum(len(v) for v in self.now.values()), 1029)       # 1029 then; 5.0.16 adds points

    def test_the_surface_of_5_0_16(self):
        """5.0.16: the converters and the HVDC stations of the drawing in RMS (ROADMAP §101 step 2): converters_of and stations_of of
        pcl.model (experimental like the module, the model of the drawing at version 4), the current source of a DC grid
        (Network.dc_source, experimental), the capacitance of a DC bus at the end of Network.dc_bus (C), the option 'stations' of the
        study 'rms'."""
        from pcl import model, study
        self.assertGreaterEqual(model.VERSION, 4)                                      # (5 from 5.0.17)
        for k in ('pcl.model.converters_of', 'pcl.model.stations_of', 'pcl.network.Network.dc_source'):
            self.assertIn(k, self.now['pcl'])
            self.assertTrue(api_surface.experimental('pcl', k), k)
        self.assertFalse(api_surface.experimental('pcl', 'pcl.network.Network.dc_bus'))
        self.assertEqual(self.now['pcl']['pcl.network.Network.dc_bus']['params'][-1], 'C')
        self.assertEqual(self.now['pcl']['pcl.network.Network.dc_source']['params'], ['bus', 'I', 'name'])
        self.assertIn('stations', study.OPTIONS['rms'])
        self.assertGreaterEqual(sum(len(v) for v in self.now.values()), 1032)       # 1032 then

    def test_the_surface_of_5_0_17(self):
        """5.0.17: the stations of the drawing with the terminal n off the ground (ROADMAP §101 step 2): the model of the drawing at
        version 5 (its grids of pairs of poles), no new points; the limiter of the DC overvoltage of a station of pcl.rms.HVDC as
        data of the station (ovl, V_dc,max, k_ov), off by default (the stations of the API as in 5.0.15)."""
        from pcl import model, rms
        self.assertGreaterEqual(model.VERSION, 5)                                      # (6 from 5.1.7)
        self.assertEqual({k: rms.STATION_DEFAULTS[k] for k in ('ovl', 'Vdcmax', 'kov')}, {'ovl': 0.0, 'Vdcmax': 1.1, 'kov': 10.0})
        self.assertGreaterEqual(sum(len(v) for v in self.now.values()), 1032)       # 1032 then

    def test_the_surface_of_5_0_18(self):
        """5.0.18: the grid-forming station of hvdc_gfm in RMS (ROADMAP §101 step 2): no new points; a station of pcl.rms.HVDC
        with the model 'gfm' takes the data of its law under the names of a grid-forming converter of pcl.rms (GFM_DEFAULTS, and
        law, avc, Pref, Qref, Vref, Uref); the model of the drawing stays at version 5."""
        from pcl import model, rms
        self.assertGreaterEqual(model.VERSION, 5)                                      # (6 from 5.1.7)
        self.assertEqual(rms.GFM_STATION_KEYS, set(rms.GFM_DEFAULTS) | {'law', 'avc', 'Pref', 'Qref', 'Vref', 'Uref'})
        self.assertGreaterEqual(sum(len(v) for v in self.now.values()), 1032)       # 1032 then

    def test_the_surface_of_5_1(self):
        """5.1: the two-area system and the excitation systems of IEEE Std 421.5 in RMS (ROADMAP §101 step 1): the case two_area
        after the others of MORE, pcl.rms.two_area_machines (one new point); the excitation 'ac1a' and the stabilizers 'pss1a',
        'pss2b' as data of a unit (the 'pss' and the excitations of 5.0.13 as they were, the saturation of the DC1A by two
        points or V_X of the book only when given)."""
        from pcl import model, network, rms
        self.assertEqual(network.MORE[-1], 'two_area')
        self.assertGreaterEqual(model.VERSION, 5)                                      # (6 from 5.1.7)
        self.assertEqual(set(rms.AVR_DEFAULTS), {'st1a', 'dc1a', 'ac1a'})
        self.assertEqual(rms.PSS_TYPES, ('pss', 'pss1a', 'pss2b'))
        self.assertEqual(self.now['pcl']['pcl.rms.two_area_machines']['params'], ['excitation', 'limits'])
        self.assertEqual({k: rms.AVR_DEFAULTS['dc1a'][k] for k in ('E1', 'SE1', 'E2', 'SE2', 'VXEXP')},
                         {'E1': None, 'SE1': None, 'E2': None, 'SE2': None, 'VXEXP': 0.0})
        self.assertGreaterEqual(sum(len(v) for v in self.now.values()), 1033)       # 1033 then

    def test_the_surface_of_5_1_2(self):
        """5.1.2: the two-area system in EMT and in the card «Δυναμική RMS» (ROADMAP §101 step 1): no new points; one new parameter at
        the end of Network.dynamic (modes, False by default: the result as it was), the option 'modes' of the study 'rms'; the model of
        the drawing stays at version 5."""
        from pcl import model, study
        self.assertGreaterEqual(model.VERSION, 5)                                      # (6 from 5.1.7)
        self.assertEqual(self.now['pcl']['pcl.network.Network.dynamic']['params'][-2:], ['stations', 'modes'])
        self.assertEqual(study.OPTIONS['rms'][-2:], ('stations', 'modes'))
        self.assertGreaterEqual(sum(len(v) for v in self.now.values()), 1033)       # 1033 then

    def test_the_surface_of_5_1_4(self):
        """5.1.4: the wind turbines of IEC 61400-27-1 in RMS (ROADMAP §101): the device pcl.rms.Wind with the methods of a kind
        (init, eval, limits, outputs: five new points, experimental as all of pcl.rms); a generator with the model 'wt4a' or 'wt4b'
        in the machines of Network.dynamic (no new parameter); the event 'qref'; the model of the drawing stays at version 5."""
        from pcl import model, rms
        self.assertGreaterEqual(model.VERSION, 5)                                      # (6 from 5.1.7)
        self.assertEqual(rms.WIND_MODELS, ('wt4a', 'wt4b'))
        for k in ('Wind', 'Wind.init', 'Wind.eval', 'Wind.limits', 'Wind.outputs'):
            self.assertIn('pcl.rms.' + k, self.now['pcl'])
            self.assertTrue(api_surface.experimental('pcl', 'pcl.rms.' + k), k)
        self.assertEqual(self.now['pcl']['pcl.network.Network.dynamic']['params'][-1], 'modes')
        self.assertGreaterEqual(sum(len(v) for v in self.now.values()), 1038)       # 1038 then

    def test_the_surface_of_5_1_5(self):
        """5.1.5: the LCC link in the load flow AC/DC and in RMS (ROADMAP §101 step 2): the element Network.lcc, the module pcl.lcc
        (operating_point, consts, pf_parts, vdcol, benchmark_network, LCCError) and the device pcl.rms.LCC with the methods of a kind
        (init, eval, limits, outputs): twelve new points, all experimental; no new parameter of Network.dynamic or of acdc_flow (the
        events 'iord', 'dcfault', 'dcclear'); the model of the drawing stays at version 5."""
        from pcl import model
        self.assertGreaterEqual(model.VERSION, 5)                                      # (6 from 5.1.7)
        new = ['pcl.network.Network.lcc'] + ['pcl.lcc.' + k for k in ('LCCError', 'pf_parts', 'consts', 'vdcol', 'operating_point', 'benchmark_network')] + \
            ['pcl.rms.' + k for k in ('LCC', 'LCC.init', 'LCC.eval', 'LCC.limits', 'LCC.outputs')]
        for k in new:
            self.assertIn(k, self.now['pcl'])
            self.assertTrue(api_surface.experimental('pcl', k), k)
        self.assertEqual(self.now['pcl']['pcl.network.Network.dynamic']['params'][-1], 'modes')
        self.assertEqual(self.now['pcl']['pcl.network.Network.acdc_flow']['params'], ['method', 'tol', 'max_iter', 'flat', 'q_limits', 'limits'])
        self.assertGreaterEqual(sum(len(v) for v in self.now.values()), 1050)

    def test_the_surface_of_5_1_6(self):
        """5.1.6: the LCC link, continued: the tap changers in the steady state (pcl.lcc.tap_step, operating_point_taps), two new
        points, experimental; consts with the tap positions (n); the losses, the tap changers, the commutation failure and the half
        steps of backward Euler as data of the stations and of the device (no new parameter of Network.dynamic or of acdc_flow);
        the model of the drawing stays at version 5."""
        from pcl import model
        self.assertGreaterEqual(model.VERSION, 5)                                      # (6 from 5.1.7)
        for k in ('pcl.lcc.tap_step', 'pcl.lcc.operating_point_taps'):
            self.assertIn(k, self.now['pcl'])
            self.assertTrue(api_surface.experimental('pcl', k), k)
        self.assertEqual(self.now['pcl']['pcl.lcc.consts']['params'], ['e', 'Ur', 'Ui', 'n'])
        self.assertEqual(self.now['pcl']['pcl.network.Network.dynamic']['params'][-1], 'modes')
        self.assertEqual(self.now['pcl']['pcl.network.Network.acdc_flow']['params'], ['method', 'tol', 'max_iter', 'flat', 'q_limits', 'limits'])
        self.assertGreaterEqual(sum(len(v) for v in self.now.values()), 1052)                  # (1092 from 5.1.8)

    def test_the_surface_of_5_1_7(self):
        """5.1.7: the LCC link as a part of the drawing and in the card «Δυναμική RMS» (ROADMAP §101 step 2): no new points; the
        model of the drawing at version 6 (the stations LCCS, the filters FILT3 and the links lcc); the link of the drawing as
        Network.lcc with the parameters of 5.1.5 (no new parameter of Network.lcc, Network.dynamic or acdc_flow)."""
        from pcl import model
        self.assertEqual(model.VERSION, 6)
        self.assertIn('LCCS', model.TYPES)
        self.assertIn('FILT3', model.TYPES)
        self.assertEqual(self.now['pcl']['pcl.network.Network.dynamic']['params'][-1], 'modes')
        self.assertEqual(self.now['pcl']['pcl.network.Network.acdc_flow']['params'], ['method', 'tol', 'max_iter', 'flat', 'q_limits', 'limits'])
        self.assertGreaterEqual(sum(len(v) for v in self.now.values()), 1052)                  # (1092 from 5.1.8)

    def test_the_surface_of_5_1_8(self):
        """5.1.8: circuits from code (ROADMAP §104 step 2): pcl.compose, experimental: the Circuit (a pcl.Project with add,
        connect, disconnect, remove, set, get, check, free, part, parts, rename, adopt, sim, draw), Part, Pin, Wave, Run, Runs,
        the commands (circuit, current_circuit, sim, draw, check, connect, remove, parts, describe, plot) and one point for the
        constructors of every type of part (R(…), VDC(…)): 40 new points, none removed."""
        for k in ('pcl.compose.Circuit.add', 'pcl.compose.Circuit.connect', 'pcl.compose.Circuit.remove', 'pcl.compose.sim', 'pcl.compose.<τύπος>'):
            self.assertIn(k, self.now['pcl'])
            self.assertTrue(api_surface.experimental('pcl', k))
        self.assertEqual(self.now['pcl']['pcl.compose.Circuit.add']['params'], ['type', 'id', 'at', '**params'])
        self.assertEqual(self.now['pcl']['pcl.compose.<τύπος>']['params'], ['*value', 'id', 'at', '**params'])
        self.assertEqual(sum(len(v) for v in self.now.values()), 1092)

    def test_the_surface_of_4_19_5(self):
        # one setting of the solver more in the file format: the end of a piece of run() on the event that lies within eps after it
        # ('off': the path of before 4.19.5, for comparison)
        self.assertIn('evSnap', self.now['project']['file.solve']['params'])   # (4.23 adds settings after it)
        # the continuation load flow: the module is experimental, the method of the network and the study are stable additions
        self.assertTrue(api_surface.experimental('pcl', 'pcl.cpf.run'))
        self.assertEqual(self.now['pcl']['pcl.cpf.run']['params'], ['net', 'direction', 'q_limits', 'step', 'dV', 'lower', 'stop', 'V_stop', 'max_points', 'tol'])
        self.assertIn('pcl.network.Network.cpf', self.now['pcl'])
        self.assertFalse(api_surface.experimental('pcl', 'pcl.network.Network.cpf'))
        from pcl import netview, study
        self.assertIn('cpf', study.STUDIES)
        self.assertEqual(set(study.OPTIONS['cpf']), set(self.now['pcl']['pcl.cpf.run']['params'][1:]))      # every option of the routine is an option of the study
        self.assertIn('collapse', netview.LAYERS)
        # the sweep with compensation: six points of pcl.powerflow, a method by its name and not a proposal of the engine
        from pcl import powerflow
        for k in ('Tree', 'Tree.solve', 'Tree.patterns', 'Case.link_tree', 'sweep_comp', 'breakpoint_matrix'):
            self.assertIn('pcl.powerflow.' + k, self.now['pcl'])
        self.assertIn('sweepc', powerflow.METHODS)
        # state estimation: the module is experimental, Network.estimate and the study 'se' are stable additions
        self.assertTrue(api_surface.experimental('pcl', 'pcl.se.run'))
        self.assertFalse(api_surface.experimental('pcl', 'pcl.network.Network.estimate'))
        self.assertEqual(self.now['pcl']['pcl.se.run']['params'][:2], ['net', 'measurements'])
        self.assertEqual(set(study.OPTIONS['se']), set(self.now['pcl']['pcl.se.run']['params'][1:]))        # every option of the routine is an option of the study
        self.assertEqual((study.STUDIES[9], netview.DEFAULT['se']), ('se', 'residual'))           # (4.20: 'acdc' after them; 5.0.11: 'sc')
        self.assertIn('residual', netview.LAYERS)
        # the harmonic load flow: the module is experimental, Network.harmonics and the study are stable; a load may carry a spectrum
        # and a shunt may be a capacitor or a tuned filter (two parameters and three more on methods that were there)
        self.assertTrue(api_surface.experimental('pcl', 'pcl.harmonic.run'))
        self.assertFalse(api_surface.experimental('pcl', 'pcl.network.Network.harmonics'))
        self.assertEqual(set(study.OPTIONS['harmonic']), set(self.now['pcl']['pcl.harmonic.run']['params'][1:]))
        self.assertEqual(self.now['pcl']['pcl.network.Network.load']['params'][-2:], ['spectrum', 'delta'])
        self.assertEqual(self.now['pcl']['pcl.network.Network.shunt']['params'][-3:], ['R', 'X', 'B'])
        self.assertEqual((study.STUDIES[10], netview.DEFAULT['harmonic']), ('harmonic', 'thd'))     # (5.0.11: 'sc' at the end)
        from pcl import network
        self.assertEqual((network.MORE[:2], len(network.CASES)), (('harmonic14', 'mtdc5'), 10))
        # the three-phase load flow of a feeder: the module is experimental, the study is a stable addition with its own list (its
        # network is a feeder and not a Network); every option of the routine is an option of the study
        from pcl import unbalanced
        self.assertTrue(api_surface.experimental('pcl', 'pcl.unbalanced.run'))
        self.assertEqual(self.now['pcl']['pcl.unbalanced.run']['params'], ['feeder', 'regulators', 'spread', 'tol', 'max_iter'])
        self.assertEqual(set(study.OPTIONS['unbalanced']), set(self.now['pcl']['pcl.unbalanced.run']['params'][1:]))
        for k in ('Feeder', 'Feeder.bus', 'Feeder.set_source', 'Feeder.config', 'Feeder.line', 'Feeder.switch', 'Feeder.transformer', 'Feeder.regulator', 'Feeder.load', 'Feeder.distributed',
                  'Feeder.capacitor', 'Feeder.to_dict', 'Feeder.from_dict', 'Feeder.run', 'case_data', 'case_solution', 'as_network', 'sequence'):
            self.assertIn('pcl.unbalanced.' + k, self.now['pcl'])
        self.assertEqual((study.FEEDER_STUDIES, netview.DEFAULT['unbalanced'], unbalanced.CASES), (('unbalanced',), 'unbalance', ('feeder13',)))
        self.assertIn('unbalance', netview.LAYERS)

    def test_the_surface_of_4_19_3(self):
        # the two settings of the solver are in the file format (stable); the large network is one more name of the test networks
        self.assertEqual(self.now['project']['file.solve']['params'][11:13], ['modeVec', 'initSolver'])
        from pcl import network
        self.assertIn('pegase1354', network.CASES)

    def test_the_surface_of_4_19_2(self):
        # the choices of a study are stable additions to the methods of the network (backend, start, a change of the loads); the
        # backends with their GPU path, the script of the accelerator, the start models and the ONNX files are experimental
        self.assertEqual(self.now['pcl']['pcl.network.Network.batch_flow']['params'][-3:], ['backend', 'how', 'start'])
        self.assertEqual(self.now['pcl']['pcl.network.Network.contingency']['params'][-2:], ['backend', 'how'])
        for k in ('pcl.network.Network.batch_flow', 'pcl.network.Network.contingency', 'pcl.network.Network.opf'):
            self.assertFalse(api_surface.experimental('pcl', k), k)
        for k in ('pcl.backend.choose', 'pcl.backend.Backend.solver', 'pcl.accel.run', 'pcl.nnstart.train', 'pcl.nnstart.Model.load', 'pcl.onnxio.write',
                  'pcl.onnxio.read', 'pcl.onnxio.run'):
            self.assertIn(k, self.now['pcl'])
            self.assertTrue(api_surface.experimental('pcl', k), k)
        self.assertIn('warm', self.now['pcl']['pcl.ipm.ipm']['params'])
        self.assertIn('dS', self.now['pcl']['pcl.opf.solve']['params'])
        for k in ('python -m pcl accel', 'python -m pcl nnstart'):
            self.assertIn(k, self.now['cli'])
            self.assertTrue(api_surface.experimental('cli', k), k)

    def test_the_surface_of_4_19_1(self):
        # the studies are stable from the start: the methods of the network, the report object, the studies as data, the two actions
        # of the server, the smallest step in the file; the kernels of the steady-state solvers are listed as experimental
        for k in ('pcl.network.Network.power_flow', 'pcl.network.Network.opf', 'pcl.network.Network.contingency', 'pcl.network.Network.report',
                  'pcl.report.Report', 'pcl.report.Report.chart', 'pcl.report.Report.from_dict', 'pcl.report.Report.load', 'pcl.report.network_report',
                  'pcl.study.run', 'pcl.study.report'):
            self.assertIn(k, self.now['pcl'])
            self.assertFalse(api_surface.experimental('pcl', k), k)
        for k in ('pcl.powerflow.newton', 'pcl.powerflow.batch', 'pcl.opf.solve', 'pcl.ipm.ipm'):
            self.assertIn(k, self.now['pcl'])
            self.assertTrue(api_surface.experimental('pcl', k), k)
        self.assertEqual(self.now['pcl']['pcl.report.Report.chart']['params'][:3], ['kind', 'x', 'series'])
        self.assertIn('/api/network_study', self.now['server'])
        self.assertIn('/api/network_report', self.now['server'])
        self.assertIn('hmin', self.now['project']['file.solve']['params'])

    def test_the_rule_is_active_from_4_0(self):
        # 4.0: STABLE_FROM is active. A removal within 4.x does not pass, not even with --allow-removal; in 5.0 only what
        # was deprecated in 4.x may go; experimental points change freely; up to 4.0 a reason was enough
        snap = lambda v, deps=None: {**json.loads(json.dumps(api_surface.merged({'groups': {}, 'removed': []}, self.now, v))), 'deprecated': deps or {}}
        gone = [('pcl', 'pcl.Project.run', 'λείπει')]
        exp = [('pcl', 'pcl.control.InverseTrainer', 'λείπει')]
        V = api_surface.verdict
        self.assertIsNotNone(V(snap('3.19'), gone, '4.0'))                       # no reason
        self.assertIsNone(V(snap('3.19'), gone, '4.0', 'λόγος'))                 # provisional until 4.0
        self.assertIn('4.x', V(snap('4.0'), gone, '4.1', 'λόγος'))              # within 4.x: never
        self.assertIn('DEPRECATED', V(snap('4.0'), gone, '4.1', 'λόγος'))
        self.assertIsNotNone(V(snap('4.3'), gone, '5.0', 'λόγος'))               # 5.0: not deprecated, stays
        dep = {'pcl': {'pcl.Project.run': {'since': '4.2', 'instead': 'pcl.Project.go'}}}
        self.assertIsNone(V(snap('4.3', dep), gone, '5.0', 'λόγος'))             # 5.0: deprecated in 4.x, goes
        self.assertIsNotNone(V(snap('4.3', dep), gone, '5.0'))                   # still with a reason
        self.assertIsNone(V(snap('4.0'), exp, '4.1'))                            # experimental: no rule
        self.assertIsNotNone(V(snap('4.0'), exp + gone, '4.1', 'λόγος'))        # mixed: the stable one counts
        self.assertIsNone(V(snap('4.0'), [], '4.1'))
        # the report says stable, lists the deprecated points and marks them in the tables
        r = api_surface.report(snap('4.0'))
        self.assertIn('**σταθερό** από την 4.0', r)
        self.assertIn('Κανένα στην 4.0', r)
        self.assertIn('**προσωρινό**', api_surface.report(snap('3.19')))
        r = api_surface.report(snap('4.2', dep))
        self.assertIn('| pcl | `pcl.Project.run` | 4.2 | pcl.Project.go |', r)
        self.assertIn('· παρωχ. 4.2', r)
        # a deprecated point must still be in the code
        old = api_surface.DEPRECATED
        try:
            api_surface.DEPRECATED = {'pcl': {'pcl.nothing': ('4.1', '—'), 'pcl.Project.run': ('4.1', '—')}}
            self.assertEqual(api_surface.stale_deprecations(self.now), [('pcl', 'pcl.nothing')])
        finally:
            api_surface.DEPRECATED = old
        self.assertEqual(api_surface.STABLE_FROM, '4.0')

if __name__ == '__main__':
    unittest.main()
