# Stage 18A | Caption retrieval

**PROVISIONAL · development only.** Keep the blend as a research candidate. It cleared a 20% reduction in log-ratio MAE on seen creators by point estimate only. Neither candidate cleared it on proxy-unseen creators. No production model or evaluation record changed.

| June 10–July 7 | Posts | Usual | 17C | Retrieval quantiles | Retrieval blend | Blend reduction vs usual (95% CI) | MAE saved vs 17C (95% CI) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Seen | 13,323 | .78534 | .66189 | .62831 | .62696 | 20.17% [17.71, 22.54] | .03493 [.02476, .04519] |
| Proxy unseen | 1,361 | .72991 | .67636 | .63229 | .63291 | 13.29% [7.83, 18.83] | .04345 [.01541, .07364] |

Usual predicts zero for ln((views + 1)/(usual + 1)). Paired intervals resample creators within group 1,000 times with seed 42, preserving all posts and recomputing the ratio of summed absolute errors. Quantiles alone improved 19.9953% and 13.3744%. No switching models by cohort. Intervals describe sampling variation on reused development data.

| July 1–7 rehearsal | Posts | 17C → blend MAE | 80% coverage | Mean log width |
|---|---:|---:|---:|---:|
| Seen | 3,197 | .63385 → .61266 | 81.17% → 80.58% | 2.188 → 2.062 |
| Proxy unseen | 356 | .69281 → .64113 | 80.06% → 81.46% | 2.194 → 2.070 |

The weakest proxy group had no close match. By best title cosine, the gain was 2.53% below .25 (263 posts), 14.47% from .25 to below .50 (473), and 18.79% at .50 or higher (625). Seen gains were 11.63%, 17.64% and 25.15%. This descriptive breakdown does not establish causality. All posts count. The proxy MAE would have to fall another .04898 to reach .58393.

## Protocol

- Stage 17C nested split, 135 of 1,350 development creators withheld with seed 42. Of those, 100 contributed qualifying posts. The seen group had 936 active creators. Training through June 2 used 489,601 posts. TF-IDF and 24 SVD components were fitted without proxy creators. Only 6,788 seen June 10–23 observations entered the symmetric conformal rehearsal.
- Caption mode uses the proposed title and tags. Each creator can supply their own earlier history, including proxy creators. Up to 200 earlier posts at least seven days old supply title and tag matches. Binary unigram/bigram cosine normalizes episode numbers. Nearest-neighbor log views, dispersion, recency and prior performance relative to the usual result complement the 17C features. No creator ID enters the model.
- Three 56-leaf LightGBM quantiles plus an equal-weight median blend with a 40-leaf absolute-error model, clipped inside the two outer quantiles. Fixed settings, seed 42. Caption-only evidence cannot be used directly in history-only buying decisions.
- YouNiverse prefix coverage 16.715%. File order and cumulative views from a multi-date crawl can bias results. Seven-day visibility is assumed. This comparison does not establish performance on a fresh test set.

## Reproduce locally

With verified development projections, Stage 9 history cache and project dependencies available, run in order from the repository root.

    python -B -m eval.intel18_base
    python -B -m eval.retrieval18
    python -B -m eval.intel18
    python -B -c "from eval.intel18 import similarity_diagnostic; similarity_diagnostic()"

Local arrays and scores stay in work/research18. Tools used include Python 3.11, NumPy, SciPy, scikit-learn, PyArrow, LightGBM, pytest and OpenAI Codex for implementation and analysis.
