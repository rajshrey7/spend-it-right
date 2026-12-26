from src.trend.data import *
from src.intel import tmp
import hashlib,csv
def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def run():
    hashes=json.loads(Path('reports/stage5/verification.json').read_text())['results']['hashes']
    for key,source in hashes.items():
        path={'manifest.json':Path('splits/v2/manifest.json'),'stage5.json':Path('config/stage5.json')}.get(key,tmp/key)
        if digest(path)!=source:raise ValueError(f'Frozen Stage 5 file changed: {key}')
    assert digest(Path('splits/topics.json'))==json.loads((out/'topics.json').read_text())['results']['sha256']
    with (out/'brief_titles.csv').open(encoding='utf-8-sig',newline='') as f:
        reader=csv.DictReader(f)
        assert reader.fieldnames==['creator_pseudonym','title','tags']
        rows=list(reader)
        assert len(rows)==200 and all(r['title'].strip() for r in rows)
    result=json.loads((out/'auditor.json').read_text())['results']
    assert [r['seed'] for r in result['draws']]==list(range(100))
    print(len(hashes),'Stage 5 hashes verified; blind CSV, seeds and vocabulary PASS')
if __name__=='__main__':run()
