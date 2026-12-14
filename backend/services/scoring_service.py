"""Module 2: AI Lead Scoring Service.

Combines:
1. Configurable rules-based scoring (0-100) from backend/scoring_config.json
2. scikit-learn RandomForestClassifier trained on non-leaking pre-conversion features
3. Weighted blended final score + Hot/Warm/Cold tier + human-readable one-line reason
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sqlalchemy.orm import Session

from backend.models import Lead

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
CONFIG_PATH = ROOT_DIR / "backend" / "scoring_config.json"
MODEL_PATH = ROOT_DIR / "ml" / "artifacts" / "lead_rf_model.joblib"
METRICS_PATH = ROOT_DIR / "ml" / "artifacts" / "model_metrics.json"

# Strictly pre-conversion features (NO stage / Won / Lost anywhere -> zero data leakage!)
FEATURE_COLUMNS = [
    "budget_fit_ratio",
    "urgency_score",
    "source_quality",
    "email_opens",
    "site_visits",
    "replies_count",
    "response_speed_score",
    "contact_completeness",
    "demo_or_visit_intent",
    "is_real_estate",
    "engagement_norm",
    "intent_x_budget",
    "engaged_fast_reply",
]

FEATURE_LABELS = {
    "budget_fit_ratio": "Budget Fit",
    "urgency_score": "Urgency",
    "source_quality": "Lead Source Quality",
    "email_opens": "Email Opens",
    "site_visits": "Site Visits / Demo Activity",
    "replies_count": "Replies Count",
    "response_speed_score": "Response Speed",
    "contact_completeness": "Contact Info Completeness",
    "demo_or_visit_intent": "Demo / Visit Intent in Message",
    "is_real_estate": "Business Vertical",
    "engagement_norm": "Overall Engagement Index",
    "intent_x_budget": "Urgency x Budget Fit",
    "engaged_fast_reply": "Replies x Response Speed",
}

INTENT_KEYWORDS = (
    "site visit", "demo", "scholarship", "pre-approved", "book",
    "weekend", "tomorrow", "immediately", "urgent", "brochure", "visit",
)

_cached_bundle: dict[str, Any] | None = None


def load_scoring_config() -> dict[str, Any]:
    with CONFIG_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def _compute_budget_fit(lead: Lead, cfg: dict[str, Any]) -> float:
    benchmarks = cfg["vertical_budget_benchmarks_inr"]
    b = benchmarks.get(lead.business_vertical, {"min": 20000, "ideal": 150000})
    min_b = float(b["min"])
    ideal_b = float(b["ideal"])
    budget = float(lead.budget or 0.0)
    if budget <= 0:
        return 0.10
    if budget >= ideal_b:
        return 1.0
    if budget <= min_b:
        return round(0.20 + 0.15 * (budget / max(min_b, 1.0)), 4)
    ratio = (budget - min_b) / max(ideal_b - min_b, 1.0)
    return round(min(1.0, 0.35 + 0.65 * ratio), 4)


def _compute_response_speed(lead: Lead) -> tuple[float, float | None]:
    hours = lead.response_time_hours
    if hours is None and lead.last_replied_at and lead.created_at:
        diff = (lead.last_replied_at - lead.created_at).total_seconds() / 3600.0
        if diff >= 0:
            hours = round(diff, 1)

    if hours is None:
        return 0.30, None
    if hours <= 2.0:
        return 1.0, hours
    if hours <= 6.0:
        return 0.85, hours
    if hours <= 24.0:
        return 0.65, hours
    if hours <= 48.0:
        return 0.42, hours
    return 0.15, hours


def _compute_contact_completeness(lead: Lead) -> float:
    checks = [
        bool(lead.name and lead.name.strip()),
        bool(lead.phone and lead.phone.strip()),
        bool(lead.email and lead.email.strip()),
        bool(lead.city and lead.city.strip()),
        bool(lead.need and lead.need.strip()),
        bool((lead.budget or 0) > 0),
    ]
    return round(sum(checks) / len(checks), 4)


def _has_demo_or_visit_intent(lead: Lead) -> int:
    text = f"{lead.raw_message or ''} {lead.need or ''}".lower()
    return 1 if any(kw in text for kw in INTENT_KEYWORDS) else 0


def extract_features(lead: Lead, cfg: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build leakage-free feature dict for both Rules and Random Forest scoring."""
    cfg = cfg or load_scoring_config()
    budget_fit = _compute_budget_fit(lead, cfg)
    urgency_score = float(cfg["urgency_scores"].get(lead.urgency or "Medium", 0.5))
    source_quality = float(cfg["source_quality_scores"].get(lead.source or "Website", 0.5))
    email_opens = int(lead.email_opens or 0)
    site_visits = int(lead.site_visits or 0)
    replies_count = int(lead.replies_count or 0)
    response_speed_score, response_hours = _compute_response_speed(lead)
    completeness = _compute_contact_completeness(lead)
    demo_intent = _has_demo_or_visit_intent(lead)

    # Composite normalized engagement score (0..1) for rules engine
    eng_opens = min(email_opens, 6) / 6.0
    eng_visits = min(site_visits, 3) / 3.0
    eng_replies = min(replies_count, 4) / 4.0
    engagement_norm = round(0.25 * eng_opens + 0.40 * eng_visits + 0.35 * eng_replies, 4)

    return {
        "budget_fit_ratio": budget_fit,
        "urgency_score": urgency_score,
        "source_quality": source_quality,
        "email_opens": email_opens,
        "site_visits": site_visits,
        "replies_count": replies_count,
        "response_speed_score": response_speed_score,
        "response_hours": response_hours,
        "contact_completeness": completeness,
        "demo_or_visit_intent": demo_intent,
        "is_real_estate": 1 if lead.business_vertical == "Real Estate" else 0,
        "engagement_norm": engagement_norm,
        "intent_x_budget": round(urgency_score * budget_fit, 4),
        "engaged_fast_reply": round(replies_count * response_speed_score, 4),
    }


