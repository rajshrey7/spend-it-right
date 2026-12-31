"""Run once after the writer reaches the required checkpoint."""
import json,subprocess,sys,shutil
from pathlib import Path
from src.ingest.storage import psutil
from src.ingest.rules import cfg
from src.guard.archive import require_archive
require_archive()
out=Path('outputs')
folder=Path('splits/v2')
folder.mkdir(parents=True,exist_ok=True)

def step(*args):
    print('Running',args,flush=True)
    subprocess.run([sys.executable,'-u',*args],check=True)

def git(*args):
    return subprocess.check_output(['git',*args],text=True,timeout=90).strip()

def milestone(msg,tag=False):
    if git('branch','--show-current')!='main':
        raise RuntimeError('Branch changed')
    git('add','--','splits/v2')
    git('commit','-m',msg,'--','splits/v2')
    if tag:
        from src.ingest.recovery import require_recovery
        require_recovery(json.loads((folder/'structure.json').read_text()))
        git('tag','stage2-split-v2')
    try:
        refs=['main']+(['refs/tags/stage2-split-v2'] if tag else [])
        print(git('push','--atomic','origin',*refs),flush=True)
        print(git('ls-remote','origin','refs/heads/main','refs/tags/stage2-split-v2'),flush=True)
    except subprocess.SubprocessError as e:
        print('GitHub sync pending',e,flush=True)

if any(folder.iterdir()):
    raise SystemExit('Existing v2 results require review')
step('-m','src.ingest.source_structure')
from src.ingest.recovery import require_recovery
require_recovery(json.loads((out/'structure.json').read_text()))
step('-m','src.ingest.expanded_audit')
evidence=json.loads((out/'structure.json').read_text())
evidence['coverage_pct']=json.loads((out/'acceptance.json').read_text())['metrics']['coverage_pct']
(out/'structure.json').write_text(json.dumps(evidence,indent=2))
shutil.copyfile(out/'structure.json',folder/'structure.json')
r=json.loads((out/'acceptance.json').read_text())
m=r['metrics']
coverage=f"{m['raw_creators']:,} of {m['channels_in_reference']:,} reference channels ({m['coverage_pct']:.4f}%)"
print('Final prefix coverage',coverage,flush=True)
if not all(r['checks'].values()) or m['sample']!=4000:
    raise SystemExit('Acceptance failed')
shutil.copyfile(out/'acceptance.json',folder/'acceptance.json')
milestone('Verify the expanded prefix against Stage 1 thresholds')
step('-m','src.guard.split')
step('-m','src.guard.prepare')
shutil.copyfile(out/'eligibility.json',folder/'eligibility.json')
step('-m','unittest','discover','-s','tests','-v')
e=json.loads((folder/'eligibility.json').read_text())
s=json.loads((folder/'manifest.json').read_text())
lines=['# Expanded cohort and split v2','',f'Prefix coverage is {coverage}. File order can bias the sample. Legacy malformed and skipped counts are unavailable. Scan counters include the initial replay.','',f"At least 50% on topic qualified {m['pool']:,} candidates. Seed 42 sampled {m['sample']:,}. The final cohort includes {m['creators']:,} creators and {m['posts_dates'][0]:,} posts.",'',f"Development {s['development']}, held out {s['held']}. {s['method']}. Held-out counts by follower floor: {s['bands']}.",'','All acceptance and leakage tests passed. Preliminary development eligibility uses earlier titles, tags and posting dates. Full development cohort selection can affect earlier dates.','']
lines.extend(f"- {d} — {n} eligible" for d,n in e['eligible'].items())
lines.extend(['','Training awaits approval. View visibility pending mentor response.'])
(folder/'report.md').write_text('\n'.join(lines),encoding='utf8')
for p in folder.iterdir():
    shutil.copyfile(p,out/p.name)
shutil.copyfile(folder/'report.md',out/'Stage1.md')
step('-m','src.ingest.review_gate')
step('-m','src.ingest.recovery_summary')
milestone('Record the expanded seed-42 holdout after all leakage checks pass',True)
print('WAITING FOR SPLIT APPROVAL',flush=True)

