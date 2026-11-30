@echo off
echo Starting SLBM INTELLIGENCE Backend Server on http://127.0.0.1:8000...
cd backend
.\venv\Scripts\python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
pause
