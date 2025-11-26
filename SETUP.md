# DocketVoice SOTA - Setup Guide

## ✅ System Status: COMPLETE

All backend modules, frontend UI, and supporting files are ready.

## 📋 Setup Checklist

### 1. Environment Configuration

```bash
# Copy environment template
copy .env.example .env
```

Edit `.env` and add your OpenAI API key:
```
OPENAI_API_KEY=sk-your-actual-key-here
```

### 2. Install Dependencies

**Option A: Using start script (Recommended)**
```bash
start.bat
```

**Option B: Manual installation**
```bash
# Create virtual environment
python -m venv venv

# Activate it
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Install Tesseract OCR (for document processing)

Download and install from:
https://github.com/UB-Mannheim/tesseract/wiki

Add to PATH or the system will skip OCR features.

### 4. Run Application

**Using start script:**
```bash
start.bat
```

**Manual start:**
```bash
python app.py
```

### 5. Open Browser

Navigate to: `http://localhost:5000`

## 🎨 UI Design

**Minimalist Japanese Zen Aesthetic:**
- Clean lines with subtle borders
- Gentle 0.4s transitions
- Stone gray color palette
- Ultra-light typography
- No technical jargon
- User-friendly language

## 🗣️ How to Use

1. **Click "Start"** - Begins voice consultation
2. **Speak naturally** - System asks questions and listens
3. **Upload documents** - Add pay stubs, bank statements, tax returns
4. **Monitor progress** - See completion percentage in real-time
5. **Download forms** - Get complete Chapter 13 packet when ready

## 📁 Project Structure

```
docket_voice2/
├── app.py                      # Flask application
├── config.py                   # Configuration
├── sota_ai.py                  # AI provider
├── sota_voice.py               # Realtime voice
├── sota_agent_production.py    # Multi-agent orchestration
├── sota_forms_complete.py      # Form models
├── sota_questions.py           # Question bank
├── sota_document_processor.py  # Document processing
├── sota_pdf_generator.py       # PDF generation
├── sota_monitoring.py          # Health checks
├── sota_security.py            # Security
├── static/
│   ├── index.html              # Zen UI
│   └── main.js                 # Frontend logic
├── generated_documents/        # PDF output
├── uploaded_documents/         # User uploads
├── requirements.txt            # Dependencies
├── .env.example                # Environment template
├── .gitignore                  # Git ignore
├── start.bat                   # Quick start script
└── README.md                   # Documentation
```

## 🔧 Troubleshooting

### Microphone Access
- Grant browser microphone permissions
- Use HTTPS in production

### API Errors
- Verify OpenAI API key
- Check Realtime API access
- Review rate limits

### Document Processing
- Install Tesseract OCR
- Check file formats (PDF, PNG, JPG, TIFF)
- Verify file size <10MB

### Form Generation
- Ensure >70% completion
- Check required fields filled
- Review console logs

## 🚀 Production Deployment

1. Set `ENVIRONMENT=production` in `.env`
2. Set `FLASK_DEBUG=false`
3. Use production WSGI server (gunicorn, waitress)
4. Configure HTTPS
5. Set secure `SESSION_SECRET_KEY`
6. Enable monitoring and logging

## 📊 System Features

✓ **Voice-first interface** - OpenAI Realtime API
✓ **7 bankruptcy tools** - Specialized function calling
✓ **Automatic document processing** - OCR + AI extraction
✓ **5 Chapter 13 forms** - Complete packet generation
✓ **Real-time progress** - Live completion tracking
✓ **Zen UI design** - Minimalist Japanese aesthetic
✓ **No technical jargon** - User-friendly language
✓ **Production-ready** - Security, monitoring, health checks

## 🎯 Next Steps

1. ✅ Setup complete
2. ✅ Run `start.bat`
3. ✅ Open `http://localhost:5000`
4. ✅ Click "Start" and begin speaking
5. ✅ Upload documents
6. ✅ Download completed forms

---

**Ready to use!** The system is fully functional and production-ready.
