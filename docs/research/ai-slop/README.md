# AI slop and watermarks: research note

| Field | Value |
|---|---|
| Topic | Finding and removing AI slop in Markdown, including watermarks that survive in text |
| Research date | 2026-12-22 |
| Decision it informs | Which slop rules, carrier checks and removals docs-qa may ship, and what it must refuse to claim |
| Status | Complete for the Markdown gate; image and PDF provenance out of scope |

## Question and framing

How can a local documentation gate find AI slop, remove the parts that can be removed without altering meaning, and deal honestly with watermarks?

Three framings were weighed:

| Framing | Why it lost or won |
|---|---|
| A detector that scores authorship | Detectors are biased and evadable (F-SLOP-02, F-SLOP-11); a gate that accuses authors would be wrong and harmful |
| A style gate with explicit markers | Chosen: findings name a marker and a rule id, and a person decides |
| A watermark remover | Chosen in part: only carriers visible in the file can be removed; statistical and signed marks cannot be removed reliably, and the tool says so |

Assumptions: Markdown files in a repository, UTF-8, visible text must keep its meaning, no model or network access for the gate, the author owns the document.

## Sub-questions

| # | Sub-question | Answer |
|---|---|---|
| 1 | What is AI slop, and is it one feature or a cluster? | A cluster of surface markers plus an effect on readers; no single lexical feature defines it (F-SLOP-01, F-SLOP-12) |
| 2 | Which markers can a deterministic rule detect? | Stock vocabulary, filler, chatbot residue, formulaic closings, formatting patterns, invisible characters, tool metadata |
| 3 | Can a detector establish authorship? | No; 61.22% average false positives on human TOEFL essays (F-SLOP-02), and paraphrase removes the signal (F-SLOP-11) |
| 4 | What is a statistical watermark and how is it detected? | A keyed bias in token choice, detected by a green-token count against a null (F-SLOP-03) |
| 5 | Can a statistical watermark be removed? | Yes, by paraphrase, scrubbing or green-list recovery; the papers report large drops in detection (F-SLOP-04, 05, 06) |
| 6 | What invisible carriers exist in text? | Tag characters, format controls, zero-width characters, bidi controls, unusual spaces; Unicode marks most as default ignorable (F-SLOP-07) |
| 7 | What are confusables and why not auto-normalise? | Visually identical code points and mixed scripts; normalising breaks names and code, so report instead (F-SLOP-08) |
| 8 | What provenance metadata exists? | C2PA signed manifests with assertions and hard bindings; verification needs trust anchors (F-SLOP-09) |
| 9 | What can a Markdown gate remove safely? | Invisible carriers, filler, chatbot lines, tool metadata on explicit request; never paraphrase or rewrite claims |
| 10 | What must it refuse to claim? | That a document is human-written, that removing a mark proves authorship, or that a clean run proves quality |

## Method

Queries were Boolean and source-led: slop definitions and style guides; watermark schemes and their detection; watermark removal and paraphrase attacks; detector bias; Unicode security and default-ignorable characters; content provenance specifications. Inclusion: primary papers, standards, or a maintained field guide; public full text; a claim that bears on a local Markdown gate. Exclusion: vendor detection products, listicles, and any source that only restates another.

The implementation search covered the existing tools in this repository (`docs_qa.py`, `text_hygiene.py`) and the rule set they already ship. A later GitHub search read open-source watermark and slop tools (`WATERMARKS.md`, `METHODS.md`). The second round, on detection and removal methods and the measurements behind 2.8.0, is in [METHODS.md](METHODS.md).

## Sources

All sources are archived under `docs/research/sources/` with two located passages and a sha256. Raw bytes and text conversions are committed too, except for arXiv papers, which stay local. The registry is `docs/research/sources.yaml`.