def compute_rules_score(features: dict[str, Any], cfg: dict[str, Any]) -> tuple[int, dict[str, float]]:
    w = cfg["rules_weights"]
    components = {
        "budget_fit": round(w["budget_fit"] * features["budget_fit_ratio"], 2),
        "urgency": round(w["urgency"] * features["urgency_score"], 2),
        "source_quality": round(w["source_quality"] * features["source_quality"], 2),
        "engagement": round(w["engagement"] * features["engagement_norm"], 2),
        "response_speed": round(w["response_speed"] * features["response_speed_score"], 2),
        "contact_completeness": round(w["contact_completeness"] * features["contact_completeness"], 2),
    }
    total = int(round(max(0.0, min(100.0, sum(components.values())))))
    return total, components


def load_model_bundle() -> dict[str, Any] | None:
    global _cached_bundle
    if _cached_bundle is not None:
        return _cached_bundle
    if MODEL_PATH.exists():
        _cached_bundle = joblib.load(MODEL_PATH)
        return _cached_bundle
    return None


def clear_model_cache() -> None:
    global _cached_bundle
    _cached_bundle = None


def predict_ml_probability(features: dict[str, Any]) -> float | None:
    bundle = load_model_bundle()
    if not bundle:
        return None
    model: RandomForestClassifier = bundle["model"]
    x_row = np.array([[features[col] for col in FEATURE_COLUMNS]], dtype=float)
    proba = float(model.predict_proba(x_row)[0][1])
    return max(0.0, min(1.0, proba))


