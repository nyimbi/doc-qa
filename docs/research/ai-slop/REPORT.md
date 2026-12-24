# AI slop and watermarks

| Field | Value |
|---|---|
| Reader | A maintainer or reviewer deciding what a documentation gate may claim |
| Scope | Markdown in a repository; text carriers and statistical marks; not image or PDF forensics |
| Sources | Twelve archived sources, listed at the end and registered in `docs/research/sources.yaml` |
| Date | 2026-12-22 |

## In short

AI slop is a style that readers recognise and distrust: inflated importance, sales language, stock vocabulary, vague attribution, formulaic closings, chatbot residue, and formatting that looks assembled rather than written. A deterministic gate can find a useful subset of these markers and remove the mechanical ones. It cannot decide who wrote a document, and it cannot remove a statistical watermark or a signed provenance record without rewriting the text or destroying evidence. Those are the boundaries this research fixes.

## 1. What slop is

The term is used for low-quality, mass-produced generated content, judged by its effect on readers and on shared information rather than by a detector score (F-SLOP-12). The field guide maintained by Wikipedia editors catalogues the surface markers: claims of significance, `serves as` constructions, stock adjectives, vague sources, sections titled around challenges and outlook, emoji headings, and chatbot phrases (F-SLOP-01). No single marker is decisive. A careful human can write `crucial`; a model writes it far more often, and writes several such markers together.

That statistical view matters for a gate. A rule can say "this phrase is a stock phrase"; it cannot say "this document is slop" without a calibrated model, and no archived source supplies one for documentation. The design that follows is deliberately modest: name the marker, let a person judge the document.

## 2. Three ways a text can carry a mark

A mark can live in the content, in the characters, or beside the file.

| Channel | What carries it | Survives editing? |
|---|---|---|
| Statistical watermark | Token choices biased by a key | Weakly; a paraphrase removes much of it |
| Invisible carrier | Code points that render as nothing | Until someone strips them |
| Provenance metadata | A manifest or EXIF record attached to the file | Until someone removes or breaks it |

The three are independent. A document can carry all three, or none, and a clean file proves nothing about who wrote it.

## 3. The statistical watermark

A watermarking scheme assumes a vocabulary and a key. Before generating token t, a pseudo-random function of the key and the preceding context selects a green list G of fraction gamma of the vocabulary. The sampler favours G. A detector that knows the key counts green tokens and computes

    z = (G - gamma T) / sqrt(T gamma (1 - gamma))

where T is the number of scored tokens and G the number of green ones. Under the null model of unwatermarked text, z is approximately standard normal, so a threshold sets a false-positive rate and the test gains power with the square root of length. Kirchenbauer and co-authors describe this scheme and report detection from short spans with negligible quality loss (F-SLOP-03).

Two consequences follow. First, detection needs the key, or an approximation recovered from repeated queries. Second, the mark is in the token sequence, not in the file's bytes as a stable identifier; any process that changes many tokens can remove it.

SynthID-Text is a production scheme from Google DeepMind; its authors report that the watermark preserves text quality and can be detected after edits (F-SLOP-10). The evaluation is by the vendor, so it establishes feasibility and a claim, not independent robustness.

## 4. Invisible carriers

Unicode contains code points that most renderers draw as nothing. The Unicode Character Database marks a set as default ignorable, including format controls and tag characters; the standard says implementations should treat them as invisible unless a higher-level protocol gives them meaning (F-SLOP-07). Tag characters U+E0000 to U+E007F are a parallel ASCII space: U+E0041 corresponds to `A` and renders as nothing. A message encoded this way survives copy and paste in many pipelines and is invisible to a reader.

Other carriers:

- zero-width space, non-joiner and joiner;
- bidirectional controls, which can reorder displayed text;
- soft hyphen, word joiner and byte-order mark;
- unusual space characters, which can encode bits by choosing among visually similar widths;
- variation selectors, which normally choose a glyph presentation.

The security standard on confusables adds a related risk: characters from different scripts can look identical, and mixed-script words can hide a substitution or impersonate an identifier (F-SLOP-08). The standard's remedy is detection and restriction levels, not silent normalisation, because normalising can change a name, a quotation or a code identifier.

Two exceptions matter for removal. The zero-width joiner and the emoji variation selector are part of emoji sequences: removing them turns a family emoji into separate people, or a text-style heart into a monochrome glyph. A gate that strips "all invisible characters" without this exception damages visible content.

## 5. Provenance metadata

C2PA defines a manifest as a set of assertions about an asset, a claim that binds them, and a hard binding to the asset's bytes, signed so that a verifier can check integrity against trust anchors (F-SLOP-09). It answers questions such as "was this asset produced by a camera, edited by this tool, and signed by this organisation". It does not answer "who wrote these words", and a missing manifest does not answer it either.

Metadata has the same property in weaker form. EXIF and XMP can record a tool, a device or an edit history; removing them can be legitimate privacy work, and it also removes evidence. A Markdown gate can report metadata markers in linked images and PDFs (`--assets`), but it cannot verify a manifest or edit the binary.

## 6. Removal and what it costs

Removal methods for statistical watermarks are cheap and published. A strong paraphraser cut watermark detection from 100% to 57.2% and DetectGPT from 70.3% to 4.6% at a 1% false-positive rate while preserving meaning (F-SLOP-04). Black-box recovery of the green list enabled scrubbing and spoofing above 80% average success for under $50 (F-SLOP-05). Recovering the green list before paraphrasing dropped detection below 10% even for schemes designed to survive paraphrase (F-SLOP-06). The general lesson is in the Sadasivan analysis: detection from text alone is not reliable against an adversary who can paraphrase (F-SLOP-11).

