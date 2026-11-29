"""T014 exact native, SE(3), sharing, revision and transaction regressions."""
from copy import deepcopy
import json
import math
from threading import Barrier, Event, Thread
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from experiments.cad_t009 import history as base
from experiments.cad_t009.history import FeatureError
from experiments.cad_t014 import assembly
from experiments.cad_t014.transforms import (compose, identity, inverse, matrix,
                                            transform_point, validate_transform)


class Transforms(unittest.TestCase):
    def assertPoint(self,a,b):
        for x,y in zip(a,b): self.assertAlmostEqual(x,y,places=8)

    def test_composition_inverse_and_column_major(self):
        a={'translation_mm':[10,20,30],'quaternion_xyzw':[0,0,math.sqrt(.5),math.sqrt(.5)]}
        b={'translation_mm':[1,2,3],'quaternion_xyzw':[math.sqrt(.5),0,0,math.sqrt(.5)]}
        p=[4,-5,6]; ab=compose(a,b)
        self.assertPoint(transform_point(ab,p),transform_point(a,transform_point(b,p)))
        self.assertPoint(transform_point(inverse(ab),transform_point(ab,p)),p)
        self.assertPoint(transform_point(a,[2,3,4]),[7,22,34])
        m=matrix(ab)
        self.assertPoint([sum(m[i+4*j]*p[j] for j in range(3))+m[i+12] for i in range(3)],transform_point(ab,p))
        self.assertEqual([m[i] for i in (3,7,11,15)],[0,0,0,1])
        self.assertPoint(transform_point(compose(a,inverse(a)),p),p)
        self.assertPoint(transform_point({**a,'quaternion_xyzw':[-v for v in a['quaternion_xyzw']]},p),transform_point(a,p))

    def test_no_scale_reflection_nonfinite_or_nonunit(self):
        for change in ({'quaternion_xyzw':[0,0,0,0]},{'quaternion_xyzw':[0,0,0,2]},
                       {'quaternion_xyzw':[0,0,False,1]},{'translation_mm':[math.inf,0,0]},
                       {'translation_mm':[100001,0,0]},{'translation_mm':[80000,80000,0]},
                       {'translation_mm':[10**400,0,0]},{'scale':2},{'translation_mm':[0,0]}):
            with self.subTest(change=change),self.assertRaises(ValueError): validate_transform({**identity(),**change})

    def test_occt_native_rigid_reference(self):
        from build123d import Solid
        from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
        from OCP.BRepCheck import BRepCheck_Analyzer
        from OCP.BRepGProp import BRepGProp
        from OCP.GProp import GProp_GProps
        from OCP.gp import gp_Quaternion, gp_Trsf, gp_Vec
        box=Solid.make_box(30,20,10)
        t=[68,10,0]; q=[0,0,math.sqrt(.5),math.sqrt(.5)]
        placement={'translation_mm':t,'quaternion_xyzw':q}
        native=gp_Trsf(); native.SetRotation(gp_Quaternion(*q)); native.SetTranslationPart(gp_Vec(*t))
        result=BRepBuilderAPI_Transform(box.wrapped,native,False).Shape()
        self.assertTrue(BRepCheck_Analyzer(result).IsValid())
        props=GProp_GProps(); BRepGProp.VolumeProperties_s(result,props)
        self.assertAlmostEqual(props.Mass(),6000,places=7)
        c=props.CentreOfMass(); self.assertPoint([c.X(),c.Y(),c.Z()],transform_point(placement,[15,10,5]))


class AssemblyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.seed=assembly.Assembly()

    def fresh(self):
        # Independent transaction state, sharing only the immutable committed native cache.
        h=assembly.Assembly({'kind':'cad-assembly','schema':1,'units':'mm','parts':[],'instances':[]})
        with self.seed._lock:
            h._doc=deepcopy(self.seed._doc); h._cache=self.seed._cache; h._stats=self.seed._stats
        return h

    def test_real_native_definition_and_placement(self):
        s=self.seed.snapshot()
        self.assertEqual(s['regeneration']['rebuilt'],['Block','Pin'])
        self.assertEqual(len(s['meshes']),2); self.assertEqual(len(s['instances']),3)
        a,b,c=s['instances']; self.assertEqual(a['geometry_key'],b['geometry_key']); self.assertNotEqual(a['geometry_key'],c['geometry_key'])
        self.assertAlmostEqual(a['volume_mm3'],6000); self.assertAlmostEqual(c['volume_mm3'],500*math.pi)
        for got,wanted in zip(b['center_mm'],[58,25,5]): self.assertAlmostEqual(got,wanted)
        self.assertAlmostEqual(s['instance_volume_sum_mm3'],12000+500*math.pi)
        self.assertTrue(all(m['brep_valid'] for m in s['meshes'].values()))
        # Snapshots cannot mutate the session or cache.
        s['meshes'][a['geometry_key']]['vertices'].clear()
        self.assertTrue(self.seed.snapshot()['meshes'][a['geometry_key']]['vertices'])

    def test_pose_duplicate_and_history_do_not_regenerate(self):
        h=self.fresh(); before=h.snapshot(); doc=before['document']
        doc['instances'][1]['transform']['translation_mm'][0]+=20
        clone=deepcopy(doc['parts'][0]); clone['id']='Clone'; doc['parts'].append(clone)
        doc['instances'].append({'id':'New','part':'Clone','transform':identity()})
        with patch.object(assembly,'regenerate_part',side_effect=AssertionError('Unexpected native rebuild')):
            s=h.apply(doc,0); self.assertEqual(s['regeneration']['rebuilt'],[]); self.assertEqual(s['regeneration']['reused'],['Block','Pin','Clone'])
            self.assertEqual(len(s['meshes']),2); self.assertEqual(s['instances'][0],before['instances'][0]); self.assertEqual(s['instances'][2],before['instances'][2]); self.assertAlmostEqual(s['instances'][1]['center_mm'][0],78)
            self.assertEqual(h.undo(1)['document'],assembly.sample()); self.assertEqual(h.redo(2)['document'],doc)
            self.assertEqual(h.apply(doc,3)['revision'],3)
        with self.assertRaisesRegex(FeatureError,'Stale revision'): h.apply(doc,0)

    def test_definition_change_updates_all_references_and_unrelated_stays(self):
        h=self.fresh(); old=h.snapshot(); doc=old['document']; part=doc['parts'][0]['document']
        part['features'].append({'id':'Shell','op':'shell','body':'solid','faces':['s:profile:top-face'],'thickness_mm':2}); part['output']='Shell'
        s=h.apply(doc,0); a,b,c=s['instances']
        self.assertEqual(s['regeneration'],{'rebuilt':['Block'],'reused':['Pin']})
        self.assertEqual(s['parts']['Block']['feature_regeneration']['rebuilt'],['Shell'])
        self.assertEqual(a['geometry_key'],b['geometry_key']); self.assertNotEqual(a['geometry_key'],old['instances'][0]['geometry_key'])
        self.assertAlmostEqual(a['volume_mm3'],2672); self.assertAlmostEqual(b['volume_mm3'],2672); self.assertEqual(c,old['instances'][2])
        self.assertEqual(h.undo(1)['document']['parts'][0]['document']['output'],'solid')

    def test_schema_1_legacy_part_save_open_and_empty(self):
        h=self.fresh(); doc=h.snapshot()['document']; doc['parts'][0]['document']['schema']=1
        s=h.apply(doc,0); self.assertAlmostEqual(s['instances'][0]['volume_mm3'],6000)
        for schema in (2,3,4):
            doc['parts'][0]['document']['schema']=schema
            s=h.apply(doc,s['revision']);self.assertAlmostEqual(s['instances'][0]['volume_mm3'],6000)
        text=h.save_text(); self.assertNotIn('vertices',text); self.assertNotIn('world_from_part',text)
        h2=assembly.Assembly({'kind':'cad-assembly','schema':1,'units':'mm','parts':[],'instances':[]})
        opened=h2.open_text(text,0); self.assertEqual(opened['document'],doc); self.assertFalse(opened['can_undo']); self.assertEqual(opened['instances'],s['instances'])
        empty={**doc,'parts':[],'instances':[]}; self.assertEqual(h2.apply(empty,1)['instance_volume_sum_mm3'],0)

    def test_invalid_document_and_failed_native_are_atomic(self):
        h=self.fresh(); before=h.snapshot()
        changes=[lambda d:d['parts'].pop(0),lambda d:d['instances'].append(deepcopy(d['instances'][0])),
                 lambda d:d['parts'].append(deepcopy(d['parts'][0])),lambda d:d['instances'][0]['transform'].update(scale=2),
                 lambda d:d['instances'][0]['transform'].update(quaternion_xyzw=[0,0,0,2]),
                 lambda d:d['parts'][0]['document']['features'][1].update(depth_mm=-1),
                 lambda d:d['instances'].extend({'id':f'Copy{i}','part':'Block','transform':identity()} for i in range(64)),
                 lambda d:d.update(schema=True)]
        for change in changes:
            doc=deepcopy(before['document']); change(doc)
            with self.subTest(change=change),self.assertRaises(FeatureError):h.apply(doc,0)
            self.assertEqual(h.snapshot(),before)
        doc=deepcopy(before['document']); part=doc['parts'][0]['document']; part['features'].append({'id':'Shell','op':'shell','body':'solid','faces':['s:profile:top-face'],'thickness_mm':500}); part['output']='Shell'
        with self.assertRaises(FeatureError):h.apply(doc,0)
        self.assertEqual(h.snapshot(),before)

    def test_cancellation_during_actual_native_regeneration(self):
        h=self.fresh(); before=h.snapshot(); doc=deepcopy(before['document']); doc['parts'][0]['document']['features'][1]['depth_mm']=18
        cancel=Event(); started=Event(); outcome=[]; original=base.subprocess.Popen
        def wrapped_popen(*args,**kwargs):
            proc=original(*args,**kwargs);started.set();return proc
        def run():
            try:h.apply(doc,0,cancel)
            except (RuntimeError,FeatureError) as exc:outcome.append(str(exc))
        with patch.object(base.subprocess,'Popen',side_effect=wrapped_popen):
            t=Thread(target=run);t.start();self.assertTrue(started.wait(5));cancel.set();t.join(8)
        self.assertFalse(t.is_alive());self.assertTrue(outcome and 'cancel' in outcome[0].lower());self.assertEqual(h.snapshot(),before)

    def test_revision_race_publishes_only_one(self):
        h=self.fresh(); barrier=Barrier(2);results=[]; original=h._regenerate
        def regen(*args):
            value=original(*args);barrier.wait(5);return value
        def run(x):
            doc=assembly.sample();doc['instances'][0]['transform']['translation_mm'][0]=x
            try:results.append(('success',h.apply(doc,0)['revision']))
            except FeatureError as exc:results.append(('stale',str(exc)))
        with patch.object(h,'_regenerate',side_effect=regen):
            threads=[Thread(target=run,args=(x,)) for x in (12,24)]
            for t in threads:t.start()
            for t in threads:t.join(8)
        self.assertEqual(sorted(r[0] for r in results),['stale','success']);self.assertEqual(h.snapshot()['revision'],1)

    def test_scene_budget_rollback(self):
        h=self.fresh(); before=h.snapshot(); doc=deepcopy(before['document']); doc['instances'].append({'id':'More','part':'Block','transform':identity()})
        with patch.object(assembly,'MAX_DRAW_TRIANGLES',1),self.assertRaisesRegex(FeatureError,'triangle budget'):h.apply(doc,0)
        self.assertEqual(h.snapshot(),before)

    def test_loopback_http_state_commands_and_static(self):
        from experiments.cad_t014.server import PREFIX, Server
        h=self.fresh()
        with Server(('127.0.0.1',0),h) as server:
            t=Thread(target=server.serve_forever,daemon=True);t.start();url=f'http://127.0.0.1:{server.server_port}'
            def fetch(path,data=None):
                req=Request(url+path,data=None if data is None else json.dumps(data).encode(),headers={'Content-Type':'application/json'})
                with urlopen(req,timeout=10) as r:return r.read()
            try:
                self.assertIn(b'CAD Assemblies',fetch(PREFIX));self.assertIn(b'drawElementsInstanced',fetch(PREFIX+'renderer.mjs'))
                s=json.loads(fetch('/api/state'));self.assertEqual(s['revision'],0)
                d=s['document'];d['instances'][0]['transform']['translation_mm'][0]=42
                cmd={'action':'apply','revision':0,'request_id':'t014','document':d}
                result=json.loads(fetch('/api/command',cmd));self.assertEqual(result['revision'],1);self.assertEqual(result['regeneration']['rebuilt'],[])
                with self.assertRaises(HTTPError) as stale:fetch('/api/command',cmd)
                self.assertEqual(stale.exception.code,422);stale.exception.close()
                self.assertEqual(json.loads(fetch('/api/cancel',{'request_id':'t014'})),{'accepted':False})
            finally:server.shutdown();t.join(5)


if __name__=='__main__':unittest.main()
