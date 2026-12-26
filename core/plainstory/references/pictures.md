# Pictures: an SVG and a PNG

Draw when a picture answers a question faster than the text, or when the person asks. A few steps by one
person are a paragraph. A picture restates the feature and adds no fact.

## Pick one type

| The question | Type | Its fields and an example |
| --- | --- | --- |
| Which rule sends two cases down two paths? | flowchart | _shared/references/type-flowchart.md |
| Who does each step, and where is it handed over? | swimlane | _shared/references/type-swimlane.md |
| Who tells whom what, in which order? | sequence | _shared/references/type-sequence.md |
| Which states can one thing be in? | state | _shared/references/type-state.md |
| How does one person get through it, and where does it hurt? | journey | _shared/references/type-journey.md |
| What does the first release hold? | feature-map | _shared/references/type-feature-map.md |

The full edition draws more types. Here, take the nearest one or write the paragraph.

## Fields every type shares

`type`, `title` (a sentence that says the finding, at most 96 characters: "Finance decides; the customer
never waits for a phone call"), `actors` (one to six names) and `nodes`: each an `id` of letters, a
`label` of at most 32 characters and `spec_ids`, the criteria or rules it shows. Lines are `edges` with
`from`, `to` and a `label` of at most 48. Words are data: no colours, no positions, no markup.

`style` is one of field (the plain one), ticket, manifest, draft, ink, sketch, overprint, rail, bento
and objects. Leave it out unless the person asks; to keep a choice, add `diagrams:` with `style: NAME`
to `project.yaml`.

## Draw

1. Write the JSON from the type's example.
2. `python3 scripts/draw.py spec.json --name FEAT-001.flow --alt "what it shows (AC-001-1, AC-001-2)"`.
   It keeps the SVG, the PNG and the JSON in `diagrams/` and shows the picture in the feature. A picture
   of more than one feature takes a plain name, `--name project.map`, and no `--alt`.
3. Exit 1: shorten the words it names, or split the picture. Exit 3: write a paragraph.
4. Look at the PNG before you show it: is every line, name and number true to the text?
5. Give the person both files. The PNG goes into slides, chats and tickets; the SVG stays sharp at any
   size. When no PNG could be made here, say so in plain words. Never install a program for it.

Redraw after a change: edit the JSON in `diagrams/` and run the same command. A feature has two
pictures at most, each for its own question. One that is accepted takes a new picture only as a change
to it (`references/change.md`).

Without a project: `python3 scripts/draw.py spec.json --out picture.svg` writes both files.
