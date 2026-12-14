"""Pytest suite for Module 1: Intelligent Lead Management CRUD, CSV import & extraction."""


def test_lead_crud_duplicate_stage_and_activity(client):
    payload = {
        "name": "Pytest Aarav Sharma",
        "email": "pytest.aarav.sharma@example.com",
        "phone": "+91 98100-55443",
        "city": "Pune",
        "business_vertical": "Real Estate",
        "source": "WhatsApp",
        "stage": "New",
        "budget": 9500000,
        "urgency": "High",
        "need": "3BHK Ready-to-Move Flat in Baner",
    }

    # Create
    r_create = client.post("/api/v1/leads", json=payload)
    assert r_create.status_code == 201, r_create.text
    lead = r_create.json()
    lid = lead["id"]
    assert lead["name"] == payload["name"]
    assert lead["stage"] == "New"

    try:
        # Duplicate email/phone blocked with 409 Conflict
        r_dup = client.post("/api/v1/leads", json=payload)
        assert r_dup.status_code == 409

        # Search & Filter
        r_list = client.get("/api/v1/leads", params={"search": "Pytest Aarav", "stage": "New"})
        assert r_list.status_code == 200
        assert any(item["id"] == lid for item in r_list.json()["items"])

        # Edit
        r_edit = client.put(f"/api/v1/leads/{lid}", json={"city": "Bengaluru", "budget": 11000000})
        assert r_edit.status_code == 200
        assert r_edit.json()["city"] == "Bengaluru"
        assert r_edit.json()["budget"] == 11000000

        # Move stage + log note
        r_stage = client.patch(
            f"/api/v1/leads/{lid}/stage",
            json={"stage": "Qualified", "note": "Home loan pre-approved"},
        )
        assert r_stage.status_code == 200
        assert r_stage.json()["stage"] == "Qualified"

        r_act = client.post(
            f"/api/v1/leads/{lid}/activities",
            json={"activity_type": "call", "content": "Scheduled weekend site visit"},
        )
        assert r_act.status_code == 201

        detail = client.get(f"/api/v1/leads/{lid}").json()
        assert len(detail["activities"]) >= 3
    finally:
        # Delete cleanup
        r_del = client.delete(f"/api/v1/leads/{lid}")
        assert r_del.status_code == 200
        assert client.get(f"/api/v1/leads/{lid}").status_code == 404


def test_extract_from_message_and_csv_duplicate_detection(client):
    msg = (
        "Namaste, my name is Pytest Meera Nair. Looking for 3BHK flat in Whitefield, Bengaluru "
        "around 1.25 Cr urgently this weekend. Phone +91 98711-22339."
    )
    r_ext = client.post(
        "/api/v1/leads/extract-and-create",
        json={"raw_message": msg, "source": "WhatsApp", "auto_create": True},
    )
    assert r_ext.status_code == 200
    data = r_ext.json()
    assert data["created"] is True
    assert data["extracted"]["budget"] == 12500000.0
    assert data["extracted"]["urgency"] == "High"
    ext_id = data["lead"]["id"]

    try:
        # Second submission should detect duplicate phone
        r_ext_dup = client.post(
            "/api/v1/leads/extract-and-create",
            json={"raw_message": msg, "source": "WhatsApp", "auto_create": True},
        ).json()
        assert r_ext_dup["duplicate_found"] is True
        assert r_ext_dup["created"] is False
    finally:
        client.delete(f"/api/v1/leads/{ext_id}")

    # CSV import with 1 email dup + 1 phone dup
    csv_body = (
        "name,email,phone,city,business_vertical,source,stage,budget,urgency,need\n"
        "Pytest CSV One,pytest.csv1@example.com,+91 90123-45671,Pune,Real Estate,WhatsApp,New,8500000,High,3BHK\n"
        "Pytest CSV Two,pytest.csv2@example.com,+91 90123-45672,Kota,Coaching Institute,Referral,New,125000,High,NEET\n"
        "Pytest CSV Dup Email,pytest.csv1@example.com,+91 90123-99999,Pune,Real Estate,Website,New,7000000,Low,Dup\n"
        "Pytest CSV Dup Phone,pytest.csv4@example.com,9012345672,Kota,Coaching Institute,Instagram,New,95000,Medium,Dup\n"
    )
    r_csv = client.post(
        "/api/v1/leads/import-csv",
        files={"file": ("pytest_leads.csv", csv_body.encode("utf-8"), "text/csv")},
    )
    assert r_csv.status_code == 200
    rep = r_csv.json()
    try:
        assert rep["created_count"] == 2
        assert rep["skipped_duplicates_count"] == 2
        assert rep["error_count"] == 0
    finally:
        for cid in rep["created_ids"]:
            client.delete(f"/api/v1/leads/{cid}")
