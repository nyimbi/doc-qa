# Changelog

## 2.10.0

The optional checks close the gaps found in review, and the whole repository passes a strict type check.

Added:

- `TYPE002`, each document type's own rule, and `TERM002`, project terms used before they are explained.
- `GLOSS001` finds spaced and joined spellings, two built-in synonym pairs and aliases listed in a glossary file.
- `--format agent` gives the exact span and advice written for each rule.
- A voice profile replaces the generic thresholds `SLOP015` to `SLOP018`.
- `learn-edits` mines what people removed from agent drafts.
- Error strings in JavaScript, Go, Rust, Java, shell, Ruby and more; the `pr` command and the Action's `pr-body` input.
- `label --rater` records who judged each finding.
- `bench/labels/`: 97 model-judged findings on public documentation.

Changed:

- `CLI001` also reports unknown subcommands and short flags.
- `REF002` covers config keys, `VER001` release tags, `CONF001` ports and quantities.
- `TIME001` asks for both a date and a recheck date. `CLAIM002` includes "all" and accepts only a test, finding ID or footnote as evidence.

Fixed:

- `--fix` with `--check` crashed on an integer where it expected a list of paths.
- The word rules no longer read link destinations and bare URLs as prose.
- `TERM002` no longer reports the first half of a name that wraps across lines.
- The MCP tool call caught `UnicodeDecodeError` after `ValueError`, which already covers it.
- A `pyproject.toml` without a `[tool.docs-qa]` table no longer hides `.docs-qa.toml`.
- `GLOSS001` counted no word that ended a sentence.

Types:

- `pyrefly.toml` runs the strict preset over every Python file, tests included. `pyrefly check` reports nothing, and CI runs it.
- The 426 findings it first reported are fixed, not silenced: `Rule.fn` and `Check.fn` are callables, `stats`, `features` and the JSON tables carry real types, and the test classes share one base class instead of copying `setUp` around.

## 2.9.1

Fixed:

- `--quiet` printed nothing. It now prints the summary line, as its help says.

## 2.9.0

Thirty optional features. A default run reports the same findings as before and imports none of the new modules.

Added:

- Truth checks: `examples`, `cli`, `refs`, `values`, `versions`, `stale`, `conflicts`, `quotes`, `expiry`, `absolutes`.
- Reader checks: `types`, `answer`, `terms`, `glossary`, `redundancy`, `orphans`, `cost`, and the `reader` tool.
- Writing help: `--format agent`, `verify`, `rewrite`, `learn-voice` with the `voice` check, `learn-edits`.
- Trust: `label`, `precision`, `--demote`, `--scores`, `--ratchet`.
- `--surfaces` for code comments, docstrings, error strings, `.mdx` and `.docx`.
- `mcp`, `lsp` and `hook` commands.

Faster, with identical findings:

- A repository run fell from 0.27s to 0.19s and import time from 66ms to 24ms.
- 2,000 files fell from 31s to 14s serial and from 9s to 3s in parallel.

## 2.8.0

Removal no longer damages text, and detection has fewer false positives.

Fixed:

- `--fix` deleted any short line that began with a chatbot phrase, including `Certainly! The server listens on port 8080.` It now removes only the artifact sentence.
- `--fix` left a lowercase sentence after dropping `it should be noted that`.
- `--fix` turned `serves as many as 40` into `is many as 40`.
- `--rewrite-slop` changed technical terms and names (`test harness` to `test use`, `underscore` to `stress`). The table now holds marketing words only and skips headings, tables, compounds and capitalised names.
- `underscore` as a character, link attribute lists and HTML tags no longer count as slop.

Added:

- `SLOP020`, inflating participle clause.
- A guard that discards any automatic edit which changes a code span, URL, number, quoted string or negation.
- `stark reminder`, `poignant reminder` and `powerful reminder` as warnings.

## 2.7.1

The reader test applied to the research report itself.

- The report's capability table now includes the structure and sentence rules, `XSCRIPT002`, `--assets`, `--stdin` and `--slop-review`.
- The provenance section and the unknowns no longer claim that linked assets are invisible to the gate; it detects their metadata markers but does not verify or edit them.
- The removal count no longer undercounts the modes.
- `SLOP013` no longer reads the noun phrase `research report` as vague attribution.
-  no longer reads the noun phrase  as vague attribution.

The mechanical slop profile of the report is zero; the reader test still found stale claims, which is the point of having it.

## 2.7.0

Reader review mode.

Added:

- `--slop-review` prints a per-document mechanical profile: words, density, sentence mean and variation, hedging and nominalisation density, and the densest paragraphs with line numbers, markers and text. Paragraphs at zero density appear when they are among the densest, so the blind spots are visible.
- `--review-limit` sets how many paragraphs are shown per document.
- `docs/READER-TEST.md`: the five questions a person applies after the profile, what a pass means, how to record the outcome and what the test does not cover.
- The site and README point at the reader test.

