@echo off
setlocal
set "PYTHONUTF8=1"
set "PYTHONDONTWRITEBYTECODE=1"
python "%~dp0tools\tools.py" %*
exit /b %ERRORLEVEL%
