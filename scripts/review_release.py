"""S7 scoped security/freeze review, including streamed compressed evidence."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import re
import subprocess

START='88a92dd73cde6aa952f824354d8bf376835f0adb'


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--extra-secret-file',type=Path,action='append',default=[]);a=p.parse_args()
    root=Path.cwd();git=lambda *args:subprocess.check_output(['git',*args])
    norm=json.loads((root/'docs/s01/freeze_manifest.json').read_text(encoding='utf-8'))['artifacts_sha256'];frozen=[]
    for name,h in norm.items():
        if name=='README.md':continue
        assert hashlib.sha256((root/name).read_bytes()).hexdigest()==h,name;frozen.append(name)
    changed_tests=[]
    for name in git('ls-tree','-r','--name-only',START,'tests').decode().splitlines():
        assert (root/name).exists(),name
        if git('show',f'{START}:{name}').replace(b'\r\n',b'\n')!=(root/name).read_bytes().replace(b'\r\n',b'\n'):changed_tests.append(name)
    assert changed_tests==['tests/test_service_integration.py'],changed_tests
    for name in git('ls-tree','-r','--name-only',START,'src','data','requirements.lock','requirements.in','tests/fixtures').decode().splitlines():
        assert git('show',f'{START}:{name}').replace(b'\r\n',b'\n')==(root/name).read_bytes().replace(b'\r\n',b'\n'),name
    private=[]
    for env in [root/'.env',*a.extra_secret_file]:
        if env.exists():
            for line in env.read_text(encoding='utf-8').splitlines():
                key,_,value=line.partition('=')
                if any(k in key for k in ('PASSWORD','SECRET','TOKEN')) and len(value)>=12:private.append(value.encode())
    patterns=[rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----',rb'gh[pousr]_[A-Za-z0-9]{30,}',rb'AKIA[0-9A-Z]{16}',rb'sk-(?:proj-|svcacct-)?[A-Za-z0-9_-]{25,}']
    files={n for n in git('ls-files','--cached','--others','--exclude-standard','-z').decode().split('\0') if n};findings=[];stored=logical=compressed=0;largest=(0,'')
    for name in sorted(files):
        f=root/name
        if not f.is_file():continue
        size=f.stat().st_size;stored+=size;largest=max(largest,(size,name));assert size<50*2**20,name
        assert not any(x in f.parts for x in ('.venv','__pycache__','node_modules')) and f.name!='.env',name
        opener=gzip.open if name.endswith('.gz') else open
        compressed+=int(name.endswith('.gz'));tail=b''
        with opener(f,'rb') as s:
            for b in iter(lambda:s.read(1024*1024),b''):
                logical+=len(b);data=tail+b
                if any(v in data for v in private) or any(re.search(pattern,data) for pattern in patterns):findings.append(name);break
                tail=data[-4096:]
    assert not findings,findings
    value=dict(status='PASS',starting_sha=START,frozen_artifacts_unchanged=frozen,unchanged='S1–S6 production cache/data/HTTP/driver source, data manifest/index, pins and fixtures',changed_baseline_test_files=changed_tests,reason='Use current interpreter for portable test setup; no test case removed',published_files=len(files),stored_bytes=stored,logical_bytes_scanned=logical,compressed_files_scanned=compressed,largest_file=largest,secret_findings=findings)
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(value,indent=2,ensure_ascii=False)+'\n',encoding='utf-8',newline='\n');print(json.dumps(value))


if __name__=='__main__':main()
