"""Validate human returns first. Never use the audit half to select vocabulary."""
import csv,json,hashlib,argparse
from pathlib import Path
from collections import Counter
from src.ingest.acceptance import TOPIC,AVOID

root=Path('reports/stage6')
blind=root/'brief_titles.csv'
fields=['gaming_headset','violence_adult']
def read_rows(file):
    with file.open(encoding='utf-8-sig',newline='') as f:
        reader=csv.reader(f)
        return next(reader),list(reader)

def load(file,original,resolve=False):
    header,rows=read_rows(file)
    columns,source=original
    if header!=columns+fields or len(rows)!=200:raise ValueError('Use the original 200 rows with the two label columns appended')
    result=[]
    for ix,(a,b) in enumerate(zip(source,rows),2):
        if b[:3]!=a or len(b)!=5:raise ValueError(f'Changed or reordered row {ix}')
        valid={'0','1',''} if resolve else {'0','1'}
        if not set(b[3:])<=valid:raise ValueError(f'Invalid human label on row {ix}')
        result.append(b[3:])
    return result

def evaluate(paths,source=blind):
    original=read_rows(source)
    if not paths:return dict(status='PENDING human review',titles=len(original[1]),fit='rule-based',calibration='disabled')
    if len(paths) not in (2,3) or len({p.resolve() for p in paths})!=len(paths):raise ValueError('Provide distinct reviewer exports and optional adjudications')
    first,second=[load(p,original) for p in paths[:2]]
    third=load(paths[2],original,True) if len(paths)==3 else [['',''] for _ in first]
    meta=json.loads((root/'sampling.json').read_text())['results']
    counts=Counter(); confusion=Counter(); mismatches=Counter()
    for i,(alias,title,tags) in enumerate(original[1]):
        side=int(alias[0],16)%2
        key='audit' if side else 'calibration'
        text=title+' '+tags
        pred=[int(bool(p.search(text))) for p in (TOPIC,AVOID)]
        stratum='avoid' if pred[1] else 'topic' if pred[0] else 'other'
        counts[side,stratum]+=1
        weight=meta['population'][str((side,stratum))]/meta['per_partition'][stratum]
        for col,name in enumerate(fields):
            vote=first[i][col]
            if vote!=second[i][col]:
                vote=third[i][col]
                mismatches[name]+=1
                if not vote:raise ValueError(f'Adjudication required on CSV line {i+2}, {name}')
            for mode,mult in [('raw',1),('weighted',weight)]:
                confusion[key,name,mode,int(vote),pred[col]]+=mult
    for side in [0,1]:
        for k,n in meta['per_partition'].items():
            if counts[side,k]!=n:raise ValueError('Stratum count changed')
    results={}
    for group in ['calibration','audit']:
        results[group]={}
        for target in fields:
            results[group][target]={}
            for mode in ['raw','weighted']:
                tn,fp,fn,tp=[confusion[group,target,mode,i,j] for i in range(2) for j in range(2)]
                results[group][target][mode]=dict(tn=tn,fp=fp,fn=fn,tp=tp,precision=tp/(tp+fp) if tp+fp else None,recall=tp/(tp+fn) if tp+fn else None)
    return dict(status='adjudicated human audit of frozen rules',disagreements=mismatches,scores=results,checksums=[hashlib.sha256(p.read_bytes()).hexdigest() for p in paths])

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('files',nargs='*',type=Path)
    obj=evaluate(cli.parse_args().files)
    path=Path('reports/stage8/brief_status.json') if 'PENDING' in obj['status'] else Path('work/private_brief_audit.json')
    path.write_text(json.dumps(obj,indent=2))
    print(path,obj['status'])
