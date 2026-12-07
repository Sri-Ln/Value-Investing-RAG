# Team Warren Buffett: GenAI Final Project

A Streamlit app with (1) a RAG chatbot answering questions with Warren Buffett's investment insights,
grounded in our 600 Q&A pairs, and (2) a dashboard showing any stock's financial statements and
Buffett's key financial ratios.

## Setup
1. `pip install -r requirements-dev.txt`
2. Copy `.env.example` to `.env` and add your Groq API key
3. `streamlit run app.py`

Smoke test: `python -m src.fundamentals.ratios AAPL MSFT KO JPM`
