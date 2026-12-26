# Draw on request

Pictures are for people. Nothing here draws on its own: this station runs only when the person
asks for a picture, from ps-start or ps-craft, at any step. The chip in the features round
(`references/illustration-need.md`) is a separate path and stays as it is.

## What the person says

| They say | The picture is of |
| --- | --- |
| "draw FEAT-004", "diagram the refund flow of FEAT-004" | one feature |
| "draw AC-004-2 and AC-004-3" | those criteria, kept with their feature |
| "draw the refunds group", "draw milestone m1" | features together (feature map, gantt, timeline, dependency) |
| "draw IDEA-refunds", "sketch the idea" | an idea brief, before any feature exists |
| "draw the project", "draw who hands off to whom" | the project, no single feature |
| "draw how refunds work", any other words | `_shared/scripts/graph.py find "<words>"`: one hit is that item; several are listed, never picked; none is a project picture |
| "… as a sequence", "… in Ink" | the type or style they named, this once |

Words that start it: draw, diagram, illustrate, picture of, sketch, visualise.

## Steps

1. **Target.** `scripts/draw_request.py target <ref>… --cwd <project>`. It prints what the
   picture is of, the base file name, the pictures a feature already has, and `save`.
2. **Type.** The type they named; else `references/type-picker.md` by the question the picture
   answers. Finish "After this picture the reader knows that …" with them: it becomes the title.
   No sentence: ask what they want to see, one question with options. The chip's verdict does
   not stop a requested picture.
3. **Style.** The style they named, once (`--style`); else the saved `diagrams.style`. The
   project's first picture follows `references/style.md`, Who chooses.
4. **Draw.** Write the JSON from the feature text, citations only (`spec_ids`); add no fact the
   text does not hold. Render into the working folder, named `<base>.<type>`:
   `scripts/render_diagram.py .metadata/run/draw/<base>.<type>.json .metadata/run/draw/<base>.<type>.svg`.
   Exit 4: shorten or split, render again. Exit 3 (one actor, fewer than five items): say a
   paragraph says it better and offer the paragraph or a wider picture (the group, the flow
   around it); never invent actors to pass.
5. **Check and show.** `scripts/check_borders.py` and `scripts/check_offline.py` on the SVG, then
   give the person its path.
6. **Keep it,** by `save`:

| `save` | Do |
| --- | --- |
| `embed` (a draft or in-review feature) | `draw_request.py save <svg> --alt "<what it shows, AC ids>"`: kept in `diagrams/` and shown in the feature at once, as the chip does |
| `change` (an accepted feature, not done on the tracker) | `save` keeps it in `diagrams/`; ask whether to show it in the feature. Yes: `record.py change --of FEAT-NNN`, then `embed_diagram.py … --change CR-NNN`, and the owner accepts again |
| `beside` (done on the tracker) | `save` keeps it in `diagrams/`; it is never shown in the feature |
| `ask` (criteria aside: a group, a milestone, an idea, the project) | ask once: keep it in `diagrams/` (recommended), keep it at a path they name (`--to <path>`), or don't keep it |

"Don't keep it" runs nothing: the picture stays in `.metadata/run/draw/`, which is git-ignored
and never read. A path outside the project folder is written only when the person names it. A
feature holds two pictures at most: for a third, ask which one it replaces (`save` refuses
until one is removed). A picture that cites two features or more is no feature's own
(`references/illustration-need.md`, Chip).

`save` puts a PNG beside the SVG and prints both: give the person both files. When `png` is null,
pass its `note` on in your own words; the SVG is saved all the same. A picture nobody kept gets no
PNG. A requested picture is never a gate: it holds no accept, no tasks and no publish.
