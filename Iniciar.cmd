@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  py -3.12 -m venv .venv || goto error
)
if not exist ".venv\afg-ready" (
  ".venv\Scripts\python.exe" -m pip install --only-binary=:all: --require-hashes -r windows.lock || goto error
  echo listo> ".venv\afg-ready"
)
".venv\Scripts\python.exe" server.py
if errorlevel 1 goto error
exit /b 0
:error
echo No se pudo iniciar. Revisa el mensaje anterior y LEEME.md. Se requiere Python 3.12 de 64 bits.
pause
exit /b 1
