import json,shutil
from pathlib import Path
from src.ingest.recovery import require_recovery
from src.guard.archive import require_archive
require_archive()
folder=Path('splits/v2')
evidence=json.loads((folder/'structure.json').read_text())
require_recovery(evidence)
audit=evidence['recovery']
metrics=json.loads((folder/'acceptance.json').read_text())['metrics']
if audit['expected']['extension']!=metrics['scan']['inserted'] or audit['distinct_source_ids']!=metrics['scan']['retained']:
    raise ValueError('Checkpoint cohort mismatch')
rows=['## View recovery','',f"Final prefix coverage {metrics['coverage_pct']:.4f}% of reference channels. Both cohorts used the same rule. {audit['rule']}",'','| Cohort | Rows | Already valid | Recovered views | Still unusable views | Recovered posts | Still unusable posts | Unexplained |','|---|---:|---:|---:|---:|---:|---:|---:|']
for name in ('legacy','extension'):
    item=audit[name]
    rows.append('| '+name+' | '+' | '.join(f'{item[k]:,}' for k in ('rows','already_valid','recovered_views','still_unusable_views','recovered_posts','still_unusable_posts','unexplained'))+' |')
rows.extend(['','View-only counts include posts without usable titles. Post counts require both title and views, before the study-window, category and boundary filters. A missing title and a missing count on the same post count once toward unusable posts.','',f"Legacy reasons {audit['legacy']['reasons']}. Extension reasons {audit['extension']['reasons']}. Legacy malformed/skipped counts remain unavailable. Cohorts use the first retained occurrence of each ID in source order. File-order bias remains."])
summary='\n'.join(rows)
for name in ('report.md','DATA_NOTE.md'):
    with (folder/name).open('a',encoding='utf8') as f:f.write('\n\n'+summary+'\n')
    shutil.copyfile(folder/name,Path('outputs')/name)
shutil.copyfile(folder/'report.md','outputs/Stage1.md')
print(summary,flush=True)
