# Spec: thirty optional features

## Goal

Add thirty checks and tools to docs-qa. Each one is off until asked for. A run
without new flags or config behaves as it did in 2.8.0 and is no slower.

## Measured substrate

Measured on 2026-12-24, Apple Silicon, Python 3.11.18.

| Run | 2.8.0 | After the speed tranche |
|---|---|---|
| This repository, 11 files | 0.27 s | 0.19 s |
| 2,000 files, one process | 31.1 s | 14.4 s |
| 2,000 files, parallel | 9.0 s | 2.9 s |
| `import docs_qa` | 66 ms | 24 ms |

The speed tranche produced the same 27,991 findings as 2.8.0 on the 2,000-file
set.

## Behaviour

### Switching a feature on

- Checks: `--check NAME[,NAME]`, or `enable = [...]` in the config file.
- Tools: a first argument that names a tool, such as `docs-qa verify a b`.
  A directory with a tool's name is checked as `./name`.
- Settings for a feature live in a config table of the same name.
- A check's findings obey ignore directives, severity overrides, `ignore`,
  baselines and every output format, as core rules do.

### Trust

- A check that runs commands (`examples`, `cli`, `values`) needs `--allow-exec`.
  Named on the command line without it, the run exits 2. Enabled only by config,
  it is skipped with a CFG001 warning.
- Commands run with a time limit and a stripped environment. Where the operating
  system offers a sandbox (`sandbox-exec`, `unshare`), network is denied.
  This limits damage and is not a security boundary.
- A model endpoint comes from a flag or an environment variable, never from the
  repository. A non-loopback endpoint also needs `--allow-remote-model`.
- The MCP server, language server and hook never execute commands.

### Is it true?

| # | Check | Reports |
|---|---|---|
| 1 | `examples` | EX001: a marked block fails or prints something other than the shown output |
| 2 | `cli` | CLI001: a documented flag missing from the program's help |
| 3 | `refs` | REF001: a named path does not exist. REF002: a named function or key is not in the code |
| 4 | `values` | NUM001: a marked number differs from its command's output |
| 5 | `versions` | VER001: a version in the docs differs from the package version |
| 6 | `stale` | STALE001: a referenced file changed after the paragraph did |
| 7 | `conflicts` | CONF001: one setting given two default values |
| 8 | `quotes` | QUOTE001: a quote missing from its source. QUOTE002: checksum mismatch |
| 9 | `expiry` | TIME001: a time-bound claim without a date. TIME002: past its recheck date |
| 10 | `absolutes` | CLAIM002: an absolute claim with no evidence beside it |

### Is it useful to the reader?

| # | Check or tool | Reports |
|---|---|---|
| 11 | `types` | TYPE001: a section required for this document type is missing |
| 12 | `answer` | ANS001: purpose, install step or decision comes late |
| 13 | `terms` | TERM001: an acronym used before it is expanded |
| 14 | `glossary` | GLOSS001: a banned synonym or a second spelling of one name |
| 15 | `redundancy` | DUP001: a paragraph repeated across files, naming the copy to keep |
| 16 | `orphans` | NAV001: no path from a README. NAV002: more than three links away |
| 17 | `cost` | COST001 (note): reading time over the limit, with the sections to cut first |
| 18 | tool `reader` | A model answers reader questions from the document alone. Advisory: exit 0 |

### Does it improve the writing?

| # | Feature | Behaviour |
|---|---|---|
| 19 | `--format agent` | Each finding with its line, the reason, what a fix must preserve, an example |
| 20 | tool `verify` | Also reports synonym swaps and removed caveats |
| 21 | tool `verify old new` | Exit 1 if a rewrite lost a number, link, code span, quote or negation |
| 22 | tool `rewrite` | A model rewrites flagged paragraphs. A change is kept only if `verify` passes and findings fall |
| 23 | tool `learn-voice`, check `voice` | VOICE001: a document far from the house profile |
| 24 | tool `learn-edits` | Proposes slop phrases that people repeatedly removed in git history |

### Can people trust and adopt it?

| # | Feature | Behaviour |
|---|---|---|
| 25 | `--explain`, `--demote FILE` | Shows measured precision where labels exist. Demotes weak rules to notes |
| 26 | tools `label`, `precision` | Label findings, then compute precision per rule with a 95% interval |
| 27 | `--scores` | Integrity, truth, usability and style scores, each 0 to 100 |
| 28 | `--ratchet FILE` | Fails when a changed file's score drops |
| 29 | tools `mcp`, `lsp`, `hook` | MCP server, language server, editor hook for one written file |
| 30 | `--surfaces` | Prose rules on docstrings, comments, error strings, `.mdx` and `.docx` |

