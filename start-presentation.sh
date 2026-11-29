#!/bin/sh
set -eu
project_root=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
backend_root="$project_root/inventory-management/backend"
presentation_python="$backend_root/.venv-presentation/bin/python"
if [ ! -x "$presentation_python" ]; then
  printf '%s\n' 'First-time setup: create backend/.venv-presentation and install backend/requirements.txt there.'
  exit 1
fi
printf '%s\n' 'Presentation: http://127.0.0.1:8002/?view=analytics&preview=1&favorita_source=csv#biForecast' 'Keep this terminal open during the demonstration. Press Ctrl+C when finished.'
exec "$presentation_python" -m uvicorn favorita_app:app --app-dir "$backend_root" --host 127.0.0.1 --port 8002
