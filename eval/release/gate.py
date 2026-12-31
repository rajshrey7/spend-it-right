"""Fail closed. Trust root and write-once journal are provisioned by the human lead."""
import json,os,re,subprocess,hashlib,sys
from contextvars import ContextVar
from pathlib import Path
from datetime import datetime,timezone


phase=ContextVar('release_phase',default=None)
ROOT=Path.home()/'.spend-it-right-release'
TAG='evaluation-v1'
V2_TAG='evaluation-v2'


def journal(root):
    # A different output destination does not grant a second attempt.
    legacy=root/'journal'
    if TAG!=V2_TAG:
        return legacy
    need(not legacy.is_symlink() and (not legacy.exists() or not any(legacy.iterdir())),
         'Existing release attempt. A new output directory does not reset the one-time gate.')
    return root/'journal_v2'


def need(condition,message):
    if not condition:raise PermissionError(message)

def checksum(data):return hashlib.sha256(data).hexdigest()

def git(*args):
    return subprocess.check_output(['git','--no-replace-objects',*args],stderr=subprocess.DEVNULL).decode().strip()

def repo():
    need(os.getenv('FINAL')=='1','FINAL=1 required')
    need(__debug__ and sys.version_info[:2]==(3,11),'Python 3.11 without optimization required')
    need(Path(git('rev-parse','--show-toplevel')).resolve()==Path.cwd().resolve(),'Run in checkout root')
    need(not git('status','--porcelain=v1','--untracked-files=all','--ignore-submodules=none'),'Dirty checkout')
    head=git('rev-parse','--verify','HEAD')
    tag='refs/tags/'+TAG
    need(git('cat-file','-t',tag)=='tag','Annotated evaluation tag required')
    need(git('rev-parse',tag+'^{commit}')==head,'Evaluation tag differs from HEAD')
    # git status can be fooled by assume-unchanged and skip-worktree flags.
    need(not any(row.startswith(('S ', 's ')) or row[:1].islower() for row in git('ls-files','-v').splitlines()),'Nonstandard index flags')
    return head,git('rev-parse',tag)

def evidence(root):
    # Both documents stay with the team lead outside the repository.
    receipt=(root/'receipt.json').read_bytes()
    approval=json.loads((root/'approval.json').read_bytes())
    need(checksum(receipt)==approval['receipt_sha256'],'Receipt changed')
    return approval,json.loads(receipt)

def authorize(certificate,head,tag,receipt,clock):
    need(len(head) in (40,64) and re.fullmatch('[a-f0-9]+',head) and len(tag)==len(head) and re.fullmatch('[a-f0-9]+',tag),'Invalid object ID')
    need(certificate['commit']==receipt['commit']==head and certificate['tag_object']==tag,'Commit or receipt mismatch')
    need(receipt['submitted'] is True and receipt['receipt_id'] and receipt['organizer'],'Organizer receipt missing')
    need(certificate['authorized'] is True and certificate['operator_approved'] is True and certificate['sharing_approved'] is True,'Human clearance missing')
    need(certificate['organizer_cutoff']==receipt['cutoff_utc'],'Cutoff mismatch')
    def instant(v):
        need(re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ',v),'UTC required')
        return datetime.fromisoformat(v)
    need(instant(receipt['submitted_utc'])<=instant(receipt['cutoff_utc'])<=instant(certificate['approved_utc'])<=clock<instant(certificate['expires_utc']),'Release window closed')
    need(certificate['policy_approved'] is True and certificate['provider_approved'] is True and certificate['authorized_requests']==200,'Missing disclosure authorization')

def claim(vault,receipt):
    # The runner mount must be durable, restricted and shared by every authorized replica.
    # A prior claim under any earlier naming convention also consumes the attempt.
    if any(vault.glob('*.once')):
        raise FileExistsError('Existing journal claim')
    path=vault/'evaluation.once'
    with path.open('xb') as f:
        f.write(json.dumps(dict(receipt=receipt['receipt_id'],commit=receipt['commit'],status='claimed')).encode())
        f.flush();os.fsync(f.fileno())
    return path

def verify_assets():
    # Check the same package search order as the project runtime on Windows.
    from src.intel import settings
    if Path('work/stage9deps').is_dir():
        sys.path.insert(0,str(Path('work/stage9deps').resolve()))
    from importlib.metadata import version
    need(settings['bootstrap']==1000 and settings['seed']==42,'Bootstrap drift')
    for pin in Path('requirements.txt').read_text().splitlines():
        if '==' in pin:
            name,number=pin.strip().split('==')
            need(version(name)==number,'Dependency mismatch '+name)
    lock=json.loads(Path('config/development.lock.json').read_bytes())
    for name,expected in lock['public'].items():
        if name.startswith(('config/','splits/','reports/stage6/models/','reports/stage5/')):
            raw=Path(name).read_bytes()
            if name.endswith('.txt'):raw=raw.replace(b'\r\n',b'\n')
            need(checksum(raw)==expected,'Frozen public input changed '+name)
    for name,expected in lock['private'].items():
        if name.startswith('work/stage9/') or (name.endswith('.txt') and not name.endswith('n.txt')):
            need(checksum(Path(name).read_bytes())==expected,'Frozen weights changed '+name)
    return lock


def unlock():
    head,tag=repo()
    need(os.getenv('LIVE_LLM')=='1' and os.environ.get('GEMINI_API_KEY','').strip(),'API authorization required')
    need(sys.stdin.isatty(),'Interactive lead required')
    for key in ('GIT_DIR','GIT_INDEX_FILE','GIT_WORK_TREE','GIT_CONFIG_COUNT','GIT_OBJECT_DIRECTORY','GIT_COMMON_DIR','GIT_ALTERNATE_OBJECT_DIRECTORIES'):
        need(key not in os.environ,'Custom Git environment refused')
    approval,receipt=evidence(ROOT)
    authorize(approval,head,tag,receipt,datetime.now(timezone.utc))
    vault=journal(ROOT)
    need(not vault.is_symlink() and not ROOT.is_symlink(),'Linked journal')
    vault.mkdir(exist_ok=True)
    need(not any(vault.iterdir()),'Existing journal. Stop for review.')
    need(input('Type the submitted commit to authorize private preflight: ').strip()==head,'Operator cancelled')
    verify_assets()
    return approval,receipt,vault


def execute(prepare,run,*,check_only=False):
    approval,receipt,vault=unlock()
    token=phase.set(('prepare',approval))
    try:
        prepared=prepare(approval)
    finally:
        phase.reset(token)
    if not check_only:
        while True:
            answer=input('Type RUN ONCE to confirm 200 paid requests and final scoring: ')
            # A buffered Enter from title review is neither consent nor cancellation.
            if not answer.strip():
                continue
            need(answer=='RUN ONCE','Cancelled')
            break
    head,tag=repo()
    need(evidence(ROOT)==(approval,receipt),'Release evidence changed')
    authorize(approval,head,tag,receipt,datetime.now(timezone.utc))
    verify_assets()
    if TAG==V2_TAG:
        need(journal(ROOT)==vault and not vault.is_symlink(),'Journal mismatch')
    need(not any(vault.iterdir()),'Prior attempt or output')
    if check_only:
        return
    claim(vault,receipt)
    token=phase.set(('claimed',vault))
    try:
        return run(prepared,vault)
    finally:
        phase.reset(token)
