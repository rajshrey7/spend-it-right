"""Build a private, allowlisted Docker context from the reviewed UI snapshots."""
import gzip
import json
import shutil
import tempfile
from pathlib import Path
from src.planner.integrity import load_snapshot, verify

FILES = (
    'app/runtime.py', 'src/llm/conversation.py',
    'app/__init__.py', 'app/app.py', 'app/index.html',
    'src/__init__.py', 'src/llm/__init__.py', 'src/llm/adapter.py', 'src/llm/reviewed_gemini.jsonl',
    'src/llm/language.py', 'src/llm/semantic.py', 'app/scenarios.py', 'src/llm/cache.json', 'src/planner/__init__.py',
    'src/planner/plan.py', 'src/planner/portfolio.py',
    'src/planner/integrity.py', 'src/planner/constraints.py',
    'config/base.yaml', 'config/briefs.json', 'config/stage3.json',
    'config/llm.yaml', 'config/snapshots.json', 'config/development.lock.json',
)


def build(reviewer=False):
    lock = json.loads(Path('config/development.lock.json').read_bytes())['public']
    destination = Path(tempfile.mkdtemp(prefix='studio-', dir='work'))
    for name in FILES:
        if name in lock:
            verify(name, lock[name])
        target = destination / name
        target.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(name, target)
    evidence=Path('work/agent_signals.json')
    if evidence.exists():
        (destination/"snapshot").mkdir(exist_ok=True)
        shutil.copyfile(evidence,destination/"snapshot"/evidence.name)
    shutil.copyfile('app/Dockerfile', destination / 'Dockerfile')
    if reviewer:
        shutil.copyfile('app/reviewer.py',destination/'app/reviewer.py')
        docker=destination/'Dockerfile'
        docker.write_bytes(docker.read_bytes().replace(b'"app.app"', b'"app.reviewer"'))
    pin = next(line for line in Path('requirements.txt').read_text().splitlines()
               if line.startswith('numpy=='))
    (destination / 'requirements.txt').write_text(pin+'\n')
    (destination / 'README.md').write_text(
        '---\ntitle: Spend It Right\nsdk: docker\napp_port: 7860\n---\n')
    (destination / 'snapshot').mkdir(exist_ok=True)
    for name in ('stage7_pool.json', 'scenarios.json'):
        data = load_snapshot(name)
        raw = json.dumps(data, ensure_ascii=False, separators=(',', ':')).encode()
        (destination / 'snapshot' / (name+'.gz')).write_bytes(gzip.compress(raw, compresslevel=6, mtime=0))
    return destination


if __name__=='__main__':
    import argparse
    cli=argparse.ArgumentParser()
    cli.add_argument('--reviewer',action='store_true')
    folder = build(cli.parse_args().reviewer)
    print(folder.resolve())
    print(shutil.make_archive(str(folder), 'zip', folder))
