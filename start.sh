#!/bin/bash

# Start FastAPI in the background
echo "Starting FastAPI backend..."
uvicorn main:app --host 0.0.0.0 --port 8000 &

# Wait a bit for FastAPI to start
sleep 5

# Start Streamlit in the foreground
echo "Starting Streamlit frontend..."
streamlit run streamlit_app.py --server.port 8501 --server.address 0.0.0.0
