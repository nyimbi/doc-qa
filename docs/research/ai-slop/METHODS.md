# Finding and removing slop: methods and measurements

Research date 2026-12-24. Claims are F-SLOP-13 to F-SLOP-20 in `../findings.yaml`. The numbers marked "measured" come from runs against local copies of the named corpora; the corpora are not committed.

## The result that matters

On the LAMP corpus, professional writers made 8,035 span edits to 1,057 model-written paragraphs. The share of those edits that contained any docs-qa marker was between 1.4% and 8.1% by category (measured). Word lists and patterns reach a small slice of what a good editor changes. The rest needs a reader, which is what `--slop-review` and the reader test are for.

The same data tests automatic substitution. docs-qa's replacements matched 130 spans, and 51 of them (39%) overlapped a writer edit. The writers edited 37.8% of all characters, so a replaced span was about as likely to be edited as any other stretch of text (measured). A table of swaps tidies vocabulary. It does not reproduce editing, and docs-qa should not claim that it does.

## Detection methods

| Method | What it does | Where it stands | docs-qa |
|---|---|---|---|
| Phrase and vocabulary lists | Match stock words and frames | Cheap and explainable; low recall | `SLOP001` to `SLOP010` |
| Excess vocabulary | Compare style-word frequency with a pre-LLM baseline | Population estimate: at least 13.5% of 2024 biomedical abstracts (Kobak et al.) | Measured, not adopted |
| Grammatical profile | Count participle clauses, nominalisations and similar features | Instruction-tuned models use participle clauses at 2 to 5 times the human rate (Reinhart et al.) | `SLOP017`, `SLOP020` |
| Structure and rhythm | Openings, headings, sentence variance, repetition | Weak alone, useful in a profile | `SLOP011`, `SLOP012`, `SLOP015`, `SLOP018`, `SLOP019` |
| Expert taxonomy and span labels | People mark spans by category | The reference standard; subjective, and full automation is open (Shaib et al.) | `--slop-review` asks a person |
| Model-output benchmarks | Count surface slop across many samples per model | Ranks models, not documents (SlopBench) | Used as a bench corpus |
| Authorship classifiers | Predict whether a model wrote the text | Biased and evadable (F-SLOP-02, F-SLOP-11) | Refused |

### What was measured here

Document flag rates after 2.8.0, human against AI (measured):

| Rule | Human tech docs (152) | Russell news, human / AI (150 / 150) | SlopBench, human / AI (87 / 2,162) |
|---|---:|---:|---:|
| `SLOP010` | 9.2% | 21.3% / 55.3% | 1.1% / 15.9% |
| `SLOP019` | 4.6% | 2.0% / 3.3% | 0.0% / 0.5% |
| `SLOP020` | 2.0% | 2.0% / 18.7% | 0.0% / 7.0% |

On SlopFinder's short mixed-source texts `SLOP020` flagged 1.5% of AI and 0.7% of human items, so it adds little there.

The technical control is 152 pages of Node 16 and FastAPI 0.68.0 documentation, both written before assistants were common. It is the closest thing here to the files docs-qa runs on. `SLOP005` (title-case heading) flagged 25% of those pages and `SLOP007` 15%: they are house-style rules and say nothing about who wrote a page.

The excess-vocabulary list (Kobak et al., `excess_words.csv`, style words) separated AI from human news at 45 words per 1,000 (65% against 17%). The threshold was picked on the same data and the human rate is high, so it is not a rule.

## Removal methods

| Method | Acts on | Keeps meaning | Where it stands |
|---|---|---|---|
| Deterministic substitution | Existing text | Only for a narrow table | docs-qa `--fix`, `--rewrite-slop` |
| Invariant check on a rewrite | Before and after pair | Catches lost code, numbers, quotes, negations | docs-qa discards such an edit; `noslop` ships a similar post-check |
| Detect then rewrite with a model | Existing text | Needs verification | LAMP: writers agree on the problems, and model edits are preferred over unedited text but not over writer edits (Chakrabarty et al.) |
| Sampler that backtracks on banned strings | Generation | Yes, in the authors' tests | Antislop sampler (Paech et al.) |
| Token preference fine-tuning | A model | Reported, 90% slop reduction | Antislop FTPO |
| Activation ablation | Generation | Reported | PASTA (Anand et al.); its target is detector-visible style |

Only the first two work on a finished Markdown file without a model. The generation-time methods are the right place to stop slop if you control the model, and useless afterwards.

### What 2.8.0 fixed

Testing removal on real and adversarial lines found that `--fix` deleted short lines beginning `Certainly!`, turned `serves as many as 40` into `is many as 40`, and that `--rewrite-slop` turned `test harness` into `test use`. On 152 technical pages, automatic edits fell from 464 changed lines to 120, with no line dropped (measured; most of the remainder is curly quotes and `in order to`).

## Implementations read

- [Paldom/noslop](https://github.com/Paldom/noslop) (MIT): agent skills that rewrite flagged spans, with a script that verifies code, quotes, numbers, links, identifiers and negation in the result. Read from its README; not run. docs-qa adopted the invariant idea in a smaller form.
- [sam-paech/auto-antislop](https://github.com/sam-paech/auto-antislop) (MIT): the Antislop pipeline. Model side; not run.
- [Shaib et al.](https://arxiv.org/abs/2509.19163): the span annotations the calibration waits for were not published on 2026-12-24.

## Open

- A judged corpus of documentation. None exists, so every precision figure here is a proxy.
- A model-assisted rewrite mode with the invariant check as its gate. It would break the no-model rule of the gate, so it belongs in a separate command if it is built at all.
- Non-English and translated prose.
