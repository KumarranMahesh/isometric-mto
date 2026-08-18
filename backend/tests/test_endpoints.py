import time


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_extract_happy_path(client, png_bytes):
    r = client.post("/api/extract", files={"file": ("iso.png", png_bytes, "image/png")})
    assert r.status_code == 200
    body = r.json()
    assert body["source"] == "mock"
    cats = {i["category"] for i in body["items"]}
    assert {"PIPE", "FITTING", "FLANGE", "GASKET", "BOLT"} <= cats
    # totals are self-consistent
    assert body["summary"]["gaskets"] == body["summary"]["bolt_sets"]


def test_async_flow_and_csv(client, png_bytes):
    up = client.post("/api/upload", files={"file": ("iso.png", png_bytes, "image/png")})
    assert up.status_code == 202
    job_id = up.json()["job_id"]

    status = None
    for _ in range(30):
        status = client.get(f"/api/mto/{job_id}").json()
        if status["status"] in ("done", "error"):
            break
        time.sleep(0.1)
    assert status["status"] == "done"

    csv = client.get(f"/api/mto/{job_id}/csv")
    assert csv.status_code == 200
    assert csv.headers["content-type"].startswith("text/csv")
    assert b"item_no,category" in csv.content


def test_oversize_returns_400(client):
    big = b"%PDF-" + b"0" * (21 * 1024 * 1024)
    r = client.post("/api/extract", files={"file": ("big.pdf", big, "application/pdf")})
    assert r.status_code == 400


def test_unsupported_type_rejected(client):
    r = client.post("/api/upload", files={"file": ("x.txt", b"hello", "text/plain")})
    assert r.status_code == 415


def test_unknown_job_404(client):
    assert client.get("/api/mto/doesnotexist").status_code == 404


def test_image_endpoint_returns_png(client, png_bytes):
    up = client.post("/api/upload", files={"file": ("iso.png", png_bytes, "image/png")})
    job_id = up.json()["job_id"]
    status = None
    for _ in range(30):
        status = client.get(f"/api/mto/{job_id}").json()
        if status["status"] in ("done", "error"):
            break
        time.sleep(0.1)
    img = client.get(f"/api/mto/{job_id}/image")
    assert img.status_code == 200
    assert img.headers["content-type"] == "image/png"
    assert img.content[:8] == b"\x89PNG\r\n\x1a\n"
