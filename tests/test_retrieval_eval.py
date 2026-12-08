"""The retrieval eval set is well-formed. Doesn't build the index."""

from src.rag.eval import load_eval
from src.rag.ingest import ALLOWED_LABELS, QA_FILES, load_qa


def test_eval_set_shape():
    cases = load_eval()  # raises if an expected row doesn't exist
    assert len(cases) == 22
    assert {c["label"] for c in cases} == ALLOWED_LABELS


def test_eval_questions_are_reworded():
    dataset = {q.lower() for f in QA_FILES for q in load_qa(f)["questions"]}
    assert not [c["question"] for c in load_eval() if c["question"].lower() in dataset]
