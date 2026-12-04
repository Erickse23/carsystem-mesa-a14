#!/usr/bin/env bash
# Carsystem Conecta · arranque con un solo comando (Mac / Linux)
# Instala dependencias, crea la base SQLite, carga los CSV del expediente y levanta la API + la web.
set -e
cd "$(dirname "$0")"
PY=${PYTHON:-python3}
if [ ! -d .venv ]; then
  echo "→ Creando entorno de Python (.venv)…"
  $PY -m venv .venv
fi
echo "→ Instalando dependencias…"
.venv/bin/pip install -q --disable-pip-version-check -r requirements.txt
if [ ! -f .env ]; then
  echo "→ No hay archivo .env: copio .env.example (las claves de Gemini y Make quedan vacías)."
  cp .env.example .env
fi
echo "→ Levantando Carsystem Conecta…"
exec .venv/bin/python app/servidor.py
