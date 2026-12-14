"""Pytest suite for Security Headers, Upload Size Caps & Zero-Friction Judge Demo Access."""


def test_security_headers_and_open_demo_default(client):
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    assert resp.headers.get("x-content-type-options") == "nosniff"
    assert resp.headers.get("x-frame-options") == "DENY"
    assert resp.headers.get("referrer-policy") == "strict-origin-when-cross-origin"
    assert "camera=()" in (resp.headers.get("permissions-policy") or "")
    # Judges must not hit a password wall by default
    assert resp.json()["admin_protected"] is False


def test_csv_upload_size_limit_enforced(client):
    oversized = b"name,email\n" + (b"a" * (5 * 1024 * 1024 + 10))
    resp = client.post(
        "/api/v1/leads/import-csv",
        files={"file": ("huge.csv", oversized, "text/csv")},
    )
    assert resp.status_code == 413


def test_rag_upload_size_limit_and_extension_enforced(client):
    bad_ext = client.post(
        "/api/v1/rag/documents/upload",
        files={"file": ("malware.exe", b"not allowed", "application/octet-stream")},
    )
    assert bad_ext.status_code == 400

    oversized = b"x" * (10 * 1024 * 1024 + 10)
    too_big = client.post(
        "/api/v1/rag/documents/upload",
        files={"file": ("huge.txt", oversized, "text/plain")},
    )
    assert too_big.status_code == 413
