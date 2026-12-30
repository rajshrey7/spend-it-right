"""Join static video length by approved development keys, discard all identifiers."""
import gzip
from itertools import islice, groupby
from eval.engagement_audit20 import positions, decode
from eval.context20 import sample, ROOT, development, day, np, lag


def build():
    selected = positions()
    channels, _ = development()
    durations = []
    previous = 0
    with gzip.open('C:/spend-it-right/data/yt_metadata_en.jsonl.gz', 'rb') as archive:
        for line, key, channel, uploaded in selected:
            if uploaded >= '2019-07-08' or line <= previous or channel not in channels:
                raise ValueError('Unexpected development key')
            raw = next(islice(archive, line-previous-1, None))
            previous = line
            if key.encode() not in raw or channel.encode() not in raw:
                raise ValueError('Index mismatch')
            record = decode(raw)
            if (record['display_id'], record['channel_id'], record['upload_date'][:10]) != (key, channel, uploaded):
                raise ValueError('Post mismatch')
            seconds = float(record.get('duration') or 0)
            durations.append((channels[channel], day(uploaded), key, seconds))
            if len(durations)%100000 == 0:
                print(len(durations), flush=True)
    rows = sample()[0]
    values = []
    for channel, group in groupby(sorted(durations), key=lambda r:r[0]):
        data = list(group)
        days = np.array([r[1] for r in data])
        ix = np.flatnonzero(days.searchsorted(days-lag,side='right') >= 10)
        block = rows[len(values):len(values)+len(ix)]
        np.testing.assert_array_equal(block[:,1],days[ix])
        if not np.all(block[:,0]==int(channel[1:])-1):
            raise ValueError('Creator order')
        values.extend(data[j][3] for j in ix)
    if len(values)!=len(rows):
        raise ValueError('Incomplete join')
    print('Positive durations',sum(v>0 for v in values),len(values))
    np.save(ROOT/'seconds.npy',np.array(values,dtype='f4'))


if __name__=='__main__':
    build()
