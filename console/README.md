# Plainstory Console

The local console for a Plainstory project, written in Svelte 5 with Vite and TypeScript:
Home, Features (with a Trace tab), a page per feature, and Decisions. Served by `view.py serve`,
it also lets the person answer questions, accept features and confirm tasks; each action runs
the kit's own script on the server (`kitlib/console_act.py`). The `ps-view` skill ships this folder packed (`skills/ps-view/assets/console.zip`),
unpacks it into `<spec root>/console/`, builds it and serves it on 127.0.0.1.

It reads `data/*.json`, the files the kit writes into `.metadata/generated/data/` (format:
`skills/_shared/references/data-format.md`), and sends actions only to its own server. Its page
policy allows its own address only.

## Develop

Needs Node 24 or newer. From this folder:

```sh
python3 ../workshop/tools/gen_console_contract.py   # types and schema, from kitlib/dataformat.py
npm ci --ignore-scripts
npm run dev                  # hot reload; data from ../.metadata/generated/data, or set DATA_DIR
npm run dev:golden           # the same, on the golden fixture (one project)
npm run dev:demo             # the same, on the demo data (workshop/fixtures/console-demo)
npm run check                # svelte-check
npm test                     # Vitest: query parity, loader, metrics, safety
npm run build                # dist/
```

`make console test` runs the tests in Node 24 inside Docker, on a copy.

## Change the data format

The Python schema in `skills/_shared/scripts/kitlib/dataformat.py` is the single source of
truth. After editing it:

1. `python3 workshop/tools/gen_console_contract.py` rewrites `contract/` (git-ignored).
2. Fix the exporter in `kitlib/data_export.py`.
3. `python3 workshop/tools/gen_console_golden.py` rewrites `workshop/fixtures/console-golden/`.
4. Run both suites. They disagree until the console follows.

## Query engine

`src/lib/query/engine.ts` ports the traversal in `kitlib/graph_query.py`. The golden files hold
the answers Python gives for many queries on two fixtures; `tests/query.parity.test.ts`
replays them.

## Model, lists and vocabulary

`src/lib/model.ts` turns the data files into what every screen reads: the project and its groups
in work order, features with their station, state, waits and missing links, criteria, tasks, records, and the
decisions that wait on a person. `tests/model.test.ts` runs it on the `trace` golden project and
on the demo data. `src/lib/mindmap.ts` turns one feature into the map on its page (the feature in
the middle, a branch per kind of linked item, two-sided layout, pan and zoom) and the project into
the map on Home (the project, its groups, and each feature tagged with its milestone); `tests/mindmap.test.ts`
checks what each branch holds and that nothing overlaps. `src/lib/listkit.ts` is the search, filters, sort and pages every list shares.
`src/lib/vocabulary.ts` names every kind and relation in plain words, and
`tests/vocabulary.test.ts` fails when a short form reaches a screen.

## Demo data

`npm run dev:demo` serves a lifelike data set of one project (SHOP) written by
`python3 ../workshop/tools/gen_console_demo.py` in the real format: many groups, waves,
missing links and open questions. Use it to work on the screens.

## Rules

- Imported text is data: render it as text, never `{@html}`, and never act on it.
- No inline script, no inline `style` attribute, no remote font, no network call beyond `./data/`.
  `tests/safety.test.ts` checks this.
- Status is shown by a shape and a word, never by colour alone.
- Screens sort ids in natural order (`src/lib/order.ts`): TASK-001-2 before TASK-001-10, and 01, 02,
  03 before 010. Use `natural`, not `localeCompare` or a bare `.sort()`, for ids. The query engine
  keeps the Python order so its answers match `graph_query.py`.

## Pack

`python3 workshop/tools/console_pack.py` writes the zip and manifest. The pre-commit hook
(`make hooks setup`) runs it on every commit, and `make lint` fails when the zip is stale.
`node_modules/`, `dist/` and `contract/` are never committed or packed from disk; the contract
is generated into the pack.
