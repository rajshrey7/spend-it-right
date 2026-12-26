"""Re-score locked weekly development targets without calling any fit routine."""
from src.trend.scout import *

def run():
    model=lgb.Booster(model_file='reports/stage6/models/topic-lightgbm.txt')
    ridge=json.loads((work/'ridge.json').read_text())
    meta=json.loads((work/'vintage.json').read_text())
    data=np.load(work/'activity.npz')
    locked=json.loads(Path('splits/topics.json').read_text())['topics']
    ix=[meta['universe'].index(w) for w in locked]
    posts=data['posts']; active=data['active']
    scores={}
    for ds,d in zip(cfg['tuning'],origins):
        i=d-first
        if i+28>len(posts):raise ValueError('Incomplete dev outcome')
        x,last,prev=history_activity(posts,active,i)
        changed=posts.copy();changed[i:]=999
        np.testing.assert_array_equal(history_activity(changed,active,i)[0],x)
        eligible=[j for j in ix if last[j]+prev[j]>=10]
        assert len(eligible)>=50
        def rank(v,k):return set(sorted(eligible,key=lambda j:(-v[j],meta['universe'][j]))[:k])
        truth=rank((posts[i:i+28].sum(0)+5)/(last+5),round(.2*len(eligible)))
        values={'ridge':(x-ridge['mean'])/ridge['scale']@ridge['weights']+ridge['intercept'],'lightgbm':model.predict(x,num_threads=2),'last_month':(last+5)/(prev+5)}
        scores[ds]={k:len(rank(v,10)&truth) for k,v in values.items()}
        expected=json.loads((out/'scout.json').read_text())['results']['dates'][ds]
        assert all(expected[k]==v for k,v in scores[ds].items())
    report8=Path('reports/stage8/forecasts.json')
    report8.write_text(json.dumps(scores,indent=2))
    print(scores)
if __name__=='__main__':run()
