# UAX #44: Unicode Character Database

- locator-scope: archived extract for src-slop-tagchars
- url: https://www.unicode.org/reports/tr44/
- fetched: 2026-12-22
- tier: T1 | kind: regulator | grade: n/a | credibility: 0.9
- sha256: d951c7cf4f697c238e7a96ab891cf27fdf0b1d94454aa0071a9d5b0d3a0e1ab4
- raw: docs/research/sources/raw/src-slop-tagchars.html | markdown: docs/research/sources/md/src-slop-tagchars.md

## Passage 1
- locator: sentence matching 'tag characters and ZWJ'

> are some non-emoji characters that are used in various emoji sequences, such as tag characters and ZWJ. Extended_Pictographic B N = Yes for pictographic symbols, as well as reserved ranges in blocks largely associated with emoji characters.

## Passage 2
- locator: sentence matching 'Default_Ignorable_Code_Point, all defined'

> among the first-class derived properties important for such implementations are: Uppercase, Lowercase, XID_Start, XID_Continue, Math, and Default_Ignorable_Code_Point, all defined in DerivedCoreProperties.txt, as well as derived properties for the optimization of normalization, defined in DerivedNormalizationProps.txt.

## Claim

Unicode marks a set of code points as default ignorable; tag characters and format controls are invisible in most renderers and can carry hidden data.
