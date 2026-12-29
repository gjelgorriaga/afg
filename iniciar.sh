#!/bin/sh
set -eu
cd "$(dirname "$0")"
umask 077
test -x .venv/bin/python || python3 -m venv .venv
if [ ! -e .venv/afg-ready ]; then
  .venv/bin/python -m pip install --only-binary=:all: -r requirements.txt
  touch .venv/afg-ready
fi
exec .venv/bin/python server.py
