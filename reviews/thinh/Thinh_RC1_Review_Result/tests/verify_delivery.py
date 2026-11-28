"""Verify the extracted review and every file declared by its checksum manifest."""
import hashlib
from pathlib import Path


def main():
    root=Path(__file__).resolve().parents[1]
    manifest=root/'SHA256SUMS.txt'
    expected={}
    for line in manifest.read_text(encoding='utf8').splitlines():
        digest, name=line.split('  ',1)
        if name in expected:
            raise ValueError(f'Duplicate manifest entry: {name}')
        expected[name]=digest
    actual={p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file() and p!=manifest}
    if set(expected)!=actual:
        raise ValueError(f'Missing: {set(expected)-actual}; unlisted: {actual-set(expected)}')
    for name in sorted(actual):
        with (root/name).open('rb') as stream:
            digest=hashlib.file_digest(stream,'sha256').hexdigest()
        if digest!=expected[name]:
            raise ValueError(f'Checksum mismatch for {name}')
    print(f'All {len(actual)} manifest entries verified.')

if __name__=='__main__':
    main()
