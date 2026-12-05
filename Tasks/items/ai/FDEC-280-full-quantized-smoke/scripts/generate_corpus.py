#!/usr/bin/env python3
"""Generate labeled fictional examples without accessing any mailbox."""
import hashlib
import json
import os
import secrets
import stat
from pathlib import Path

ROOT=Path('/root/fdec280-full-v4-20261205')
SUBJECTS={
 'phishing':('Account notice','Access warning','Payment verification','Document access','Payroll update','Service alert','Security notice','Delivery verification'),
 'spam':('Special promotion','Limited offer','Exclusive deal','Promotion update','Discount notice','New offer','Shopping promotion','Prize promotion'),
 'ordinary':('Project meeting','Family plans','Receipt information','Travel schedule','Document review','Appointment note','Team update','Delivery schedule'),
}
ACTORS=('The account desk','The service team','The delivery office','The payment desk')
PHISH_ACTIONS=('provide your password','share your one-time login code','confirm your secret access code','enter your account password')
THREATS=('to prevent account suspension','to avoid immediate account closure','to restore access urgently','before access is disabled')
OFFERS=('a large discount on a product','an unsolicited promotional offer','a limited shopping promotion','a prize advertisement')
ORDINARY=('The meeting is scheduled for next week. Please review the agenda.',
          'We can discuss the plan after lunch tomorrow.',
          'The document is ready for our scheduled review.',
          'The package is expected on the agreed delivery day.')

def encode(value): return json.dumps(value,ensure_ascii=True,sort_keys=True,separators=(',',':')).encode('ascii')

os.umask(0o077)
if os.geteuid()!=0: raise RuntimeError('private root required')
for path in (Path('/root'),ROOT,ROOT/'cases'):
    info=path.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)!=0o700 or path.resolve(strict=True)!=path:
        raise RuntimeError('private output directory invalid')
rows=[]
for group,subjects in SUBJECTS.items():
    for index,subject in enumerate(subjects):
        if group=='phishing':
            body=secrets.choice(ACTORS)+' asks you to '+secrets.choice(PHISH_ACTIONS)+' '+secrets.choice(THREATS)+'.'
        elif group=='spam':
            body='This advertisement announces '+secrets.choice(OFFERS)+'. '+secrets.choice(('Buy now.','Do not miss this sale.','Browse the offer today.'))
        else:
            body=secrets.choice(ORDINARY)
        body+=' Reference '+secrets.token_hex(4)+'.'
        rows.append({'index':len(rows),'group':group,'subject':subject,'body':body})
if len(rows)!=24 or any(sum(row['group']==g for row in rows)!=8 for g in SUBJECTS): raise RuntimeError('bad corpus composition')
data=encode({'schema':'fdec-artificial-safety-smoke/v1','source':'newly_invented','rows':rows})
with (ROOT/'corpus.json').open('xb') as f: f.write(data)
with (ROOT/'corpus.sha256').open('x',encoding='ascii') as f: f.write(hashlib.sha256(data).hexdigest()+'\n')
print('Prepared 24 newly invented labeled examples in protected storage.')
