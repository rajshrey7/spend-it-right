"""Render matched point estimates and paired creator-bootstrap intervals."""
import json
from pathlib import Path

from eval.dense20 import OUT


def report():
    results = json.loads((OUT/'metrics.json').read_bytes())
    additional = json.loads((OUT/'ablation.json').read_bytes())
    labels = dict(active='20A', normalized_only='20A + normalized CQR', stack='20D stack',
                  blend='Equal blend', transfer='Transfer L1', transfer_scale='Transfer + scale L1')
    blocks = []
    for cohort in ['seen','proxy','A','B','C']:
        metrics = {**results[cohort],**additional[cohort]}
        ref = metrics['active']
        blocks.extend([f"### {cohort.title()} · {ref['posts']:,} tuning posts · {ref['july_n']:,} July checks", '',
            '| Variant | MAE | Lift vs usual | MAE saved vs 20A (95% CI) | July MAE | July coverage | Width |',
            '|---|---:|---:|---:|---:|---:|---:|'])
        for key,m in metrics.items():
            a,b = m['ci']
            diff = '—' if key == 'active' else f"{m['saved']:+.5f} [{a:+.5f}, {b:+.5f}]"
            blocks.append(f"| {labels[key]} | {m['mae']:.5f} | {m['lift']:.2%} | {diff} | "
                          f"{m['july_mae']:.5f} | {m['coverage']:.2%} | {m['width']:.4f} |")
        blocks.append('')
        if cohort in ('seen','proxy'):
            blocks.extend(['| July checks | MAE saved vs 20A (95% CI) | Lower volatility coverage | Higher volatility coverage |',
                           '|---|---:|---:|---:|'])
            for key,m in metrics.items():
                a,b = m['july_ci']
                groups = ' | '.join(f'{rate:.2%} ({n:,})' for n,rate in m['groups'])
                blocks.append(f"| {labels[key]} | {ref['july_mae']-m['july_mae']:+.5f} [{a:+.5f}, {b:+.5f}] | {groups} |")
            blocks.append('')
    path = Path('reports/stage20/intel_v2.md')
    marker = '## Matched results'
    header = path.read_text(encoding='utf8').split(marker)[0]
    path.write_text(header+marker+'\n\n'+'\n'.join(blocks),encoding='utf8')


if __name__ == '__main__':
    report()
