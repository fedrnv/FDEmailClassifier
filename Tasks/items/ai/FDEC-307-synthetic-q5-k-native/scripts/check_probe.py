#!/usr/bin/env python3
"""Reject missing, duplicated or wrong-mode synthetic native probe results."""
from pathlib import Path
import re
import sys


def validate(out, err, mode):
    if mode not in ('default','qualified'):
        raise ValueError('invalid mode')
    if out.count('running 1 test') != 1 or out.count('test result: ok. 1 passed; 0 failed;') != 1:
        raise ValueError('probe did not pass exactly once')
    if len(re.findall(r'^test .*::fdec307_q5_k_native_observation \.\.\. ok$',out,re.M)) != 1:
        raise ValueError('wrong probe identity')
    if mode == 'default':
        if err.count('FDEC307 default denied roles=3') != 1 or 'FDEC307 qualified complete' in err:
            raise ValueError('missing denial marker')
    elif (err.count('FDEC307 qualified complete roles=3') != 1
          or err.count('FDEC307 synthetic role=') != 7
          or err.count('FDEC307 synthetic general role=') != 2):
        raise ValueError('missing qualified observations')


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit('invalid invocation')
    root, mode = Path(sys.argv[1]), sys.argv[2]
    validate((root/(mode+'-probe.stdout')).read_text(),(root/(mode+'-probe.stderr')).read_text(),mode)
    print('PASS: expected probe and mode markers')
