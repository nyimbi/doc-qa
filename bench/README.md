# Calibration corpora

`calibrate.py` takes JSONL with `text` and `label` (`slop` or `clean`; `ai` and `human` are aliases). These are the resources worth knowing about, and what each one actually labels.

| Resource | Labels | Licence | Fit |
|---|---|---|---|
| [Bench Labs SlopFinder](https://huggingface.co/datasets/bench-labs/slop-classification) | Human votes on perceived slop, score -1 to +1 | MIT | The only released human-judged slop data found, but samples come from mixed public datasets, including conversation transcripts and short texts |
| [Shaib et al., Measuring AI Slop in Text](https://arxiv.org/abs/2509.19163) | Expert span annotations over 150 news articles and 100 MS MARCO passages, with a taxonomy and agreement statistics | MIT repository, data page says "Coming soon" as of 2026-12-22 | The right corpus for this task when it is released; the annotation schema is usable now |
| [Russell et al., human_detectors](https://github.com/jenna-russell/human_detectors) | 300 AP news articles, 150 human and 150 AI, with five annotator votes and detector scores | MIT | Judged documents, but the label is authorship, not quality. Useful as a proxy and as a false-positive check |
| [HC3](https://huggingface.co/datasets/Hello-SimpleAI/HC3) | Human against ChatGPT answers, many domains | CC BY-SA 4.0 | Large and easy, but answers are short and the label is authorship |
| [RAID](https://huggingface.co/datasets/liamdugan/raid) | Machine text across many models, domains and attacks | MIT | Robustness and false-positive testing at scale |
| CHEAT, M4, TuringBench | Essays, multi-domain and multilingual machine text | Check each dataset card | Authorship proxies with different registers |

## What the measurements showed

On the 300 AP news documents from Russell et al. (150 human, 150 AI), with the text as the article body:

- `SLOP001` reached precision 0.89 at recall 0.28. When it fires on news prose, it is usually AI-written.
- `SLOP014` density found three AI documents and no human documents at the default threshold: precision 1.0, recall 0.02. The best F1 over all thresholds was 0.667 at a threshold of zero, which would flag every document.
- Em dashes and curly quotes were poor AI signals here; human AP copy uses both.

On 279 non-neutral votes from SlopFinder (138 slop, 141 clean), density reached a best F1 of 0.465 at a threshold of zero. Most misses were conversation transcripts and short texts with no document structure, which is outside what a Markdown gate measures.

## What this means

These corpora measure authorship or perceived slop on mixed content. Neither is a corpus of editor-judged documentation. Use them to test false positives and to compare rules, not to claim that a rule detects authorship.

The density threshold still needs a judged documentation set. Until then, eight markers per 1,000 words is an editorial default, not a measured optimum.

## Building a corpus

For Russell et al.:

```bash
curl -L -o hd.json https://raw.githubusercontent.com/jenna-russell/human_detectors/main/human_detectors.json
python3 bench/from_human_detectors.py hd.json corpus.jsonl
python3 bench/calibrate.py corpus.jsonl
```

For SlopFinder, combine the JSONL batches, keep votes with `slop_score` at most -0.25 as slop and at least 0.25 as clean, and pass the result to `calibrate.py`. Neutral votes are left out rather than forced into a label.

For an editor-judged set, use the same JSONL shape and record the rubric beside the file: marker density, specificity, attribution and structure, each scored before the label is assigned.
