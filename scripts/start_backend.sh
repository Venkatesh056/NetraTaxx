#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
exec backend/.venv/bin/python -B -X utf8 backend/app.py
