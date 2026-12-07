"""The strict loader accepts our data and rejects bad files."""

import pytest

from src.rag.ingest import ALLOWED_LABELS, QA_FILES, load_qa


def test_real_data_files_pass():
    # qa_pairs.csv is append-only, so check a floor and valid labels, not an exact size
    qa = load_qa(QA_FILES[0])
    assert len(qa) >= 600
    assert set(qa["label"]) <= ALLOWED_LABELS - {"Financial Ratios"}
    assert set(load_qa(QA_FILES[1])["label"]) == {"Financial Ratios"}


def test_headers_are_normalized(tmp_path):
    f = tmp_path / "qa.csv"
    f.write_text("Questions ,ANSWERS,Labels\nWhat?,This.,Timing\n", encoding="utf-8-sig")
    assert list(load_qa(f).columns) == ["questions", "answers", "label"]


def test_unknown_label_is_rejected(tmp_path):
    f = tmp_path / "qa.csv"
    f.write_text("questions,answers,labels\nWhat?,This.,Risk Mgmt\n")
    with pytest.raises(ValueError, match="qa.csv: unknown labels -> line 2: 'Risk Mgmt'"):
        load_qa(f)


def test_empty_answer_is_rejected(tmp_path):
    f = tmp_path / "qa.csv"
    f.write_text("questions,answers,labels\nFine?,Yes.,Timing\nWhat?,,Timing\n")
    with pytest.raises(ValueError, match="qa.csv: empty values -> line 3"):
        load_qa(f)


def test_missing_column_is_rejected(tmp_path):
    f = tmp_path / "qa.csv"
    f.write_text("questions,labels\nWhat?,Timing\n")
    with pytest.raises(
        ValueError, match=r"qa.csv: line 1 \(header\): missing columns \['answers'\]"
    ):
        load_qa(f)


def test_text_is_only_stripped(tmp_path):
    f = tmp_path / "qa.csv"
    f.write_text('questions,answers,labels\n"  What is  a MOAT?  "," It\'s  wide. ",Timing\n')
    row = load_qa(f).iloc[0]
    assert row["questions"] == "What is  a MOAT?" and row["answers"] == "It's  wide."
