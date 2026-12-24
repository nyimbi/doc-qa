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

## Base rate and controls (2026-12-24)

SlopBench at 120 words or more is about 96% AI, so a precision of 1.0 or 0.997 there is close to what flagging at random would give. Read the false-positive rate on the human controls instead. The tables above keep the precision columns as printed by `calibrate.py`.

Two further checks, not produced by `calibrate.py`, are in [../docs/research/ai-slop/METHODS.md](../docs/research/ai-slop/METHODS.md): flag rates on 152 pre-assistant technical documentation pages, and coverage of the LAMP writer edits.

## Resolution

Decision made 2026-12-22 for the 2.6 line: `slop.max_density` stays at 8. The open calibration question is closed until a documentation corpus exists.

Why 8, given the tables:

- On SlopBench it flagged 25 of 1,895 AI documents and none of the 87 human controls: precision 1.0, recall 0.013.
- Lowering to 1 raises recall to 0.074 and takes 6.1 points of extra recall for two human controls out of 87. On SlopFinder the same threshold has precision 0.591. A warning that fires on human prose at that rate costs more trust than the recall buys, especially because `--strict` can turn it into a failure.
- No corpus of editor-judged documentation exists to justify a different trade-off. SlopBench and Russell label authorship; SlopFinder labels perceived slop on mostly short, mixed-source text.

`--slop-score` remains the review mode: it sets the threshold to zero so every document with high-confidence markers reports its density, without changing the default gate. A repository that wants more sensitivity can set `slop.max_density` lower and accept the false positives.

This decision has a named re-open trigger: the release of the Shaib et al. annotations, or any editor-judged documentation set of at least 200 documents. At that point:

```bash
python3 bench/fetch_slopbench.py --output slopbench.jsonl --include-hard
python3 bench/calibrate.py that-corpus.jsonl
```

Change the default only when a threshold improves F1 at precision 0.95 or better on that corpus. Record the table here and bump the version. Until then the threshold is an editorial default backed by the tables above, not a measured optimum.
