"""Chatbot tab. Owner: UI."""

import streamlit as st

from src.rag.chain import answer


def render():
    st.header("Ask about Warren Buffett's investing")
    if "messages" not in st.session_state:
        st.session_state.messages = []
    for m in st.session_state.messages:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])

    if question := st.chat_input("Ask a question"):
        st.session_state.messages.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)
        result = answer(question)
        with st.chat_message("assistant"):
            st.markdown(result["answer"])
            with st.expander("Sources"):
                for s in result["sources"]:
                    st.markdown(f"- {s['question']} ({s['label']})")
        st.session_state.messages.append({"role": "assistant", "content": result["answer"]})
