"""Read-only S6 storage census and lossless gzip level-9 trials."""
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import zipfile
from datetime import datetime, timezone

from cachepol.execution import REPO
from measure.reader import canonical, read


def tree_size(root):
    return sum(p.stat().st_size for p in root.rglob('*') if p.is_file()) if root.exists() else 0


def main():
    sample_sim=REPO/'data/s5-development/execution-02/raw/sim/cluster052-sim-c05-s25/lru_all/run_1'
    sample_db=REPO/'data/s5-development/execution-02/raw/db/cluster052-db-c05-s25/lru_all/run_1'
    categories=[]
    for layer,bundle in [('sim',sample_sim),('db',sample_db)]:
        for p in bundle.glob('*.jsonl.gz'):
            h=hashlib.sha256();logical=0
            with tempfile.TemporaryDirectory(prefix='cachepol-compression-') as temporary:
                target=Path(temporary)/p.name
                with gzip.open(p,'rb') as source,target.open('wb') as raw,gzip.GzipFile(filename='',fileobj=raw,mode='wb',compresslevel=9,mtime=0) as compressed:
                    for block in iter(lambda:source.read(1024*1024),b''):
                        h.update(block);logical+=len(block);compressed.write(block)
                hh=hashlib.sha256()
                with gzip.open(target,'rb') as restored:
                    for block in iter(lambda:restored.read(1024*1024),b''):hh.update(block)
                assert h.digest()==hh.digest()
                categories.append(dict(layer=layer,artifact=p.name,logical_bytes=logical,canonical_stored_bytes=p.stat().st_size,canonical_ratio=logical/p.stat().st_size,gzip9_bytes=target.stat().st_size,gzip9_ratio=logical/target.stat().st_size,logical_sha256=h.hexdigest(),roundtrip=True,trial_retention='temporary derivative discarded; canonical untouched'))
    roots=[]
    for name in ('data/s6-development/paired-sim-01','data/s6-development/db-import-01','data/s6-development/cli-02','data/s5-development/execution-02'):
        root=REPO/name
        if not root.exists():continue
        logical=stored=metadata=temporary=0
        breakdown=dict(compressed_logs=0,raw_sidecars=0,derived=0,manifests=0)
        for p in root.rglob('*'):
            if not p.is_file():continue
            size=p.stat().st_size;stored+=size
            relative=p.relative_to(root).as_posix()
            category='compressed_logs' if p.name.endswith('.jsonl.gz') else 'raw_sidecars' if relative.startswith('raw/') else 'manifests' if relative.startswith('manifests/') else 'derived'
            breakdown[category]+=size
            if '.partial' in str(p) or p.suffix=='.tmp':temporary+=size
            if p.name.endswith('.jsonl.gz'):
                with gzip.open(p,'rb') as f:
                    for block in iter(lambda:f.read(1024*1024),b''):logical+=len(block)
            else:logical+=size;metadata+=size
        roots.append(dict(root=name,stored_bytes=stored,logical_bytes=logical,metadata_and_derived_bytes=metadata,temporary_bytes=temporary,stored_breakdown=breakdown))
    duplicated=tree_size(REPO/'data/s6-development/db-import-01/raw')
    git_size=tree_size(REPO/'.git')
    old=read(REPO/'docs/s5/storage.json') if (REPO/'docs/s5/storage.json').exists() else {}
    forecast=2496002725
    result=dict(captured_utc=datetime.now(timezone.utc).isoformat(),unit='bytes; MiB=2^20, GiB=2^30, GB=10^9',categories=categories,roots=roots,
                qa_working_evidence_bytes={p.relative_to(REPO).as_posix():tree_size(p) for p in (REPO/'data/s6-development').glob('*evidence') if p.is_dir()},
                imported_duplicate_bytes=duplicated,uncompressed_canonical_duplicates='none in selected S5/S6 roots; streamed trial output only',
                git_directory_bytes=git_size,git_count_objects=subprocess.check_output(['git','count-objects','-v'],cwd=REPO,text=True),
                disk_free_bytes=shutil.disk_usage(REPO).free,
                official_forecast=dict(canonical_stored_bytes=forecast,GB=forecast/1e9,GiB=forecast/2**30,
                    provenance='S5 three SIM policy sizes x120 plus four real DB sizes mean x20; not measured full-matrix size',
                    new_git_objects_estimate_bytes=forecast,zip_with_git_and_raw_estimate_bytes=2*forecast+git_size,
                    disk_allowance_bytes=16000000000,uncertainty='Git packing, static inputs, derived figures, metadata and ZIP headers add overhead; recompression trial is not assumed representative across conditions.'),
                retention='No existing evidence deleted. Imported DB duplicates counted separately. Independent execution copies retained.',
                github=dict(per_file_warning_MiB=50,per_file_block_MiB=100,push_limit_GiB=2,ideal_repo_GB=1,strongly_recommended_repo_GB=5,
                    sources=['https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github','https://docs.github.com/en/get-started/using-git/troubleshooting-the-2-gb-push-limit']))
    (REPO/'docs/s6/storage.json').write_bytes(canonical(result));print(json.dumps(result))


if __name__=='__main__':main()
