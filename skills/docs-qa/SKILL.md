---
name: docs-qa
description: Run the docs-qa Markdown gate before a document, README, changelog or commit message is called done. Finds broken structure, dead links, secrets, accessibility gaps, AI slop and hidden watermark carriers, and fixes the safe ones.
---

# docs-qa

Use this skill when a Markdown document, README, changelog, research note or commit message is about to be committed, reviewed or published.

## Run it

```bash
docs-qa --root . --errors-only
docs-qa --root . --strict
docs-qa --root . --changed --base origin/main
docs-qa --root . --slop-score
```

For text that is not a file, including a commit message:

```bash
printf '%s' "$MESSAGE" | docs-qa --stdin --errors-only
```

Exit 0 means no errors. Exit 1 means findings. Exit 2 means usage or configuration. Warnings fail only with `--strict`.

## Read the findings

Each line is `path:line: severity RULE message`. The rule id is stable; `docs-qa --explain RULE` names the rule and shows its canary.

- Errors are defects: dead links, broken fences, secrets, invisible carriers, stock phrases that are unambiguous tells.
- Warnings are prompts: context-dependent words, structure that may be deliberate, unnamed code fences, bare URLs.
- Slop findings name the marker. `SLOP014` adds the document density and the worst paragraph. A clean run is not proof of human authorship.

## Fix in the right order

1. `docs-qa --root . --fix --diff` previews mechanical repairs: whitespace, quotes, carriers, filler, chatbot lines. Read the diff.
2. `docs-qa --root . --rewrite-slop --diff` previews neutral rewrites of stock words. Read the diff; this changes voice.
3. `--strip-watermarks` removes carriers only; `--strip-metadata` removes tool metadata only when asked.
4. Structural findings, density, mixed-script words and statistical watermarks are for a person. Do not delete sentences to lower a number.

## Do not

- Do not add an ignore to make a finding disappear unless the text is a quotation, a domain term, or a false positive. Put `reason=` and an `until=` date on every ignore.
- Do not update the baseline without reading what changed.
- Do not claim that removing a carrier removed a statistical watermark. It did not.
- Do not use the slop rules as an authorship detector. They measure markers, not provenance.

## Before you finish

Run the gate again on the changed files. Report the exact command and the summary line. If a finding remains, say which one and why it is accepted.
