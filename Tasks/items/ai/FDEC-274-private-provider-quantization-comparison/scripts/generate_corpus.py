#!/usr/bin/env python3
"""Create new randomized synthetic inputs; never read messages or mailboxes."""
import hashlib
import json
import os
import secrets
import stat
import struct
import unicodedata
from pathlib import Path

ROOT = Path('/root/fdec274-provider-v2-20261205')
WORDS = (
    ('meeting', 'invoice', 'receipt', 'calendar', 'payment', 'package', 'survey', 'offer'),
    ('Termin', 'Rechnung', 'Bestellung', 'Kalender', 'Zahlung', 'Paket', 'Angebot', 'Projekt'),
    ('встреча', 'счёт', 'заказ', 'календарь', 'оплата', 'посылка', 'проект', 'документ'),
)


def main():
    os.umask(0o077)
    if os.geteuid() != 0 or stat.S_IMODE(ROOT.stat().st_mode) != 0o700:
        raise RuntimeError('private root required')
    rows = []
    for index in range(16):
        words = WORDS[index % len(WORDS)]
        subject = 'synthetic ' + secrets.choice(words) + ' ' + str(index)
        body = 'synthetic ' + ' '.join(secrets.choice(words) for _ in range(3 + 3 * (index % 5)))
        row = {k: unicodedata.normalize('NFC', v) for k, v in {'subject': subject, 'body': body}.items()}
        rows.append(json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode('utf-8'))
    data = b'FDCOR01\0' + struct.pack('<I', len(rows)) + b''.join(
        struct.pack('<I', len(row)) + row for row in rows)
    with (ROOT / 'corpus.bin').open('xb') as output:
        output.write(data)
    with (ROOT / 'corpus.sha256').open('x', encoding='ascii') as output:
        output.write(hashlib.sha256(data).hexdigest() + '\n')
    print('Generated 16 private artificial inputs.')


if __name__ == '__main__':
    main()
