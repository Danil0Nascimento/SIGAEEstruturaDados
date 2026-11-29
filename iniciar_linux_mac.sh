#!/usr/bin/env sh
# SIGAE WEB - instala (na primeira vez) e inicia o servidor no Linux/macOS.
set -e
cd "$(dirname "$0")"

if [ ! -x ".venv/bin/python" ]; then
    echo "Criando ambiente virtual .venv ..."
    python3 -m venv .venv
fi

echo "Instalando dependências ..."
.venv/bin/python -m pip install --disable-pip-version-check -q -r requirements.txt

.venv/bin/python app.py "$@"
