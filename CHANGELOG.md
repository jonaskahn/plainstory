# Changelog

## 0.1.0

- `ps-start` finds or creates the project folder and routes to the next step; milestones are
  taken from your plan when you have one, otherwise suggested and confirmed.
- `ps-craft` turns notes, docs and tickets into features with acceptance criteria, their tasks,
  questions, decisions, change requests and diagrams; technical concerns are explained in plain
  words and settled as a decision or parked as an open question.
- `ps-ship` publishes accepted work to Jira, GitHub or GitLab after a dry run and a fresh yes,
  with PNG twins of the diagrams, and pulls task statuses back only when asked, saving each new
  status mapping in `project.yaml`.
- `ps-view` opens a local console: Home, Features with a Trace tab, each Feature and Decisions,
  with person-run actions checked by the kit's scripts.
- Changes after publish: edited in place while the tracker item is not done; a proposed change
  request, linked both ways, once it is.
- Everything is plain Markdown in one folder per project; slash-command wrappers including
  `/ps-continue`; script installers for macOS, Linux and Windows.
