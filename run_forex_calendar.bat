@echo off
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
uv run --with pandas --with openpyxl forex_factory_calendar.py
pause
