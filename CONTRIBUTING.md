# Contributing

Five of us, no fixed roles: pick up whatever issue is free. Work is tracked in
[GitHub issues](https://github.com/Sri-Ln/Value-Investing-RAG/issues).

## Picking an issue

1. Pick an open issue without the `blocked` label. A blocked issue starts with
   `Depends on #N`; it's ready once those issues are closed.
2. **Assign yourself before you start**, so nobody else picks up the same work.
   If you stop working on it, unassign yourself.
3. Labels tell you the area: `phase:setup`, `phase:rag`, `phase:fundamentals`, `phase:ui`,
   `phase:demo`. `enhancement` marks stretch goals: do these only after both tabs work end to end.

## Branches and PRs

- **One issue per branch**, branched from `master`, named `feature/<short-name>`
  (e.g. `feature/groq-chain`).
- No direct pushes to `master`. Open a PR and merge after a quick look from one teammate.
- **The PR description says `Closes #N`** (one line per issue) so the issue closes on merge.
- Keep PRs small and merge often.
- When your PR closes an issue, **remove the `blocked` label** from any issue that depended on it.

## Before opening a PR

```bash
pytest
ruff check . && ruff format .
python -m src.fundamentals.ratios AAPL MSFT KO JPM   # fundamentals PRs: must print all 14 ratios
```

## Ground rules

- Keep changes inside your own area. Don't refactor someone else's module.
- Don't change the interfaces (`answer()`, `get_statements()`, `compute_ratios()`) without telling
  the team first.
- `data/qa_pairs.csv` is shared: append rows, don't reorder or rewrite existing ones. Text fixes go
  into the CSV in a reviewed PR; the loader never modifies Q&A text.
- No `import streamlit` in `src/rag` or `src/fundamentals`.
- Never commit API keys. `.env` and `.streamlit/secrets.toml` are gitignored.

If your PR changes a design decision (repo layout, interfaces, ratio rules, loader rules), say so
in the PR description so the team knows.
