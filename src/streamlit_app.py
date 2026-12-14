import os
import pandas as pd
import requests
import streamlit as st

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")

st.set_page_config(page_title="EPL Data Assistant", page_icon="⚽")
st.title("EPL Data Assistant")
st.caption("Ask questions about Premier League matches from 2018-2019 to 2022-2023.")

choice = st.radio("Where should I look?", ["Match database (SQL)", "Season reports (RAG)"], horizontal=True)
mode = "sql" if choice.startswith("Match") else "rag"

if mode == "sql":
    st.write("Good for counting, totals, averages and rankings. Example: *Which team has the most home wins?*")
else:
    st.write("Good for describing a team's season. Example: *How did Liverpool perform in 2019-2020?*")

question = st.text_input("Your question")

if st.button("Ask") and question.strip():
    with st.spinner("Thinking..."):
        try:
            response = requests.post(f"{API_URL}/ask", json={"question": question, "mode": mode}, timeout=90)
            data = response.json()
        except Exception as e:
            st.error(f"Could not reach the API at {API_URL}. Is it running? ({e})")
            st.stop()

    if response.status_code != 200:
        st.error(data.get("detail", "Something went wrong."))
        st.stop()
    if data.get("error"):
        st.warning(data["error"])

    if data.get("answer"):
        st.subheader("Answer")
        st.write(data["answer"])

    if mode == "sql":
        if data.get("sql"):
            with st.expander("SQL used"):
                st.code(data["sql"], language="sql")
        if data.get("rows"):
            st.dataframe(pd.DataFrame(data["rows"]), use_container_width=True)
    else:
        with st.expander("Sources used"):
            for i, s in enumerate(data.get("sources", []), start=1):
                st.markdown(f"**[{i}] {s['team']} | {s['season']}** (distance {s['distance']})")
                st.write(s["text"])