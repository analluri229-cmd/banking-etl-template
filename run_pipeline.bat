@echo off
cd /d %~dp0
call .venv\Scripts\activate
python pipeline.py || exit /b 1
python report.py --filter ALL
