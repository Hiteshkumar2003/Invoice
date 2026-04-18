#!/bin/bash

echo "Starting FastAPI backend..."
uvicorn main:app --host 0.0.0.0 --port 8000 &

# Wait until FastAPI is actually ready (agents can take 60+ seconds to init)
echo "Waiting for FastAPI to be ready..."
until curl -sf http://localhost:8000/ > /dev/null 2>&1; do
    sleep 2
done
echo "FastAPI is ready."

echo "Starting Streamlit frontend..."
streamlit run streamlit_app.py --server.port 8501 --server.address 0.0.0.0
