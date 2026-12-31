"""Public offline verification. Run python scripts/reproduce.py from a checkout."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

base=Path(__file__).resolve().parents[1]


def run():
    os.chdir(base)
    sys.path.insert(0,str(base))
    parser=argparse.ArgumentParser()
    modes=parser.add_mutually_exclusive_group()
    modes.add_argument('--check',action='store_true')
    modes.add_argument('--serve',action='store_true')
    modes.add_argument('--results',action='store_true',help='Print the six saved-result tables offline and exit')
    args=parser.parse_args()
    if args.results:
        return subprocess.call([sys.executable, '-I', '-B', str(base/'scripts/reproduce_results.py')])
    os.environ.update(LIVE_LLM='0',FINAL='0',PYTHONDONTWRITEBYTECODE='1',OMP_NUM_THREADS='1',
                      OPENBLAS_NUM_THREADS='1',MPLBACKEND='Agg')
    os.environ.pop('GEMINI_API_KEY',None)
    for name,digest in json.loads(Path('config/artifacts_sha256.json').read_bytes())['sha256'].items():
        with Path(name).open('rb') as stream:
            if hashlib.file_digest(stream,'sha256').hexdigest()!=digest:
                raise ValueError('Asset checksum mismatch '+name)
    Path('work').mkdir(exist_ok=True)
    if not args.serve:
        subprocess.run([sys.executable,'-m','pip','install','-r','scripts/demo.txt'],check=True)
        subprocess.run([sys.executable,'-B','-m','pytest','-q','tests/workspace/test_resilience.py',
                        'tests/workspace/test_recovery.py','app/app.py'],check=True)
        subprocess.run([sys.executable,'-B','-m','src.planner.portable'],check=True)
    if not args.check:
        import runpy
        runpy.run_module('app.app',run_name='__main__')


if __name__=='__main__':
    sys.exit(run())
