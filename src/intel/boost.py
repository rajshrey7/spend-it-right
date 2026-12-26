"""Stage 9A. History inputs must already be censored for the prediction date."""
from pathlib import Path
import json
import sys
from src.intel import np
from src.intel.features import plan_names, caption_names

folder = Path('work/stage9')
extra_names = ['weighted3','weighted5','weighted10','weighted20','vol20','skew20',
               'cadence_change','momentum','relative_vol','visible_gap','sample_size']
text_names = [f'svd{i}' for i in range(24)] + ['prior_cosine']


def columns(mode):
    if mode == 'plan':
        return plan_names + extra_names
    return caption_names + extra_names + text_names


def richer(days, views, target):
    """Same length histories in a batch, earliest to latest, up to twenty posts."""
    z = np.log1p(np.asarray(views, dtype=float))
    std = z.std(axis=1)
    medians = []
    for n in (3, 5, 10, 20):
        window = z[:, -n:]
        order = window.argsort(axis=1)
        weight = (order + 1).cumsum(axis=1)
        mid = (weight * 2 >= weight[:, -1:]).argmax(axis=1)
        row = np.arange(len(z))
        medians.append(window[row, order[row, mid]])
    gaps = np.diff(days, axis=1)
    return np.column_stack(medians + [
        std, ((z-z.mean(axis=1,keepdims=True))**3).mean(axis=1)/(std+.01)**3,
        np.median(gaps[:, -4:],axis=1)-np.median(gaps,axis=1),
        medians[0]-medians[-1], z[:, -10:].std(axis=1)/(std+.05),
        target-days[:, -1], np.full(len(z),z.shape[1])])


def history(rows, target):
    tail = rows[-20:]
    days = np.array([[r[0] for r in tail]])
    return richer(days, [[r[2] for r in tail]], target)[0].tolist()


def vectorizer(vocabulary=None):
    if Path('work/stage9deps').is_dir() and str(Path('work/stage9deps').resolve()) not in sys.path:
        sys.path.insert(0, str(Path('work/stage9deps').resolve()))
    from sklearn.feature_extraction.text import TfidfVectorizer
    return TfidfVectorizer(max_features=12000, dtype=np.float32,
                           sublinear_tf=True, vocabulary=vocabulary)


def load_text():
    vocab = json.loads((folder/'vocabulary.json').read_bytes())
    model = vectorizer(vocab)
    with np.load(folder/'text.npz',allow_pickle=False) as data:
        model.idf_ = data['idf']
        return model, data['components']


def encode(model, components, documents, previous):
    x = model.transform(documents)
    y = model.transform(previous)
    return np.column_stack([x @ components.T, np.asarray(x.multiply(y).sum(axis=1))])
