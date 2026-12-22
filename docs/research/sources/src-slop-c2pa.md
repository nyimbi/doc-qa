# C2PA Technical Specification 2.3

- locator-scope: archived extract for src-slop-c2pa
- url: https://spec.c2pa.org/specifications/specifications/2.3/specs/C2PA_Specification.pdf
- fetched: 2026-12-22
- tier: T1 | kind: regulator | grade: n/a | credibility: 0.85
- sha256: ff2a76b8226ae28592deeaff90d45ca0d69f1cf0b629c9b4a4e51a8dcb9e0053
- raw: docs/research/sources/raw/src-slop-c2pa.pdf | markdown: docs/research/sources/md/src-slop-c2pa.md

## Passage 1
- locator: sentence matching 'provenance data and hard bindings'

> A property of digital content comprising a set of facts (such as the provenance data and hard bindings) that can be cryptographically verified as not having been tampered with. 2.3.11. Content binding Information that associates digital content to a specific C2PA Manifest associated with a specific asset, either as a hard binding or a soft binding.

## Passage 2
- locator: sentence matching 'free from tampering'

> a given set of provenance data is 'good' or 'bad,' merely whether the assertions included within can be validated as associated with the underlying asset, correctly formed, and free from tampering. It is important that the specification does not negatively impact content accessibility for consumers.

## Claim

C2PA records provenance as signed manifests attached to assets, so an asset can carry assertions about its origin and edits; verification needs the manifest and trust anchors, and removal is not proof of authorship.
