"""Read-only storage census and complete ZIP64 prototype, including .git."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import time
import zipfile


def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--results',type=Path,required=True);p.add_argument('--archive',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    root=Path.cwd().resolve();results=a.results.resolve();assert results.is_relative_to(root)
    assert not a.archive.exists(),'preserve existing archives'
    totals={};unique={};largest=0
    for layer in ('sim','db'):
        stored=logical=compressed=metadata=0
        for f in (results/'raw'/layer).rglob('*'):
            if not f.is_file():continue
            size=f.stat().st_size;stored+=size;largest=max(largest,size);unique.setdefault(sha(f),size)
            if f.name.endswith('.gz'):
                compressed+=size
                with gzip.open(f,'rb') as s:
                    for block in iter(lambda:s.read(1024*1024),b''):logical+=len(block)
            else:logical+=size;metadata+=size
        totals[layer]=dict(stored_bytes=stored,logical_bytes=logical,gzip_bytes=compressed,metadata_bytes=metadata)
    paths={root/name for name in subprocess.check_output(['git','ls-files','-z']).decode().split('\0') if name}
    paths.update(f for f in (root/'.git').rglob('*') if f.is_file())
    paths.update(f for f in results.rglob('*') if f.is_file())
    assert not (root/'.git/objects/info/alternates').exists(),'archive must be self-contained'
    assert all(f.is_relative_to(root) for f in paths)
    assert not any('.venv' in f.relative_to(root).parts or f.name=='.env' for f in paths)
    a.archive.parent.mkdir(parents=True,exist_ok=True);started=time.perf_counter();hashes={}
    with zipfile.ZipFile(a.archive,'x',compression=zipfile.ZIP_STORED,allowZip64=True) as z:
        for f in sorted(paths):
            name=f.relative_to(root).as_posix();hashes[name]=sha(f);z.write(f,name)
    with zipfile.ZipFile(a.archive) as z:
        assert z.testzip() is None
        assert '.git/HEAD' in z.namelist()
        for name,h in hashes.items():
            hh=hashlib.sha256()
            with z.open(name) as s:
                for b in iter(lambda:s.read(1024*1024),b''):hh.update(b)
            assert hh.hexdigest()==h,name
    value=dict(purpose='S7 pilot packaging prototype, not final submission',layers=totals,
        raw_unique_content_bytes=sum(unique.values()),largest_raw_file_bytes=largest,
        temporary_files=[f.relative_to(root).as_posix() for f in results.rglob('*') if f.suffix in ('.tmp','.partial')],
        git_bytes=sum(f.stat().st_size for f in (root/'.git').rglob('*') if f.is_file()),
        archive_bytes=a.archive.stat().st_size,archive_sha256=sha(a.archive),archive_members=len(hashes),
        archive_roundtrip='all members SHA256 and CRC pass; .git included; .env/venv excluded',
        archive_elapsed_s=time.perf_counter()-started,free_disk_bytes=shutil.disk_usage(root).free,
        official_reference_stored_bytes=2496002725,required_free_disk_bytes=20000000000,
        official_zip_conservative_bytes=5200000000,official_git_conservative_bytes=2600000000,
        forecast_limit='S5 2.50GB is already gzip1; pilot cannot establish every trace/capacity/LFU size. Git may share identical blobs without deleting execution paths.',
        github_file_block_MiB=100,github_push_limit_GiB=2,push_batch_ceiling_MiB=512,
        classroom_upload_limit='NOT VERIFIED: latest authenticated Classroom announcement unavailable')
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8',newline='\n');print(json.dumps(value))


if __name__=='__main__':main()
