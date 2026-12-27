# EPL Data Assistant

An AI agent that answers questions about Premier League matches (2018-2019 to 2022-2023). It chooses between two tools: a **text-to-SQL** tool for exact numbers, and a **RAG** tool that searches season reports. Every answer shows the steps the agent took.

**Live demo:** https://epl-data-assistant.streamlit.app

![App screenshot](images/app1.png)
![App screenshot](images/app2.png)


## What it does

- **Agent (LangGraph + Gemini):** reads the question, decides whether to query the database or search the reports, then writes a short answer.
- **SQL tool:** the model writes a SQLite query, which is checked before it runs (read-only database, a single SELECT, blocked keywords, row limit, one automatic retry).
- **RAG tool:** team-season reports are chunked, embedded and stored in Chroma. Searches use team and season filters, and answers cite their sources.
- **Tracing (Langfuse):** every question, tool call and result is recorded so failures can be debugged.
- **Two ways to run it:** a single Streamlit app with the agent (`app.py`, used for the live demo), and a FastAPI backend with a Streamlit front end (`src/api.py` and `src/streamlit_app.py`, used in the Docker setup).
- **Power BI dashboard** summarising the same data.

## Architecture

```mermaid
flowchart LR
    U["User"] --> S["Streamlit app"]
    S --> G["LangGraph agent (Gemini)"]
    G -->|"exact numbers"| Q["SQL tool with safety checks"]
    G -->|"descriptions"| R["Report search tool (filters by team and season)"]
    Q --> D[("SQLite database")]
    R --> C[("Chroma vector store")]
    G -.->|"traces"| F["Langfuse"]
```

## Evaluation

I tested each part with fixed questions that have known correct answers.

| Test set | Result |
|---|---|
| Text-to-SQL, 10 questions, first run | 8/10 |
| Text-to-SQL, after fixes | 10/10 |
| RAG, correct report found, without filters | 9/10 |
| RAG, correct report found, with filters | 10/10 |
| RAG, fully correct answers, without filters | 6/10 |
| RAG, fully correct answers, with filters | 10/10 |
| Agent, 12 questions, first run | 11/12 |
| Agent, after fixes | 12/12 |


**What I learned from testing:** The model misread abbreviated columns until I added a data dictionary. "Highest scoring match" returned one of six tied matches until I added a tie rule. Plain similarity search mixed up seasons until I added filters.

## Data

Five seasons, 1,900 matches (380 per season). The original score column contained a hidden control character, so I split it into home and away goals, added a result column, and converted dates to ISO format. Attendance is missing for most COVID-era matches.

## Machine learning experiments

- Regression of goals on expected goals (R2 = 0.362, MAE = 0.812 goals; each +1.0 xG adds ~0.98 actual goals).
- Home win prediction from pre-match odds, with 5-fold cross-validation (ROC-AUC = 0.733) and a time-based test on 2022–2023 (ROC-AUC = 0.722 vs. 0.500 baseline). Draws are very hard to predict (recall = 0.02–0.05 in multi-class H/D/A classification).

## Tech stack

Python, pandas, SQLite, Google Gemini API, LangGraph, ChromaDB, Langfuse, FastAPI, Streamlit, scikit-learn, Docker, Power BI.

## Project structure

```
app.py                 single Streamlit app with the agent (live demo)
requirements.txt
Dockerfile
notes.md               working log: what failed, what I fixed, scores
data/raw/              cleaned match data (CSV)
images/                screenshots
src/
  load_data.py         load the CSV into SQLite
  ask_data.py          text-to-SQL helpers and safety checks
  evaluate.py          SQL test set
  build_reports.py     generate team-season reports
  build_index.py       chunk the reports and fill Chroma
  rag.py               retrieval with filters, cited answers
  rag_eval.py          RAG test set
  agent.py             LangGraph agent with two tools
  agent_eval.py        agent test set
  api.py               FastAPI backend
  streamlit_app.py     front end for the API
  ml_refresh.py, ml_metrics.py   scikit-learn experiments
```

## Run it locally

```
pip install -r requirements.txt
```

Create a `.env` file in the project root:

```
GEMINI_API_KEY=your-key
# optional tracing
LANGFUSE_PUBLIC_KEY=pk-lf-...
LANGFUSE_SECRET_KEY=sk-lf-...
LANGFUSE_BASE_URL=https://cloud.langfuse.com
```

Then:

```
streamlit run app.py
```

The first start builds the database, the reports and the vector store.

To run the API and its front end instead:

```
python src/load_data.py
python src/build_reports.py
python src/build_index.py
uvicorn api:app --app-dir src --reload
streamlit run src/streamlit_app.py
```

## Run it with Docker

```
docker build -t epl-assistant .
docker run --rm -p 8501:8501 --env-file .env epl-assistant
```

Then open http://localhost:8501. The container runs the FastAPI backend and the Streamlit front end together.

## Limitations and next steps

- The reports are generated from the same data, so the RAG part is a learning exercise. A real system would use external match reports or articles.
- The data covers five seasons only.
- The free Gemini tier limits how many questions can be asked, so the public demo caps questions per session.
- Next: more evaluation questions, a question router that works without an LLM call, and one process per container with Docker Compose.

## Power BI dashboard

![EPL dashboard](images/dashboard.png)

A one-page dashboard with a season filter, key numbers, goals per match by season, the split of match results, and home wins by team.