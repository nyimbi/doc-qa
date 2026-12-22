# Watermark Stealing in Large Language Models (Jovanovic et al., 2024)

- locator-scope: archived extract for src-slop-steal
- url: https://arxiv.org/abs/2402.19361
- fetched: 2026-12-22
- tier: T1 | kind: paper | grade: self_reported | credibility: 0.55
- sha256: 23a3729443627877cf856a39002f7d7625952d00482b7c86a0348b075ff1dd8a
- raw: docs/research/sources/raw/src-slop-steal.pdf | markdown: docs/research/sources/md/src-slop-steal.md

## Passage 1
- locator: sentence matching 'scrubbing'

> querying the API of the watermarked LLM to approximately reverse- engineer a watermark enables practical spoofing attacks, as hypothesized in prior work, but also greatly boosts scrubbing attacks, which was pre- viously unnoticed.

## Passage 2
- locator: sentence matching 'watermark stealing'

> Stealing in Large Language Models Nikola Jovanović 1 Robin Staab 1 Martin Vechev 1 Abstract LLM watermarking has attracted attention as a promising way to detect AI-generated content, arXiv:2402.19361v2 [cs.LG] 24 Jun 2024 with some works suggesting that current schemes may already be fit for deployment.

## Claim

An attacker with only black-box access can estimate a watermark's green list and then scrub it, turning paraphrase removal from near zero to high success for long texts.
