"""The lenient loader accepts our data, skips bad rows, and rejects broken files."""

import warnings

import pytest

from src.rag.ingest import ALLOWED_LABELS, QA_FILES, load_qa


def test_real_data_files_pass():
    # qa_pairs.csv is append-only, so check a floor and valid labels, not an exact size.
    # Warnings are errors here: the app skips bad rows, but our own data must have none.
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        qa = load_qa(QA_FILES[0])
        ratio = load_qa(QA_FILES[1])
    assert len(qa) >= 600
    assert set(qa["label"]) <= ALLOWED_LABELS - {"Financial Ratios"}
    assert set(ratio["label"]) == {"Financial Ratios"}


def test_headers_are_normalized(tmp_path):
    f = tmp_path / "qa.csv"
    f.write_text("Questions ,ANSWERS,Labels\nWhat?,This.,Timing\n", encoding="utf-8-sig")
    assert list(load_qa(f).columns) == ["questions", "answers", "label"]


def test_unknown_label_row_is_skipped(tmp_path):
    f = tmp_path / "qa.csv"
    f.write_text("questions,answers,labels\nWhat?,This.,Risk Mgmt\nFine?,Yes.,Timing\n")
    with pytest.warns(UserWarning, match="qa.csv: skipping line 2: unknown label 'Risk Mgmt'"):
        df = load_qa(f)
    assert list(df["questions"]) == ["Fine?"]


def test_empty_answer_row_is_skipped(tmp_path):
    f = tmp_path / "qa.csv"
    f.write_text("questions,answers,labels\nFine?,Yes.,Timing\nWhat?,,Timing\nOk?,Sure.,Timing\n")
    with pytest.warns(UserWarning, match="qa.csv: skipping line 3: empty value"):
        df = load_qa(f)
    assert list(df["questions"]) == ["Fine?", "Ok?"]


def test_skipped_rows_keep_csv_line_numbers(tmp_path):
    # eval.py maps rows to CSV lines via index + 2, so dropping rows must not reindex
    f = tmp_path / "qa.csv"
    f.write_text("questions,answers,labels\nWhat?,,Timing\nFine?,Yes.,Timing\n")
    with pytest.warns(UserWarning):
        df = load_qa(f)
    assert [i + 2 for i in df.index] == [3]


def test_empty_label_warns_once(tmp_path):
    f = tmp_path / "qa.csv"
    f.write_text("questions,answers,labels\nWhat?,This.,\nFine?,Yes.,Timing\n")
    with pytest.warns(UserWarning) as record:
        load_qa(f)
    assert [str(w.message) for w in record] == [f"{f}: skipping line 2: empty value"]


def test_file_with_no_valid_rows_is_rejected(tmp_path):
    f = tmp_path / "qa.csv"
    f.write_text("questions,answers,labels\nWhat?,This.,Risk Mgmt\n")
    with pytest.warns(UserWarning), pytest.raises(ValueError, match="qa.csv: no valid rows"):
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
