# AI watermarking and removal: a GitHub survey

| Field | Value |
|---|---|
| Survey date | 2026-12-22 |
| Method | GitHub repository search for watermark removal, Unicode watermarking, watermark stealing and invisible-character cleaners; READMEs read for the eight repositories below |
| Scope | Text and file provenance marks; image inpainting and visible logo removal are out of scope |
| Status | Survey, not an independent test. Star counts and vendor claims are not evidence |

## Four kinds of mark

| Kind | What carries it | Removal |
|---|---|---|
| Statistical token watermark | A keyed bias in token choice, such as a green list (Kirchenbauer) or SynthID-Text | Rewriting or token substitution; can be attacked with a model that estimates the bias |
| Unicode carrier | Zero-width characters, tag characters, bidi controls, exotic spaces, variation selectors | Deterministic enumeration and deletion, with emoji exceptions |
| Metadata and provenance | C2PA manifests, EXIF, XMP, document properties, container boxes | Container-level stripping or a verifier that ignores the manifest |
| Visible mark | A logo, caption or overlay | Inpainting or cropping; not a text problem |

The tools below mostly address the middle two. A few attempt the first with a rewrite.

## Repositories

| Repository | Stars | Licence | Layer | Technique | Assessment |
|---|---:|---|---|---|---|
| [Ackites/hidden-word](https://github.com/Ackites/hidden-word) | 758 | MIT | Embedding | Unicode-based invisible watermark and metadata in text | Shows the carrier technique from the other side; useful for tests |
| [guillaumemeyer/watermarks-remover](https://github.com/guillaumemeyer/watermarks-remover) | 31k | MIT | Carriers, files, rewrite | Deterministic Unicode and container stripping; statistical marks go through an agent rewrite hook | The deterministic layers are inspectable; the rewrite layer is best effort and unverified |
| [haidrrrry/claude-watermark-remover](https://github.com/haidrrrry/claude-watermark-remover) | 73 | NOASSERTION | Carriers, files, rewrite | Strips invisible Unicode, C2PA, EXIF and generator tags; rewrite for token marks | "Claude watermark" in practice means carriers and metadata, not a keyed statistical mark |
| [PyModel/watermark-remover](https://github.com/PyModel/watermark-remover) | 43 | MIT | Carriers, files, optional models | Zero-dependency core; audits what it removed; model and inpainting behind extras | The most honest labelling of deterministic against best-effort results |
| [sagarithm/cleanart](https://github.com/sagarithm/cleanart) | 20 | MIT | Files, images | Browser-side container stripping plus image DSP; claims SynthID cleaning | Metadata removal is plausible; a statistical image watermark is not reliably removed by a pixel filter |
| [plll4zzx/CharacterRemoval4WM](https://github.com/plll4zzx/CharacterRemoval4WM) | 10 | MIT | Statistical | Character-level perturbations and guided attacks against KGW-style watermarks (NDSS 2026) | Research code with models and detectors; not a local scrub |
| [eth-sri/watermark-stealing](https://github.com/eth-sri/watermark-stealing) | 30 | MIT | Statistical | Black-box querying, learning the watermark, then scrubbing or spoofing (ICML 2024) | The strongest published removal route; needs access to a watermarked model and compute |
| [javimezba/LLM-Watermark-Removal](https://github.com/javimezba/LLM-Watermark-Removal) | 0 | MIT | Statistical | BERT word substitutions on about 12% of words, with a semantic similarity floor | Small hackathon project; reports attacks on KGW, Unigram and SIR; no independent replication |
| [cpeoples/ai-watermark-detector](https://github.com/cpeoples/ai-watermark-detector) | 14 | MIT | Detection | C2PA inspection plus keyed checks for SynthID, KGW, Gumbel, Unigram and SWEET; an image heuristic | Useful map of schemes; text verification needs the key, and no verifier is shipped for arbitrary documents |
| [AI45Lab/UniMark](https://github.com/AI45Lab/UniMark) | 22 | none | Multimodal | Embedding and detection for text, image, audio and video | Research toolkit; no text-document provenance path for this gate |
| [Rinne414/SynthID-detector](https://github.com/Rinne414/SynthID-detector) | 18 | MIT | Image detection | CLIP probe plus a noise-residual matcher | Model-based image detector; not a text rule |
| [D-Ogi/WatermarkRemover-AI](https://github.com/D-Ogi/WatermarkRemover-AI) | 2.2k | MIT | Visible | Florence-2 boxes plus LaMA inpainting for image and video overlays | Out of scope for Markdown; visible marks are not text |
| [bchewy/chewremover](https://github.com/bchewy/chewremover) | 2 | MIT | Visible | Local LaMA inpainting of generator badges | Out of scope |

Two observations cut through the marketing.

First, most repositories that name Claude, Gemini or Copilot are stripping **carriers and metadata**, not a keyed model watermark. That is useful hygiene and it is deterministic, but it is not proof that a statistical mark was removed.

Second, every statistical removal route changes the text. Character perturbations, paraphrase, word substitution and green-list scrubbing all trade watermark strength against meaning or fluency. None can promise removal without the model or the key.

## Techniques worth knowing

### Statistical marks

- **Paraphrase.** DIPPER-style rewriting changes enough tokens to drop detection sharply; the original paper reports watermark detection falling from 100% to 57.2% and DetectGPT from 70.3% to 4.6% at a 1% false-positive rate.
- **Targeted substitution.** Replace a minority of words with context-aware alternatives while keeping embeddings close, as the BERT-substitution project does. It breaks green-list continuity and changes token identities.
- **Character perturbation.** Insert, delete or swap characters to disturb token-level statistics while preserving readability, the NDSS 2026 line.
- **Green-list stealing and scrubbing.** Query the watermarked model, estimate its green lists, then steer away from them. The ICML 2024 code shows scrubbing success above 80% in the authors' setting.
- **Smoothing.** Exploit model confidence to wash out the signal, a non-paraphrase attack reported in 2024.

### Unicode carriers

- Enumerate Unicode default-ignorable and format characters: zero-width space, non-joiner, joiner, word joiner, soft hyphen, byte-order mark, bidi controls, tag characters, variation selectors, Mongolian vowel separator, interlinear annotation controls, and exotic spaces.
- Strip them, but keep the zero-width joiner and the emoji variation selector inside emoji sequences. Removing those changes what a reader sees.
- `hidden-word` shows how the same characters embed a payload: every carrier that can hide a copyright mark can hide a model's mark.

### Metadata and provenance

- C2PA manifests, EXIF, XMP, document properties and container boxes are separate from the text. `c2patool`, `exiftool`, `mat2` and the container logic in the repositories above remove them.
- Removal destroys evidence. Verification needs the manifest and a trust list; absence proves nothing about authorship.
- A Markdown gate sees none of this unless it opens linked assets.

## What this survey changed in docs-qa

Adopted:

- The complete format-control carrier set: combining grapheme joiner, interlinear annotation controls, shorthand format controls, musical symbol controls, plus more space variants.
- The Unicode UTS #39 confusables table, generated from Unicode 18.0.0 into `confusables.py`, for mixed-script words and lookalike link text.
- Linked-asset provenance detection under `--assets`: C2PA markers, EXIF and XMP in images and PDFs. Detection only, no binary editing.

Not adopted, with reasons:

- Keyed statistical verification: needs the vendor key, the tokenizer and the scheme parameters. Without them a verifier would be theatre.
- Agent or model rewriting: changes the text and cannot prove removal; kept outside the gate.
- Container stripping for DOCX, PDF, images and video: a Markdown gate is the wrong place to rewrite binary formats.
- Visible mark inpainting: not a text problem.

## Scope decision

The watermark scope is fixed for the 2.x line. This table is the contract.

| Layer | In scope | Behaviour |
|---|---|---|
| Unicode carriers in Markdown | Yes | Report and strip, with emoji exceptions |
| Tool metadata in text | Yes | Report; strip only with `--strip-metadata` |
| Confusables and lookalike link text | Yes | Report, never rewrite |
| Metadata in linked local images and PDFs | Detect only | `--assets` reports C2PA, EXIF and XMP; binaries are never edited |
| C2PA verification and trust chains | No | Needs a verifier and certificates |
| Binary metadata stripping | No | Belongs in a container tool, not a Markdown gate |
| Statistical text watermarks | No | No key, no model, no claim |
| Image, audio and video watermarks | No | Different media and different tools |
| Visible marks and inpainting | No | Not a text problem |

The reasons are technical, not stylistic. A keyed statistical scheme cannot be verified without the key, tokenizer and parameters. A manifest cannot be verified without trust anchors. Binary stripping can destroy evidence and belongs to a tool that understands the container. A Markdown gate that claimed any of these would be lying.

Re-open only on a concrete change: a named scheme with a public keyed verifier and tokenizer, a C2PA verifier with a trust store the repository wants to use, or a decision to become a multi-format tool. None of those is in the 2.x plan.

## What docs-qa does

- Reports and strips Unicode carriers (`TY006`, `TY010`, `TY011`, `TY012`) and preserves emoji sequences.
- Reports tool metadata in front matter and comments (`META001`, `META002`) and strips it only with `--strip-metadata`.
- Uses the Unicode UTS #39 confusables table to report mixed-script words and lookalike link text (`XSCRIPT001`, `XSCRIPT002`).
- Refuses statistical watermark detection and removal. It has no key and does not send text to a model. The removal path is a rewrite outside the gate, followed by a docs-qa run to see whether slop markers returned.

## Deliberately deferred

- Asset signature verification.
- DOCX, PDF and HTML container stripping.
- A rewrite adapter that claims statistical removal.

Each is a separate tool or a separate decision, not a missing feature of this gate.
