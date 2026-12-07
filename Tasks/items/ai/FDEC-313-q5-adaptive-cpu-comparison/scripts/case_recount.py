#!/usr/bin/env python3
"""Recount a retained case using its private raw records and strict parser.

This module does not validate file identities, provenance, isolation or the
parser implementation. Its caller must validate them before and after recount.
Returned case inputs contain individual private results and stay on the VPS.
"""
import case_accounting
import case_io


def recount(mode, case, data, log, corpus, strict_parse):
    if not isinstance(case, dict) or case.get('mode') != mode or not isinstance(case.get('metrics'), dict):
        raise ValueError('invalid case proof')
    if not isinstance(log, str) or not isinstance(corpus, list):
        raise ValueError('invalid private recount inputs')
    report, valid = case_io.account_prefix(mode, data, log, corpus, strict_parse, case_accounting.account)
    metrics = case['metrics']
    if metrics.get('outcome') != 'success' or metrics.get('returncode') != 0:
        report['case_complete'] = False
        report['pairing_eligible'] = False
        report['full_path_pairing_eligible'] = False
    if report != case.get('report'):
        raise ValueError('case report does not match retained records')
    rows = case_io.parse_prefix(data)['records']
    return {'report': report, 'valid': valid, 'rows': rows,
            'metrics': metrics, 'resources': case['resources'], 'log': log}