def build_one_line_reason(
    lead: Lead,
    features: dict[str, Any],
    components: dict[str, float],
    final_score: int,
    cfg: dict[str, Any],
) -> str:
    """Generate a concise, specific one-line reason from top contributing features."""
    positives: list[tuple[float, str]] = []
    negatives: list[tuple[float, str]] = []

    # Budget
    if features["budget_fit_ratio"] >= 0.72:
        positives.append((components["budget_fit"], "strong budget fit"))
    elif features["budget_fit_ratio"] <= 0.35:
        negatives.append((cfg["rules_weights"]["budget_fit"] - components["budget_fit"], "budget below ideal range"))

    # Demo / Visit / Engagement
    if features["site_visits"] >= 2:
        positives.append((components["engagement"] + 4, f"{features['site_visits']} site/demo visits"))
    elif features["demo_or_visit_intent"]:
        positives.append((components["engagement"] + 2, "asked for a demo/site visit"))
    elif features["replies_count"] >= 2:
        positives.append((components["engagement"], f"{features['replies_count']} replies & {features['email_opens']} opens"))
    elif features["engagement_norm"] < 0.25:
        negatives.append((cfg["rules_weights"]["engagement"] - components["engagement"], "low engagement so far"))

    # Response speed
    hrs = features["response_hours"]
    if hrs is not None and hrs <= 2.0:
        positives.append((components["response_speed"] + 3, f"replied within {hrs:.1f} hr"))
    elif hrs is not None and hrs <= 8.0:
        positives.append((components["response_speed"], f"fast reply ({hrs:.0f} hrs)"))
    elif hrs is not None and hrs >= 36.0:
        negatives.append((cfg["rules_weights"]["response_speed"] - components["response_speed"], f"slow response ({hrs:.0f} hrs)"))
    elif hrs is None:
        negatives.append((cfg["rules_weights"]["response_speed"] * 0.7, "no reply yet"))

    # Urgency
    if lead.urgency == "High":
        positives.append((components["urgency"], "high urgency"))
    elif lead.urgency == "Low":
        negatives.append((cfg["rules_weights"]["urgency"] - components["urgency"], "low urgency"))

    # Source
    if features["source_quality"] >= 0.80:
        positives.append((components["source_quality"], f"high-intent {lead.source} lead"))
    elif features["source_quality"] <= 0.45:
        negatives.append((cfg["rules_weights"]["source_quality"] - components["source_quality"], f"colder {lead.source} channel"))

    # Completeness
    if features["contact_completeness"] < 0.67:
        negatives.append((6.0, "incomplete contact info"))

    positives.sort(key=lambda x: x[0], reverse=True)
    negatives.sort(key=lambda x: x[0], reverse=True)

    hot_t = cfg["tier_thresholds"]["hot"]
    warm_t = cfg["tier_thresholds"]["warm"]

    if final_score >= hot_t:
        phrases = [p[1] for p in positives[:3]] or ["strong overall conversion signals"]
    elif final_score >= warm_t:
        phrases = [p[1] for p in positives[:2]]
        if negatives:
            phrases.append(f"but {negatives[0][1]}")
        if not phrases:
            phrases = ["moderate budget and engagement fit"]
    else:
        phrases = [n[1] for n in negatives[:3]] or ["low overall engagement and urgency"]

    sentence = ", ".join(phrases)
    return sentence[0].upper() + sentence[1:]


def score_lead_instance(lead: Lead, cfg: dict[str, Any] | None = None) -> dict[str, Any]:
    """Compute Rules + ML + Blended score and update lead fields in-place."""
    cfg = cfg or load_scoring_config()
    features = extract_features(lead, cfg)
    rules_score, components = compute_rules_score(features, cfg)
    ml_prob = predict_ml_probability(features)

    if ml_prob is not None:
        ml_score = int(round(ml_prob * 100))
        w_rules = float(cfg["blend_weights"]["rules"])
        w_ml = float(cfg["blend_weights"]["ml"])
        final_score = int(round(w_rules * rules_score + w_ml * ml_score))
    else:
        ml_score = 0
        final_score = rules_score

    final_score = max(0, min(100, final_score))
    hot_t = int(cfg["tier_thresholds"]["hot"])
    warm_t = int(cfg["tier_thresholds"]["warm"])
    tier = "Hot" if final_score >= hot_t else ("Warm" if final_score >= warm_t else "Cold")
    reason = build_one_line_reason(lead, features, components, final_score, cfg)

    lead.rules_score = rules_score
    lead.ml_score = ml_score
    lead.final_score = final_score
    lead.score_tier = tier
    lead.score_reason = reason

    return {
        "lead_id": lead.id,
        "rules_score": rules_score,
        "ml_probability": round(ml_prob, 4) if ml_prob is not None else None,
        "ml_score": ml_score,
        "final_score": final_score,
        "score_tier": tier,
        "score_reason": reason,
        "rules_breakdown": components,
        "model_used": ml_prob is not None,
    }


def rescore_all_leads(db: Session) -> dict[str, Any]:
    cfg = load_scoring_config()
    leads = db.query(Lead).all()
    counts = {"Hot": 0, "Warm": 0, "Cold": 0}
    for lead in leads:
        res = score_lead_instance(lead, cfg)
        counts[res["score_tier"]] += 1
    db.commit()
    return {
        "total_rescored": len(leads),
        "tier_counts": counts,
        "model_used": load_model_bundle() is not None,
    }


