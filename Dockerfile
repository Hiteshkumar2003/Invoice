FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# ✅ Install ALL required system dependencies (IMPORTANT FIX)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    libgl1 \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender1 \
    libgomp1 \
    poppler-utils \        # ✅ PDF reading (CRITICAL)
    tesseract-ocr \        # ✅ OCR (CRITICAL)
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first (better caching)
COPY requirements.txt .

# Install dependencies
RUN pip install --upgrade pip setuptools wheel && \
    pip install -r requirements.txt psycopg2-binary

# Copy app files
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

# ✅ Ensure persistence directory exists
RUN mkdir -p /app/chroma_db

# Expose ports
EXPOSE 8000 8501

# Start both services
CMD ["./start.sh"]