## 2.6.2

Folded the later research and implementation into the research documents.

- The report's "what changed" section now lists the full rule set: sentence profile, density, rewrites, UTS #39 confusables, asset provenance and stdin.
- The synthesis implications and gaps match the shipped behaviour and the calibration decision.
- The research note has a traceability table from each finding to its rule, flag or explicit refusal.

## 2.6.1

Closed the two open items.

- Calibration: `slop.max_density` stays at 8. The decision, the measured trade-offs, the review mode and the named re-open trigger are recorded in `bench/RESULTS.md`.
- Watermark scope: a contract table in `docs/research/ai-slop/WATERMARKS.md` states what is in scope, what is deferred and why, with concrete re-open conditions. The main README points at it.

No rule behaviour changed.

## 2.6.0

Techniques adopted from the wider field of slop detectors.

Added:

- `--stdin` checks text from standard input, for commit messages, PR bodies and changelogs. Link resolution is skipped and fix flags are refused.
- `SLOP014` now names the worst paragraph and its line, a deterministic per-paragraph view in place of a probabilistic heat map.
- `skills/docs-qa/SKILL.md`: an agent skill that explains when to run the gate, how to read findings, which fixes are safe, and the claims the tool refuses.

Not adopted, with reasons:

- Ensemble classifiers, perplexity, GLTR, Binoculars and sentence-level AI tags need models and weights; they are not deterministic and not a Markdown parser.
- Code AST linting for hollow functions and slopsquatting targets source repositories, not documentation.
- Browser feed filters and UI slop rules act at consumption or generation time, not on a document.
- Visible image and video watermark removal is not a text problem.

## 2.5.0

Sentence structure, the Unicode confusables table, and linked-asset provenance.

Added:

- `SLOP015` sentence-length uniformity, `SLOP016` hedging density, `SLOP017` nominalisation density, `SLOP018` long sentences and `SLOP019` repeated phrases.
- `confusables.py`: 1,792 non-ASCII characters from Unicode UTS #39 that map to ASCII, generated from confusables.txt (Unicode 18.0.0, Unicode License v3).
- `XSCRIPT001` now covers confusable scripts beyond Greek and Cyrillic and reports the Latin skeleton; `XSCRIPT002` reports confusable link text and hosts.
- `--assets` detects C2PA, EXIF and XMP metadata in linked images and PDFs. Detection only.
- Additional format controls in the carrier inventory: combining grapheme joiner, interlinear annotation, shorthand format and musical symbol controls; more space variants.
- `docs/research/ai-slop/WATERMARKS.md`: a GitHub survey of watermark removal tools, the techniques they use, what docs-qa adopted and what it refuses.

Changed:

- `SLOP019` requires long sentences and repeated identifiers are excluded, which cut false positives from 100 to 10 on this kit's docs.

## 2.4.0

The best available corpora, fetched and measured.

Added:

- `bench/fetch_slopbench.py` downloads the SlopBench Zenodo archive in memory and writes calibration JSONL, including the Gutenberg human controls and optional hard cases.
- `bench/fetch_slopfinder.py` downloads Bench Labs SlopFinder votes, aggregates by content hash and drops neutral votes.
- `bench/RESULTS.md` records the measurements, threshold tables, false-positive checks and limits.

Measured:

- SlopBench, 1,982 documents at 120 words or more: density at the default threshold flagged 25 of 1,895 AI documents and none of the 87 human controls. `SLOP001` precision 1.0 at recall 0.038; `SLOP010` precision 0.997 at recall 0.160.
- Russell news, 300 documents: `SLOP001` precision 0.894 at recall 0.280.
- SlopFinder, 276 non-neutral contents: density best F1 0.468, limited by short, mixed-source texts.

The default density threshold stays at 8: the evidence supports a high-precision warning, not an authorship detector.

## 2.3.1

Calibration corpora and the measurements that keep the slop claims honest.

- `bench/README.md` lists the released human-judged slop data, authorship corpora and their licences and limits.
- `bench/from_human_detectors.py` converts the Russell news corpus to calibration JSONL.
- Measured on 300 AP news documents: `SLOP001` precision 0.89 at recall 0.28; density precision 1.0 at recall 0.02 at the default threshold. On 279 SlopFinder votes, density best F1 0.465.
- Corrected the research note's earlier claim that no public slop corpus existed.

## 2.3.0

Removing slop, not only naming it.

Added:

- `--rewrite-slop` applies a neutral replacement table to stock words (`world-class` to `excellent`, `pivotal` to `important`, `delve into` to `examine`, and similar). Quotes, blockquotes and code are left untouched, and a/an is corrected.
- `bench/calibrate.py` measures per-rule precision and recall and the best density threshold on a labelled JSONL corpus.
- More chatbot and opener artifacts (`Certainly!`, `Let's explore`, `in this article, we will`, `dive deeper`).
- More vague-attribution sources and formulaic headings (`Looking ahead`, `The road ahead`).

