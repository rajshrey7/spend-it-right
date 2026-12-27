"""Process-local caches for the immutable development snapshot only."""
from collections import OrderedDict
from copy import deepcopy
from functools import lru_cache
from pathlib import Path
from threading import Lock
import json

from src.planner.plan import pools, pattern, solve, flips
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
    return {ch: sum(bool(rx.search(t)) for t in r['texts']) / len(r['texts']) if rx else 0.
            for ch, r in pools[ds].items()}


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
