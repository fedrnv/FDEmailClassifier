#!/usr/bin/env python3
"""Create a noncausal copy of the public random 1024-wide GGUF fixture."""
import hashlib
import os
import struct
from pathlib import Path

SOURCE = Path('/root/fdec292-bound-roles-20261206/technical-encoder-1024.gguf')
DEST = Path('/root/fdec304-q8kv-20261206/random-wide-noncausal.gguf')
EXPECTED = '197ec096c673f1839c3915268230f8d39abe1072d7b1321fd8ee9f43506084c7'
SIZES = {0:1,1:1,2:2,3:2,4:4,5:4,6:4,7:1,10:8,11:8,12:8}


def header(data):
    pos = 0
    def take(n):
        nonlocal pos
        if n < 0 or pos+n > len(data): raise ValueError('truncated technical GGUF')
        out=data[pos:pos+n]; pos+=n; return out
    def number(fmt): return struct.unpack('<'+fmt,take(struct.calcsize('<'+fmt)))[0]
    def string(): return take(number('Q')).decode('utf-8')
    if take(4) != b'GGUF': raise ValueError('invalid GGUF')
    version=number('I'); tensors=number('Q'); count=number('Q')
    if version not in (2,3) or count > 10000 or tensors > 100000: raise ValueError('invalid header')
    alignment=32; architecture=None; causal=None
    for _ in range(count):
        name=string(); kind=number('I')
        if kind in SIZES:
            value=take(SIZES[kind])
        elif kind == 8:
            value=string()
        elif kind == 9:
            subtype=number('I'); length=number('Q')
            if length > 10000000: raise ValueError('oversized metadata')
            if subtype in SIZES: take(SIZES[subtype]*length)
            elif subtype == 8:
                for _ in range(length): take(number('Q'))
            else: raise ValueError('unsupported metadata array')
            value=None
        else: raise ValueError('unsupported metadata')
        if name == 'general.alignment':
            if kind != 4: raise ValueError('invalid alignment')
            alignment=struct.unpack('<I',value)[0]
        if name == 'general.architecture': architecture=value
        if name == 'qwen3.attention.causal': causal=value
    metadata_end=pos
    for _ in range(tensors):
        string(); dims=number('I')
        if dims > 4: raise ValueError('invalid tensor')
        for _ in range(dims): number('Q')
        number('I'); number('Q')
    tensor_end=pos
    if alignment == 0 or alignment > 4096 or alignment & (alignment-1): raise ValueError('invalid alignment')
    data_start=(tensor_end+alignment-1)//alignment*alignment
    if data_start > len(data): raise ValueError('invalid tensor data')
    return {'version':version,'count':count,'tensors':tensors,'metadata_end':metadata_end,
            'tensor_end':tensor_end,'data_start':data_start,'alignment':alignment,
            'architecture':architecture,'causal':causal}


def main():
    if os.geteuid()!=0 or os.path.lexists(DEST): raise RuntimeError('invalid fixture destination')
    data=SOURCE.read_bytes()
    if hashlib.sha256(data).hexdigest()!=EXPECTED: raise RuntimeError('technical fixture changed')
    old=header(data)
    if old['architecture']!='qwen3' or old['causal'] is not None: raise RuntimeError('unexpected source metadata')
    key=b'qwen3.attention.causal'
    entry=struct.pack('<Q',len(key))+key+struct.pack('<I',7)+b'\x00'
    prefix=bytearray(data[:old['metadata_end']]); struct.pack_into('<Q',prefix,16,old['count']+1)
    prefix.extend(entry); prefix.extend(data[old['metadata_end']:old['tensor_end']])
    prefix.extend(b'\x00'*((-len(prefix))%old['alignment']))
    output=bytes(prefix)+data[old['data_start']:]
    new=header(output)
    if (new['architecture']!='qwen3' or new['causal']!=b'\x00' or new['count']!=old['count']+1
            or new['tensors']!=old['tensors'] or output[new['data_start']:]!=data[old['data_start']:]):
        raise RuntimeError('fixture verification failed')
    fd=os.open(DEST,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'wb') as file: file.write(output); file.flush(); os.fsync(file.fileno())
    print('Synthetic noncausal fixture SHA-256:',hashlib.sha256(output).hexdigest())


if __name__ == '__main__':
    main()
