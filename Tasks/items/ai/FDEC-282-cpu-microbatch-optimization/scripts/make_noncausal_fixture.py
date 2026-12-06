#!/usr/bin/env python3
"""Copy the public random-weight technical GGUF with non-causal metadata."""
import hashlib
import os
import stat
import sys
from pathlib import Path
ROOT=Path('/root/fdec282-microbatch-20261205')
SOURCE=Path('/root/fdec-linux-build-20261204/random-qwen.gguf')
GGUF=Path('/root/fdec-linux-build-20261204/llama/gguf-py')
EXPECTED='734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6'

def main():
    os.umask(0o077)
    if os.geteuid()!=0: raise RuntimeError('private root required')
    for path in (Path('/root'),ROOT):
        info=path.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)!=0o700 or path.resolve(strict=True)!=path:
            raise RuntimeError('invalid root')
    with SOURCE.open('rb') as f: digest=hashlib.file_digest(f,'sha256').hexdigest()
    if digest!=EXPECTED: raise RuntimeError('unexpected technical fixture')
    output=ROOT/'random-qwen-noncausal.gguf'
    if os.path.lexists(output): raise RuntimeError('fixture already exists')
    sys.path.insert(0,str(GGUF)); import gguf
    reader=gguf.GGUFReader(SOURCE,'r')
    architecture=reader.get_field('general.architecture').contents()
    if architecture!='qwen3': raise RuntimeError('unexpected technical architecture')
    causal_key='qwen3.attention.causal'
    if reader.get_field(causal_key) is not None: raise RuntimeError('unexpected source metadata')
    writer=gguf.GGUFWriter(output,architecture,endianess=reader.endianess)
    for field in reader.fields.values():
        if field.name=='general.architecture' or field.name.startswith('GGUF.'):
            continue
        typ=field.types[0]
        subtype=field.types[-1] if typ==gguf.GGUFValueType.ARRAY else None
        value=field.contents()
        if value is not None: writer.add_key_value(field.name,value,typ,sub_type=subtype)
    writer.add_key_value(causal_key,False,gguf.GGUFValueType.BOOL)
    for tensor in reader.tensors:
        writer.add_tensor_info(tensor.name,tensor.data.shape,tensor.data.dtype,tensor.data.nbytes,tensor.tensor_type)
    writer.write_header_to_file(); writer.write_kv_data_to_file(); writer.write_ti_data_to_file()
    for tensor in reader.tensors: writer.write_tensor_data(tensor.data,tensor_endianess=reader.endianess)
    writer.close()
    check=gguf.GGUFReader(output,'r')
    if check.get_field(causal_key).contents() is not False or len(check.tensors)!=len(reader.tensors):
        raise RuntimeError('fixture verification failed')
    print('Created a non-causal random-weight technical fixture.')

if __name__=='__main__': main()
