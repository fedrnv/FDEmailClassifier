#!/usr/bin/env python3
"""Create a tiny all-zero BERT GGUF to exercise a real no-KV context."""
import hashlib
import os
import struct
from pathlib import Path

SOURCE = Path('/root/fdec-linux-build-20261204/llama/models/ggml-vocab-bert-bge.gguf')
DEST = Path('/root/fdec304-q8kv-v2-20261206/random-bert-no-kv.gguf')
EXPECTED = 'fbcbe22278fb302694d5f4a41bfe48c5f90e8e3554eab1c0435387dff654a854'
SIZES = {0:1,1:1,2:2,3:2,4:4,5:4,6:4,7:1,10:8,11:8,12:8}


def build(data):
    pos=0
    def take(n):
        nonlocal pos
        if n<0 or pos+n>len(data): raise ValueError('truncated vocabulary GGUF')
        value=data[pos:pos+n]; pos+=n; return value
    def number(fmt): return struct.unpack('<'+fmt,take(struct.calcsize('<'+fmt)))[0]
    def string(): return take(number('Q')).decode('utf-8')
    if take(4)!=b'GGUF' or number('I')!=3 or number('Q')!=0: raise ValueError('unexpected vocabulary')
    count=number('Q'); metadata=bytearray(data[:24]); seen=set(); vocab=None
    overrides={'bert.block_count':1,'bert.context_length':64,'bert.embedding_length':32,
               'bert.feed_forward_length':64,'bert.attention.head_count':1,'general.file_type':0}
    for _ in range(count):
        start=pos; name=string(); kind=number('I'); value_start=pos
        if kind in SIZES: take(SIZES[kind])
        elif kind==8: string()
        elif kind==9:
            subtype=number('I'); length=number('Q')
            if length>10000000: raise ValueError('metadata too large')
            if name=='tokenizer.ggml.tokens': vocab=length
            if subtype in SIZES: take(SIZES[subtype]*length)
            elif subtype==8:
                for _ in range(length): take(number('Q'))
            else: raise ValueError('unsupported array')
        else: raise ValueError('unsupported metadata')
        record=bytearray(data[start:pos])
        if name in overrides:
            if kind!=4 or name in seen: raise ValueError('unexpected model metadata')
            struct.pack_into('<I',record,value_start-start,overrides[name]); seen.add(name)
        metadata.extend(record)
    if seen!=set(overrides) or vocab!=30522: raise ValueError('unexpected vocabulary fields')
    names={
        'token_embd.weight':(32,vocab), 'position_embd.weight':(32,64),
        'token_embd_norm.weight':(32,), 'token_embd_norm.bias':(32,),
        'blk.0.attn_q.weight':(32,32), 'blk.0.attn_k.weight':(32,32),
        'blk.0.attn_v.weight':(32,32), 'blk.0.attn_output.weight':(32,32),
        'blk.0.attn_output_norm.weight':(32,), 'blk.0.attn_output_norm.bias':(32,),
        'blk.0.ffn_up.weight':(32,64), 'blk.0.ffn_down.weight':(64,32),
        'blk.0.layer_output_norm.weight':(32,), 'blk.0.layer_output_norm.bias':(32,),
    }
    struct.pack_into('<Q',metadata,8,len(names))
    descriptors=bytearray(); tensors=bytearray()
    for name,dims in names.items():
        encoded=name.encode('ascii'); offset=len(tensors)
        descriptors.extend(struct.pack('<Q',len(encoded))+encoded+struct.pack('<I',len(dims)))
        for dim in dims: descriptors.extend(struct.pack('<Q',dim))
        descriptors.extend(struct.pack('<IQ',0,offset))  # F32 and aligned relative offset.
        size=4
        for dim in dims: size*=dim
        tensors.extend(b'\x00'*size); tensors.extend(b'\x00'*((-len(tensors))%32))
    out=metadata+descriptors; out.extend(b'\x00'*((-len(out))%32)); out.extend(tensors)
    return out


def main():
    if os.geteuid()!=0 or os.path.lexists(DEST): raise RuntimeError('invalid fixture destination')
    data=SOURCE.read_bytes()
    if hashlib.sha256(data).hexdigest()!=EXPECTED: raise RuntimeError('vocabulary source changed')
    result=build(data)
    fd=os.open(DEST,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'wb') as file: file.write(result); file.flush(); os.fsync(file.fileno())
    print('Synthetic no-KV fixture SHA-256:',hashlib.sha256(result).hexdigest())


if __name__ == '__main__':
    main()
