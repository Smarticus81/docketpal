@echo off
REM DocketVoice SOTA - Quick Start Script

echo ========================================
echo DocketVoice SOTA - Chapter 13 System
echo ========================================
echo.

REM Check if .env exists
if not exist .env (
    echo [ERROR] .env file not found!
    echo.
    echo Please create .env file:
    echo   1. Copy .env.example to .env
    echo   2. Add your OPENAI_API_KEY
    echo.
    pause
    exit /b 1
)

REM Check if venv exists
if not exist venv (
    echo Creating virtual environment...
    python -m venv venv
    echo.
)

REM Activate venv
echo Activating virtual environment...
call venv\Scripts\activate.bat

REM Install dependencies
echo.
echo Installing dependencies...
pip install -r requirements.txt

REM Create directories
if not exist generated_documents mkdir generated_documents
if not exist uploaded_documents mkdir uploaded_documents

REM Start application
echo.
echo ========================================
echo Starting DocketVoice SOTA...
echo ========================================
echo.
echo Open your browser to: http://localhost:5000
echo.
echo Press Ctrl+C to stop the server
echo.

python app.py
