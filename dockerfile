FROM python:3.11-slim

WORKDIR /app
ENV PYTHONUNBUFFERED=1

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src ./src
COPY data ./data

# Build the SQLite database during image build
RUN python src/load_data.py

EXPOSE 8501 8000

# Build reports + Chroma index on startup (with .env keys), then launch FastAPI + Streamlit
CMD ["sh", "-c", "python src/build_reports.py && python src/build_index.py && (uvicorn api:app --app-dir src --host 0.0.0.0 --port 8000 & streamlit run src/streamlit_app.py --server.port=8501 --server.address=0.0.0.0)"]
