#!/usr/bin/env python3
"""Generate a fixed, private artificial corpus without reading any mailbox."""
import hashlib
import json
import os
import secrets
import stat
import struct
from pathlib import Path

ROOT = Path('/root/fdec273-security-v2-20261205')
WORDS = ('meeting', 'invoice', 'account', 'urgent', 'login', 'package', 'bonus', 'notice',
         'verify', 'payment', 'offer', 'refund', 'conference', 'password', 'receipt', 'survey',
         'project', 'document', 'shipment', 'review', 'support', 'calendar', 'update', 'reminder')


def main():
    os.umask(0o077)
    if os.geteuid() != 0 or stat.S_IMODE(ROOT.stat().st_mode) != 0o700:
        raise RuntimeError('private root required')
    messages = []
    for index in range(16):
        subject = 'synthetic ' + secrets.choice(WORDS) + ' ' + str(index)
        body = 'synthetic ' + ' '.join(secrets.choice(WORDS) for _ in range(3))
        encoded = json.dumps({'body': body, 'subject': subject}, sort_keys=True,
                             separators=(',', ':'), ensure_ascii=True).encode('ascii')
        messages.append(encoded)
    data = b'FDCOR01\0' + struct.pack('<I', len(messages)) + b''.join(
        struct.pack('<I', len(value)) + value for value in messages)
    with (ROOT / 'corpus.bin').open('xb') as output:
        output.write(data)
    with (ROOT / 'corpus.sha256').open('x', encoding='ascii') as output:
        output.write(hashlib.sha256(data).hexdigest() + '\n')
    print('Generated 16 private artificial inputs.')


if __name__ == '__main__':
    main()
