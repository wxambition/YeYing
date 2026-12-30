@echo off
cd /d "%~dp0"
python app\mf.py stop
python app\agent.py stop
