"""Stage 19C. Research-only weekly counts on the verified development projection."""
from src.trend.data import posts, tags, day, first, weeks, cfg, np, json, work, Path, start
from src.planner.integrity import verify

DEST = Path('work/research19')


def roster():
    verify('splits/topics.json',json.loads(Path('reports/stage6/topics.json').read_text())['results']['sha256'])
    meta = json.loads((work/'vintage.json').read_text())
    locked = json.loads(Path('splits/topics.json').read_text())['topics']
    if len(set(locked))!=80 or any(meta['weeks'][str(d)]!=locked for d in weeks if d>=start):
        raise ValueError('Topic drift')
    return meta


def build():
    meta = roster()
    idx = {t:j for j,t in enumerate(meta['universe'])}
    lookup = {}
    n = day(cfg['cutoff'])-first
    if cfg['cutoff']!='2019-08-05':
        raise ValueError('Cutoff changed')
    anchor = weeks[0]
    cube = np.zeros(((day(cfg['cutoff'])-anchor)//7,len(idx),1350),'i4')
    print(cube.shape,flush=True)
    counts = np.zeros((n,len(idx)),'i4')
    for ch,date,raw in posts(['ch','d','tags']):
        i = day(date)
        if not first<=i<first+n:
            raise ValueError('Outside development')
        c = lookup.setdefault(ch,len(lookup))
        for tag in tags(raw)&idx.keys():
            j = idx[tag]
            counts[i-first,j]+=1
            if i>=anchor:
                cube[(i-anchor)//7,j,c]+=1
    np.testing.assert_array_equal(counts,np.load(work/'activity.npz')['posts'])
    DEST.mkdir(exist_ok=True)
    np.save(DEST/'weekly19.npy',cube)
    print(len(lookup),'channels. Counts matched.')


if __name__=='__main__':
    build()