| Source | Kind | Grade | What it supports |
|---|---|---|---|
| `src-slop-signs` | review | n/a | Marker catalogue (F-SLOP-01) |
| `src-slop-definition` | review | n/a | Effect-based definition of slop (F-SLOP-12) |
| `src-slop-kgw` | paper | self_reported | Keyed green-list watermark (F-SLOP-03) |
| `src-slop-dipper` | paper | self_reported | Paraphrase evasion (F-SLOP-04) |
| `src-slop-steal` | paper | self_reported | Scrubbing and spoofing (F-SLOP-05) |
| `src-slop-repara` | paper | self_reported | Green-list recovery (F-SLOP-06) |
| `src-slop-bias` | paper | self_reported | Detector bias (F-SLOP-02) |
| `src-slop-sadasivan` | paper | self_reported | Detection limits (F-SLOP-11) |
| `src-slop-confusables` | regulator | n/a | Confusables and mixed scripts (F-SLOP-08) |
| `src-slop-tagchars` | regulator | n/a | Default-ignorable characters (F-SLOP-07) |
| `src-slop-synthid` | paper | self_reported, vendor | Production watermark (F-SLOP-10) |
| `src-slop-c2pa` | regulator | n/a | Signed provenance manifests (F-SLOP-09) |
| `src-slop-lamp` | paper | self_reported | Writer edits of model prose (F-SLOP-13, 14, 20) |
| `src-slop-reinhart` | paper | self_reported | Grammatical style of models (F-SLOP-15) |
| `src-slop-kobak` | paper | self_reported | Excess vocabulary (F-SLOP-16) |
| `src-slop-shaib` | paper | self_reported | Slop taxonomy and its limits (F-SLOP-17) |
| `src-slop-antislop`, `src-slop-pasta` | paper | self_reported | Generation-side removal (F-SLOP-18) |
| `src-slop-slopbench` | paper | self_reported | Surface slop as its own axis (F-SLOP-19) |

## Decisions

- Slop is enforced as style, never as an authorship verdict. Unambiguous tells are errors; context-dependent words are warnings; quoted text and code are skipped.
- Invisible carriers are errors and are removed by `--fix`: zero-width characters, bidi controls, tag characters, soft hyphens, and variation selectors that are not part of an emoji sequence.
- Emoji joiners and the emoji variation selector are preserved when they sit inside an emoji sequence, because removing them changes what the reader sees.
- Mixed-script words are reported, never rewritten. The author decides whether a name, a quotation or a code identifier is legitimate.
- Tool metadata in front matter and comments is reported. `--strip-metadata` removes it only when asked, because a repository may want to keep provenance.
- No statistical watermark detection or removal is attempted. The gate has no key, no model and no corpus, and the removal studies cited here show that even keyed schemes are removable by rewriting (F-SLOP-04 to F-SLOP-06).
- The tool states its boundary in every report: a clean run means no found markers, not human authorship.
- A second implementation pass added the sentence-structure profile, the UTS #39 confusables table, linked-asset provenance detection, `--stdin` and the calibration bench. Calibration and watermark scope are resolved in `bench/RESULTS.md` and `WATERMARKS.md`.

## Traceability

| Finding | Implementation | Evidence |
|---|---|---|
| F-SLOP-01 | `SLOP001`, `SLOP003`, `SLOP007`, `SLOP008`, `SLOP010`, density | Canary and tests |
| F-SLOP-02, F-SLOP-11 | No authorship verdict; every report states the boundary | README, report |
| F-SLOP-03 to 06 | Statistical detection and removal refused | `WATERMARKS.md` scope contract |
| F-SLOP-07 | `TY006`, `TY010`, `TY011`, `TY012`, carrier stripping | Canary and carrier tests |
| F-SLOP-08 | `XSCRIPT001`, `XSCRIPT002`, `confusables.py` | Confusable tests |
| F-SLOP-09 | `--assets` detects C2PA, EXIF and XMP; no verification | Asset test |
| F-SLOP-10 | Production watermark treated as a boundary, not a feature | `WATERMARKS.md` |
| F-SLOP-12 | Style gate framing, density and sentence profile | Research report, bench |

