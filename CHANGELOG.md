# Changelog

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
