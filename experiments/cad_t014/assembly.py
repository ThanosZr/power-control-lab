"""Isolated flat assembly document with native definition reuse and atomic history."""
from copy import deepcopy
import math
import re
from time import monotonic

from experiments.cad_t009.history import (History as Base, FeatureError, MAX_DOCUMENT,
                                          check_cancel, encode)
from experiments.cad_t010.history import fixed_polygon
from experiments.cad_t011.history import fixed_circle
from experiments.cad_t013.contract import validate as validate_part
from experiments.cad_t013.history import regenerate as regenerate_part
from experiments.cad_t014.transforms import identity, matrix, transform_point, validate_transform

MAX_PARTS = 8
MAX_INSTANCES = 64
MAX_FEATURES = 48
MAX_SCENE_BYTES = 2*1024*1024
MAX_CACHE_BYTES = 8*1024*1024
MAX_DRAW_TRIANGLES = 1_000_000
ID = re.compile(r'[A-Za-z][A-Za-z0-9_-]{0,63}')


def ident(value):
    if not isinstance(value, str) or not ID.fullmatch(value):
        raise ValueError('Invalid stable ID')
    return value


def validate(doc):
    if (not isinstance(doc,dict) or set(doc)!={'kind','schema','units','parts','instances'} or
            doc['kind']!='cad-assembly' or type(doc['schema']) is not int or doc['schema']!=1 or doc['units']!='mm'):
        raise FeatureError('assembly','Expected cad-assembly schema 1 in mm')
    try:
        if len(encode(doc).encode()) > MAX_DOCUMENT:
            raise ValueError('Assembly exceeds 64 KiB')
        if (not isinstance(doc['parts'],list) or len(doc['parts'])>MAX_PARTS or
                not isinstance(doc['instances'],list) or len(doc['instances'])>MAX_INSTANCES):
            raise ValueError('Assembly part/instance count limit')
        ids=set(); count=0
        for part in doc['parts']:
            if not isinstance(part,dict) or set(part)!={'id','document'}:
                raise ValueError('Expected part definition ID and document')
            key=ident(part['id'])
            if key in ids: raise ValueError('Duplicate part ID')
            ids.add(key); validate_part(part['document'])
            count+=len(part['document']['features'])
        if count>MAX_FEATURES: raise ValueError('Assembly feature count limit')
        instances=set()
        for instance in doc['instances']:
            if not isinstance(instance,dict) or set(instance)!={'id','part','transform'}:
                raise ValueError('Expected instance ID, part ID and transform')
            key=ident(instance['id'])
            if key in instances: raise ValueError('Duplicate instance ID')
            instances.add(key)
            if ident(instance['part']) not in ids: raise ValueError('Dangling instance part reference')
            validate_transform(instance['transform'])
    except (ValueError,TypeError,KeyError,OverflowError,RecursionError) as exc:
        raise FeatureError('assembly',str(exc)) from exc


class Budget:
    def __init__(self, cancel):
        self.cancel=cancel; self.deadline=monotonic()+60

    def is_set(self):
        return monotonic()>=self.deadline or (self.cancel is not None and self.cancel.is_set())

    def check(self):
        check_cancel(self.cancel,self.deadline)


def regenerate(doc, previous, cancel):
    validate(doc)
    budget=Budget(cancel); cache={}; by_key={v[0]:v[1] for v in previous.values()}
    rebuilt,reused=[],[]
    for part in doc['parts']:
        budget.check()
        ident=part['id']; definition=part['document']; key=encode(definition)
        if key in by_key:
            value=by_key[key]; reused.append(ident)
        else:
            try:
                old=previous[ident][1]['cache'] if ident in previous else {}
                features,stats=regenerate_part(definition,old,budget)
                mesh=features[definition['output']][1]
                if mesh['brep_valid'] is not True: raise ValueError('Invalid native part')
                sizes={k:len(encode(v[1]).encode()) for k,v in features.items()}
                value={'cache':features,'mesh':mesh,'feature_regeneration':stats,
                       'bytes':sum(sizes.values()),'mesh_bytes':sizes[definition['output']]}
            except (ValueError,RuntimeError,TimeoutError,KeyError,TypeError) as exc:
                raise FeatureError(ident,str(exc)) from exc
            by_key[key]=value; rebuilt.append(ident)
        cache[ident]=(key,value)
    unique={key:value for key,value in cache.values()}
    mesh_sizes={value['mesh']['geometry_key']:value['mesh_bytes'] for value in unique.values()}
    if sum(v['bytes'] for v in unique.values())>MAX_CACHE_BYTES:
        raise FeatureError('assembly','Native definition cache budget exceeded')
    if sum(mesh_sizes.values())>MAX_SCENE_BYTES:
        raise FeatureError('assembly','Display geometry budget exceeded')
    if sum(len(cache[i['part']][1]['mesh']['triangles']) for i in doc['instances'])>MAX_DRAW_TRIANGLES:
        raise FeatureError('assembly','Instanced triangle budget exceeded')
    budget.check()
    return cache, {'rebuilt':rebuilt,'reused':reused}


def part_document(model, depth):
    return {'schema':5,'units':'mm','features':[
        {'id':'profile','op':'sketch','model':model},
        {'id':'solid','op':'extrude','profile':'profile','depth_mm':depth}], 'output':'solid'}


def sample():
    box=part_document(fixed_polygon([(0,0),(30,0),(30,20),(0,20)]),10)
    pin=part_document(fixed_circle(5),20)
    return {'kind':'cad-assembly','schema':1,'units':'mm',
            'parts':[{'id':'Block','document':box},{'id':'Pin','document':pin}],
            'instances':[{'id':'BlockA','part':'Block','transform':identity()},
                         {'id':'BlockB','part':'Block','transform':{
                             'translation_mm':[68,10,0],'quaternion_xyzw':[0,0,math.sqrt(.5),math.sqrt(.5)]}},
                         {'id':'PinA','part':'Pin','transform':{
                             'translation_mm':[33,37,0],'quaternion_xyzw':[0,0,0,1]}}]}


class Assembly(Base):
    _sample=staticmethod(sample)
    _validate=staticmethod(validate)
    _regenerate=staticmethod(regenerate)

    def snapshot(self):
        with self._lock:
            meshes={}; parts={}; instances=[]
            for key,(_,value) in self._cache.items():
                mesh=value['mesh']; geometry=mesh['geometry_key']
                meshes[geometry]=mesh
                parts[key]={'geometry_key':geometry,'volume_mm3':mesh['volume_mm3'],
                            'center_mm':mesh['center_mm'],'feature_regeneration':value['feature_regeneration']}
            for i in self._doc['instances']:
                part=parts[i['part']]; placement=i['transform']
                instances.append({'id':i['id'],'part':i['part'],'geometry_key':part['geometry_key'],
                                  'world_from_part':matrix(placement),
                                  'center_mm':transform_point(placement,part['center_mm']),
                                  'volume_mm3':part['volume_mm3']})
            return deepcopy({'revision':self._revision,'document':self._doc,
                             'parts':parts,'meshes':meshes,'instances':instances,
                             'instance_volume_sum_mm3':math.fsum(i['volume_mm3'] for i in instances),
                             'regeneration':self._stats,'can_undo':bool(self._undo),'can_redo':bool(self._redo)})
