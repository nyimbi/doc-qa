# Reader test

docs-qa finds markers. A reader finds meaning, or the lack of it. This is the check to run after the mechanical profile.

## Run the profile

```bash
docs-qa --root . --slop-review docs/guide.md
docs-qa --root . --slop-review --review-limit 8
```

For each document it prints the paragraph count, words, marker density per 1,000 words, sentence mean and variation, hedging and nominalisation density, then the five densest paragraphs with their line numbers and markers. It ends with the questions below. The profile is text only; it is a reading aid, not a gate.

## The five questions

1. **Summarise each paragraph in one sentence.** If the sentence restates the heading, the previous paragraph or the obvious, cut the paragraph. A document that survives this pass has structure rather than length.
2. **For every claim, name the evidence behind it.** A number, a date, a name, an example, a linked source, a test result or a decision. If there is none, the claim is decoration and should become a question or leave.
3. **Ask what it would cost the writer to be wrong.** A paragraph that would cost nothing to be wrong about is filler, however fluent. Specific, checkable claims are the ones that matter.
4. **Find the hard part.** Every real subject has one: the trade-off, the failure mode, the measurement that is hard to take. Equal depth everywhere usually means the hard part was never found.
5. **Read it aloud.** Uniform rhythm, over-explanation, repeated sentence openings and the same three adjectives are audible before they are measurable.

## Reading the profile

- **Density** counts high-confidence markers per 1,000 words. Zero means no listed marker, not good writing. The research explains why: markers are a subset of style, and style is a subset of slop.
- **Soft markers** are context-dependent words. They are shown because a reader can judge them; they do not raise density.
- **Sentence CV** is the coefficient of variation of sentence length. A very low value over many sentences is one signal of assembled prose; a high value is not proof of a person.
- **Hedges and nominalisations** are counts, not verdicts. Technical writing hedges for good reasons and uses nouns for good reasons.
- **A paragraph with density zero** is worth reading closely. It is where the gate is blind.

## When a paragraph passes

A paragraph is ready when it names what it is about, carries at least one checkable specific, and would cost the writer something if it were wrong. A document is ready when a reader can say what changed in their understanding after reading it.

## Record the outcome

In the review or pull request, record the line, the question that failed, and the action taken: cut, add evidence, split, or keep with a reason. A review that says "reader test: fine" without a line and a reason is not a review.

## What this does not cover

- Non-English prose; the marker lists are English.
- Whether a cited source actually supports the sentence. Link checks prove the link opens, not that it says what the sentence claims.
- Statistical watermarks. They are invisible to the profile and cannot be detected without a key.
- Taste. The five questions test substance, not whether the writing is worth reading for pleasure.
