"""The strict loader accepts our data and rejects bad files."""
import pytest

from src.rag.ingest import QA_FILES, load_qa


def test_real_data_files_pass():
    qa = load_qa(QA_FILES[0])
    assert len(qa) == 600
    assert (qa["label"].value_counts() == 100).all()
    assert set(load_qa(QA_FILES[1])["label"]) == {"Financial Ratios"}


def test_headers_are_normalized(tmp_path):
    f = tmp_path / "qa.csv"
    f.write_text("Questions ,ANSWERS,Labels\nWhat?,This.,Timing\n", encoding="utf-8-sig")
    assert list(load_qa(f).columns) == ["questions", "answers", "label"]


def test_unknown_label_is_rejected(tmp_path):
    f = tmp_path / "qa.csv"
    f.write_text("questions,answers,labels\nWhat?,This.,Risk Mgmt\n")
    with pytest.raises(ValueError, match="row 2: 'Risk Mgmt'"):
        load_qa(f)


def test_empty_answer_is_rejected(tmp_path):
    f = tmp_path / "qa.csv"
    f.write_text("questions,answers,labels\nWhat?,,Timing\n")
    with pytest.raises(ValueError, match="empty values"):
        load_qa(f)
