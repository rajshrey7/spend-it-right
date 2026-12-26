"""Development reproduction never trains or mounts the sealed evaluation workspace."""
import os,json,sys,subprocess,hashlib,time
from pathlib import Path


def sha(path):
    if path.parent==Path('reports/stage6/models') and path.suffix=='.txt':
        return hashlib.sha256(path.read_bytes().replace(b'\r\n',b'\n')).hexdigest()
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def check(profile):
    files=json.loads(Path('config/development.lock.json').read_text())[profile]
    for rel,signature in files.items():
        if not Path(rel).is_file() or sha(Path(rel))!=signature:raise RuntimeError('Missing or changed '+rel+'; restore the reviewed development bundle')
    print(profile,len(files),'files verified',flush=True)

def run(fast):
    if os.getenv('FINAL')=='1' or not __debug__:raise SystemExit('Use an unoptimized development interpreter')
    check('public')
    check('fast')
    # Saved outcomes are read only for evaluation. Do not run the live adapter during reproduction.
    # No accidental network access. Post approvals and any live smoke test are separate.
    env=dict(os.environ,LIVE_LLM='0',REPLAY_FROZEN='1',MPLBACKEND='Agg',PYTHONUTF8='1')
    env.pop('GEMINI_API_KEY',None)
    def launch(module,*args):
        print('Running',module,flush=True)
        subprocess.run([sys.executable,'-m',module,*args],env=env,check=True)
    if not fast:
        if not Path('work/development/creators.parquet').is_file():
            raise SystemExit('Missing private development projection')
        check('private')
        launch('eval.validation.verify')
        launch('src.intel.evaluate')
        launch('src.trend.topics')
        launch('eval.forecast')
        launch('eval.validation.verify')
        launch('src.planner.snapshot')
        launch('src.planner.prepare')
        launch('eval.replay')
        previous=json.loads(Path('reports/stage7/replay.json').read_text())['results']
        current=json.loads(Path('reports/stage8/cache_replay/replay.json').read_text())['results']
        assert len(previous)==len(current)==10 and all(all(a[k]==b[k] for k in ('date','budget','spent','on','off','moved')) for a,b in zip(current,previous))
        launch('src.audit.auditor')
        launch('eval.ablate')
        # Compare all published replay decisions and interval endpoints before redrawing tables.
        check('fast')
        launch('eval.saved')
        import numpy as np
        with np.load('reports/stage8/tuning.npz',allow_pickle=False) as expected, np.load('work/rebuilt.npz',allow_pickle=False) as actual:
            assert set(actual.files)==set(expected.files)
            for k in expected.files:np.testing.assert_array_equal(actual[k],expected[k])
        check('public')
        check('private')
    launch('eval.fast')
    launch('eval.validation.brief_review')

if __name__=='__main__':
    begin=time.monotonic()
    run('--fast' in sys.argv)
    print('Wall seconds',round(time.monotonic()-begin,3))
