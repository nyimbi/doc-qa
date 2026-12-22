# AI slop and watermarks: synthesis

| Field | Value |
|---|---|
| Topic | Finding and removing AI slop in Markdown, including watermarks |
| Research dates | 2026-12-22 |
| Audit trail | [README.md](README.md) |
| Claims | `docs/research/findings.yaml`, F-SLOP-01 to F-SLOP-12 |
| Decision it informs | The slop, carrier and metadata rules docs-qa ships, and the claims it refuses |

## Executive synthesis

A documentation gate can find and remove a large, useful class of AI residue: stock vocabulary, filler, chatbot lines, invisible carrier characters, and tool metadata. It cannot establish authorship, and it cannot remove a statistical or signed watermark without rewriting the text or destroying provenance. The honest product is a style and carrier gate that says exactly that.

| Claim | Status |
|---|---|
| AI slop is a cluster of surface markers, not a single feature (F-SLOP-01) | Supported |
| Detectors misclassify human writing heavily and cannot serve as authorship verdicts (F-SLOP-02) | Supported |
| Statistical watermarks are keyed, detectable with the key, and removable by paraphrase or scrubbing (F-SLOP-03 to 06) | Supported |
| Unicode tag characters and format controls are invisible and can carry hidden data (F-SLOP-07) | Established |
| Confusables and mixed-script words should be reported, not silently normalised (F-SLOP-08) | Established |
| C2PA manifests record signed provenance; removal destroys evidence without proving authorship (F-SLOP-09) | Established |
| A local Markdown gate can strip visible carriers and tool metadata; it cannot strip statistical watermarks (F-SLOP-10 to 12) | Supported |

## Problem framing

The question is not "was this written by a model". That question is not answerable from text alone at the reliability a gate needs, and answering it wrongly harms people (F-SLOP-02, F-SLOP-11). The answerable question is narrower: does this document carry the markers that make readers distrust it, and does it carry channels that hide content from them?

Framings considered and rejected: an authorship detector (biased, evadable, needs a model); a paraphrase service (changes meaning, removes marks by accident); a provenance stripper (destroys evidence and exceeds a Markdown scanner). The chosen framing is a style and carrier gate.

## How a mark can live in text

Three mechanisms matter, and they behave differently under editing.

**Statistical watermark.** At each token, a keyed pseudo-random function of the previous token selects a green list of fraction gamma of the vocabulary. Sampling favours green tokens. For a text of T tokens with G green, the score

    z = (G - gamma T) / sqrt(T gamma (1 - gamma))

is approximately standard normal under the null hypothesis of no watermark, so a threshold on z gives a false-positive rate and longer texts are easier to identify (F-SLOP-03). The signal lives in token choice, so a rewrite that changes many tokens removes it; so does recovering the green list and steering away from it (F-SLOP-04 to 06). SynthID-Text is a production instance whose vendor reports robustness to edits (F-SLOP-10).

**Invisible carrier.** Unicode reserves code points that render as nothing: zero-width characters, bidirectional controls, tag characters, variation selectors, soft hyphens and unusual spaces. Tag characters U+E0000 to U+E007F mirror ASCII and can encode a message in visible text without changing its appearance; the standard marks them, and other format controls, as default ignorable (F-SLOP-07). Removing these changes no visible glyph, with two exceptions: the zero-width joiner and the emoji variation selector are part of emoji sequences, and removing them changes what a reader sees.

**Provenance metadata.** C2PA attaches a signed manifest to an asset: a claim, a set of assertions, and a hard binding to the bytes, verified against trust anchors (F-SLOP-09). It is evidence about an asset's history, not about who typed the words. Removing it can destroy the only provenance record and does not make the content human.

## What the evidence shows

- Detector bias: seven detectors averaged a 61.22% false-positive rate on 91 human TOEFL essays; 97.80% were flagged by at least one (F-SLOP-02).
- Paraphrase: watermark detection fell from 100% to 57.2% and DetectGPT from 70.3% to 4.6% at a 1% false-positive rate, with meaning preserved (F-SLOP-04).
- Scrubbing: black-box recovery of a watermark enabled spoofing and scrubbing above 80% average success for under $50 in the authors' tests (F-SLOP-05).
- Green-list recovery: predicting the green list above 0.8 F1 dropped detection below 10% even for paraphrase-robust schemes (F-SLOP-06).
- Removal attacks are not hypothetical; they are cheap and published.

## Contested and open

- How well watermark removal works outside the tested models, lengths and schemes is unsettled.
- C2PA adoption and verifier behaviour across platforms are unsettled; a manifest's presence is not proof of honesty, only of a signed assertion.
- Detection-independent slop measurement has no editor-judged documentation benchmark: the density default is calibrated against authorship and perceived-slop proxies, not documentation, and non-native and translated English remain untested (F-SLOP-12).
- Whether removing a watermark is legitimate depends on context (privacy, whistleblowing, fraud). The gate takes no position and removes no statistical mark.

## Implications for the gate

| Mechanism | Detection | Removal |
|---|---|---|
| Statistical watermark | Requires the key or a recovered approximation; not attempted | Rewriting, which the gate does not do |
| Unicode carrier | Deterministic, by code point, with an expanded format-control inventory | Strip, except joiners and the emoji variation selector inside emoji |
| Confusable or mixed script | Deterministic, from the UTS #39 table | Report only, including lookalike link text; normalising breaks names and code |
| Tool and asset metadata | Deterministic for text keys and comments; C2PA, EXIF and XMP markers in linked assets | Strip text metadata only on an explicit flag; assets are never edited |
| Style markers | Phrase lists, structure, density, sentence profile | Safe filler and artifact removal; opt-in neutral rewrite; the rest is a finding |

The gate reports what it can see and states what it cannot. A clean run is not a certificate of human authorship, and a marked run is not an accusation.

## Gaps and next research

- An editor-judged documentation corpus with per-marker precision and recall. The calibration decision and its re-open trigger are in `bench/RESULTS.md`.
- Non-English and translated prose; the current lists are English.
- DOCX and HTML asset metadata; images and PDFs are detected but not verified or edited.
- Verifier behaviour for C2PA in common publishing pipelines.
- Re-review when a production watermark reports a robustness change or a new removal attack is published.
