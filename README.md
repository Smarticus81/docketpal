# DocketVoice SOTA – Chapter 13 System

Voice-first Chapter 13 bankruptcy packet builder with minimalist Japanese zen design.

## Quick Start

1. **Create environment file**
```bash
copy .env.example .env
```

2. **Add your OpenAI API key to `.env`**
```
OPENAI_API_KEY=sk-your-key-here
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Run the application**
```bash
python app.py
```

5. **Open browser**
```
http://localhost:5000
```

## Features

✓ Voice-first interface with OpenAI Realtime API
✓ Automatic document processing with OCR
✓ Complete Chapter 13 forms generation
✓ Real-time progress tracking
✓ Minimalist Japanese zen UI
✓ No technical jargon

## System Architecture

### Backend (11 Python Modules)
- **config.py** - Centralized configuration
- **sota_ai.py** - AI provider (OpenAI/Anthropic)
- **sota_voice.py** - Realtime API with 7 bankruptcy tools
- **sota_forms_complete.py** - Chapter 13 form models
- **sota_questions.py** - Question bank
- **sota_document_processor.py** - OCR and extraction
- **sota_pdf_generator.py** - PDF generation
- **sota_agent_production.py** - Multi-agent orchestration
- **sota_security.py** - Security and validation
- **sota_monitoring.py** - Health checks
- **app.py** - Flask application

### Frontend
- **index.html** - Zen-inspired minimalist UI
- **main.js** - WebRTC and UI logic

## Usage

1. Click **Start** to begin voice consultation
2. Speak naturally about your financial situation
3. Upload documents (pay stubs, bank statements, tax returns)
4. System automatically fills Chapter 13 forms
5. Download completed packet when ready

## Forms Generated

- **Petition** - Voluntary petition (Form B101)
- **Assets & Debts** - Schedules (Form B106)
- **Financial History** - Statement of affairs (Form B107)
- **Income Statement** - Monthly income (Form B121)
- **Payment Plan** - Disposable income calculation (Form B122)
- **Consultation Summary** - Attorney review document

## API Endpoints

- `GET /` - Main UI
- `GET /health` - Health check
- `GET /api/token` - Realtime session token
- `POST /api/webrtc-session` - WebRTC connection
- `POST /api/upload-document` - Document upload
- `GET /api/case-status` - Progress status
- `GET /generated_documents/<filename>` - Download PDF
- `POST /api/tool-call` - Tool execution

## Configuration

Edit `.env` file:

```bash
# Required
OPENAI_API_KEY=sk-your-key-here

# Optional
ANTHROPIC_API_KEY=sk-ant-your-key-here
ENVIRONMENT=production
FLASK_DEBUG=false
SESSION_SECRET_KEY=your-secret-key
```

## Troubleshooting

### Microphone not working
- Ensure browser has microphone permissions
- Use HTTPS in production (required for getUserMedia)

### OpenAI API errors
- Verify API key is correct
- Check Realtime API access is enabled
- Review rate limits

### Document processing fails
- Install Tesseract OCR
- Check file format (PDF, PNG, JPG, TIFF)
- Verify file size under 10MB

### Forms not generating
- Ensure case completion >70%
- Check required fields are filled
- Review logs for errors

## Production Deployment

1. Set `ENVIRONMENT=production` in `.env`
2. Set `FLASK_DEBUG=false`
3. Use production WSGI server (gunicorn)
4. Configure HTTPS
5. Set secure session secret key
6. Enable proper logging

## License

Proprietary - DocketVoice SOTA

## Support

For issues or questions, contact the development team.
