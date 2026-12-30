"""Process-local caches for the immutable development snapshot only."""
from collections import OrderedDict
from copy import deepcopy
from functools import lru_cache
from pathlib import Path
from threading import Lock
import json
import re

from src.planner.plan import pools, pattern, solve, flips
from src.llm.language import catalog
from src.llm.semantic import reviewed


@lru_cache(maxsize=1)
def signals():
    for path in (Path('snapshot/agent_signals.json'), Path('work/agent_signals.json')):
        if path.exists():
            return json.loads(path.read_bytes())
    return {}


@lru_cache(maxsize=1)
def receipts():
    path = Path('src/llm/reviewed_gemini.jsonl')
    return {r['receipt']['key']: r['receipt'] for r in map(json.loads, reviewed(path))} if path.exists() else {}


@lru_cache(maxsize=48)
def shares(ds, terms):
    rx = pattern(list(terms)) if terms else None
    literals = tuple(term.lower() for term in terms) if all(t.isascii() for t in terms) else ()

    def matches(text):
        # Skip the slower word-boundary regex only when no literal can occur.
        # Unicode case folding can match additional letters, so leave it to re.
        if literals and text.isascii():
            lower = text.lower()
            if not any(term in lower for term in literals):
                return False
        return bool(rx.search(text))

    return {ch: sum(map(matches, r['texts'])) / len(r['texts']) if rx else 0.
            for ch, r in pools[ds].items()}


def warm():
    signals()
    receipts()
    # Compute the default safety filter before accepting the first request.
    for ds in pools:
        shares(ds, tuple(catalog['headset']['avoid']))


def review_topics(state, text):
    """Count eligibility before resolver rulings, using the same gates as plan()."""
    ds, brief, limits = state['ds'], state['brief'], state['limits']
    topics = brief['topics']
    if not topics:
        return None
    avoid = shares(ds, tuple(brief['avoid']))
    allowed = [ch for ch, r in pools[ds].items()
               if ch not in brief['excluded_creators'] and avoid[ch] <= .1
               and r.get('audit_probability',0)<.81
               and r['person'][1]*100 <= limits['share']*brief['budget_inr']]

    def count(words):
        fit = shares(ds, tuple(words))
        return sum(fit[ch] >= .4 for ch in allowed)

    before = count(topics)
    review = dict(before=before, after=before, added=[])
    if before >= limits['min_creators'] or re.search(r'\b(only|strictly|exclusively|exactly)\b', text, re.I):
        return review
    # Base the category on the user's positive request, never on invented model terms.
    request = re.split(r'\b(avoid|without|exclude)\b', text, flags=re.I)[0]
    if re.search(r'\b(gaming|gameplay|esports|headsets?)\b', request, re.I):
        parents = catalog['headset']['topic']
    elif re.search(r'\b(tech|technology|laptops?|smartphones?|pc build|electronics)\b', request, re.I):
        parents = ['tech','technology','review','unboxing','pc build']
    else:
        return review
    existing = {term.casefold() for term in topics + brief['avoid']}
    added = [term for term in parents if term.casefold() not in existing]
    if added:
        after = count(topics + added)
        if after > before:
            brief['topics'] = topics + added
            review.update(after=after, added=added)
    return review


def signature(pool, budget, limits, forced):
    return (tuple((ch, tuple(r['person']), tuple(r['scores'])) for ch, r in pool.items()),
            budget, tuple(limits.items()), tuple(forced))


_results = OrderedDict()
_lock = Lock()


def memo(key, compute):
    # Never cache request objects, prompts or credentials. Don't lock during DP.
    with _lock:
        if key in _results:
            _results.move_to_end(key)
            return deepcopy(_results[key])
    result = compute()
    with _lock:
        _results[key] = deepcopy(result)
        if len(_results) > 96:
            _results.popitem(last=False)
    return result


def solve_cached(pool, budget, limits, forced):
    return memo(signature(pool, budget, limits, forced),
                lambda: solve(pool, budget, limits, forced))


def flips_cached(pool, order, budget, limits, forced, history, large, ledger, solver, risk):
    # The snapshot stays resident. Its identity separates dates and probabilities.
    key = (signature(pool, budget, limits, forced), tuple(order.items()), id(history), large,
           tuple((r['creator_id'], r['action']) for r in ledger), risk)
    return memo(key, lambda: flips(pool, order, budget, limits, forced, history,
                                   large, ledger, solver, risk))
