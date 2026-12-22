# Calibration results

Measured 2026-12-22 with docs-qa 2.4.0. Reproduce with the fetch scripts and `calibrate.py`; corpus files are not committed.

## Corpora used

| Corpus | Rows used | Labels | Why |
|---|---:|---|---|
| SlopBench | 2,249 documents: 2,162 AI, 87 Gutenberg human; 1,982 at least 120 words | Authorship | Largest open document-level set with AI texts, public-domain human controls and hard cases |
| Bench Labs SlopFinder | 276 non-neutral contents: 137 slop, 139 clean | Perceived slop from human votes | The only released human slop judgment; mostly short preference-pair text |
| Russell et al. | 300 AP news documents: 150 human, 150 AI | Authorship | Modern judged documents with five annotator votes |

Commands:

```bash
python3 bench/fetch_slopbench.py --output slopbench.jsonl --include-hard
python3 bench/fetch_slopfinder.py --output slopfinder.jsonl
python3 bench/calibrate.py slopbench.jsonl
```

## SlopBench: document-level behavior

At least 120 words: 1,982 documents, 1,895 AI and 87 human (Project Gutenberg, 1532 to 1915).

| Density threshold | Flagged | Precision | Recall | Human false positives |
|---:|---:|---:|---:|---:|
| 1 | 142 | 0.986 | 0.074 | 2 |
| 2 | 133 | 0.985 | 0.069 | 2 |
| 4 | 88 | 0.977 | 0.045 | 2 |
| 8 | 25 | 1.000 | 0.013 | 0 |

Per-rule, at document level across all 2,249 documents:

| Rule | Precision | Recall |
|---|---:|---:|
| SLOP001 | 1.000 | 0.038 |
| SLOP003 | 1.000 | 0.025 |
| SLOP004 | 0.864 | 0.026 |
| SLOP007 | 0.944 | 0.008 |
| SLOP010 | 0.997 | 0.160 |
| SLOP013 | 1.000 | 0.023 |
| SLOP014 (default) | 1.000 | 0.013 |

The marker rules almost never fire on the Gutenberg controls. That is a good false-positive result for old literary prose, not evidence that the rules detect modern AI slop.

## SlopFinder: perceived slop

276 non-neutral contents; 116 are at least 120 words.

| Density threshold | Precision | Recall | Human false positives |
|---:|---:|---:|---:|
| 0 | 0.509 | 1.000 | all clean documents |
| 1 | 0.591 | 0.220 | 9 of 57 |
| 4 | 0.500 | 0.102 | 6 of 57 |
| 8 | 0.444 | 0.068 | 5 of 57 |

Best F1 is 0.468 at threshold zero, which is a trivial flag-everything result. The corpus mostly holds short preference-pair text; only 116 contents reach the density minimum, and most misses have no document structure to measure.

## Russell et al.: modern news

300 documents, all long enough for density.

| Measure | Result |
|---|---|
| `SLOP001` | precision 0.894, recall 0.280 |
| `SLOP014` at default | precision 1.000, recall 0.020 |
| Best density F1 | 0.667 at threshold zero |

Stock phrases are a precise signal in modern news and miss most AI articles. Em dashes and curly quotes were poor signals because human AP copy uses both.

## Conclusion

The best available corpus for document-level slop signals is SlopBench, with SlopFinder as the only human slop judgment and Russell as a modern judged control. None labels editor-judged slop in documentation.

What the data supports:

- Keep `slop.max_density` at 8 as a high-precision warning. Lower thresholds add recall and a small number of human false positives; they are a review aid, not a detector.
- Treat `SLOP001`, `SLOP003`, `SLOP010` and `SLOP013` as precision signals. None is an authorship test.
- Do not claim that a clean run means human authorship or that a flagged run means slop.

What is still missing: a corpus of editor-judged documentation, with slop and clean labels, large enough to tune density and weights. Shaib et al. is the closest and its data is not released yet.
