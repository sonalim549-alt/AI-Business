"""Standalone script to backfill engagement metrics (if needed), train the
Random Forest lead scoring model, save joblib artifact, and rescore all leads.

Usage:
    python ml/train_lead_scorer.py
"""

import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.database import SessionLocal, init_db
from backend.services.scoring_service import train_model_from_db
from scripts.seed_data import backfill_engagement_metrics


def main() -> None:
    init_db()
    backfill_engagement_metrics()
    db = SessionLocal()
    try:
        result = train_model_from_db(db, rescore_after=True)
        print("=== Random Forest Lead Scoring Model Trained ===")
        print(json.dumps(result["metrics"], indent=2))
        print("=== Rescore Summary ===")
        print(json.dumps(result["rescore_summary"], indent=2))
    finally:
        db.close()


if __name__ == "__main__":
    main()
