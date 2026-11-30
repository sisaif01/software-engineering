"""TC-NOTICE, TC-MAP and TC-ADM: announcements, campus map and admissions."""
from conftest import login


def test_announcement_audiences(client, data):  # REQ-NOTICE-01/02/03
    login(client, "prof@campus.example.com")
    for audience in ("all", "students", "faculty"):
        r = client.post("/api/announcements", json={"title": f"For {audience}", "body": "Details", "audience": audience})
        assert r.status_code == 201
    client.post("/api/auth/logout")
    login(client, "student1@campus.example.com")
    titles = {a["title"] for a in client.get("/api/announcements").json()}
    assert titles == {"For all", "For students"}
    assert client.post("/api/announcements", json={"title": "Hi", "body": "x"}).status_code in (403, 422)


def test_announcement_edit_and_withdraw(client, data):  # REQ-NOTICE-04/05
    login(client, "prof@campus.example.com")
    aid = client.post("/api/announcements", json={"title": "Lab closed", "body": "Friday"}).json()["announcement_id"]
    client.post("/api/auth/logout")
    login(client, "prof2@campus.example.com")
    assert client.patch(f"/api/announcements/{aid}", json={"title": "Changed"}).status_code == 403
    client.post("/api/auth/logout")
    login(client, "prof@campus.example.com")
    r = client.patch(f"/api/announcements/{aid}", json={"body": "Friday and Saturday"})
    assert r.json()["body"] == "Friday and Saturday" and r.json()["updated_at"] is not None
    assert client.patch(f"/api/announcements/{aid}", json={"withdraw": True}).json()["status"] == "withdrawn"
    client.post("/api/auth/logout")
    login(client, "student1@campus.example.com")
    assert client.get("/api/announcements").json() == []


def test_campus_map_search_and_admin(client, data):  # REQ-MAP-01/02/03/04
    login(client, "student1@campus.example.com")
    found = client.get("/api/buildings", params={"q": "engineering"}).json()
    assert found[0]["name"] == "Engineering Hall" and {r["room_no"] for r in found[0]["rooms"]} == {"101", "301"}
    assert client.post("/api/buildings", json={"name": "Library"}).status_code == 403
    client.post("/api/auth/logout")
    login(client, "admin@campus.example.com")
    r = client.post("/api/buildings", json={"name": "Library", "floors": 3, "map_x": 70, "map_y": 55})
    assert r.status_code == 201
    assert client.post("/api/buildings", json={"name": "library"}).status_code == 409


def test_admission_workflow_and_conversion(client, data):  # REQ-ADM-01/02/03/04
    login(client, "admin@campus.example.com")
    r = client.post("/api/applicants", json={"full_name": "Kim Minji", "email": "minji@example.com",
                                             "dept_id": data["dept"].dept_id})
    assert r.status_code == 201 and r.json()["application_ref"].startswith("APP-")
    aid = r.json()["applicant_id"]
    assert client.post(f"/api/applicants/{aid}/convert", json={"initial_password": "Welcome123"}).status_code == 400
    assert client.post(f"/api/applicants/{aid}/status", json={"status": "accepted"}).status_code == 400  # must be reviewed first
    client.post(f"/api/applicants/{aid}/status", json={"status": "under_review"})
    r = client.post(f"/api/applicants/{aid}/status", json={"status": "accepted"})
    assert [h["status"] for h in r.json()["history"]] == ["submitted", "under_review", "accepted"]
    r = client.post(f"/api/applicants/{aid}/convert", json={"initial_password": "Welcome123"})
    assert r.status_code == 200 and r.json()["student_id"] is not None
    assert client.post(f"/api/applicants/{aid}/convert", json={"initial_password": "Welcome123"}).status_code == 409
    client.post("/api/auth/logout")
    login(client, "minji@example.com", "Welcome123")
    assert client.get("/api/auth/me").json()["role"] == "student"


def test_health_and_security_headers(client):
    r = client.get("/api/health")
    assert r.json() == {"status": "ok"} and r.headers["X-Frame-Options"] == "DENY"
