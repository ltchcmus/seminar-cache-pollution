"""Historical real evidence reuse; fresh clones execute the real development CLI."""
from pathlib import Path
import shutil
from measure.reader import REPO


def development_root(destination):
    original=REPO/'data/s5-development/execution-02'
    if original.exists():
        shutil.copytree(original,destination,ignore=shutil.ignore_patterns('evaluation','figures','verification.json'))
    else:
        from measure.runner import execute
        execute(REPO/'data',destination,'development',offline=True)
    return Path(destination)
