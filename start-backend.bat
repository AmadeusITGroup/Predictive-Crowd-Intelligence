@echo off
echo Starting Predictive Crowd Intelligence Backend Server...
echo ================================================

cd /d "C:\Users\gkhandpur\CascadeProjects\PredictiveCrowdIntelligence\Predictive-Crowd-Intelligence\backend"

echo Current directory: %CD%
echo Activating Python virtual environment...

REM Set Python path and start the server
set PYTHONPATH=.
"C:\Users\gkhandpur\CascadeProjects\PredictiveCrowdIntelligence\Predictive-Crowd-Intelligence\backend\.venv\Scripts\python.exe" -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

echo Backend server stopped.
pause