"""Rebuild paired creator and date results offline from frozen development-only arrays."""
from eval.tables import run
from src.intel.evaluate import ci_scores,baseline
from src.intel import *

def refresh():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    folder=Path('reports/stage8')
    run(folder)
    sample=np.load(folder/'tuning.npz',allow_pickle=False)
    assert min(sample['date'])==start and max(sample['date'])==end
    y=sample['target']
    scores=ci_scores(sample['creator'],y,dict(zero=baseline(sample['interval'],len(y)),caption=sample['caption'],plan=sample['plan']))
    original=json.loads(Path('reports/stage5/evaluation.json').read_text())['results']
    for k in ('caption','plan'):
        for name in ('mae','coverage','width'):
            np.testing.assert_allclose(scores[k][name],original[k+'10']['tuning']['model'][name],rtol=1e-9)
    obj=json.loads((folder/'ablation.json').read_text())
    (folder/'bootstrap.json').write_text(json.dumps(dict(note=obj['note'],scores=scores),indent=2))
    fig,axes=plt.subplots(2,2,figsize=(11,6),sharex=True)
    for row,b in enumerate((600000,1000000)):
        for col,stress in enumerate((False,True)):
            ax=axes[row,col]
            cases=[r for r in obj['rows'] if r['stress']==stress and r['budget']==b]
            for name in dict.fromkeys(r['mode'] for r in cases):
                values=[r['views']/1e6 for r in cases if r['mode']==name]
                ax.plot([s[5:] for s in cfg['tuning']],values,marker='o',label=name)
            ax.set_title(f"INR {b:,} / "+('altered' if stress else 'clean'))
            ax.set_ylabel('Views (millions)')
            ax.grid(alpha=.2)
    fig.suptitle('PROVISIONAL | 2019 tuning windows · 16.715% prefix · overlapping campaigns')
    fig.legend(*axes[0,0].get_legend_handles_labels(),loc='lower center',ncol=4)
    fig.tight_layout(rect=[0,.08,1,.95])
    fig.savefig(folder/'replay.png',dpi=150)
    plt.close(fig)
    print(len(y),'paired tuning predictions verified')
if __name__=='__main__':refresh()
