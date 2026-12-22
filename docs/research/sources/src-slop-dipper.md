# Paraphrasing evades detectors of AI-generated text, but retrieval is an effective defense (Krishna et al., 2023)

- locator-scope: archived extract for src-slop-dipper
- url: https://arxiv.org/abs/2303.13408
- fetched: 2026-12-22
- tier: T1 | kind: paper | grade: self_reported | credibility: 0.55
- sha256: bf8572a4a30cf6bc6005be21bde9c7eaf3361721f640a67e122de508065680d7
- raw: docs/research/sources/raw/src-slop-dipper.pdf | markdown: docs/research/sources/md/src-slop-dipper.md

## Passage 1
- locator: sentence matching 'reduces watermark detection accuracy'

> instance, paraphrasing GPT2-XL open-ended generations reduces watermark detection accuracy from 100% to 57.2%, and DetectGPT accuracy from 70.3% to just 4.6%. Trends are similar even for large LMs like GPT-3.5, for which paraphrasing reduces OpenAI’s text classifier accuracy from 30.0% to 15.6%.

## Passage 2
- locator: sentence matching 'retrieval'

> evades detectors of AI-generated text, but retrieval is an effective defense Kalpesh Krishna♠♡∗ Yixiao Song♠ Marzena Karpinska♠ John Wieting♢ † Mohit Iyyer♠† ♠ University of Massachusetts Amherst, ♡ Google, ♢ Google DeepMind arXiv:2303.13408v2 [cs.CL] 18 Oct 2023 {kalpeshk,jwieting}@google.com yixiaosong@umass.edu {mkarpinska,miyyer}@cs.umass.edu Abstract The rise in malicious usage of large language models, such as fake content cre- ation and academic plagiarism, has motivated the development of approaches that id

## Claim

A strong paraphraser cuts watermark detection and detector accuracy sharply, so rewriting is a cheap removal route and absence of a watermark is not evidence of human authorship.
