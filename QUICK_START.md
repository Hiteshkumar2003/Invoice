# Quick Start Guide - EasyOCR + Ollama Invoice Extraction

## ⚡ Quick Setup (5 minutes)

### 1. Install Ollama
```powershell
# Download and install from: https://ollama.com/download
# After installation, Ollama runs automatically as a service
```

### 2. Download the Model
```powershell
ollama pull mistral
```

### 3. Verify Setup
```powershell
python check_setup.py
```

### 4. Test Extraction
```powershell
python tests\test_extractor.py
```

That's it! ✅

---

## 🎯 What Changed

**Before (Groq Vision):**
- Used Groq API (vision models decommissioned)
- Required API key and internet connection
- Fast but unavailable

**After (EasyOCR + Ollama):**
- Uses EasyOCR (text extraction) + Ollama (local LLM)
- Completely free and offline
- No API keys needed
- Fully functional ✅

---

## 📂 Project Structure

```
capstone_project/
├── agents/
│   └── extractor.py          # ✅ Updated - Now uses EasyOCR + Ollama
├── utils/
│   ├── image_processor.py    # ✅ Existing - PyMuPDF for PDF conversion
│   └── ocr_processor.py      # ✨ NEW - EasyOCR for text extraction
├── config/
│   └── settings.py           # ✅ Updated - Added Ollama config
├── tests/
│   ├── test_extractor.py     # ✅ Ready to run
│   └── sample_invoices/      # 📁 Put your test invoices here
├── .env                      # ✅ Updated - Ollama settings added
├── requirements.txt          # ✅ Updated - easyocr, ollama added
├── check_setup.py            # ✨ NEW - Verify installation
├── SETUP_OLLAMA.md           # ✨ NEW - Detailed setup guide
└── MIGRATION_SUMMARY.md      # ✨ NEW - What changed
```

---

## 🔍 Pipeline Flow

```mermaid
graph LR
    A[Invoice PDF/Image] --> B[PyMuPDF: Convert to Image]
    B --> C[EasyOCR: Extract Text]
    C --> D[Ollama/Mistral: Parse to JSON]
    D --> E[Pydantic: Validate]
    E --> F[PostgreSQL: Store]
```

---

## 💻 System Requirements

- **OS:** Windows 10/11
- **RAM:** 8GB minimum (16GB recommended)
- **Disk:** 5GB for Ollama + models
- **CPU:** Modern multi-core (i5/Ryzen 5 or better)
- **GPU:** Optional (speeds up processing)

---

## 🛠️ Commands Reference

### Ollama Commands
```powershell
# List installed models
ollama list

# Pull a model
ollama pull mistral

# Test a model
ollama run mistral "Hello"

# Remove a model
ollama rm mistral
```

### Python Commands
```powershell
# Activate virtual environment
.\venv\Scripts\Activate.ps1

# Verify setup
python check_setup.py

# Test extraction
python tests\test_extractor.py

# Install additional packages
pip install <package_name>
```

---

## 🎨 Supported Formats

- **Images:** JPG, JPEG, PNG, GIF, WEBP
- **Documents:** PDF (auto-converted to images)

---

## 📊 Expected Performance

| Task | Time | Notes |
|------|------|-------|
| PDF to Image | 1-2s | Via PyMuPDF |
| OCR (EasyOCR) | 2-5s | Per page |
| LLM Parsing (Mistral) | 3-10s | Per invoice |
| **Total** | **5-15s** | Per invoice |

---

## 🔄 Alternative Models

```powershell
# Smaller/faster model
ollama pull phi3
# Update .env: OLLAMA_MODEL=phi3

# Llama 2
ollama pull llama2
# Update .env: OLLAMA_MODEL=llama2

# Latest Llama
ollama pull llama3.1
# Update .env: OLLAMA_MODEL=llama3.1
```

---

## ✅ Verification Checklist

- [ ] Ollama installed and running
- [ ] Mistral model downloaded (`ollama list`)
- [ ] Python packages installed (`python check_setup.py`)
- [ ] Sample invoices in `tests/sample_invoices/`
- [ ] Virtual environment activated
- [ ] Test extraction runs successfully

---

## 🆘 Common Issues

### "Connection refused"
→ Ollama not running. Install from https://ollama.com/download

### "Model not found"
→ Run: `ollama pull mistral`

### "No text extracted"
→ Check invoice quality, try a clearer image

### Slow performance
→ Use smaller model: `ollama pull phi3`

---

## 📞 Need Help?

1. Check `SETUP_OLLAMA.md` for detailed setup
2. Check `MIGRATION_SUMMARY.md` for what changed
3. Run `python check_setup.py` to diagnose issues

---

## 🎯 Next: Phase 2 & 3

Once Phase 1 works:
- **Phase 2:** Validation agent (verify extracted data)
- **Phase 3:** RAG with ChromaDB (query invoices)
- **Phase 4:** FastAPI web interface

All code is ready - just need Ollama installed! 🚀
