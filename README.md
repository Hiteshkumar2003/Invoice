# 📄 AI Invoice & Document Processing System

> An intelligent, production-ready AI system that automates invoice processing using a multi-agent pipeline with OCR, RAG, Text-to-SQL, and hybrid database storage.

[![Python](https://img.shields.io/badge/Python-3.11-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.111-green.svg)](https://fastapi.tiangolo.com/)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED.svg)](https://www.docker.com/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## 🎯 Project Overview

This system automates invoice processing through a sophisticated multi-agent pipeline that extracts, validates, and stores invoice data intelligently. The system combines OCR technology, LLM-powered extraction, validation, RAG (Retrieval-Augmented Generation), and Text-to-SQL capabilities to provide a complete invoice management solution.

### Key Capabilities

- **📸 OCR Text Extraction**: Extract text from invoice images and PDFs using EasyOCR
- **🤖 AI-Powered Data Extraction**: Convert unstructured invoice text into structured JSON using Groq LLM
- **✅ Intelligent Validation**: Validate extracted data with confidence scoring
- **💾 Dual Database Storage**: Structured data in PostgreSQL + semantic search in ChromaDB
- **🔍 RAG Query System**: Ask natural language questions about invoices
- **💬 Text-to-SQL**: Query invoice database using plain English
- **🌐 REST API**: FastAPI backend with automatic documentation
- **🖥️ Web Interface**: Interactive Streamlit UI for easy invoice management

---

## 🏗️ System Architecture

### Multi-Agent Pipeline

The system uses **LangGraph** to orchestrate three specialized agents:

```
┌─────────────────┐      ┌──────────────────┐      ┌─────────────────┐
│  1. Extractor   │  →   │  2. Validator    │  →   │  3. RAG Agent   │
│     Agent       │      │     Agent        │      │                 │
└─────────────────┘      └──────────────────┘      └─────────────────┘
    ↓ OCR + LLM              ↓ Confidence              ↓ Vector DB
    Extract JSON             Score & Verify            Store & Index
```

**Agent 1: Extractor**
- Uses EasyOCR to extract text from invoice images/PDFs
- Groq LLM (Llama 3.3) parses text into structured JSON
- Handles complex invoice layouts and formats
- Returns strict schema: vendor, dates, amounts, line items

**Agent 2: Validator**
- Validates extracted invoice data
- Calculates confidence scores
- Checks for missing or inconsistent data
- Provides validation summary

**Agent 3: RAG Agent**
- Stores invoices in ChromaDB with vector embeddings
- Enables semantic search across invoice database
- Answers natural language queries
- Also stores in PostgreSQL for relational queries

### Database Architecture

**Dual Storage System:**

1. **PostgreSQL** (Relational)
   - Structured storage for invoices and line items
   - Supports complex SQL queries
   - ACID transactions for data integrity
   - Used by Text-to-SQL agent

2. **ChromaDB** (Vector Database)
   - Semantic search capabilities
   - Stores invoice embeddings
   - Enables RAG-based querying
   - Fast similarity search

---

## 🛠️ Technology Stack

### Core Technologies

| Component | Technology | Purpose |
|-----------|-----------|---------|
| **LLM** | Groq API (Llama 3.3-70B) | Ultra-fast inference for extraction & queries |
| **OCR** | EasyOCR | Text extraction from images/PDFs |
| **Orchestration** | LangGraph | Multi-agent workflow management |
| **Vector DB** | ChromaDB | Semantic search & embeddings |
| **Relational DB** | PostgreSQL 15 | Structured data storage |
| **API** | FastAPI + Pydantic | RESTful backend with validation |
| **Frontend** | Streamlit | Interactive web interface |
| **Deployment** | Docker Compose | Containerized deployment |

### Python Libraries

```
langchain >= 1.2.0          # LLM framework
langchain-groq >= 1.1.0     # Groq integration
langgraph >= 1.1.0          # Agent orchestration
easyocr >= 1.7.0            # OCR processing
chromadb == 0.5.0           # Vector database
sqlalchemy == 2.0.30        # ORM for PostgreSQL
fastapi == 0.111.0          # API framework
streamlit == 1.32.0         # Web UI
```

---

## 🚀 Getting Started

### Prerequisites

- **Python 3.11** or higher
- **Docker & Docker Compose** (for containerized deployment)
- **Groq API Key** - [Get free API key](https://console.groq.com/)

### Option 1: Docker Deployment (Recommended)

**Step 1**: Set your Groq API key
```bash
# Windows PowerShell
$env:GROQ_API_KEY="your_groq_api_key_here"

# Linux/Mac
export GROQ_API_KEY="your_groq_api_key_here"
```

**Step 2**: Build and run containers
```bash
cd capstone_project
docker-compose build
docker-compose up
```

**Step 3**: Access the applications
- **Streamlit UI**: http://localhost:8501
- **FastAPI Docs**: http://localhost:8000/docs
- **PostgreSQL**: localhost:5432

**Step 4**: Stop the services
```bash
docker-compose down          # Stop containers
docker-compose down -v       # Stop and remove volumes
```

### Option 2: Local Development Setup

**Step 1**: Clone and navigate to project
```bash
cd capstone_project
```

**Step 2**: Create virtual environment
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate
```

**Step 3**: Install dependencies
```bash
pip install -r requirements.txt
```

**Step 4**: Set up PostgreSQL
```bash
# Install PostgreSQL 15+ locally or use Docker:
docker run -d \
  --name invoice_postgres \
  -e POSTGRES_USER=postgres \
  -e POSTGRES_PASSWORD=postgres \
  -e POSTGRES_DB=invoices_db \
  -p 5432:5432 \
  postgres:15-alpine
```

**Step 5**: Configure environment variables
```bash
# Create .env file
GROQ_API_KEY=your_groq_api_key_here
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/invoices_db
CHROMA_PERSIST_DIRECTORY=./chroma_db
```

**Step 6**: Run the application
```bash
# Terminal 1 - Start FastAPI
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Terminal 2 - Start Streamlit
streamlit run streamlit_app.py
```

---

## 📖 Implementation Details

### 1. OCR Processing (`utils/ocr_processor.py`)

The OCR module extracts text from invoice images and PDFs:

```python
# EasyOCR for text extraction
- Supports 80+ languages
- No Tesseract installation required
- GPU acceleration supported
- Handles rotated/skewed images
```

**How it works:**
1. Load invoice image/PDF
2. EasyOCR detects and extracts text
3. Text is cleaned and formatted
4. Returns raw text for LLM processing

### 2. Data Extraction (`agents/extractor.py`)

Converts unstructured OCR text into structured JSON:

```python
Pipeline: OCR Text → Groq LLM → Structured JSON

Extracted Fields:
- Vendor name
- Invoice number & dates
- Amounts (subtotal, tax, total)
- Currency
- Line items (description, quantity, unit price, amount)
```

**LLM Prompt Engineering:**
- Role-based prompting for accuracy
- JSON schema enforcement
- Null handling for missing data
- Few-shot examples for consistency

### 3. Validation (`agents/validator.py`)

Validates extracted invoice data:

```python
Validation Checks:
✓ Required fields present
✓ Amount calculations correct
✓ Date format consistency
✓ Data type validation
✓ Line item totals match

Output:
- Confidence score (0-100%)
- Error list with details
- Validation summary
```

### 4. RAG Storage & Query (`agents/rag_agent.py`)

Implements Retrieval-Augmented Generation:

```python
Storage Process:
1. Convert invoice to searchable text
2. Generate embeddings (sentence transformers)
3. Store in ChromaDB with metadata
4. Also save to PostgreSQL

Query Process:
1. Convert question to embedding
2. Semantic search in ChromaDB
3. Retrieve relevant invoices
4. Use LLM to generate answer from context
```

**Example Queries:**
- "Show all invoices from SuperStore"
- "What's my total spending in March?"
- "Find invoices over $1000"

### 5. Text-to-SQL (`agents/sql_agent.py`)

Converts natural language to SQL queries:

```python
Query Flow:
Question → LLM → SQL Query → PostgreSQL → Results

Examples:
"Show all invoices" → SELECT * FROM invoices;
"Total amount by vendor" → SELECT vendor_name, SUM(total_amount) 
                           FROM invoices GROUP BY vendor_name;
```

**Features:**
- Automatic table schema detection
- SQL injection prevention
- Error handling and retries
- Query timeout protection

### 6. Database Models (`models/database.py`)

SQLAlchemy models for PostgreSQL:

```python
Tables:
- invoices: Main invoice data
- line_items: Individual items per invoice

Relationships:
- One-to-Many: Invoice → Line Items
- Foreign key constraints
- Cascading deletes
```

### 7. API Endpoints (`main.py`)

FastAPI REST API with automatic documentation:

```
POST   /extract/         - Extract data from invoice
POST   /validate/        - Validate extracted data
POST   /store/          - Store in databases
POST   /query/rag/      - RAG query
POST   /query/sql/      - Text-to-SQL query
GET    /health/         - Health check
```

### 8. Web Interface (`streamlit_app.py`)

Interactive Streamlit dashboard:

- **Upload Tab**: Upload and process invoices
- **Query Tab**: Ask questions (RAG/SQL)
- **View Tab**: Browse stored invoices
- **Stats Tab**: Analytics and insights

---

## 🔧 Configuration

All settings are in `config/settings.py`:

```python
# Groq API
GROQ_API_KEY         # Your API key
GROQ_MODEL           # llama-3.3-70b-versatile

# Database
DATABASE_URL         # PostgreSQL connection string

# ChromaDB
CHROMA_PERSIST_DIRECTORY  # Vector DB storage path
CHROMA_COLLECTION_NAME    # Collection name

# API
API_URL              # Backend URL (for Streamlit)
```

---

## 📊 Project Structure

```
capstone_project/
├── agents/                    # Multi-agent pipeline
│   ├── extractor.py          # Agent 1: OCR + LLM extraction
│   ├── validator.py          # Agent 2: Data validation
│   ├── rag_agent.py          # Agent 3: RAG storage & query
│   ├── sql_agent.py          # Text-to-SQL agent
│   └── workflow.py           # LangGraph orchestration
├── api/                      # API models
│   └── models.py            # Request/response models
├── config/                   # Configuration
│   └── settings.py          # Environment settings
├── models/                   # Database models
│   ├── database.py          # SQLAlchemy models
│   └── invoice.py           # Pydantic schemas
├── utils/                    # Utilities
│   ├── ocr_processor.py     # OCR text extraction
│   └── image_processor.py   # Image preprocessing
├── tests/                    # Test suite
│   ├── test_extractor.py    # Extractor tests
│   ├── test_validator.py    # Validator tests
│   └── sample_invoices/     # Test data
├── main.py                   # FastAPI application
├── streamlit_app.py         # Streamlit UI
├── docker-compose.yml       # Docker orchestration
├── Dockerfile               # Container definition
├── requirements.txt         # Python dependencies
└── README.md                # This file
```

---

## 🧪 Testing

Run tests with pytest:

```bash
# Run all tests
pytest

# Run specific test file
pytest tests/test_extractor.py

# Run with coverage
pytest --cov=agents --cov=utils
```

---

## 🐛 Troubleshooting

### Docker Issues

**Problem**: Cannot pull Docker images (network timeout)
```bash
# Solution: Fix DNS or use VPN
# Check connectivity:
ping google.com
curl -I https://registry-1.docker.io
```

**Problem**: Port already in use
```bash
# Solution: Stop existing services
docker-compose down
# Or change ports in docker-compose.yml
```

### API Issues

**Problem**: Groq API timeout
```bash
# Solution: Check API key and network
# Verify key is set:
echo $GROQ_API_KEY
```

**Problem**: PostgreSQL connection failed
```bash
# Solution: Verify database is running
docker ps | grep postgres
# Check connection string in .env
```

---

## 📚 Additional Resources

- [Groq API Documentation](https://console.groq.com/docs)
- [LangChain Documentation](https://python.langchain.com/)
- [LangGraph Guide](https://langchain-ai.github.io/langgraph/)
- [FastAPI Tutorial](https://fastapi.tiangolo.com/)
- [ChromaDB Docs](https://docs.trychroma.com/)

---

## 🤝 Contributing

This is an educational project. Feel free to fork and modify for your own use cases.

---

## 📄 License

MIT License - Free to use for educational and commercial purposes.

---

## 👨‍💻 Author

Developed as a capstone project demonstrating modern AI/ML engineering practices with production-ready architecture.

---

**Happy Invoice Processing! 📄🤖**
