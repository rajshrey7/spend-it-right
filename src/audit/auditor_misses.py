"""Retrospective diagnosis only. Clean counterparts are never inputs to detection."""
from src.audit.auditor import load_histories,original_signals,audit,timedelta,np,report
from src.trend.data import out,json

def run():
    histories,lo,hi=load_histories()
    early=hi-timedelta(days=365)
    ref=np.sort([original_signals(part,lo,early) for rows in histories.values() if len(part:=[r for r in rows if r[0]<early])>=10],axis=0)
    def evaluate_rows(rows):
        raw=original_signals(rows,lo,hi)
        pct=[np.searchsorted(ref[:,i],v)/len(ref) for i,v in enumerate(raw)]
        return raw,pct
    clean={ch:evaluate_rows(rows) for ch,rows in histories.items()}
    prior=json.loads((out/'auditor_original.json').read_text())['results']['draws']
    misses={'spike':[],'deletion':[]}
    aliases={ch:f'C{i:04d}' for i,ch in enumerate(sorted(histories),1)}
    seed=0
    def inspect(edited,truth):
        nonlocal seed
        scores={k:evaluate_rows(rows) if k in truth else clean[k] for k,rows in edited.items()}
        ranked=sorted(scores,key=lambda k:(-max(scores[k][1]),k))
        assert sum(k in truth for k in ranked[:10])==prior[seed]['detectors']['total']
        for ch,kind in truth.items():
            if kind not in misses or len(misses[kind])>=10 or ch in ranked[:10]:continue
            rows=edited[ch];source=histories[ch];j=int(kind=='deletion')
            record=dict(seed=seed,creator=aliases[ch],rank=1+ranked.index(ch),cutoff=max(scores[ranked[9]][1]),detector_percentile=scores[ch][1][j],before=clean[ch][0][j],after=scores[ch][0][j])
            if kind=='spike':
                changed=[i for i,(a,b) in enumerate(zip(source,rows)) if a[2]!=b[2]]
                record.update(affected=len(changed),first=str(rows[changed[0]][0]),last=str(rows[changed[-1]][0]))
            else:
                ds=[r[0].toordinal() for r in rows]
                record.update(max_internal=int(max(np.diff(ds))),leading=ds[0]-lo.toordinal(),trailing=hi.toordinal()-1-ds[-1],cadence90=float(np.quantile(np.diff(ds),.9)),span=ds[-1]-ds[0],removed=len(source)-len(rows))
            misses[kind].append(record)
        seed+=1
    audit(histories,draws_count=10,evaluate=inspect)
    assert all(len(items)==10 for items in misses.values())
    report('auditor_misses.json',misses)
if __name__=='__main__':run()
