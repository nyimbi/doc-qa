# Antislop: identifying and eliminating repetitive patterns in language models (Paech et al.)

- locator-scope: archived extract for src-slop-antislop
- url: https://arxiv.org/abs/2510.15061
- fetched: 2026-12-24
- tier: T1 | kind: paper | grade: self_reported | credibility: 0.55
- sha256: e20e46fa115451aeb39fd4ba36a2956746f58d3bea1208f59e43e3b9bf694711
- raw: docs/research/sources/raw/src-slop-antislop.pdf | markdown: docs/research/sources/md/src-slop-antislop.md

## Passage 1
- locator: sentence matching 'uses backtracking to suppress'

> Our approach combines three innovations: (1) The Antislop Sampler, which uses backtracking to suppress unwanted strings at inference time without destroying vocabulary; (2) An automated pipeline that profiles model-specific slop against human baselines and generates training data; (3) Final Token Preference Optimization (FTPO), a novel fine-tuning method that operates on individual tokens, surgically adjusting logits wherever a banned pattern has appeared in an inference trace.

## Passage 2
- locator: sentence matching '90% slop reduction'

> Most importantly, FTPO achieves 90% slop reduction while maintaining or improving performance in cross-domain evals including GSM8K, MMLU, and creative writing tasks.

## Claim

Slop can be suppressed at generation time (backtracking sampler, token preference fine-tuning); this acts on a model, not on an existing document.
