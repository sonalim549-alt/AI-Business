"""Pytest suite covering System, Follow-ups, Business Profile, Content, Social, Campaigns & Analytics APIs."""


def test_health_and_demo_mode_endpoints(client):
    r_health = client.get("/api/v1/health")
    assert r_health.status_code == 200
    body = r_health.json()
    assert body["status"] == "ok"
    assert body["leads_in_db"] >= 1

    r_demo = client.post("/api/v1/system/demo-mode", json={"enabled": True})
    assert r_demo.status_code == 200
    assert r_demo.json()["demo_mode"] is True


def test_followups_end_to_end_human_in_the_loop(client):
    lead = client.post(
        "/api/v1/leads",
        json={
            "name": "Pytest Followup Lead",
            "email": "pytest.fu@example.com",
            "phone": "+91 98111-90001",
            "city": "Kota",
            "business_vertical": "Coaching Institute",
            "source": "WhatsApp",
            "stage": "New",
            "budget": 140000,
            "urgency": "High",
            "need": "2-Year NEET Batch",
            "replies_count": 2,
            "site_visits": 2,
            "response_time_hours": 1.2,
        },
    ).json()
    lid = lead["id"]

    try:
        # Generate score sequence
        r_seq = client.post(
            "/api/v1/followups/sequence",
            json={"lead_id": lid, "channel": "WhatsApp", "tone": "friendly", "language": "Hinglish"},
        )
        assert r_seq.status_code == 201
        steps = r_seq.json()
        assert len(steps) in (2, 3)
        assert all(s["status"] == "Pending" for s in steps)

        # Approve & Send Step 1 in Demo Mode -> must move New -> Contacted
        r_send = client.post(
            f"/api/v1/followups/{steps[0]['id']}/approve",
            json={"send_now": True, "demo_mode": True},
        )
        assert r_send.status_code == 200
        assert r_send.json()["status"] == "Sent"
        assert r_send.json()["delivery_mode"] == "simulated"

        # Reject Step 2
        r_rej = client.post(f"/api/v1/followups/{steps[1]['id']}/reject", json={"reason": "Not needed"})
        assert r_rej.status_code == 200
        assert r_rej.json()["status"] == "Skipped"

        # Verify stage moved to Contacted
        lead_after = client.get(f"/api/v1/leads/{lid}").json()
        assert lead_after["stage"] == "Contacted"

        # Simulate lead reply
        r_rep = client.post(
            f"/api/v1/followups/leads/{lid}/simulate-reply",
            json={"channel": "WhatsApp", "reply_text": "Yes, visiting tomorrow!"},
        )
        assert r_rep.status_code == 200
        assert r_rep.json()["needs_attention"] is False
    finally:
        client.delete(f"/api/v1/leads/{lid}")


def test_business_profile_content_social_and_campaigns(client):
    # Business Profile
    r_prof = client.get("/api/v1/business-profile")
    assert r_prof.status_code == 200
    assert r_prof.json()["business_name"]

    # Content Marketing Generate + Save + Delete
    r_gen = client.post(
        "/api/v1/content/generate",
        json={
            "topic": "RERA 3BHK Checklist Pune",
            "content_type": "Blog Post",
            "tone": "Friendly",
            "language": "Hinglish",
            "use_rag": False,
        },
    )
    assert r_gen.status_code == 200
    c_gen = r_gen.json()
    assert len(c_gen["seo_keywords"]) >= 3
    assert "whatsapp" in c_gen["channel_rewrites"]

    r_save = client.post(
        "/api/v1/content/library",
        json={
            "topic": c_gen["topic"],
            "content_type": c_gen["content_type"],
            "tone": c_gen["tone"],
            "language": c_gen["language"],
            "seo_keywords": c_gen["seo_keywords"],
            "outline": "\n".join(c_gen["outline"]),
            "draft": c_gen["full_draft"],
            "meta_title": c_gen["meta_title"],
            "meta_description": c_gen["meta_description"],
            "channel_rewrites": c_gen["channel_rewrites"],
        },
    )
    assert r_save.status_code == 201
    cid = r_save.json()["id"]
    client.delete(f"/api/v1/content/library/{cid}")

    # Campaign Generator + Delete
    r_camp = client.post(
        "/api/v1/campaigns/generate",
        json={
            "product": "2BHK Ready Flats",
            "goal": "Generate 50 site visits",
            "budget": 80000,
            "target_audience": "Salaried couples in Pune",
            "duration": "4 Weeks",
        },
    )
    assert r_camp.status_code == 201
    camp = r_camp.json()
    assert sum(ch["budget_share_pct"] for ch in camp["recommended_channels"]) == 100
    assert "variant_a" in camp["ab_ad_copy"] and "variant_b" in camp["ab_ad_copy"]
    client.delete(f"/api/v1/campaigns/{camp['id']}")


def test_analytics_overview_insights_and_exports(client):
    r_ov = client.get("/api/v1/analytics/overview")
    assert r_ov.status_code == 200
    ov = r_ov.json()
    assert ov["kpis"]["total_leads"] >= 1
    assert len(ov["conversion_funnel"]) == 4
    assert ov["before_vs_after"]["is_demo_estimate"] is True

    r_ins = client.post("/api/v1/analytics/ai-insights", json={})
    assert r_ins.status_code == 200
    ins = r_ins.json()
    assert 4 <= len(ins["insights"]) <= 6

    r_csv = client.get("/api/v1/analytics/export/csv")
    assert r_csv.status_code == 200 and b"KPI SUMMARY" in r_csv.content

    r_pdf = client.get("/api/v1/analytics/export/pdf")
    assert r_pdf.status_code == 200 and r_pdf.content.startswith(b"%PDF-")
