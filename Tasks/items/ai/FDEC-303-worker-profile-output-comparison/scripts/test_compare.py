#!/usr/bin/env python3
"""Exercise pairing, omission and transition accounting with invented values."""
import copy
import importlib.util
from pathlib import Path

path = Path(__file__).with_name('compare.py')
spec = importlib.util.spec_from_file_location('profile_compare',path)
module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)


def result(state='unknown', topics=None, status='classified'):
    return {'status':status, 'priority':'normal', 'suggested_action':'none',
            'topics':topics if topics is not None else ['a','b'],
            'security':{head:state for head in module.HEADS}}


def reject(value):
    try:
        module.compare(value)
    except ValueError:
        return
    raise AssertionError('invalid comparison accepted')


profiles = {mask:{i:result() for i in range(24)} for mask in range(1,8)}
profiles[5][0] = result('clear',['b','a'])
profiles[4] = {i:result(status='abstained',topics=[]) for i in range(24)}
report = module.compare(profiles)
assert len(report) == 6 and all(item['paired'] == 24 and item['unpaired'] == 0 for item in report.values())
assert report['5']['equal']['topics_set'] == 24 and report['5']['equal']['topics_wire'] == 23
assert report['5']['security']['spam']['full_to_profile']['unknown -> clear'] == 1
assert report['5']['security']['spam']['full_to_profile']['unknown -> unknown'] == 23
assert report['1']['security_role_enabled'] is False
assert report['1']['security']['spam']['availability'] == 'omitted'
assert report['1']['security']['spam']['full_to_profile']['unknown -> unknown'] == 24
assert report['1']['security']['malware']['availability'] == 'unsupported'
assert report['4']['general_roles'] == 0 and report['4']['equal']['status'] == 0
broken = copy.deepcopy(profiles); del broken[2][8]; reject(broken)
broken = copy.deepcopy(profiles); broken[3][24] = broken[3].pop(23); reject(broken)
broken = copy.deepcopy(profiles); del broken[6]; reject(broken)
broken = copy.deepcopy(profiles); broken[5][4]['security']['spam'] = 'safe'; reject(broken)
rows = [{'group':'ordinary'} for _ in range(24)]
observations = [{'kind':'start','mask':1,'mode':'profile-1','context':2048,'threads':2,
                 'test_authority':True,'stub':False}]
observations += [{'kind':'request','index':i,'group':'ordinary','outcome':'schema_valid',
                  'native_decode_calls':1,'seconds':1.0,'result':result()} for i in range(24)]
observations += [{'kind':'complete','requests':24,'snapshot_released':True}]
import json
parser = json.loads
assert len(module.validate_observations(observations,1,rows,parser)[0]) == 24
for mutate in ('mask','index','group','decode','schema','missing','security'):
    bad = copy.deepcopy(observations)
    if mutate == 'mask': bad[0]['mask'] = 2
    if mutate == 'index': bad[2]['index'] = 0
    if mutate == 'group': bad[2]['group'] = 'spam'
    if mutate == 'decode': bad[2]['native_decode_calls'] = 2
    if mutate == 'schema': bad[2]['outcome'] = 'error'
    if mutate == 'missing': bad.pop(2)
    if mutate == 'security': bad[2]['result']['security']['spam'] = 'clear'
    try:
        module.validate_observations(bad,1,rows,parser)
    except RuntimeError:
        continue
    raise AssertionError('invalid observation accepted: '+mutate)
print('PASS: complete pairing, omissions, transitions and negative cases')