Changed:

- The rewrite table is separate from `--fix`, so safe fixes stay conservative by default.
- Slop density counts high-confidence markers only.

## 2.2.1

Fixes from the first parallel release.

- Parallel workers are the default above 200 files, with `-j 1` for serial and `-j 0` for every CPU.
- A worker that dies falls back to a serial pass instead of failing the run.
- Removed the line-level caches that let a few large files exhaust worker memory.
- Slop density counts high-confidence markers only; context-dependent stock words still warn individually but no longer raise the density score.
- The compatibility launcher guards its entry point so spawned workers do not re-run the CLI.

## 2.2.0

Speed, pull-request workflow, CI formats, and a document-level slop score.

Added:

- `-j`/`--jobs` parallel file checks, defaulting to one worker per CPU above 200 files.
- `--changed` and `--base` to check only Markdown changed since a git base.
- `--format junit` for GitLab, Azure Pipelines and other CI runners.
- `SLOP011` repeated sentence openings, `SLOP012` formulaic headings, `SLOP013` vague attribution without a citation.
- `SLOP014` slop density per 1,000 words, with the top markers named; `--slop-score` reports it for every document; `slop.max_density` sets the threshold.
- A seeded fuzz suite and an optional differential conformance suite against markdown-it-py.
- `pre-commit-hooks.yaml` and a composite GitHub Action.
- More stock phrases and safer auto-fixes (`Note that`, `many`, `In the end`).

Changed:

- Phrase matching uses combined regular expressions and a per-document marker cache, reducing repeated scans.
- The 5,718-file benchmark fell from 93 seconds serial to 16 seconds with eight workers.

## 2.1.0

Research on AI slop and watermarks, and the rules it supports. The note and its twelve archived sources are under `docs/research/ai-slop/`.

Added:

- `TY010` bidirectional control characters and `TY011` Unicode tag characters, both errors and fixable.
- `TY012` variation selectors outside an emoji sequence.
- `META001` tool metadata in front matter and `META002` tool signatures in comments.
- `XSCRIPT001` mixed-script words, reported as warnings and never rewritten.
- `--strip-watermarks` removes carriers only; `--strip-metadata` removes tool metadata only when asked.
- Slop phrases from the field guide, split into errors and context-dependent warnings.

Changed:

- `--fix` preserves the zero-width joiner and the emoji variation selector inside emoji sequences.
- The slop catalogue now includes stock phrases such as `ever-evolving`, `imagine a world` and `when it comes to`.

The research states the boundary: statistical watermarks cannot be detected without the key or removed without rewriting, and provenance metadata removal destroys evidence.

## 2.0.0

The gate is rebuilt around a parsed document model and a self-verifying rule registry.

Added:

- 55 rules in a registry with id, severity, tags, fixable flag and a canary document.
- `--canary` proves every rule fires on a planted defect and a clean document produces none.
- `--list-rules` and `--explain RULE`.
- A Markdown parser covering ATX and setext headings, explicit `{#id}` anchors, blockquote fences, indented code, front matter, tables, inline and reference links, autolinks, inline HTML, comments and HTML blocks.
- Anchor checking across documents, including duplicate heading suffixes, explicit ids and HTML anchors.
- Path case checking that works on case-insensitive filesystems.
- Reference link definitions: undefined and unused definitions are reported.
- Accessibility rules for image alt text and empty table header cells.
- External link checking (`--links`) with a one-week cache, per-host rate limiting, redirects and SSRF protection.
- Output formats: text, JSON, SARIF 2.1.0 and GitHub annotations, plus `--output` and `--statistics`.
- Baseline files for adopting the gate in an existing repository, with stale-entry reporting.
- Ignore directives with expiry dates and reasons, block disable and enable, and `--check-ignores`.
- `--fix` for changes that cannot alter meaning, and `--diff` to preview them.
- Configuration from `pyproject.toml` or `.docs-qa.toml`, with per-rule severity, enable and disable, and unknown-key warnings.
- Slop split into errors (unambiguous tells), warnings (context-dependent words) and `--strict` for zero tolerance. Quoted and code text is skipped.
- Expanded secret patterns with redacted messages.
- Default excludes for agent and tool directories.

Changed:

- The text report is unchanged, but the summary goes to stderr for machine formats.
- Default excludes and the rule set are larger; a repository that passed 1.x may need fixes, a baseline, or a per-rule setting.
- The parser replaces regular-expression scanning for headings, fences, tables and links.

## 1.x

Hard checks for Markdown with a small rule set: typography, headings, tables, dead local links, secrets, stock phrases and status claims. Dependency free, single file, no parser.