Carrier removal is different. Deleting an invisible code point changes no visible glyph, unless it is a joiner or variation selector inside an emoji sequence. This is a safe, deterministic operation and the one a local gate can own.

Metadata removal is a policy decision. Stripping a C2PA manifest can destroy the only record of an asset's history; stripping a `generator:` line from front matter can remove a useful audit note. A gate should report these and strip only when asked.

## 7. Detection is not authorship

The strongest empirical warning is the detector bias study: seven widely used detectors averaged a 61.22% false-positive rate on 91 human TOEFL essays, and 97.80% of those essays were flagged by at least one detector (F-SLOP-02). A tool with that error profile cannot be used to accuse a writer. Even a perfect watermark test answers a narrower question: this text was produced by a model holding this key. It does not identify the person who prompted it, and its absence does not identify a human.

A documentation gate should therefore gate the document, not the author: does it contain markers a reviewer would have to remove, and does it carry hidden channels a reader cannot see. That framing is defensible, testable and useful.

## 8. What a local gate can do

| Job | Feasible | Rule or flag |
|---|---|---|
| Find stock phrases, filler, chatbot residue | Yes, as style markers | SLOP001 to SLOP010 |
| Find invisible carriers | Yes, by code point | TY006, TY010, TY011, TY012 |
| Remove carriers safely | Yes, with emoji exceptions | `--fix`, `--strip-watermarks` |
| Find structure, density and sentence-shape markers | Yes, as warnings | SLOP011 to SLOP020 |
| Report mixed-script words and lookalike links | Yes, as a warning | XSCRIPT001, XSCRIPT002 |
| Detect metadata in linked images and PDFs | Yes, markers only | `--assets` |
| Report tool metadata | Yes | META001, META002 |
| Remove tool metadata | Yes, on request | `--strip-metadata` |
| Check a commit message or other text | Yes | `--stdin` |
| Profile paragraphs for a reader | Yes | `--slop-review` |
| Detect a statistical watermark | No, without the key | Not attempted |
| Remove a statistical watermark | No, without rewriting | Not attempted |
| Verify C2PA provenance | No, in a Markdown scanner | Out of scope |
| Decide authorship | No | Refused |

## 9. What changed in docs-qa

The research became 72 rules, a set of removal modes and a set of explicit refusals.

Slop detection and removal:

- Phrase lists split into errors, warnings and context-dependent words, with quoted and code text skipped.
- `SLOP011` repeated sentence openings, `SLOP012` formulaic headings, `SLOP013` vague attribution, `SLOP014` density per 1,000 words with the worst paragraph located.
- `SLOP015` uniform sentence lengths, `SLOP016` hedging density, `SLOP017` nominalisation density, `SLOP018` long sentences, `SLOP019` repeated phrases, `SLOP020` inflating participle clauses.
- `--fix` for filler and whole chatbot sentences, `--rewrite-slop` for plain replacements of marketing words, both refusing an edit that changes code, URLs, numbers, quotes or negations, `--slop-score` for density on every document, `--slop-review` for a paragraph profile and the reader test.

Carriers and provenance:

- `TY006`, `TY010`, `TY011` and `TY012` cover zero-width characters, bidi controls, tag characters and variation selectors, with an expanded set of format controls and space variants. The fixes keep emoji joiners and the emoji variation selector inside emoji.
- `META001` and `META002` report tool metadata in front matter and comments; `--strip-metadata` removes it only when asked.
- The Unicode UTS #39 confusables table, 1,792 non-ASCII characters mapped to ASCII, drives `XSCRIPT001` for mixed-script words and `XSCRIPT002` for lookalike link text and hosts.
- `--assets` detects C2PA markers, EXIF and XMP in linked local images and PDFs. It reports and never edits binaries.
- `--stdin` runs the same prose rules on commit messages and other text.

Calibration and scope:

- `bench/fetch_slopbench.py`, `fetch_slopfinder.py` and `calibrate.py` measure the rules against the available corpora. The density default is resolved at 8, precision-first, with a named re-open trigger.
- The scope contract in `WATERMARKS.md` fixes what the gate will and will not do: it removes carriers and text metadata, detects asset metadata, and refuses statistical detection, binary rewriting, image forensics and authorship verdicts.

On professionally edited model prose the rules reach under 10% of what the writers changed, so a clean run is far from an edited document. [METHODS.md](METHODS.md) gives the measurements.

## 10. Disputes and unknowns

- The robustness of SynthID and similar schemes outside vendor evaluations is unknown.
- No benchmark measures slop-marker precision and recall on documentation, and none measures it on non-native or translated English. The lists are heuristics.
- C2PA adoption is uneven; a verifier's behaviour depends on its trust list.
- The legitimacy of watermark removal depends on context (privacy, whistleblowing, fraud), which a gate cannot judge.
- Image and PDF metadata are detected by `--assets`, but C2PA signatures were not verified and no binary was edited.

## Further reading

The nineteen archived sources are the reading list, each with two located passages:

- `src-slop-signs`, `src-slop-definition` for the style markers and the effect-based definition.
- `src-slop-kgw`, `src-slop-synthid` for statistical watermarking.
- `src-slop-dipper`, `src-slop-steal`, `src-slop-repara`, `src-slop-sadasivan` for removal and detection limits.
- `src-slop-bias` for detector error against human writers.
- `src-slop-confusables`, `src-slop-tagchars` for Unicode carriers and scripts.
- `src-slop-c2pa` for signed provenance.
- `src-slop-lamp`, `src-slop-reinhart`, `src-slop-kobak`, `src-slop-shaib`, `src-slop-slopbench` for how slop is judged and measured.
- `src-slop-antislop`, `src-slop-pasta` for removal at generation time.
