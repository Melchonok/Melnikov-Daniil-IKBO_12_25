#!/bin/sh
set -eu

root=$(CDPATH= cd "$(dirname "$0")" && pwd)
if [ -x "$root/.venv/bin/python" ]; then
    interpreter="$root/.venv/bin/python"
elif [ -x "$root/.venv/Scripts/python.exe" ]; then
    interpreter="$root/.venv/Scripts/python.exe"
else
    interpreter=python3
fi

if [ "$#" -eq 0 ]; then
    set -- --help
fi

exec "$interpreter" -B "$root/src/main.py" "$@"
