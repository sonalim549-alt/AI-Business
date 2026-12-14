#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

if [ ! -d ".venv" ]; then
  echo "Creating virtual environment..."
  python3 -m venv .venv
  .venv/bin/pip install -r requirements.txt
fi

if [ ! -f "growth_ai.db" ]; then
  echo "Seeding 6-month Indian SMB demo data..."
  .venv/bin/python scripts/seed_data.py --reset
fi

if [ ! -f "ml/artifacts/lead_rf_model.joblib" ]; then
  echo "Training Random Forest lead scoring model..."
  .venv/bin/python ml/train_lead_scorer.py
fi

echo "Starting GrowthPilot AI — Capture. Score. Follow up. Grow."
echo "  Backend API Docs : http://127.0.0.1:8000/docs"
echo "  Streamlit Web UI : http://localhost:8501"

.venv/bin/python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 &
API_PID=$!
trap 'kill $API_PID 2>/dev/null || true' EXIT

sleep 3
.venv/bin/python -m streamlit run frontend/app.py --server.port 8501
