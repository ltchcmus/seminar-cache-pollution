"""Copy canonical official evidence and build a byte-verified ZIP64 handoff."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import zipfile


def digest(stream):
    return hashlib.file_digest(stream,"sha256").hexdigest()


def inventory(root):
    records={}
    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            raise ValueError(f"Unexpected symlink {path}")
        if not path.is_file():
            continue
        relative=path.relative_to(root)
        if any(part in {".git",".env",".venv"} for part in relative.parts) or path.suffix in {".pem",".key",".partial"}:
            raise ValueError(f"Unexpected evidence path {relative}")
        with path.open("rb") as stream:
            records[relative.as_posix()]={"bytes":path.stat().st_size,"sha256":digest(stream)}
    return records


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source",type=Path)
    parser.add_argument("publication",type=Path)
    parser.add_argument("receipt",type=Path)
    args=parser.parse_args()
    original,publication= args.source,args.publication
    relative=Path("results/official/thinh")/original.name
    handoff=publication/"results/handoff/official/thinh"/original.name
    copy=publication/relative
    assert not copy.exists() and not handoff.exists()
    verify=json.loads((original/"verification.json").read_bytes())
    assert verify["verified_runs"]==verify["expected_runs"]==380 and verify["official_core_pass"]
    copied=shutil.copytree(original,copy)
    original_list=inventory(original)
    assert inventory(copied)==original_list
    assert len([name for name in original_list if name.startswith("manifests/run_")])==380
    assert sum(name.startswith("raw/") for name in original_list)==3100
    handoff.mkdir(parents=True)
    sums="".join(f"{x['sha256']}  {p}\n" for p,x in original_list.items())
    (handoff/"SHA256SUMS.txt").write_text(sums,encoding="utf8",newline="\n")
    (handoff/"inventory.json").write_text(json.dumps(original_list,indent=2)+"\n",encoding="utf8",newline="\n")
    zpath=args.receipt.parent/f"{original.name}-official-results.zip"
    assert not zpath.exists()
    with zipfile.ZipFile(zpath,"x",compression=zipfile.ZIP_STORED,allowZip64=True) as archive:
        for name in original_list:
            archive.write(copy/name,f"{original.name}/{name}")
        archive.writestr("SHA256SUMS.txt",sums)
    with zipfile.ZipFile(zpath) as archive:
        assert set(archive.namelist())=={f"{original.name}/{name}" for name in original_list}|{"SHA256SUMS.txt"}
        assert archive.read("SHA256SUMS.txt").decode("utf8")==sums
        for name, expected in original_list.items():
            info=archive.getinfo(f"{original.name}/{name}")
            assert info.file_size==expected["bytes"]
            with archive.open(info) as stream:
                assert digest(stream)==expected["sha256"],name
    with zpath.open("rb") as stream:
        zipsha=digest(stream)
    receipt=dict(status="PASS", archive=zpath.name, archive_bytes=zpath.stat().st_size,
                 archive_sha256=zipsha, archive_entries=len(original_list)+1, official_files=len(original_list),
                 official_bytes=sum(x["bytes"] for x in original_list.values()),
                 evidence_path=relative.as_posix(),handoff_path=handoff.relative_to(publication).as_posix())
    args.receipt.write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf8",newline="\n")
    print(json.dumps(receipt),flush=True)


if __name__=="__main__":
    main()
