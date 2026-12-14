"""Pytest suite for Module 2: AI Lead Scoring (bounds 0-100, labels, zero leakage, auto-rescore)."""

from backend.services.scoring_service import FEATURE_COLUMNS


def _expected_tier(score: int) -> str:
    if score >= 70:
        return "Hot"
    if score >= 40:
        return "Warm"
    return "Cold"


def test_zero_stage_leakage_in_model_features():
    assert "stage" not in FEATURE_COLUMNS
    assert not any("won" in col.lower() or "lost" in col.lower() for col in FEATURE_COLUMNS)


def test_scoring_bounds_labels_and_auto_rescore(client):
    # Create a low-signal Cold lead
    cold_payload = {
        "name": "Pytest Scoring Prospect",
        "email": "pytest.scoring@example.com",
        "phone": "+91 90001-55551",
        "city": "Indore",
        "business_vertical": "Real Estate",
        "source": "Cold Email",
        "stage": "New",
        "budget": 1800000,
        "urgency": "Low",
        "need": "Just checking rates",
        "email_opens": 0,
        "site_visits": 0,
        "replies_count": 0,
    }
    r_create = client.post("/api/v1/leads", json=cold_payload)
    assert r_create.status_code == 201
    lead = r_create.json()
    lid = lead["id"]

    try:
        assert 0 <= lead["rules_score"] <= 100
        assert 0 <= lead["ml_score"] <= 100
        assert 0 <= lead["final_score"] <= 100
        assert lead["score_tier"] == _expected_tier(lead["final_score"])
        assert lead["score_reason"]

        # Upgrade engagement & urgency -> must auto-rescore higher and flip to Hot
        r_upd = client.put(
            f"/api/v1/leads/{lid}",
            json={
                "source": "Referral",
                "budget": 14500000,
                "urgency": "High",
                "need": "Ready to book 3BHK flat - site visit tomorrow",
                "email_opens": 6,
                "site_visits": 3,
                "replies_count": 4,
                "response_time_hours": 0.8,
            },
        )
        assert r_upd.status_code == 200
        hot_lead = r_upd.json()
        assert 0 <= hot_lead["final_score"] <= 100
        assert hot_lead["final_score"] > lead["final_score"] + 25
        assert hot_lead["score_tier"] == "Hot"
        assert hot_lead["score_tier"] == _expected_tier(hot_lead["final_score"])

        # Explicit score single lead endpoint
        r_single = client.post(f"/api/v1/scoring/score/{lid}")
        assert r_single.status_code == 200
        sc = r_single.json()
        assert 0 <= sc["final_score"] <= 100
        assert sc["score_tier"] == _expected_tier(sc["final_score"])
        assert "rules_breakdown" in sc
    finally:
        client.delete(f"/api/v1/leads/{lid}")


def test_model_info_and_call_today_priority_order(client):
    r_info = client.get("/api/v1/scoring/model-info")
    assert r_info.status_code == 200
    info = r_info.json()
    assert info["model_ready"] is True
    assert info["metrics"]["accuracy"] >= 0.70

    r_call = client.get("/api/v1/scoring/call-today", params={"limit": 20})
    assert r_call.status_code == 200
    leads = r_call.json()
    assert len(leads) > 0
    assert all(l["stage"] in ("New", "Contacted", "Qualified") for l in leads)
    scores = [l["final_score"] for l in leads]
    assert scores == sorted(scores, reverse=True)
    for l in leads:
        assert 0 <= l["final_score"] <= 100
        assert l["score_tier"] == _expected_tier(l["final_score"])
