#!/usr/bin/env python3
"""Synthetic accounting checks for comparisons, invalid responses and repeats."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0,'/root/fdec287-shared-quantized-20261206')
import aggregate

parser = aggregate.common.module('fdec283_aggregate_test',aggregate.common.LEGACY/'aggregate.py',aggregate.OLD_AGG_SHA)


class FakeResultParser:
    @staticmethod
    def parse_result(text):
        if text == 'bad': raise ValueError('bad fixture')
        return {'category':'same'} if text in ('v1','v2') else {'category':text}


def make_case():
    records = []
    for i in range(24):
        for role in (0,1):
            records.append({'sample':i,'role':role,'code':0,'ended':1,'raw':b'v1','micros':100})
    for role in (0,1,0,1):
        records.append({'sample':0,'role':role,'code':0,'ended':1,'raw':b'v1','micros':100})
    report = {'model_bytes':10,'model_and_adapter_bytes':12,'process_peak_rss_bytes':20,
              'cgroup_peak_bytes':30,'preparation_seconds':1.0}
    parsed = {'records':records,'startup_us':1000000,'first':(0,[0.25]*1024),'last':(0,[0.25]*1024)}
    return report,parsed


class AggregateTests(unittest.TestCase):
    @unittest.skipUnless(sys.version_info[:2] == (3,13), 'requires protected CPython 3.13 parser')
    def test_checked_real_parser(self):
        fdec, identity = aggregate.secure_parser()
        self.assertEqual(len(identity),3)
        good = b'{"schema_version":"1","status":"classified","topics":["work"],"priority":"high","security":{"spam":"clear","phishing":"unknown","malware":"unknown"},"suggested_action":"review"}'
        record = {'code':0,'ended':1,'raw':good}
        self.assertEqual(parser.parse_schema(fdec,record)[0],'valid')
        record['raw'] = b'bad'
        self.assertEqual(parser.parse_schema(fdec,record)[0],'invalid_schema')

    def test_errors_never_count_as_valid_matches(self):
        cases = {name:make_case() for name in ('f16','q8','q4')}
        for name in ('f16','q8'):
            rows = cases[name][1]['records']
            for idx in (0,48,50):
                rows[idx].update(code=2,ended=0,raw=b'')
        cases['q8'][1]['records'][3].update(ended=0)
        cases['q8'][1]['records'][5].update(raw=b'bad')
        cases['q4'][1]['records'][2].update(raw=b'v2')
        result = aggregate.summarize(cases,parser,FakeResultParser)
        role0 = result['modes']['q8']['roles']['0']
        self.assertEqual(role0['native_error'],1)
        self.assertEqual(role0['repeat_native_error'],2)
        self.assertEqual(role0['repeat_raw_equal_including_errors'],2)
        self.assertEqual(role0['repeat_valid_raw_equal'],0)
        self.assertEqual(result['paired']['q8']['0']['paired_valid'],23)
        self.assertEqual(result['paired']['q8']['0']['paired_valid_raw_equal'],23)
        self.assertEqual(result['modes']['q8']['roles']['1']['unfinished'],1)
        self.assertEqual(result['modes']['q8']['roles']['1']['invalid_schema'],1)
        self.assertEqual(result['paired']['q4']['0']['paired_valid_raw_equal'],22)
        self.assertEqual(result['paired']['q4']['0']['paired_valid_schema_equal'],23)
        self.assertTrue(result['security']['f16_q8']['within_0_002'])


if __name__ == '__main__':
    unittest.main()