## Acceptance criteria

1. Without new flags or config, findings and exit status match 2.8.0.
2. Without new flags or config, no module from the new package is imported.
3. The speed figures above do not regress by more than 10%.
4. Every check has a fixture with a planted defect that `--canary` must catch,
   and a clean fixture on which it must stay silent.
5. Every tool has a test of its success path and its failure exit.
6. No check executes a command without `--allow-exec`; a test proves it.
7. No third-party dependency.
8. This repository passes `--strict` with 0 errors and 0 warnings.

## Non-goals

- A security sandbox. Run `--allow-exec` only on code you trust.
- Judging truth with a model in the gate. Model tools are advisory or verified.
- Precision figures that nobody measured. An unlabelled rule shows none.
- Parsing PDFs without `pdftotext`: QUOTE001 then says it cannot verify.
- Full LSP features. Diagnostics only.

## Review record

Round 1, completeness and safety:

- Added `--allow-exec`. The first draft let a config file enable example
  execution, which would let a pull request run commands in CI.
- Moved the model endpoint out of repository config for the same reason.
- Added criterion 2, so speed does not depend on measurement alone.
- Defined what happens to a directory named like a tool.

Round 2, correctness and scope:

- Narrowed idea 3 to backticked paths, `name()` calls and names with an
  underscore. Checking every backticked word would flag ordinary words.
- Narrowed idea 7 to default values of named flags and settings. Comparing
  every number across files would report unrelated counts.
- Ideas 25 and 26 show only figures computed from labels.
- Added clean fixtures to criterion 4: a check that fires on everything would
  otherwise pass the canary.

## Plan

### Files

| File | Holds |
|---|---|
| `docs_qa.py` | Flags, tool dispatch, one call into the package when a feature is on |
| `docsqa_ext/__init__.py` | Check and tool registries, `Project`, finding filter, canary |
| `docsqa_ext/execute.py` | Sandboxed command runner |
| `docsqa_ext/truth.py` | Ideas 1 to 10 |
| `docsqa_ext/reader.py` | Ideas 11 to 17 |
| `docsqa_ext/model.py` | HTTP client, ideas 18 and 22 |
| `docsqa_ext/writing.py` | Ideas 19 to 21, 23, 24 |
| `docsqa_ext/trust.py` | Ideas 25 to 28 |
| `docsqa_ext/serve.py` | Idea 29 |
| `docsqa_ext/surfaces.py` | Idea 30 |

### Interfaces

```python
Check(name, rules: dict[str, tuple[str, str]], fn: Callable[[Project], list[Finding]],
      bad: dict[str, str], good: dict[str, str], needs_exec=False)
Project(root, cfg, docs: list[Doc], options: dict)   # .table(name), .code_files(), .git(*args)
apply_checks(names, project) -> list[Finding]
TOOLS: dict[str, str]                                  # tool name -> "module:function"
```

Reused from `docs_qa`: `parse_document`, `Finding`, `parse_directives`,
`directive_suppresses`, `fix_text`, `_protected_tokens`, `_sentences`,
`visible`, `collect_files`, `load_config`, `check_doc`.

### Tranches

Each tranche adds tests first, then passes pytest, `--canary` and `--strict`
before its commit.

1. Registry, dispatch, runner, ideas 1 to 5. Tests: `tests/test_truth.py`.
2. Ideas 6 to 10.
3. Ideas 11 to 18. Tests: `tests/test_reader.py`.
4. Ideas 19 to 24. Tests: `tests/test_writing.py`.
5. Ideas 25 to 28. Tests: `tests/test_trust.py`.
6. Ideas 29 and 30. Tests: `tests/test_serve.py`.
7. README, changelog, version, packaging, site.

### Rollback

Each tranche is one commit. Reverting it removes its module; `docs_qa.py` only
names features in the registry table.

### Plan review record

Round 1: run checks in the parent process after the core pass, so worker
processes need no knowledge of them. Alias `__main__` to `docs_qa` before the
package imports it, or a script run would hold two rule registries.

Round 2: checks share one parsed document list and one identifier index, so
several checks cost one walk of the repository. Model tests use a local HTTP
server, so no test needs a model.
