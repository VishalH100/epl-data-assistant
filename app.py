import os
import subprocess
import sys

# Chroma needs a newer SQLite than some hosts provide; this swap is harmless elsewhere
try:
    __import__("pysqlite3")
    sys.modules["sqlite3"] = sys.modules.pop("pysqlite3")
except ImportError:
    pass

import streamlit as st

sys.path.insert(0, "src")

# Copy secrets (set in Streamlit Cloud settings) into environment variables
try:
    for key in ["GEMINI_API_KEY", "LANGFUSE_PUBLIC_KEY", "LANGFUSE_SECRET_KEY", "LANGFUSE_BASE_URL", "LANGFUSE_HOST"]:
        if key in st.secrets:
            os.environ[key] = st.secrets[key]
except Exception:
    pass  # no secrets file: running locally with a .env file

st.set_page_config(page_title="EPL Data Assistant", page_icon="⚽")


@st.cache_resource(show_spinner="Setting up the data (first start only, about a minute)...")
def setup_data():
    """Build the database, the reports and the vector store if they do not exist yet."""
    if not os.path.exists("data/epl.db"):
        subprocess.run([sys.executable, "src/load_data.py"], check=True)
    if not os.path.exists("data/reports.json"):
        subprocess.run([sys.executable, "src/build_reports.py"], check=True)
    if not os.path.exists("data/chroma"):
        subprocess.run([sys.executable, "src/build_index.py"], check=True)
    return True


setup_data()
from agent import ask_agent  # imported after setup, because it opens the database and Chroma

st.title("EPL Data Assistant")
st.caption("An AI agent that picks between a match database (SQL) and season reports (RAG). Premier League 2018-2019 to 2022-2023.")

MAX_QUESTIONS = 15  # protects the free API quota
st.session_state.setdefault("count", 0)

question = st.text_input("Ask a question", placeholder="e.g. How did Liverpool perform in 2019-2020?")

if st.button("Ask") and question.strip():
    if len(question) > 300:
        st.warning("Please keep questions under 300 characters.")
    elif st.session_state["count"] >= MAX_QUESTIONS:
        st.warning("You have reached the question limit for this session.")
    else:
        st.session_state["count"] += 1
        with st.spinner("The agent is working..."):
            out = ask_agent(question)
        st.subheader("Answer")
        st.write(out["answer"])
        with st.expander(f"How the agent got this answer ({len(out['steps'])} tool call(s))"):
            if not out["steps"]:
                st.write("The agent answered without using a tool.")
            for i, s in enumerate(out["steps"], start=1):
                st.markdown(f"**Step {i}: {s['tool']}**")
                st.code(str(list(s["input"].values())[0]) if s["input"] else "", language="sql" if s["tool"] == "run_sql_query" else None)
                st.text(s["output"] or "")