from src.intel.fit import matrix
from src.intel import *
import csv
from collections import defaultdict

def run():
    x=matrix()
    cid,d,n,y=x[:,:4].T
    mask=(n==10)&(d<=end)
    months=(np.datetime64('2019-01-01')+d[mask].astype('timedelta64[D]')).astype('datetime64[M]').astype(str)
    ids=cid[mask]
    target=y[mask]
    width=[]
    last={}
    for month in np.unique(months):
        keep=months==month
        dist=target[keep]
        creators=ids[keep]
        groups=defaultdict(list)
        for creator,v in zip(creators,dist):groups[creator].append(v)
        medians={ch:np.median(v) for ch,v in groups.items()}
        overlap=last.keys()&medians.keys()
        diff=[medians[ch]-last[ch] for ch in sorted(overlap)]
        q=np.quantile(dist,[.1,.5,.9])
        width.append(dict(status='PROVISIONAL',prefix_pct=json.loads(Path('splits/v2/manifest.json').read_text())['coverage_pct'],month=month,posts=len(dist),creators=len(groups),p10=q[0],p50=q[1],p90=q[2],paired_creators=len(diff),paired_month_change=np.median(diff) if diff else ''))
        last=medians
    with (out/'monthly.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(width[0]))
        w.writeheader()
        w.writerows(width)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,(ax,bx)=plt.subplots(2,1,sharex=True,figsize=(12,6),height_ratios=[3,1])
    xx=np.arange(len(width))
    fig.subplots_adjust(left=.09,right=.96,top=.8,bottom=.19,hspace=.14)
    fig.text(.09,.924,'How post performance shifts by publication month',size=19,weight='bold',color='#143d45')
    fig.text(.09,.864,'PROVISIONAL    /    2019 collection window pending review    /    File-order prefix %.3f%%    /    Development creators only'%width[0]['prefix_pct'],size=10,color='#87560e')
    ax.fill_between(xx,[v['p10'] for v in width],[v['p90'] for v in width],color='#daede9',label='10th to 90th percentile')
    ax.axhline(0,color='#728383',linestyle='--',lw=1)
    ax.plot(xx,[v['p50'] for v in width],color='#006750',lw=2,marker='o',markersize=4,label='Median')
    ax.set_ylabel('Log view ratio')
    ax.legend(ncol=2,loc='upper left',frameon=False)
    bx.bar(xx,[v['posts'] for v in width],color='#335779')
    bx.set_ylabel('Posts')
    bx.set_xticks(xx[::3],[v['month'] for v in width][::3])
    for panel in (ax,bx):panel.spines[['top','right']].set_visible(False)
    fig.text(.09,.06,'July 2019 covers July 1–7 only. Different time to accumulate views and changes in creator mix can affect the pattern.',size=10)
    fig.savefig(out/'drift.png',dpi=150)
    print(width[:1],width[-3:])
if __name__=='__main__':run()
