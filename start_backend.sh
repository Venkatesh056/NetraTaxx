#!/bin/sh
set -eu
cd "$(dirname "$0")/tax-fraud-gnn"
exec ../big/bin/python -X utf8 app.py
