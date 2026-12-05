@echo off
REM Carsystem Conecta - arranque con un solo comando (Windows)
REM Instala dependencias, crea la base SQLite, carga los CSV del expediente y levanta la API + la web.
cd /d "%~dp0"
where py >nul 2>nul && (set PY=py -3) || (set PY=python)
if not exist .venv (
  echo - Creando entorno de Python (.venv)...
  %PY% -m venv .venv || goto :error
)
echo - Instalando dependencias...
.venv\Scripts\python -m pip install -q --disable-pip-version-check -r requirements.txt || goto :error
if not exist .env (
  echo - No hay archivo .env: copio .env.example
  copy .env.example .env >nul
)
echo - Levantando Carsystem Conecta...
.venv\Scripts\python app\servidor.py
goto :eof
:error
echo.
echo No se pudo iniciar. Revisa que tengas Python 3.9 o superior instalado (python.org) y vuelve a intentar.
pause
