"""Load the Q&A CSVs -> Documents -> FAISS index. Owner: RAG data."""
from functools import lru_cache


@lru_cache(maxsize=1)
def get_index():
    """Build the FAISS index once per server process.

    TODO: load data/qa_pairs.csv and data/ratio_qa.csv with load_qa(),
    build one Document per Q&A pair, embed with paraphrase-MiniLM-L6-v2, return FAISS.
    """
    return None
