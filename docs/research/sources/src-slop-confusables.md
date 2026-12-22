# UTS #39: Unicode Security Mechanisms

- locator-scope: archived extract for src-slop-confusables
- url: https://www.unicode.org/reports/tr39/
- fetched: 2026-12-22
- tier: T1 | kind: regulator | grade: n/a | credibility: 0.9
- sha256: aba0abe1891b47c98acd65e91153ca9352473d7ea1ae4b03b6686d22c656f87c
- raw: docs/research/sources/raw/src-slop-confusables.html | markdown: docs/research/sources/md/src-slop-confusables.md

## Passage 1
- locator: sentence matching 'visually confusable'

> example, because Tamil only uses a Join_Control character in one specific case, most of the sequences these rules allow in Tamil are, in fact, visually confusable. Therefore based on their knowledge of the script concerned, implementations may choose to have tighter restrictions than specified in Section 3.1.1.1, Limited Contexts for Joining Controls —for example, by explicitly providing for the exceptional sequence, while otherwise disallowing the joiner in context.

## Passage 2
- locator: sentence matching 'mixed-script detection'

> Profiles for Identifiers 3.3 Email Security Profiles for Identifiers 4 Confusable Detection 4.1 Whole-Script Confusables 4.2 Mixed-Script Confusables 5 Detection Mechanisms 5.1 Mixed-Script Detection Table 1a.

## Claim

Unicode defines confusable characters and mixed-script detection because visually identical text can carry different code points; identifiers should be checked, not silently normalised.
