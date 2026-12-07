"""Retrieval eval: does retrieve() bring back the right Q&A rows? Owner: RAG data.

Run from the repo root:
    python -m src.rag.eval            # hit rates at k = 1, 2, 3, 5
    python -m src.rag.eval --misses   # also show what came back for each miss

Each eval question lists the row(s) that count as a correct retrieval, as
<file>:<CSV line> (header = line 1, same numbering as load_qa errors).
A question is a hit at k if any of its expected rows is in the top k.

The references are line numbers, so inserting rows into a Q&A CSV shifts them.
Check this file after any edit that adds rows anywhere but the end.
"""

import argparse
import csv

from src.rag.ingest import DATA_DIR, QA_FILES, load_qa

EVAL_FILE = DATA_DIR / "retrieval_eval.csv"
KS = (1, 2, 3, 5)


def load_eval(path=EVAL_FILE) -> list[dict]:
    """Read the eval set and resolve each expected row to its (question, answer)."""
    rows = {}
    for qa_path in QA_FILES:
        df = load_qa(qa_path)
        for i, row in df.iterrows():
            rows[f"{qa_path.name}:{i + 2}"] = (row["questions"], row["answers"])

    cases = []
    with open(path, encoding="utf-8-sig", newline="") as f:
        for line_no, rec in enumerate(csv.DictReader(f), start=2):
            refs = [r.strip() for r in rec["expected"].split(";") if r.strip()]
            unknown = [r for r in refs if r not in rows]
            if not refs or unknown:
                bad = unknown or refs
                raise ValueError(f"{path}: line {line_no}: bad expected rows {bad}")
            cases.append(
                {
                    "question": rec["question"].strip(),
                    "label": rec["label"].strip(),
                    "expected": {ref: rows[ref] for ref in refs},
                }
            )
    return cases


def run(cases: list[dict], ks=KS) -> list[dict]:
    """Retrieve max(ks) results per question and record the rank of the first hit."""
    from src.rag.retriever import retrieve

    results = []
    for case in cases:
        got = retrieve(case["question"], k=max(ks))
        wanted = set(case["expected"].values())
        rank = next(
            (i for i, r in enumerate(got, 1) if (r["question"], r["answer"]) in wanted),
            None,
        )
        results.append({**case, "retrieved": got, "rank": rank})
    return results


def report(results: list[dict], ks=KS, show_misses=False) -> None:
    n = len(results)
    print(f"{n} questions")
    for k in ks:
        hits = sum(1 for r in results if r["rank"] and r["rank"] <= k)
        print(f"  top-{k} hit rate: {hits}/{n} = {hits / n:.0%}")

    print("\nBy label (top-2):")
    for label in sorted({r["label"] for r in results}):
        group = [r for r in results if r["label"] == label]
        hits = sum(1 for r in group if r["rank"] and r["rank"] <= 2)
        print(f"  {label:<22} {hits}/{len(group)}")

    misses = [r for r in results if not r["rank"] or r["rank"] > 2]
    print(f"\nTop-2 misses: {len(misses)}")
    for r in misses:
        where = f"rank {r['rank']}" if r["rank"] else f"not in top {max(ks)}"
        print(f"  [{where}] {r['question']}")
        if show_misses:
            for i, got in enumerate(r["retrieved"][:2], 1):
                print(f"      {i}. ({got['label']}) {got['question']}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--misses", action="store_true", help="show the top 2 results for each miss"
    )
    args = parser.parse_args()
    report(run(load_eval()), show_misses=args.misses)


if __name__ == "__main__":
    main()
