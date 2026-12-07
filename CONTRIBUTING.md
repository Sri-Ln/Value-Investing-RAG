# Contributing

There are five of us and no fixed roles: pick up whatever issue is free. Work is tracked in [GitHub issues](https://github.com/Sri-Ln/Value-Investing-RAG/issues).

## Picking an issue

1. Pick an open issue without the `blocked` label. A blocked issue starts with `Depends on #N`. It's ready once those issues are closed.
2. Assign yourself before you start, so nobody else picks up the same work. If you stop working on it, unassign yourself.
3. Labels tell you the area: `phase:setup`, `phase:rag`, `phase:fundamentals`, `phase:ui`, `phase:demo`. The `enhancement` label marks stretch goals. Only work on these after both tabs work end to end.

## Branches and PRs

- Use one issue per branch. Branch from `master` and name the branch after the issue: `feature/<short-name>` for new work (e.g. `feature/groq-chain`), `fix/<short-name>` for bug fixes.
- Don't push directly to `master`. Open a PR, and merge it after a quick look from one teammate.
- Put `Closes #N` in the PR description so the issue closes on merge.
- Keep PRs small and merge often.
- When your PR closes an issue, remove the `blocked` label from any issue that depended on it.

## Before opening a PR

Run these from the repo root (as separate commands, so they work in every shell):

```bash
pytest
ruff check .
ruff format .
```

For fundamentals PRs, also run the smoke test. It must print all 14 ratios for every ticker (N/A is fine).

```bash
python -m src.fundamentals.ratios AAPL MSFT KO JPM
```

## Ground rules

- Keep changes within your issue's scope. Don't refactor code outside it. If something else needs changing, open an issue for it.
- Don't change the interfaces (`answer()`, `get_statements()`, `compute_ratios()`) without telling the team first.
- `data/qa_pairs.csv` is shared. You can append rows, but don't reorder or delete existing ones. Fixing typos in existing rows is fine in a reviewed PR. The loader never modifies Q&A text.
- No `import streamlit` in `src/rag` or `src/fundamentals`.
- Never commit API keys. `.env` and `.streamlit/secrets.toml` are gitignored.

If your PR changes a design decision (repo layout, interfaces, ratio rules, loader rules), say so in the PR description so the team knows.
