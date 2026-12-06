#!/usr/bin/env python3
"""Independent private recount; emits PASS or FAIL only."""
import ast,errno,hashlib,json,math,os,re,resource,socket,stat,sys,tarfile
from pathlib import Path
R=Path('/root/fdec291-private-q8-guard-20261206')
O=Path('/root/fdec265-full-smoke-20261205')
L=Path('/root/fdec283-adapter-20261206')
Q=Path('/root/fdec267-quantization-20261205')
M_SHA='c5c9711c7c0e2fb8155ca8337cccf50c16de0e2300179540e1af407c8f024689'
D_SHA='5406ce2eac1606d55371e0429e8fc820062c2887deb7c0456d7c1de5448c1249'
CONV_SHA='0598e7ce089a762d0c19658f4d4d0a2bc218458fb08b85b5cc2bc1d75bcac82e'
INSPECT_SHA='ea0c18e764c5aeaef75416aaf84ff7f0ea57ab61c67b8b0d69af69744f65561f'
ARCHIVE_SHA='e3aa5fa6c9a16c258d6f25329f56a93273b4ec313f70f012edbcf127a07dfdf5'
OVERLAY_SHA='27909a42284487ff0b68ecaf0ef096e411debe5eb2d7a81bc7cbc810245a5466'
PROBE_SHA='166ebe463495dbafa986ab334a9bfeccd2f6d2ee8fe019e24437bdf870dc63b7'
RUNNER_SHA='e14aa83e153c8cb80309d8fe093a5424d34ba4940665a4e57432dc9afbcc0338'
BUILDER_SHA='d06cb785756bbb7d39c454b2384c40296fe2c0bbbc54d4dd4e22b3c740532176'

