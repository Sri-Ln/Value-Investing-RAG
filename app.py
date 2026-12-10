"""Streamlit entry point: wires the two pages. Run: streamlit run app.py"""

import streamlit as st
from dotenv import load_dotenv

from src.ui import chat_tab, dashboard_tab

load_dotenv()
st.set_page_config(page_title="Warren Buffett Chatbot")


# Pages, not tabs: inside a tab Streamlit cannot pin the chat input to the bottom.
chat_page = st.Page(
    chat_tab.render, title="Chatbot", icon=":material/chat:", url_path="chat", default=True
)


def dashboard_page():
    st.set_page_config(layout="wide")  # wide tables; the chat page is centered
    st.title("Fundamentals dashboard")
    dashboard_tab.render(chat_page)  # "Ask Buffett" switches to the chat page


page = st.navigation(
    [
        chat_page,
        st.Page(
            dashboard_page,
            title="Fundamentals dashboard",
            icon=":material/monitoring:",
            url_path="dashboard",
        ),
    ],
    position="sidebar",
)
st.sidebar.caption("Warren Buffett Chatbot")
page.run()
