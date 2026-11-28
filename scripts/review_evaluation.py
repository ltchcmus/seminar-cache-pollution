"""Compact pre-publication review; never prints secret values."""
import hashlib
import gzip
import json
from pathlib import Path
import re
import subprocess

ROOT=Path(__file__).resolve().parents[1]
START='67996078eb4130c51961477a48d99208efac4dd0'


def git(*args):return subprocess.check_output(['git',*args],cwd=ROOT)


def main():
    frozen=json.loads((ROOT/'docs/s01/freeze_manifest.json').read_text())['artifacts_sha256']
    checked=[]
    for name,sha in frozen.items():
        if name=='README.md':continue
        assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==sha;checked.append(name)
    tests=git('ls-tree','-r','--name-only',START,'tests').decode().splitlines()
    changed=[]
    for name in tests:
        before=git('show',f'{START}:{name}').replace(b'\r\n',b'\n');after=(ROOT/name).read_bytes().replace(b'\r\n',b'\n')
        if before!=after:changed.append(name)
    assert changed==['tests/test_cli.py']
    for name in git('ls-tree','-r','--name-only',START,'src','data','requirements.lock','measure/scenarios.json','measure/planning.py').decode().splitlines():
        assert git('show',f'{START}:{name}').replace(b'\r\n',b'\n')==(ROOT/name).read_bytes().replace(b'\r\n',b'\n'),name
    files=git('ls-files','--cached','--others','--exclude-standard','-z').decode().split('\0');files=sorted(set(f for f in files if f))
    private=[]
    env=ROOT/'.env'
    if env.exists():
        for line in env.read_text().splitlines():
            if '=' in line and any(s in line.split('=',1)[0] for s in ('PASSWORD','SECRET','TOKEN')):
                value=line.split('=',1)[1].strip().strip('"\'')
                if len(value)>=12:private.append(value.encode())
    findings=[];total=0;largest=[];compressed=0;scanned=0
    patterns=[rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----',rb'gh[pousr]_[A-Za-z0-9]{30,}',rb'AKIA[0-9A-Z]{16}',rb'sk-[A-Za-z0-9]{30,}']
    for name in files:
        p=ROOT/name
        if not p.is_file():continue
        size=p.stat().st_size;total+=size;largest.append((size,name))
        assert size<50*2**20,name
        if any(part in ('.venv','__pycache__','node_modules') for part in p.parts) or name=='.env' or name.startswith(('data/raw/','data/workloads/','data/s6-development/')):findings.append(dict(path=name,kind='unwanted published path'))
        raw=p.read_bytes()
        if p.name.endswith('.gz'):
            raw=gzip.decompress(raw);compressed+=1
        scanned+=len(raw)
        if any(value in raw for value in private):findings.append(dict(path=name,kind='local secret literal'))
        if any(re.search(pattern,raw) for pattern in patterns):findings.append(dict(path=name,kind='credential pattern; inspect without printing value'))
    assert not findings,findings
    result=dict(status='passed',starting_sha=START,frozen_artifacts_unchanged=checked,baseline_test_files=len(tests),changed_baseline_tests=changed,
                test_change_reason='Three obsolete S6 stub assertions adapted to preserve missing-input nonzero coverage; all test cases retained.',
                producer_source_data_lock_unchanged=True,published_files=len(files),published_bytes=total,largest_files=sorted(largest,reverse=True)[:10],security_findings=findings,
                local_secret_values_checked=len(private),compressed_logs_scanned=compressed,logical_bytes_scanned=scanned,
                history='No force push, rebase or merge authorized/performed in S6.')
    (ROOT/'docs/s6/review.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n');print(json.dumps(result))


if __name__=='__main__':main()
