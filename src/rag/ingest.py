"""Load the Q&A CSVs -> Documents -> FAISS index. Owner: RAG data.

No Streamlit here. Heavy libraries are imported inside functions so the
loader can be tested without them.
"""

import warnings
from functools import lru_cache
from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
QA_FILES = [DATA_DIR / "qa_pairs.csv", DATA_DIR / "ratio_qa.csv"]
EMBEDDING_MODEL = "sentence-transformers/paraphrase-MiniLM-L6-v2"

ALLOWED_LABELS = {
    "Personal Life",
    "Strategy Development",
    "Timing",
    "Risk Management",
    "Adaptability",
    "Psychology",
    "Financial Ratios",
}
REQUIRED = ["questions", "answers", "label"]


def load_qa(path) -> pd.DataFrame:
    """Normalize headers, then validate (lenient).

    A missing column or a file with no valid rows raises ValueError. A bad row (empty
    value or unknown label) is skipped with a warning naming the file and CSV line
    (header = line 1), so one stray row can't take the chatbot down.
    The index is kept as-is, so `index + 2` is still the CSV line of every row.
    Question/answer text is only stripped of surrounding whitespace, never otherwise changed.
    """
    df = pd.read_csv(path, encoding="utf-8-sig")  # handles BOM
    df.columns = df.columns.str.strip().str.lower()
    df = df.rename(columns={"labels": "label"})

    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise ValueError(f"{path}: line 1 (header): missing columns {missing}")

    for c in REQUIRED:
        df[c] = df[c].astype("string").str.strip()

    is_empty = (df[REQUIRED].isna() | (df[REQUIRED] == "")).any(axis=1)
    is_bad_label = ~is_empty & ~df["label"].isin(ALLOWED_LABELS)

    for i in df.index[is_empty]:
        warnings.warn(f"{path}: skipping line {i + 2}: empty value", stacklevel=2)
    for i, lab in df.loc[is_bad_label, "label"].items():
        warnings.warn(f"{path}: skipping line {i + 2}: unknown label '{lab}'", stacklevel=2)

    df = df[~(is_empty | is_bad_label)]
    if df.empty:
        raise ValueError(f"{path}: no valid rows")

    return df[REQUIRED]


def build_documents(paths=QA_FILES) -> list:
    """One Q+A pair = one chunk, label in metadata. No character splitter."""
    from langchain_core.documents import Document

    docs = []
    for path in paths:
        df = load_qa(path)
        for row in df.itertuples(index=False):
            docs.append(
                Document(
                    page_content=f"Q: {row.questions}\nA: {row.answers}",
                    metadata={"question": row.questions, "answer": row.answers, "label": row.label},
                )
            )
    return docs


@lru_cache(maxsize=1)
def get_index():
    """Build the FAISS index once per server process."""
    from langchain_community.vectorstores import FAISS
    from langchain_huggingface import HuggingFaceEmbeddings

    embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)
    return FAISS.from_documents(build_documents(), embeddings)
