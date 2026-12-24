# Model-judged findings

`model-sample.jsonl` holds 97 findings on public documentation, each marked as a real problem or a false alarm. A language model (`claude-sonnet-5-6`) judged them, and no person has checked the judgements. Treat the figures as a first screen for noisy rules, and do not quote them as measured precision.

## Source text

The `text` field quotes one line per finding from these repositories. Each line stays under its repository's licence and copyright.

| Repository | Commit | Licence |
|---|---|---|
| [encode/httpx](https://github.com/encode/httpx) | `e347fb5` | BSD-3-Clause, copyright Encode OSS Ltd |
| [BurntSushi/ripgrep](https://github.com/BurntSushi/ripgrep) | `496a9db` | MIT or Unlicense, copyright Andrew Gallant |
| [sharkdp/fd](https://github.com/sharkdp/fd) | `d5e5384` | MIT or Apache-2.0, the fd developers |
| [astral-sh/ruff](https://github.com/astral-sh/ruff) | `c43b2af` | MIT, copyright Charles Marsh and Astral Software Inc. |

## Method

The optional reader and truth checks and the core prose rules ran at commit `42bbe46`. Up to 12 findings per rule were drawn at random from the Markdown files (seed 1). Findings the model could not judge from the quoted line and its surroundings were left out, as was the title-case heading rule, where the answer depends on house style.

## Result

| Rule | Real | Judged | What the false alarms were |
|---|---|---|---|
| `SLOP007` filler phrase | 11 | 11 | none |
| `LINK006` link text | 9 | 9 | none |
| `SLOP010` stock word | 4 | 7 | technical senses such as a test "harness" |
| `GLOSS001` two names | 4 | 8 | link anchors, and words that differ in meaning |
| `DUP001` repeated text | 4 | 12 | badges and deliberate boilerplate |
| `CLAIM002` absolutes | 2 | 9 | instructions and option descriptions |
| `REF001` missing path | 1 | 7 | example file names in tutorials |
| `TIME001` undated claim | 1 | 8 | link URLs, code names, "the latest release" in procedures |
| `REF002` missing name | 0 | 4 | settings that belong to other tools |
| `TERM001` acronym | 0 | 11 | names every reader of these pages knows |
| `TERM002` project term | 0 | 11 | names of other projects and organisations |

The counts describe the code at that commit. The link URL fault and a name split across two lines were fixed afterwards.

`TERM001`, `TERM002` and `REF002` are not worth enabling on documentation like this without a `known` or `ignore` list. To make the gate stop failing on them:

```bash
docs-qa precision bench/labels/model-sample.jsonl -o precision.json
docs-qa --demote precision.json --strict
```
