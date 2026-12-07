"""Streamlit entry point: wires the two tabs. Run: streamlit run app.py"""

import streamlit as st
from dotenv import load_dotenv

from src.ui import chat_tab, dashboard_tab

load_dotenv()
st.set_page_config(page_title="Warren Buffett Chatbot", layout="wide")
st.title("Warren Buffett Chatbot")

chat, dashboard = st.tabs(["Chatbot", "Fundamentals dashboard"])
with chat:
    chat_tab.render()
with dashboard:
    dashboard_tab.render()
