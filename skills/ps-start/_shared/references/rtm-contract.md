# RTM contract

The traceability matrix has one owner per column. The trace capability owns rows.
Enforced in kitlib/rtm.py.

## RTM columns

| Column | Owner |
| --- | --- |
| BO | ps-craft |
| BR/NFR | ps-craft |
| Feature draft | ps-craft |
| Tracker | ps-ship |
| Tracker status | ps-ship |
| Sign-off | ps-craft |
| Drift | ps-ship |

`_shared/scripts/trace.py set <id> --column <name> --as <skill>` refuses a column the skill does
not own (exit 4). The trace capability creates rows (`rebuild`). Every other skill updates only
its own columns through it.

## Registry columns

The ID registry holds external keys: `Kind`, `Tracker key`, `Confluence id`, `Label`,
`Entity property`, `Last published draft hash`, `Last snapshot`, `State`, and for
reserved items that have no file yet `Title`, `Aliases` (legacy IDs, `|` separated) and
`Source ref` (the remote page or tracker key an imported snapshot came from).
`Tracker key` and `Confluence id` mean "published as"; an import never writes them.

| Writer | May set |
| --- | --- |
| trace capability | Kind |
| ps-craft | Kind, State, Title, Aliases, Last snapshot, Source ref |
| ps-ship | Tracker key, Confluence id, Label, Entity property, Last published draft hash, Last snapshot, State |

## Qualified references

Use `SCOPE:FEAT-NNN` across projects. The matrix resolves against the selected scope; an
unqualified reference to another scope reads as an orphan.
