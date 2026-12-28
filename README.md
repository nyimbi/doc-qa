# docs-qa

A deterministic gate for human-facing Markdown. It checks typography, structure, links, secrets, accessibility and AI slop, and it stops a document before review when something mechanical is wrong.

Standard-library Python. No network unless asked. Seventy-two core rules run by default, each with a planted-defect canary, so the gate can prove it still catches what it claims to catch. Everything else is [optional](#optional-features): checks that the documentation is true and usable, help with rewriting, measured precision, and editor and agent integrations.

The documentation site is [nyimbi.github.io/doc-qa](https://nyimbi.github.io/doc-qa/).

## Why this exists

A document can be well argued and still unusable: a dead link, an anchor that points nowhere, a table whose columns do not line up, a pasted key, a house style broken by an em dash, or a paragraph that opens with `in today's rapidly evolving landscape`. Each is cheap to catch and expensive to find in review. The gate clears the mechanical class so a human reviewer can spend attention on whether the document is true.

It is not a prose judge. Where judgement is needed, a rule raises a finding and a person decides. The exception is a short list of unambiguous AI tells, which are errors: a document that contains them is not finished.

## Design principles

- Deterministic. The same bytes produce the same findings, in the same order, on every machine.
- Dependency free. Python 3.11 or newer and nothing else, so any project can run it from a checkout.
- Parsed, not guessed. Headings, fences, tables and links come from a parser with line numbers, not from regular expressions over raw text.
- Self-verifying. Every rule carries a canary document that must trigger it, plus a clean document that must produce nothing.
- Typed. The package and its tests pass `pyrefly` at the strict preset, and CI runs that check. An editor can follow every function's arguments and return value from the annotations.
- Quiet by default. Warnings do not fail a build unless the repository asks with `--strict`.
- Honest about scope. The gate proves facts about files. It does not prove that a claim is true.

## Install

```bash
uv tool install git+https://github.com/nyimbi/doc-qa.git
pipx install git+https://github.com/nyimbi/doc-qa.git
```

From a local checkout, use its path in place of the URL:

```bash
uv tool install /path/to/doc_qa
```

Or run it from the checkout with no installation:

```bash
python3 docs_qa.py --root .
```

The package installs one console script, `docs-qa`.

## Quick start

```bash
docs-qa                              # scan the repository
docs-qa docs README.md               # scan what you name
docs-qa --root . --errors-only       # errors and the summary
docs-qa --root . --strict            # warnings fail too
docs-qa --root . --format sarif -o docs-qa.sarif
docs-qa --root . --fix --diff        # preview safe fixes
docs-qa --root . --rewrite-slop --diff  # preview neutral rewrites of stock phrases
docs-qa --root . --changed            # only files changed since the merge base
docs-qa --root . --slop-score         # density for every document
docs-qa --root . --slop-review        # paragraph profile and reader test
docs-qa --root . --assets             # C2PA, EXIF and XMP in linked images and PDFs
printf '%s' "$MSG" | docs-qa --stdin   # commit messages and other text
docs-qa --root . -j 0                 # one worker per CPU
```

Exit codes:

| Code | Meaning |
|---|---|
| 0 | No errors. Warnings are allowed unless `--strict` |
| 1 | Findings at or above the failing level |
| 2 | Usage, configuration or internal error |

Text output is stable and sorted:

```text
docs/guide.md:12: error TY001 em dash
docs/guide.md:40: warning LINK008 bare URL in prose; link descriptive text instead
docs-qa: 1 errors, 1 warnings, 42 files in 0.31s
```

## Rules

`docs-qa --list-rules` prints the catalogue; `docs-qa --explain TY001` prints one rule with its canary.

| Rule | Severity | Fixable | What it catches |
|---|---|---|---|
| `DOC001` | error |  | empty document |
| `DOC002` | warning |  | no heading |
| `DOC003` | warning |  | no H1 heading |
| `DOC004` | warning |  | multiple H1 headings |
| `DOC005` | error |  | binary content or NUL byte |
| `FM001` | warning |  | front matter opened and never closed |
| `MD001` | error |  | unbalanced code fence |
| `MD003` | warning |  | heading level jumps |
| `MD004` | error |  | table column counts differ |
| `MD005` | error |  | empty heading |
| `MD006` | warning |  | duplicate heading anchor |
| `MD007` | warning |  | code block without a language |
| `MD008` | warning |  | undefined reference link |
| `MD009` | warning |  | unused reference definition |
| `MD010` | error |  | unclosed HTML comment |
| `TY001` | error |  | em dash |
| `TY002` | error |  | en dash |
| `TY003` | warning |  | double hyphen used as a dash |
| `TY004` | warning | yes | curly quote |
| `TY005` | warning | yes | trailing whitespace |
| `TY006` | error | yes | invisible Unicode character |
| `TY007` | warning | yes | unusual space character |
| `TY008` | warning | yes | no final newline |
| `TY009` | warning | yes | three or more blank lines |
| `TY010` | error | yes | bidirectional control character |
| `TY011` | error | yes | Unicode tag character (hidden data channel) |
| `TY012` | warning | yes | variation selector outside an emoji sequence |
| `META001` | warning |  | tool metadata in front matter |
| `META002` | warning |  | tool signature in a comment |
| `XSCRIPT001` | warning |  | mixed-script word |
| `XSCRIPT002` | warning |  | confusable characters in a link |
| `SLOP001` | error |  | stock phrase |
| `SLOP010` | warning |  | context-dependent stock word |
| `SLOP002` | warning |  | most list items start with a bold label |
| `SLOP003` | error |  | generic closing or outlook |
| `SLOP004` | error |  | not-only construction |
| `SLOP005` | warning |  | title-case heading |
| `SLOP006` | warning |  | emoji or symbol in heading |
| `SLOP007` | error |  | filler phrase |
| `CLAIM001` | warning |  | status claim needs evidence |
| `SEC001` | error |  | private key committed |
| `SEC002` | error |  | cloud access key committed |
| `SEC003` | error |  | source-host token committed |
| `SEC004` | error |  | API key committed |
| `SEC005` | error |  | chat token committed |
| `SEC006` | error |  | payment live key committed |
| `SEC007` | error |  | cloud API key committed |
| `SEC008` | error |  | JSON Web Token committed |
| `SEC009` | warning |  | credential-shaped assignment |
| `LINK001` | error |  | dead local link |
| `LINK002` | warning |  | missing anchor |
| `LINK003` | warning |  | workspace link not mounted |
| `LINK004` | error |  | dead external link |
| `LINK005` | warning |  | external link refused or rate limited |
| `LINK006` | warning |  | non-descriptive link text |
| `LINK007` | warning |  | local link has the wrong case |
| `LINK008` | warning |  | bare URL in prose |
| `A11Y001` | warning |  | image without alt text |
| `A11Y002` | warning |  | image alt text is a filename or filler |
| `A11Y003` | warning |  | table header cell is empty |
| `SLOP008` | error | yes | chatbot artifact |
| `SLOP009` | error |  | not-just construction |
| `SLOP011` | warning |  | repeated sentence opening |
| `SLOP012` | warning |  | formulaic section heading |
| `SLOP013` | warning |  | vague attribution with no citation |
| `SLOP015` | warning |  | uniform sentence lengths |
| `SLOP016` | warning |  | hedging density |
| `SLOP017` | warning |  | nominalisation density |
| `SLOP018` | warning |  | long sentences |
| `SLOP019` | warning |  | repeated phrase |
| `SLOP020` | warning |  | inflating participle clause |
| `SLOP014` | warning |  | document slop density |

### Slop policy

Slop is split by how confidently it can be judged, because a false positive costs more than a missed phrase.

- Errors: chatbot artifacts, filler (`in order to`, `due to the fact that`), generic closings, the `not only ... but` frame, the `not just X, it is Y` frame, and marketing superlatives such as `world-class`.
- Warnings: words that are slop in an abstract sentence and the domain's own term in a technical one, such as `landscape`, `leverage`, `underscore` (as a verb only), `showcase`, `pivotal`, `holistic` and `seamless`.
- Quoted text and code are skipped. A document may discuss `"world-class"` without failing.
- `--strict` promotes the warning class for a repository that wants zero tolerance.
- `--fix` removes what can be removed without changing meaning; the rest stays a finding.

The rule of thumb: a phrase a reader could delete without losing information is an error; a phrase that may carry technical meaning is a warning.

### Removing slop

Removal is tiered by what can be done without guessing.

1. Carriers and metadata: `--fix`, `--strip-watermarks` and `--strip-metadata` remove invisible characters, tag characters, bidi controls, unusual spaces and tool metadata. This is mechanical and changes no visible glyph, except that emoji joiners and the emoji variation selector are kept.
2. Filler and artifacts: `--fix` rewrites grammar-safe filler (`in order to` to `to`, `a myriad of` to `many`, `serves as a` to `is a`), drops `it is important to note that`, and removes whole chatbot sentences such as `I hope this helps.`, keeping the rest of the line. An edit that would change a code span, URL, number, quoted string or negation is discarded.
3. Stock words: `--rewrite-slop` applies a neutral table (`world-class` to `excellent`, `delve into` to `examine`, `boasts` to `has`). It covers marketing words only, because `harness` or `underscore` may be a real term. It changes voice, so use `--diff` and read the result. Quoted text, blockquotes, code, headings, tables, hyphenated compounds and capitalised names are left alone, and articles are corrected (`a excellent` becomes `an excellent`).
4. Structure and density: `SLOP011` to `SLOP014` point at repeated openings, formulaic headings, vague attribution and slop density. `SLOP020` points at a participle clause tacked on to say why a fact matters (`, highlighting ...`). None of these is rewritten. Deleting sentences automatically is how a rewrite loses meaning; a person edits them.
5. Statistical watermarks: not removable locally, by design.

The default run never sends text to a model, so every rewrite above is deterministic and reviewable. If a model rewrites outside the gate, run docs-qa on the result and it will show whether the markers came back. The optional [`rewrite` tool](#writing-help) does that round trip and checks for lost facts.

### Reader review

The profile is for a person, not a threshold. `--slop-review` prints, per document, the word count, marker density, sentence mean and variation, hedging and nominalisation density, and the five densest paragraphs with their line numbers, markers and first line. It ends with the five questions of [docs/READER-TEST.md](docs/READER-TEST.md): summarise each paragraph, name the evidence, ask what it would cost to be wrong, find the hard part, read it aloud.

```bash
docs-qa --root . --slop-review docs/guide.md
docs-qa --root . --slop-review --review-limit 8
```

A paragraph at density zero is still shown if it is among the densest five. That is deliberate: the gate is blindest where no marker fires.

### Calibration

`bench/calibrate.py` reads a JSONL corpus of `{"text": ..., "label": "slop" | "clean"}` (or `ai` and `human`) and reports per-rule precision and recall at document level, plus the density threshold with the best F1 for `SLOP014`.

```bash
python3 bench/calibrate.py corpus.jsonl
python3 bench/calibrate.py corpus.jsonl --json
```

[bench/README.md](bench/README.md) lists the corpora, licences and formats. The closest slop-specific resources are Bench Labs SlopFinder, which collects human votes on perceived slop, and Shaib et al., whose expert span annotations are not released yet. HC3, CHEAT, M4, RAID, TuringBench and the Russell news corpus label authorship, so they are proxies: a rule that separates model output from human text may be measuring register rather than slop.

Measured on SlopBench (1,895 AI documents and 87 public-domain human controls at 120 words or more): `SLOP001` flagged 3.8% of AI documents and no human control, `SLOP010` 16% and 1.1%, `SLOP020` 7% and none. That set is 96% AI, so its precision figures sit near the base rate and the false-positive rate is the number to read. On 300 AP news documents from the Russell corpus, `SLOP001` reached precision 0.89 at recall 0.28. On 279 SlopFinder votes, density reached a best F1 of 0.465. The tables, commands and caveats are in [bench/RESULTS.md](bench/RESULTS.md). None is an editor-judged documentation set. The default density threshold is resolved at 8 for the 2.x line, with the decision and re-open trigger in [bench/RESULTS.md](bench/RESULTS.md).

### Slop density and structure

Individual phrases are noisy. `SLOP014` adds the document view: high-confidence markers per 1,000 words, with the top markers named and the worst paragraph located by line. It fires above `slop.max_density`, eight by default, on documents of at least 120 words. `--slop-score` lowers the threshold to zero for a run, so every document with markers reports its density.

Three structural rules sit beside the phrase lists: `SLOP011` for repeated sentence openings, `SLOP012` for formulaic headings such as `Future outlook`, and `SLOP013` for attribution to experts, studies or analysts with no link or finding id on the line. All three are warnings, because structure can be deliberate; the density score is what makes a document's pattern visible in one number.

Five sentence-structure checks extend the profile, all warnings because deliberate prose can be uniform or long:

- `SLOP015` uniform sentence lengths: at least 12 sentences whose coefficient of variation is below 0.25.
- `SLOP016` hedging density: may, might, could, possibly and kin above 30 per 1,000 words.
- `SLOP017` nominalisation density: words ending in `tion`, `ment`, `ance`, `ity` and similar above 60 per 1,000 words.
- `SLOP018` long sentences: mean at least 35 words, or at least a quarter of sentences over 45.
- `SLOP019` repeated phrase: a four-word sequence in five or more sentences of at least 15 words, ignoring identifiers and digits.

They measure shape, not meaning. A clean profile is not a quality certificate, and a warning is a prompt to look at the prose.

## Watermarks and hidden text

A text can carry three different kinds of mark, and they need different treatment.

- A statistical watermark is a keyed bias in token choice, added at generation time. Without the key it cannot be detected, and removing it means rewriting the text. docs-qa does not attempt either. The absence of a detected watermark is not evidence of human authorship.
- Unicode carriers are code points that render as nothing: zero-width characters, bidirectional controls, tag characters, unusual spaces and some variation selectors. `TY006`, `TY010`, `TY011` and `TY012` report them; `--fix` and `--strip-watermarks` remove them. The zero-width joiner and the emoji variation selector are kept inside emoji sequences, where they change what the reader sees.
- Metadata records provenance beside the text. `META001` reports generator or model keys in front matter, and `META002` reports tool signatures in comments. `--strip-metadata` removes them only on request, because that record can be evidence.

Mixed-script words are reported by `XSCRIPT001` and never rewritten: normalising can break names, quotations and code. The check uses the Unicode UTS #39 confusables table (1,792 non-ASCII characters that map to ASCII), so it covers lookalikes beyond Greek and Cyrillic and names the Latin skeleton it resembles. `XSCRIPT002` does the same for link text and hosts that imitate a domain.

`--assets` inspects linked images and PDFs for C2PA provenance markers, EXIF and XMP. It reports and never edits binaries. Statistical watermarks remain out of reach. The scope contract, including what is deliberately out of scope and the conditions that would reopen it, is in [docs/research/ai-slop/WATERMARKS.md](docs/research/ai-slop/WATERMARKS.md).

The research behind these choices, with twelve archived sources, is in [docs/research/ai-slop/REPORT.md](docs/research/ai-slop/REPORT.md). A survey of open-source watermark removal tools, and what docs-qa adopted from it, is in [docs/research/ai-slop/WATERMARKS.md](docs/research/ai-slop/WATERMARKS.md).

## Optional features

The default run is the core rules and nothing else. An optional module is not even imported until you ask for it, so these features cost a normal run no time.

Turn checks on for one run, or for every run in a repository:

```bash
docs-qa --check refs,versions,terms
docs-qa --check examples,cli,values --allow-exec
```

```toml
[tool.docs-qa]
enable = ["refs", "versions", "answer"]
```

Optional checks report through the same formats, severities, ignores and baselines as core rules.

### Truth checks

These compare what a document says with what the repository holds.

| Check | Rules | What it reports |
|---|---|---|
| `examples` (needs `--allow-exec`) | `EX001` | A marked example fails, or prints something other than the output shown |
| `cli` (needs `--allow-exec`) | `CLI001` | A documented flag or subcommand that `--help` does not list |
| `values` (needs `--allow-exec`) | `NUM001` | A marked number that differs from its command's output |
| `refs` | `REF001`, `REF002` | A named file that does not exist; a named function or config key that is not in the code |
| `versions` | `VER001` | A version or release tag in the docs that differs from the package version |
| `stale` | `STALE001` | A referenced file changed after the paragraph that names it |
| `conflicts` | `CONF001` | One default, port or quantity stated two ways |
| `quotes` | `QUOTE001`, `QUOTE002` | A quoted passage that is not in its source, or a source that no longer matches its checksum |
| `expiry` | `TIME001`, `TIME002` | "Latest" or "currently" without both a date and a `recheck=` marker; a claim past that date |
| `absolutes` | `CLAIM002` | "All", "always", "never" or "fastest" with no test, finding ID or footnote beside it |

Markers in the document say what to verify:

````markdown
<!-- docs-qa: run -->
```bash
echo hello
```

```output
hello
```

<!-- docs-qa: value cmd="ls tests/*.py | wc -l" -->
The suite has 5 test files.

<!-- docs-qa: quote source=sources/paper.txt sha256=1a2b3c4d -->
> The exact words from the source.

<!-- docs-qa: recheck=2027-06-30 -->
The current release does not support Windows.
````

`--allow-exec` runs commands taken from the repository, so use it only on a repository you trust. Each command gets a temporary home, a stripped environment and a timeout. On macOS and Linux it also runs without network access where the system sandbox is available. This limits accidents and is not a security boundary.

`cli` needs the programs listed, and the other settings are optional:

```toml
[tool.docs-qa.cli.commands]
docs-qa = "python3 docs_qa.py"

[tool.docs-qa.examples]
timeout = 30

[tool.docs-qa.refs]
ignore = ["your_function_name"]

[tool.docs-qa.stale]
days = 14
```

### Reader checks

These ask whether a reader can use the page. All are warnings.

| Check | Rules | What it reports |
|---|---|---|
| `types` | `TYPE001`, `TYPE002` | A missing section, or a broken rule of the kind: unnumbered runbook steps, an ADR with no status, an API page with no example, an undated report, an install section with no command |
| `answer` | `ANS001` | The install step, decision or findings come late |
| `terms` | `TERM001`, `TERM002` | An acronym or project term used before it is explained |
| `glossary` | `GLOSS001` | One thing called by two names, such as "data set" and "dataset" |
| `redundancy` | `DUP001` | A paragraph repeated across files |
| `orphans` | `NAV001`, `NAV002` | A page no README leads to, or one many links away |
| `cost` | `COST001` | A page that takes too long to read |

```toml
[tool.docs-qa.types]
files = { "docs/ops/*.md" = "runbook" }

[tool.docs-qa.terms]
known = ["SARIF", "SSRF"]
project = ["shard map"]     # project terms to watch besides "the Capitalised Name"

[tool.docs-qa.glossary.terms]
"access key" = ["API token", "secret key"]

[tool.docs-qa.glossary]
builtin = false            # skip the built-in pairs: directory/folder, log in/sign in

[tool.docs-qa.cost]
wpm = 230
minutes = 10
```

The `reader` tool gives a page to a model that has seen nothing else and asks the questions a newcomer would. An answer counts only when the model quotes a passage that is in the page.

```bash
docs-qa reader README.md --model llama3.1
docs-qa reader README.md --model llama3.1 --question "How do I roll back?"
```

### Writing help

```bash
docs-qa --format agent                 # each finding with its exact span, why it matters, an example and what to keep
docs-qa verify old.md new.md           # what a rewrite lost: numbers, names, code, caveats
docs-qa rewrite README.md --model llama3.1          # prints a diff
docs-qa rewrite README.md --model llama3.1 --write  # applies it
docs-qa learn-voice docs/              # measure prose that people wrote
docs-qa --check voice                  # report pages that drift from that profile
docs-qa learn-edits                    # phrases people delete from agent drafts, from git history
```

With a voice profile, `--check voice` also replaces the generic sentence length, rhythm, hedging and nominalisation thresholds (`SLOP015` to `SLOP018`) with the house figures.

`learn-edits` counts a commit as an agent's when its message has an agent co-author or a "Generated with" line; `--agent PATTERN` changes that and `--all-edits` mines every edit.

`rewrite` sends only the paragraphs with slop findings. It keeps a change only when `verify` finds nothing lost or weakened and the findings go down.

`reader` and `rewrite` talk to an OpenAI-compatible endpoint, by default Ollama at `127.0.0.1:11434`. Set the endpoint with `--endpoint` or `DOCS_QA_MODEL_URL` and the model with `--model` or `DOCS_QA_MODEL`. A key, if needed, comes from `DOCS_QA_MODEL_KEY`. Text stays on your machine unless you pass `--allow-remote-model`, and a repository config file cannot set the endpoint.

### Trust and scores

A rule that is often wrong teaches people to ignore the gate. Label findings on your own documents and the gate reports how often each rule is right.

```bash
docs-qa label                                       # answer y or n for each finding
docs-qa precision -o .docs-qa-precision.json        # per-rule precision with a 95% interval
docs-qa --explain SLOP001                           # includes the measured precision
docs-qa --demote .docs-qa-precision.json --strict   # weak rules stop failing the build
docs-qa --scores                                    # integrity, truth, usability and style, 0 to 100
docs-qa --ratchet .docs-qa-scores.json              # fail when a file scores below its best
```

A rule is demoted only when it has at least ten labels and even the top of its interval is under 0.7.

### Code, comments and Office files

`--surfaces` applies the slop and typography rules to prose outside Markdown: docstrings, comments, error strings (Python, JavaScript, Go, Rust, Java, C#, shell and Ruby), `.mdx` files and `.docx` paragraphs. Findings come out as `SRF001` warnings at the line in the source file.

```bash
docs-qa --surfaces src/
docs-qa pr --file body.md          # the same rules on a pull request body
```

In the GitHub Action, `pr-body: "true"` checks the title and body of each pull request.

### Editors and agents

| Command | What it does |
|---|---|
| `docs-qa mcp` | MCP server with `check_text`, `check_file` and `verify` |
| `docs-qa lsp` | Language server that reports findings as you type |
| `docs-qa hook` | PostToolUse hook: sends errors in an edited Markdown file back to the coding agent |

None of the three runs repository commands or writes files.

```bash
claude mcp add docs-qa -- docs-qa mcp
```

```json
{"hooks": {"PostToolUse": [{"matcher": "Edit|Write",
  "hooks": [{"type": "command", "command": "docs-qa hook"}]}]}}
```

## Configuration

The gate reads `pyproject.toml` under `[tool.docs-qa]` (or `[tool.docs_qa]`), else `.docs-qa.toml`. Unknown keys produce `CFG001`, so a typo cannot silently switch a policy off.

```toml
[tool.docs-qa]
strict = true
exclude = ["generated", "vendor/**"]
baseline = ".docs-qa-baseline.json"

[tool.docs-qa.rules.SLOP010]
severity = "error"

[tool.docs-qa.rules.MD007]
enabled = false

[tool.docs-qa.slop]
extra = ["circle back", "low-hanging fruit"]

[tool.docs-qa.links]
ttl = 604800
allow_hosts = ["docs.internal.example"]
```

Keys:

| Key | Meaning |
|---|---|
| `exclude` | Extra path globs or directory names to skip |
| `strict` | Treat warnings as errors |
| `ignore` | Rule globs disabled everywhere (legacy 1.x key) |
| `rules.ID.severity` | `error`, `warning` or `note` |
| `rules.ID.enabled` | `false` removes the rule |
| `slop.extra` | Extra stock phrases for `SLOP001` |
| `slop.max_density` | High-confidence slop markers per 1,000 words that trigger `SLOP014` (default 8) |
| `baseline` | Default baseline file |
| `enable` | [Optional checks](#optional-features) to run every time |
| `links.ttl` | Seconds a cached external result stays valid |
| `links.allow_hosts` | Hosts exempt from the private-address guard |

Per-rule severity is an escape hatch for a repository that disagrees with a default. It is visible in review, unlike a silent edit to the tool.

## Suppressing a finding

Inline, on the line or the line above:

```markdown
A clause with an em dash. <!-- docs-qa: ignore TY001 reason="quoted source" -->
```

File level, anywhere in the file:

```markdown
<!-- docs-qa: ignore-file SLOP001 until=2027-01-01 reason="domain term in this document" -->
```

A block:

```markdown
<!-- docs-qa: disable LINK004 -->
...
<!-- docs-qa: enable LINK004 -->
```

Every directive may carry `until=YYYY-MM-DD` and `reason="..."`. An expired directive stops suppressing and produces `IG001` at its line, so a temporary exception cannot become permanent through neglect. `--check-ignores` reports directives that matched nothing (`IG002`) and file-level ignores without a reason (`IG003`).

## Adopting the gate in an existing repository

Years of documents will not be clean on day one. Record the current state and fail only new findings:

```bash
docs-qa --root . --update-baseline
docs-qa --root . --baseline .docs-qa-baseline.json
```

A baseline stores a fingerprint per finding: rule, path and message. It never hides a different problem on the same line. Entries that stop matching are reported as `BASE001`, so the baseline shrinks as the documents improve. Refresh it after reviewing what changed; a blind update turns a baseline into a blindfold.

## Agent skill

`skills/docs-qa/SKILL.md` teaches Claude Code, Cursor, Codex and similar agents when to run the gate, how to read a finding, which fixes are safe, and which claims the rules do not support. Point an agent at that file instead of pasting the whole README into its context.

## Speed and changed files

Files are checked in parallel with `-j` (or `--jobs`): `-j 0` uses one worker per CPU, and runs of 200 files or more do this by default. The engine is deterministic regardless of worker count. On the development machine, a 2,000-file tree takes about 14 seconds serial and 3 seconds with eight workers.

`--changed` checks only Markdown files changed since a git base:

```bash
docs-qa --root . --changed
docs-qa --root . --changed --base origin/main
```

Without `--base`, the tool takes the merge base with `origin/main`, `origin/master` or `HEAD~1`, in that order. It includes modified and untracked Markdown and skips deleted files. This is the mode a pull request should run.

## Commit messages and standard input

The same rules run on text that is not a file, which is how a commit message, PR body or changelog entry gets checked before it ships:

```bash
printf '%s' "$MESSAGE" | docs-qa --root . --stdin --errors-only
git log -1 --pretty=%B | docs-qa --root . --stdin --errors-only
```

`--stdin` reports only; it cannot edit standard input, so the fix flags are refused. Local link checks are skipped because there is no file to resolve them from.

## Outputs and CI

```bash
docs-qa --root . --format json
docs-qa --root . --format sarif -o docs-qa.sarif
docs-qa --root . --format github
docs-qa --root . --statistics
```

| Format | Use |
|---|---|
| `text` | A terminal, a pre-commit hook or a log |
| `json` | Scripts and dashboards, with a summary and one object per finding |
| `sarif` | GitHub code scanning and other SARIF consumers, with rule metadata and fingerprints |
| `github` | Workflow annotations (`::error file=...,line=...`) |
| `junit` | JUnit XML for GitLab, Azure Pipelines and other CI runners |
| `agent` | JSON for a coding agent: the line, why it fails and which facts to keep |

Machine formats write the report to stdout and the summary to stderr, so piping into a parser is safe.

A workflow step:

```yaml
- name: docs-qa
  run: python3 docs_qa.py --root . --format sarif -o docs-qa.sarif
- uses: github/codeql-action/upload-sarif@v3
  if: always()
  with:
    sarif_file: docs-qa.sarif
```

A pre-commit hook:

```yaml
repos:
  - repo: local
    hooks:
      - id: docs-qa
        name: docs-qa
        entry: docs-qa --root . --errors-only
        language: system
        types: [markdown]
        pass_filenames: false
```
The repository also ships the same hook, so a consumer can point at it directly, and a composite GitHub Action at `action.yml`:

```yaml
- uses: nyimbi/doc-qa@v2.10.0
  with:
    root: .
    format: github
    jobs: "0"
```

## External links

Off by default: a gate that needs the network fails for the wrong reason.

```bash
docs-qa --root . --links --timeout 10 --max-links 300
```

The checker follows redirects, caches results in `.docs-qa-cache.json` for a week (`--refresh` ignores the cache), allows at most eight connections and a configurable delay per host. `404` and `410` are errors. `401`, `403`, `429`, network failures and redirects into private space are warnings.

Requests are guarded against server-side request forgery. Only `http` and `https` are allowed. `localhost`, `.local`, loopback, private, link-local (`169.254.169.254`), multicast and reserved addresses are refused, both on the literal host and on every resolved address, and re-checked on every redirect. `allow_hosts` is the explicit exception for a host you own.

## Safe fixes

```bash
docs-qa --root . --fix --diff
docs-qa --root . --fix
```

`--fix` handles only changes that cannot alter meaning:

- invisible characters, non-breaking and thin spaces
- trailing whitespace, while keeping two-space hard breaks
- curly quotes to straight quotes
- a missing final newline and runs of blank lines
- filler phrases, with a small replacement table
- a small set of stock phrases, such as `serves as` to `is`
- lines that are only a chatbot artifact

Code fences, inline code and front matter are never rewritten. Anything that needs judgement stays a finding and fails the gate until a person rewrites it.

## How it works

```mermaid
flowchart LR
  A[Collect files] --> B[Parse each document]
  B --> C[Run the rule registry]
  C --> D[Apply config severities]
  D --> E[Apply ignores]
  E --> F[Apply baseline]
  F --> G[Render]
```

The parser builds one document object per file: lines, a mask marking code, front matter and HTML blocks, headings with anchors, tables with column widths, links with line and column, reference definitions and anchors. Rules read that object; none of them rescans the file.

The parser covers the CommonMark constructs a documentation gate needs: ATX and setext headings, explicit `{#id}` anchors, fenced and indented code, blockquote fences, front matter, tables, inline and reference links, autolinks, inline HTML, comments and HTML blocks. It is not a full CommonMark implementation and does not try to judge rendering. Two documents can pass and still look wrong; only a reader sees that.

## Proving the gate works

```bash
docs-qa --canary
```

Every rule has a canary document that must trigger it, and a clean document that must produce nothing. A rule that stops firing fails the canary. A gate that has never been seen to fail proves nothing.

The unit tests live in [tests/test_docs_qa.py](tests/test_docs_qa.py):

```bash
python3 -m unittest discover -s tests -v
```

`--canary` also plants a defect for every optional rule. The suite covers the parser, each rule family, configuration, ignore expiry and blocks, baselines, all output formats, fixes, SSRF refusal, parallel determinism, changed-files mode and exit codes. A seeded fuzz test runs 120 generated documents through parse, check and fix, and asserts that fixes are idempotent. When `markdown-it-py` is installed, a differential test compares heading structure with a CommonMark implementation.

## Adding a rule

1. Write a function that takes the document and the context and returns findings.
2. Register it with `@rule("XX000", "error", "summary", canary="a document that triggers it")`.
3. Run `docs-qa --canary`; the new rule is included automatically and must fire.
4. Add a unit test for the behaviour the canary cannot express.
5. Add the rule to the table above by running `docs-qa --list-rules`.
6. Update [CHANGELOG.md](CHANGELOG.md).

Rules keep their ids forever. A rule that changes meaning gets a new id, so existing ignores stay honest.

## Design decisions and limits

| Decision | Reason | Cost |
|---|---|---|
| Extras are opt-in | A default run stays fast and behaves as before | You have to know a check exists to turn it on |
| Standard library only | Runs anywhere, including a locked-down CI image | No CommonMark library and no rich terminal output |
| Parsed documents | Line numbers and structure that regex cannot provide | A parser to maintain |
| Phrase-based slop | Predictable and explainable | Misses a well-disguised tell; some words need context |
| Slop as errors for unambiguous tells | The request is that documents ship without them | A repository with older prose needs fixes, ignores or config |
| External checks opt-in | A build should not fail because a site is down | Link rot is only caught when the flag is used |
| Baseline support | Adoption is possible in a large repository | A baseline can hide old problems if it is never reviewed |
| No cache for parsing | A Markdown file is cheap to read | Large trees cost more time |
| Checked types | The parser, the rule registry and the fixes are edited often, and a type error is cheaper to see before a run than after | Annotations to keep in step with the code; the checker is a development tool, not a dependency |

The gate does not judge whether a document is true, well argued or well designed. It removes the mechanical reasons a reader would stop trusting it.

## Migrating from 1.x

- Rule ids are unchanged, so existing ignores keep working.
- Text output is unchanged: `path:line: severity RULE message`.
- `.docs-qa.toml` still works; `pyproject.toml` is also read, and the legacy `exclude`, `ignore` and `strict` keys still apply.
- Slop is stricter: unambiguous tells are errors. Repositories that relied on warnings should fix the text, record an ignore with a reason, or lower the rule's severity.
- Default excludes gained agent and tool directories, so generated logs do not fail a documentation gate.
- The script is now a package module with a console entry point. The single-file invocation still works.

## Development

Requirements: Python 3.11 or newer. No third-party packages.

```bash
python3 -m unittest discover -s tests -v
python3 docs_qa.py --canary
python3 docs_qa.py --root . --strict
uvx pyrefly check
```

`pyrefly.toml` asks for the strict preset over the whole repository, tests included; the check reports nothing. The checker is a development tool. The package still installs with no dependencies.

CI runs the suite, the canary, the gate on this repository and the site check on Python 3.11, 3.12 and 3.13, then `pyrefly check` on 3.13.

Before a release:

1. Update the version in `pyproject.toml` and `VERSION`, then tag the release.
2. Add a [CHANGELOG.md](CHANGELOG.md) entry.
3. Run the four commands above on Python 3.11, 3.12 and 3.13.
4. Build and install the wheel in a clean environment, then run `docs-qa --version`.

The source is tab-indented, matching the house Python style. The tool itself has no runtime configuration beyond the command line and the repository config file.

## History

See [CHANGELOG.md](CHANGELOG.md) for the 2.0.0 rewrite and the 1.x rule set.

## License

MIT. See [LICENSE](LICENSE).
