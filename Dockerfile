# Use Python 3.11 slim image as base
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Install system dependencies in one layer
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    libgl1 \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender1 \
    libgomp1 \
    curl \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/* /tmp/* /var/tmp/*

# Copy requirements file
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir --upgrade pip setuptools wheel && \
    pip install --no-cache-dir -r requirements.txt psycopg2-binary && \
    rm -rf /root/.cache/pip

# Copy application source code (no venv, no cache, no tests)
COPY agents/ ./agents/
COPY api/ ./api/
COPY config/ ./config/
COPY models/ ./models/
COPY utils/ ./utils/
COPY main.py ./
COPY streamlit_app.py ./
COPY start.sh ./

# Make start script executable
RUN chmod +x start.sh

# Create directory for ChromaDB persistence
RUN mkdir -p /app/chroma_db

# Pre-download EasyOCR models so they are baked into the image
# This prevents model downloads during request handling (which crashes the server)
RUN python -c "import easyocr; easyocr.Reader(['en'], gpu=False)"

# Expose ports for both FastAPI (8000) and Streamlit (8501)
EXPOSE 8000 8501

# Run both services using the startup script
CMD ["./start.sh"]