def train_model_from_db(db: Session, rescore_after: bool = True) -> dict[str, Any]:
    """Train RandomForestClassifier on closed historical leads (Won=1 vs Lost=0; zero stage leakage)."""
    cfg = load_scoring_config()
    closed_leads = db.query(Lead).filter(Lead.stage.in_(["Won", "Lost"])).all()
    if len(closed_leads) >= 16:
        training_leads = closed_leads
        target_desc = "Closed Historical Outcomes (Won=1 vs Lost=0)"
    else:
        training_leads = db.query(Lead).all()
        target_desc = "Converted (Won=1) vs Other (0)"

    if len(training_leads) < 12:
        raise ValueError("Need at least 12 leads in database to train the ML model.")

    X_rows = []
    y_rows = []
    for lead in training_leads:
        feats = extract_features(lead, cfg)
        X_rows.append([feats[col] for col in FEATURE_COLUMNS])
        y_rows.append(1 if lead.stage == "Won" else 0)

    X = np.array(X_rows, dtype=float)
    y = np.array(y_rows, dtype=int)

    positives = int(y.sum())
    if positives < 4 or (len(y) - positives) < 4:
        raise ValueError("Need at least 4 Won leads and 4 Lost leads to train the classifier.")

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, random_state=42, stratify=y
    )

    # Stratified 5-Fold CV hyperparameter tuning strictly on X_train (zero test leakage)
    n_splits = min(5, int(y_train.sum()), int(len(y_train) - y_train.sum()))
    n_splits = max(2, n_splits)
    cv = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=42)

    candidates = [
        {"n_estimators": 250, "max_depth": 3, "min_samples_leaf": 2, "class_weight": None},
        {"n_estimators": 250, "max_depth": 4, "min_samples_leaf": 2, "class_weight": None},
        {"n_estimators": 250, "max_depth": 5, "min_samples_leaf": 2, "class_weight": None},
        {"n_estimators": 250, "max_depth": 4, "min_samples_leaf": 3, "class_weight": "balanced"},
        {"n_estimators": 250, "max_depth": 6, "min_samples_leaf": 2, "class_weight": "balanced"},
    ]

    best_params = candidates[0]
    best_cv_acc = -1.0
    for params in candidates:
        cand = RandomForestClassifier(max_features="sqrt", random_state=42, **params)
        scores = cross_val_score(cand, X_train, y_train, cv=cv, scoring="accuracy")
        mean_acc = float(scores.mean())
        if mean_acc > best_cv_acc:
            best_cv_acc = mean_acc
            best_params = params

    clf = RandomForestClassifier(max_features="sqrt", random_state=42, **best_params)
    clf.fit(X_train, y_train)

    y_pred = clf.predict(X_test)
    y_prob = clf.predict_proba(X_test)[:, 1]

    accuracy = round(float(accuracy_score(y_test, y_pred)), 4)
    precision = round(float(precision_score(y_test, y_pred, zero_division=0)), 4)
    recall = round(float(recall_score(y_test, y_pred, zero_division=0)), 4)
    roc_auc = round(float(roc_auc_score(y_test, y_prob)), 4)
    cv_accuracy = round(best_cv_acc, 4)

    importances = [
        {
            "feature": col,
            "label": FEATURE_LABELS[col],
            "importance": round(float(imp), 4),
        }
        for col, imp in zip(FEATURE_COLUMNS, clf.feature_importances_)
    ]
    importances.sort(key=lambda item: item["importance"], reverse=True)

    trained_at = datetime.now(timezone.utc).replace(tzinfo=None).isoformat()
    metrics = {
        "model_type": "RandomForestClassifier (5-Fold CV Tuned, scikit-learn)",
        "target_label": target_desc,
        "leakage_guard": "Trained only on pre-conversion features; 'stage' is strictly excluded from X.",
        "trained_at": trained_at,
        "dataset_size": int(len(y)),
        "train_size": int(len(y_train)),
        "test_size": int(len(y_test)),
        "won_count": positives,
        "conversion_rate": round(positives / len(y), 4),
        "cv_accuracy": cv_accuracy,
        "accuracy": accuracy,
        "precision": precision,
        "recall": recall,
        "roc_auc": roc_auc,
        "best_params": best_params,
        "feature_importances": importances,
    }

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    bundle = {
        "model": clf,
        "feature_columns": FEATURE_COLUMNS,
        "feature_labels": FEATURE_LABELS,
        "metrics": metrics,
    }
    joblib.dump(bundle, MODEL_PATH)
    with METRICS_PATH.open("w", encoding="utf-8") as fh:
        json.dump(metrics, fh, indent=2)

    clear_model_cache()

    rescore_summary = rescore_all_leads(db) if rescore_after else None
    return {
        "metrics": metrics,
        "rescore_summary": rescore_summary,
    }


def get_model_info() -> dict[str, Any]:
    cfg = load_scoring_config()
    bundle = load_model_bundle()
    metrics = bundle["metrics"] if bundle else None
    return {
        "model_ready": bundle is not None,
        "model_path": str(MODEL_PATH),
        "metrics": metrics,
        "scoring_config": cfg,
    }