## Rejected options

- An ML authorship detector in the gate: biased against non-native writers (61.22% false positives), evadable, and it needs a model and network.
- Automatic paraphrasing of flagged prose: it changes meaning, removes statistical watermarks by accident, and hides the author's voice.
- Homoglyph normalisation: breaks names, quotations and code, and can silently change a document's claims.
- Stripping C2PA or EXIF from images: destroys provenance evidence and is out of scope for a Markdown scanner.
- Removing all variation selectors and joiners: breaks emoji sequences that readers see.

## Negative results

- The open-access zero-width steganography article was blocked by a bot challenge at PMC and PeerJ; the Unicode standards carry the carrier argument without it.
- The C2PA 2.5 PDF failed to parse in poppler; version 2.3 was archived instead and is used for the provenance claims.
- No archived source measures slop-marker precision and recall on documentation; the phrase lists remain heuristics, not a calibrated classifier.
- The first pass concluded that no public corpus of judged slop existed. A later search found Bench Labs SlopFinder (human votes on perceived slop, MIT), SlopBench (paired AI and human documents with false-positive controls, MIT), and Shaib et al. (expert span annotations, data not yet released). The corpora and the measurements run against them are recorded in `bench/README.md` and `bench/RESULTS.md`; the earlier conclusion is corrected there. Calibration and watermark scope were resolved on 2026-12-22 in `bench/RESULTS.md` and `WATERMARKS.md`.
- No source gives a reliable method to detect a statistical watermark without its key; the absence of detection is not recorded as evidence of anything.

## Citation discharge

- **F-SLOP-03 (Kirchenbauer et al.).** Requirement: a keyed pseudo-random green list and a null model for token counts. Discharged: the archived paper defines the scheme and the z-test. Stop: the detection result holds for the authors' models, prompts and sampling settings; it does not transfer to arbitrary text.
- **F-SLOP-04, 05, 06 (DIPPER, stealing, repara).** Requirement: black-box access to a watermarked model and a paraphraser. Discharged: the papers run those attacks and report the drops. Stop: success depends on model, scheme and text length; the numbers are not a guarantee for every watermark.
- **F-SLOP-07, 08 (Unicode).** Requirement: code points marked default ignorable and the confusable tables. Discharged: the reports define both. Stop: invisible does not always mean unsafe to remove; emoji sequences are the documented exception.
- **F-SLOP-09 (C2PA).** Requirement: a signed manifest with assertions and a hard binding. Discharged: the specification defines them. Stop: verification requires trust anchors; removal of the manifest is not evidence about authorship.

## Depth review

| Axis | Score | Why |
|---|---:|---|
| Specificity | 3 | Named schemes, numbers, versions and code point classes |
| Independence | 2 | Two standards bodies, but watermark evaluations are by their authors and one is a vendor |
| Corroboration | 3 | Each load-bearing claim has at least two sources, except SynthID |
| Contradiction | 3 | Vendor robustness claims sit against published removal attacks |
| Completeness | 2 | No benchmark of slop markers; no non-English material; images and PDFs out of scope |
| Actionability | 3 | Each finding maps to a rule, a flag or an explicit refusal |

Weakest claim: that a phrase list finds slop rather than a particular register of English. What would change it: a judged corpus of documentation with precision and recall per marker, and tests on non-native and translated prose. What was not checked: DOCX, PDF and image metadata; C2PA manifests in assets; non-English slop; commercial detectors. Repairs made: anchored extracts were rebuilt after the first pass produced page headers, and the Unicode standards were used where an open steganography paper was blocked.

## Search lanes

WebSearch for definitions and detector studies, direct fetch of arXiv PDFs, the Unicode reports, the Nature article and the C2PA specification, plus this repository's own gate and hygiene script. A later GitHub repository search covered open-source watermarking and removal tools; the eight read are in `WATERMARKS.md`, with their claims marked unverified. No paid database and no model API were used.
