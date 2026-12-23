# Ready for a human review

A feature needs Goal and Acceptance criteria; any other section appears only when it has real
content, and an absent one passes its check. No section is written as None.
`review.py` writes the checklist to `review/FEAT-NNN/dor.md` and refuses the accept
while a check fails. Before asking for review, check:

- Goal names a contextual actor, capability and benefit. A business objective (`bo:`) is
  checked at publish (lint L-005), not at review.
- At least two ACs with concrete G/W/T examples. Every rule branch, error row and boundary
  input is covered. Withdrawn IDs stay tombstoned. A catalogue import is sized by
  `compile_feature.py split` (3–7 criteria, one actor, one screen).
- Rules carry key numbers, and a worked example or a criterion that names them. NFRs state a
  condition and a method.
- UI names its states; a feature with no UI has no UI/UX section. Every supplied mockup, Figma link,
  screenshot or diagram is in `assets:` and in the UI/UX Visuals list.
- Dependencies are real IDs. Cross-scope IDs are qualified.
- No open question, so no Open questions section: rule in `stop-and-ask.md`.
- The `summary:` line, when present, holds no second copy of the criteria.
- Review lint passes.

Only ps-craft records approval: the owner's accept (`signoff: optional`) or, under
`signoff: required`, a sign-off with role, name, date, evidence URL and the exact draft hash.
A complete draft can still be unapproved. An approval of different content never carries
over because the FEAT ID stayed the same.

`draft_hash` lives in front matter and is excluded from the hash. Never hide behaviour, rules
or readiness decisions outside the hashed feature body.