def H(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def hn(b): return hashlib.sha256(b.replace(b'\r\n',b'\n')).hexdigest()
def D(p,d=False):
    x=p.lstat()
    assert (stat.S_ISDIR(x.st_mode) if d else stat.S_ISREG(x.st_mode))
    assert x.st_uid==0 and not stat.S_IMODE(x.st_mode)&0o077 and p.resolve(strict=True)==p
    return x
def doc(p): D(p); return json.loads(p.read_bytes())
def quiet(u):
    p=Path('/sys/fs/cgroup/system.slice')/(u+'.service')
    if p.exists(): assert dict(x.split() for x in (p/'cgroup.events').read_text('ascii').splitlines()).get('populated')=='0'
def same(p,h,size):
    x=D(p); assert x.st_size==size and H(p)==h
def isolation():
    line=Path('/proc/self/cgroup').read_text('ascii').strip()
    assert line=='0::/system.slice/fdec291-independent-recount.service'
    group=Path('/sys/fs/cgroup')/line[4:]
    assert int((group/'memory.max').read_text())<=9*1024**3 and int((group/'memory.swap.max').read_text())==0
    q,t=map(int,(group/'cpu.max').read_text().split()); assert q<=2*t
    assert int((group/'pids.max').read_text())<=128
    assert os.stat('/proc/self/ns/net').st_ino!=os.stat('/proc/1/ns/net').st_ino
    for family in (socket.AF_INET,socket.AF_INET6,socket.AF_UNIX):
        try: s=socket.socket(family,socket.SOCK_STREAM)
        except OSError as e: assert e.errno in (errno.EPERM,errno.EACCES,errno.EAFNOSUPPORT)
        else: s.close(); raise ValueError()
    for fd in Path('/proc/self/fd').iterdir():
        try: is_socket=stat.S_ISSOCK(fd.stat().st_mode)
        except FileNotFoundError: continue
        assert not is_socket
    return group
def main():
    os.umask(0o077); resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    assert os.geteuid()==0 and sys.version_info[:2]==(3,13) and not sys.argv[1:]
    group=isolation()
    for p in (Path('/root'),R,R/'cache',O,O/'cache',L,Q,Q/'quantized-v1'): D(p,True)
    mf=O/'manifest.bin'; ds=O/'description.bin'; same(mf,M_SHA,mf.stat().st_size); same(ds,D_SHA,ds.stat().st_size)
    assert H(R/'manifest.bin')==M_SHA and H(R/'description.bin')==D_SHA
    manifest=doc(mf)
    def row(logical):
        items=[x for x in manifest['files'] if x['path']==logical]; assert len(items)==1
        return items[0]
    prep=doc(R/'preparation.json'); assert prep['schema']=='fdec291-preparation/v1' and prep['phase']=='complete' and prep['real_mail'] is False
    assert prep['manifest_sha256']==M_SHA and prep['description_sha256']==D_SHA
    paths={'base/base-f16.gguf':'base','providers/833_step650/classifier-f16.gguf':'p833',
           'providers/1234_step960/classifier-f16.gguf':'p1234','providers/833_step650/adapter-f16.gguf':'a833',
           'providers/1234_step960/adapter-f16.gguf':'a1234','runtime-contract.json':'contract',
           'security/spam/model.safetensors':'spam','security/phishing/model.safetensors':'phishing',
           'security/spam/calibration.json':'scal','security/phishing/calibration.json':'pcal'}
    assert set(prep['components'])==set(paths)
    found={}
    for logical,role in paths.items():
        x=row(logical); h=x['sha256']; size=x['size']; suffix=Path(logical).suffix
        source=L/('adapter-'+role[1:]+'.gguf') if role in ('a833','a1234') else O/'cache'/(h+suffix)
        assert prep['components'][logical]=={'sha256':h,'size':size,'source':str(source)}
        same(source,h,size); same(R/'cache'/(h+suffix),h,size); found[role]=(h,size)
    conv=Q/'progress-quantize-v1.json'; inspect=Q/'inspection-v1.json'
    D(conv); D(inspect); assert H(conv)==CONV_SHA and H(inspect)==INSPECT_SHA
    conversion=doc(conv); details=doc(inspect)
    assert conversion['phase']=='complete' and conversion['originals_unchanged'] is True and conversion['pruning'] is False
    runs=[x for x in conversion['runs'] if x['role']=='base_encoder' and x['format']=='Q8_0']; assert len(runs)==1
    x=runs[0]; qh=x['sha256']; qs=x['size_bytes']
    same(Q/'quantized-v1/base_encoder-Q8_0.gguf',qh,qs); same(R/'cache'/(qh+'.gguf'),qh,qs)
    assert prep['q8']=={'source':str(Q/'quantized-v1/base_encoder-Q8_0.gguf'),'sha256':qh,'size':qs}
    a=details['roles']['base_encoder']['baseline']; b=details['roles']['base_encoder']['variants']['Q8_0']
    assert all(a[k]==b[k] for k in ('tokenizer_sha256','architecture','model_config_sha256','tensor_count'))
    assert b['file_type']==7 and b['tensor_types'].get('Q8_0',0)>0
    assert doc(R/'metadata.json')=={'q8_sha256':qh,'q8_size':qs}
    keys=[qh,found['a833'][0],found['a1234'][0]]
    lines=['fdec-private-shared-guard/v1','general-833 '+qh+' '+keys[1],'general-1234 '+qh+' '+keys[2],'security '+qh+' -']
    guard=R/'guard-list.txt'; D(guard); assert guard.read_text('ascii')=='\n'.join(lines)+'\n' and H(guard)==prep['guard_list_sha256']
    invented=R/'invented.json'; p=doc(invented); assert H(invented)==prep['invented_sha256'] and p['source']=='newly-invented' and any(ord(c)>127 for c in p['body'])
    scripts=R/'source/Tasks/items/ai/FDEC-291-private-q8-shared-guard-check/scripts'
    overlay_source=scripts/'apply_overlay.py'; assert hn(overlay_source.read_bytes())==OVERLAY_SHA
    tree=ast.parse(overlay_source.read_text('utf8')); constants={}
    for node in tree.body:
        if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name) and node.targets[0].id in ('BASE','EXTRA'):
            constants[node.targets[0].id]=ast.literal_eval(node.value)
    assert set(constants)=={'BASE','EXTRA'} and len(constants['EXTRA'])==4
    assert hn((scripts/'bridge_probe.rs').read_bytes())==PROBE_SHA
    overlay=doc(R/'overlay-attestation.json')
    assert overlay['schema']=='fdec291-test-overlay/v1' and overlay['test_only'] is True and overlay['archive_sha256']==ARCHIVE_SHA and overlay['probe_sha256']==PROBE_SHA and overlay['baseline']==constants['BASE']
    archive=R/'source.tar'; ai=archive.lstat(); assert stat.S_ISREG(ai.st_mode) and ai.st_uid==0 and ai.st_nlink==1 and not stat.S_IMODE(ai.st_mode)&0o022 and archive.resolve(strict=True)==archive and H(archive)==ARCHIVE_SHA
    known=set(); changed=set()
    with tarfile.open(archive,'r:') as tar:
        for e in tar:
            rel=Path(e.name)
            assert not rel.is_absolute() and '..' not in rel.parts and (e.isfile() or e.isdir())
            known.add(rel.as_posix().rstrip('/')); pth=R/'source'/rel
            if e.isdir():
                info=pth.lstat(); assert stat.S_ISDIR(info.st_mode) and info.st_uid==0 and not stat.S_IMODE(info.st_mode)&0o022 and pth.resolve(strict=True)==pth
                continue
            info=pth.lstat(); assert stat.S_ISREG(info.st_mode) and info.st_uid==0 and info.st_nlink==1 and not stat.S_IMODE(info.st_mode)&0o022 and pth.resolve(strict=True)==pth
            original=tar.extractfile(e).read(); expected=original
            if e.name in constants['EXTRA']:
                expected+=b'\n'+constants['EXTRA'][e.name].encode(); changed.add(e.name)
                assert hn(expected)==overlay['overlay'][e.name]
            assert pth.read_bytes()==expected
    assert changed==set(constants['EXTRA'])
    extra='Tasks/items/ai/FDEC-291-private-q8-shared-guard-check/scripts'
    allowed={extra,*(extra+'/'+n for n in ('apply_overlay.py','prepare_private.py','bridge_probe.rs','verify_private.py','build_private.py','run_case.py','test_overlay.py','independent_recount.py'))}
    for path in (R/'source').rglob('*'):
        rel=path.relative_to(R/'source').as_posix()
        assert rel in known or rel in allowed
        info=path.lstat(); assert not stat.S_ISLNK(info.st_mode) and info.st_uid==0 and not stat.S_IMODE(info.st_mode)&0o022
    for pth in (R/'source/.cargo/config',R/'source/.cargo/config.toml',R/'.cargo/config',R/'.cargo/config.toml',Path('/root/.cargo/config'),Path('/root/.cargo/config.toml'),Path('/.cargo/config'),Path('/.cargo/config.toml'),Path('/root/fdec-linux-build-20261204/cargo/config'),Path('/root/fdec-linux-build-20261204/cargo/config.toml')):
        assert not os.path.lexists(pth)
    build_path=R/'build-attestation.json'; build=doc(build_path)
    assert build['schema']=='fdec291-build/v1' and build['phase']=='complete' and build['test_only'] is True and build['source_revision']=='5d7465a' and build['controller_sha256']==BUILDER_SHA
    verification=build['verification']
    assert verification=={'preparation_sha256':H(R/'preparation.json'),'manifest_sha256':M_SHA,'description_sha256':D_SHA,
        'guard_list_sha256':H(guard),'invented_sha256':H(invented),'overlay_sha256':H(R/'overlay-attestation.json')}
    assert all(build['events'][k]==0 for k in ('oom','oom_kill','max'))
    for mode in ('default','private'):
        unit='fdec291-case-'+mode; quiet(unit)
        case=doc(R/(mode+'-case.json')); probe=doc(R/(mode+'-probe.json')); term=doc(R/(mode+'-terminal.json'))
        assert term['schema']=='fdec291-terminal/v1' and term['phase']=='complete' and term['unit']==unit and term['runner_sha256']==RUNNER_SHA
        assert term['case_sha256']==H(R/(mode+'-case.json')) and term['probe_sha256']==H(R/(mode+'-probe.json'))
        status=term['state']
        assert tuple(status[k] for k in ('LoadState','ActiveState','SubState','Result','ExecMainCode','ExecMainStatus'))==('loaded','active','exited','success','1','0')
        assert status['ControlGroup'] in ('','/system.slice/'+unit+'.service')
        assert case['schema']=='fdec291-case/v1' and case['phase']=='complete' and case['mode']==mode and case['real_mail'] is False
        assert case['source_revision']=='5d7465a' and case['runner_sha256']==RUNNER_SHA and case['verification']==verification and case['build_sha256']==H(build_path) and case['probe_sha256']==H(R/(mode+'-probe.json'))
        item=build['builds'][mode]; binary=Path(item['binary']); D(binary)
        assert binary.parent==R/('target-'+mode)/'release/deps' and H(binary)==item['sha256']==case['binary_sha256']
        raw=binary.read_bytes(); hits=[h.encode('ascii') in raw for h in keys]
        assert hits==([False]*3 if mode=='default' else [True]*3) and item['private_hits']==sum(hits)
        log=R/('build-'+mode+'.log'); D(log); assert H(log)==item['log_sha256']
        for stream in ('stdout','stderr'):
            pth=R/(mode+'-'+stream+'.log'); D(pth); assert H(pth)==case[stream+'_sha256']
            content=pth.read_bytes()
            assert all(h.encode('ascii') not in content for h in keys)
            assert all(p[k].encode('utf8') not in content for k in ('subject','body','system'))
        text=(R/(mode+'-stdout.log')).read_text('utf8')
        assert re.search(r'test result: ok\.\s+1 passed;\s+0 failed;',text)
        expected={'schema':'fdec291-probe/v1','mode':mode,'real_mail':False,'safe_allow':3 if mode=='private' else 0,
            'default_deny':0 if mode=='private' else 3,'marker_rejections':81 if mode=='private' else 0,
            'wrong_purpose':3 if mode=='private' else 0,'invalid_span':3 if mode=='private' else 0,
            'cancelled':3 if mode=='private' else 0,'swapped_lineage_rejected':True,'duplicate_lineage_rejected':True,
            'security_feature_count':1024,'security_repeat_equal':True,'budget_released':True}
        assert probe==expected and all(case['events'][k]==0 for k in ('oom','oom_kill','max'))
        assert case['elapsed_seconds']>0 and case['child_peak_rss_bytes']>0 and case['cgroup_peak_bytes']>0
        assert not (R/(mode+'-start-uncertain.json')).exists()
        quiet(unit)
    events=dict(line.split() for line in (group/'memory.events').read_text().splitlines())
    assert all(events.get(k)=='0' for k in ('oom','oom_kill','max'))
if __name__=='__main__':
    try: main()
    except BaseException: print('FAIL'); sys.exit(1)
    print('PASS')
