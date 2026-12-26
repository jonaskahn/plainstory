# Visuals capability

Produces offline diagrams and illustration templates when a picture is justified, and
checks existing visuals before calling them current. Bundled inside `ps-craft`.

## Need check

Read ps-craft's references/illustration-need.md before drawing. A current illustration is
a no-op. Fewer than five items and one actor means use a paragraph; do not invent
actors to bypass the gate. No diagram creates policy or approval.

## Workflow triggers

Only ps-craft draws. Two things start a drawing:

- The chip, in the features round: run illustration_check.py and act on it. Render and embed
  when it says a picture is needed (complex behaviour, state transitions, meaningful UI
  relationships) or a picture is stale. In review, report the chip; a warning does not block the
  accept. Repair a stale picture within scope before the final hash.
- The person's request, at any step, whatever the chip says (ps-craft's
  references/draw-on-request.md and scripts/draw_request.py).

Discover, Shape and Tasks draw nothing on their own; they read a picture when one exists.
Publish (ps-ship) never draws: it checks the referenced pictures before the final dry run and
makes a missing or stale PNG twin (`diagrams/FEAT-NNN.<type>.png`) for the tracker; the docs
keep the SVG.

## Rendering

Select a type with ps-craft's references/type-picker.md and the matching
references/type-*.md entry. Run ps-craft's scripts/render_diagram.py with absolute JSON
and approved output paths. Draw .svg by default and embed it in the feature with
ps-craft's scripts/embed_diagram.py; .html is an optional companion for the exact data
table and local navigation, never the only file. Run ps-craft's scripts/check_borders.py and
scripts/check_offline.py on every artifact. Exit 4 means the drawing has faults a reader will
see: shorten or split it before embedding. Every diagram kind has two versions: the SVG the
Markdown embeds, and a PNG twin, made when the picture is kept (`embed_diagram.py`,
`draw_request.py save`), before a publish, or by `render_diagram.py png`; never for a try. No
program for it on this machine: the SVG is saved, and the person is told so. Escape external text before putting it in
HTML. Generated diagrams are offline.

How pictures look is the person's choice, saved as `diagrams.style` in project.yaml: ps-craft's
scripts/drawing_style.py recommends, previews, saves and redraws (references/style.md).
