"""Fail closed. Trust root and write-once journal are provisioned by the human lead."""
import json,os,re,subprocess,hashlib,sys
from pathlib import Path
from datetime import datetime,timezone


ROOT=Path('/etc/campaign-review')
TAG='day12-freeze'
FILES=('roster.json','candidates.jsonl','receipt.json','source.json','brief.json','tariffs.json')
PUBLIC=('config/briefs.json','config/stage6_selection.json','config/base.yaml','config/visibility.json','config/llm.yaml','config/stage5.json','config/release_policy.json',
        'config/development.lock.json','splits/v2/manifest.json','splits/topics.json','reports/stage5/verification.json',
        'reports/stage5/evaluation.json','reports/stage5/production.json','reports/stage5/grid.json',
        'reports/stage6/models/topic-lightgbm.txt','src/llm/cache.json','requirements.txt')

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
    need(git('cat-file','-t',tag)=='tag','Annotated freeze tag required')
    need(git('rev-parse',tag+'^{commit}')==head,'Freeze tag differs from HEAD')
    # git status can be fooled by assume-unchanged and skip-worktree flags.
    need(not any(row.startswith(('S ', 's ')) or row[:1].islower() for row in git('ls-files','-v').splitlines()),'Nonstandard index flags')
    return head,git('rev-parse',tag)

def signature(root,stem,principal):
    raw=(root/(stem+'.json')).read_bytes()
    subprocess.run(['ssh-keygen','-Y','verify','-f',str(ROOT/'allowed_signers'),'-I',principal,
                    '-n','campaign-'+stem,'-s',str(root/(stem+'.sig'))],
                   input=raw,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=True)
    return json.loads(raw)

def authorize(certificate,head,tag,receipt,clock):
    need(len(head) in (40,64) and re.fullmatch('[a-f0-9]+',head) and len(tag)==len(head) and re.fullmatch('[a-f0-9]+',tag),'Invalid object ID')
    need(certificate['commit']==receipt['commit']==head and certificate['tag_object']==tag,'Commit or receipt mismatch')
    need(receipt['submitted'] is True and receipt['receipt_id'] and receipt['organizer'],'Organizer receipt missing')
    need(certificate['authorized'] is True and certificate['operator_approved'] is True and certificate['sharing_approved'] is True,'Human clearance missing')
    need(certificate['organizer_freeze']==receipt['freeze_utc'],'Freeze mismatch')
    def instant(v):
        need(re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ',v),'UTC required')
        return datetime.fromisoformat(v)
    need(instant(receipt['submitted_utc'])<=instant(receipt['freeze_utc'])<=instant(certificate['approved_utc'])<=clock<instant(certificate['expires_utc']),'Release window closed')
    need(certificate['policy_approved'] is True and certificate['provider_approved'] is True and certificate['authorized_requests']==200,'Missing disclosure authorization')

def claim(vault,receipt):
    # The runner mount must be durable, restricted and shared by every authorized replica.
    path=vault/'day12.once'
    with path.open('xb') as f:
        f.write(json.dumps(dict(receipt=receipt['receipt_id'],commit=receipt['commit'],status='claimed')).encode())
        f.flush();os.fsync(f.fileno())
    return path

def unlock():
    head,tag=repo()
    need(sys.flags.isolated and sys.dont_write_bytecode,'Isolated Python -IB required')
    need(os.name=='posix' and os.getuid()!=0,'Separate non-root release account required')
    need(os.getenv('LIVE_LLM')=='1' and os.environ.get('GEMINI_API_KEY'),'Live baseline approval required')
    need(sys.stdin.isatty(),'Interactive lead required')
    for path in (ROOT,ROOT/'allowed_signers',ROOT/'approval.json',ROOT/'approval.sig'):
        need(path.resolve()==path and path.stat().st_uid==0 and not path.stat().st_mode&0o022,'Untrusted approval mount')
    for name in ('receipt.json','receipt.sig','input'):
        entry=ROOT/name
        need(entry.resolve()==entry and entry.stat().st_uid==0 and not entry.stat().st_mode&0o022,'Untrusted evidence')
    need(not any(k in os.environ for k in ('GIT_DIR','GIT_INDEX_FILE','GIT_WORK_TREE','GIT_CONFIG_COUNT','GIT_OBJECT_DIRECTORY','GIT_COMMON_DIR','GIT_ALTERNATE_OBJECT_DIRECTORIES')),'Custom Git environment refused')
    approval=signature(ROOT,'approval','lead')
    receipt=signature(ROOT,'receipt','organizer')
    authorize(approval,head,tag,receipt,datetime.now(timezone.utc))
    need(input('Type the approved commit to authorize one evaluation: ').strip()==head,'Operator cancelled')
    private=ROOT/'input';vault=ROOT/'journal'
    need(vault.stat().st_uid==os.getuid() and not (vault/'private.jsonl').exists() and not (vault/'predictions.json').exists(),'Restricted one-use mount required')
    need(private.resolve()==private and vault.resolve()==vault and not (vault/'private.jsonl').exists() and not (vault/'predictions.json').exists(),'Prior or linked outputs')
    need(vault.is_mount() and private.is_mount() and (vault.stat().st_mode&0o077)==0,'Private restricted mounts required')
    need(not (vault/'day12.once').exists(),'Job already claimed')
    need(set(approval['files'])==(set(FILES)|set(PUBLIC)),'Incomplete release inventory')
    buffers={}
    for name in FILES+PUBLIC:
        path=(ROOT if name=='receipt.json' else private)/name if name in FILES else Path(name)
        need(path.resolve().is_relative_to(path.parent.resolve()) and not path.is_symlink(),'Unexpected link')
        raw=path.read_bytes()
        need(checksum(raw)==approval['files'][name],'Artifact mismatch')
        if name in FILES:buffers[name]=raw
    need(json.loads(buffers['receipt.json'])==receipt,'Receipt changed')
    need(approval['prompt_review'] is True and approval['history_review'] is True,'Privacy review missing')
    for artifact,expected in json.loads(Path('config/development.lock.json').read_bytes())['public'].items():
        if artifact.startswith(('reports/stage6/models/','config/')):
            content=Path(artifact).read_bytes()
            if artifact.endswith('.txt'):content=content.replace(b'\r\n',b'\n')
            need(checksum(content)==expected,'Public dependency mismatch')
    frozen=json.loads(Path('reports/stage5/verification.json').read_bytes())['results']['hashes']
    for artifact,expected in frozen.items():
        if artifact.endswith('.txt') and artifact!='n.txt':
            file=Path('work/stage5/verified')/artifact
            need(not file.is_symlink() and checksum(file.read_bytes())==expected,'Frozen model mismatch')
    # Bind every used frozen data file and model to the reviewed post-commit certificate.
    need(approval['split_sha256']==checksum(Path('splits/v2/manifest.json').read_bytes()),'Frozen split mismatch')
    need(repo()==(head,tag),'Checkout changed during review')
    authorize(approval,head,tag,receipt,datetime.now(timezone.utc))
    need(all(not Path(folder).exists() for folder in ('work/deps','work/stage5/deps','data','artifacts')),'Only frozen weights may be mounted')
    need(os.getenv('GIT_DIR') is None and os.getenv('GIT_WORK_TREE') is None and os.getenv('GIT_INDEX_FILE') is None,'Git overrides forbidden')
    os.umask(0o077)
    claim(vault,receipt)
    fd=os.open(vault,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)
    return buffers,approval,vault
