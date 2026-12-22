# Can AI-Generated Text be Reliably Detected? (Sadasivan et al., 2023)

- locator-scope: archived extract for src-slop-sadasivan
- url: https://arxiv.org/abs/2303.11156
- fetched: 2026-12-22
- tier: T1 | kind: paper | grade: self_reported | credibility: 0.55
- sha256: b351d56fbef0c7d918eefe9301487b18e0af173bc764b3b0e20cedd5c66717e3
- raw: docs/research/sources/raw/src-slop-sadasivan.pdf | markdown: docs/research/sources/md/src-slop-sadasivan.md

## Passage 1
- locator: sentence matching 'paraphraser to remove the LLM signatures'

> red: an attacker can use a paraphraser to remove the LLM signatures from an AI-generated text to avoid detection. In blue: an adversary can query the watermarked LLM multiple times to learn its watermarking scheme.

## Passage 2
- locator: sentence matching 'true positive rate of 99.8%'

> example, their watermarking scheme can achieve a high true positive rate of 99.8% at a false positive rate of 1% on a task for classifying AI text against human-written news articles. However, for watermarking to be an effective tool for preventing AI misuse, it has to be enforced on all the major LLM generators.

## Claim

Detection is fundamentally fragile: a paraphraser can remove a watermark or detector signal while preserving meaning, so reliable attribution from text alone is not available.
