@echo off
REM SIGAE WEB - instala (na primeira vez) e inicia o servidor no Windows.
cd /d "%~dp0"

where py >nul 2>nul
if %errorlevel%==0 (set PY=py -3) else (set PY=python)

if not exist ".venv\Scripts\python.exe" (
    echo Criando ambiente virtual .venv ...
    %PY% -m venv .venv
    if errorlevel 1 (
        echo ERRO: Python 3.10+ nao encontrado. Instale em https://www.python.org/downloads/
        echo e marque "Add python.exe to PATH" durante a instalacao.
        pause
        exit /b 1
    )
)

echo Instalando dependencias ...
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -q -r requirements.txt
if errorlevel 1 (
    echo ERRO ao instalar dependencias. Verifique a conexao com a internet.
    pause
    exit /b 1
)

start "" http://127.0.0.1:5000
".venv\Scripts\python.exe" app.py %*
pause
