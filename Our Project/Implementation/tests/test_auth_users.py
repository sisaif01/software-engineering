"""TC-AUTH and TC-USER: sign-in, roles and account management."""

from conftest import login


def test_login_success_and_me(client, data):  # REQ-AUTH-04
    login(client, "student1@campus.example.com")
    me = client.get("/api/auth/me").json()
    assert me["role"] == "student" and me["student_number"] == "20260001"


def test_login_wrong_password(client, data):  # REQ-AUTH-04
    r = client.post("/api/auth/login", json={"email": "student1@campus.example.com", "password": "wrong-pass"})
    assert r.status_code == 401 and r.json()["detail"] == "Incorrect email or password."


def test_protected_route_needs_sign_in(client, data):
    assert client.get("/api/courses").status_code == 401


def test_logout_ends_session(client, data):  # REQ-AUTH-06
    login(client, "student1@campus.example.com")
    client.post("/api/auth/logout")
    assert client.get("/api/auth/me").status_code == 401


def test_passwords_are_hashed(db, data):  # REQ-AUTH-07
    user = db.get(type(data["admin"]), data["admin"].user_id)
    assert user.password_hash.startswith("pbkdf2_sha256$") and "Password123" not in user.password_hash


def test_role_enforced_on_server(client, data):  # REQ-AUTH-05
    login(client, "student1@campus.example.com")
    assert client.get("/api/users").status_code == 403


def test_admin_creates_student_and_duplicates_rejected(client, data):  # REQ-AUTH-01/02/03
    login(client, "admin@campus.example.com")
    new = {
        "email": "new@campus.example.com",
        "full_name": "New Student",
        "password": "Welcome123",
        "role": "student",
        "student_number": "20260099",
        "dept_id": data["dept"].dept_id,
    }
    assert client.post("/api/users", json=new).status_code == 201
    assert client.post("/api/users", json=new).status_code == 409  # same email
    other = dict(new, email="other@campus.example.com")
    r = client.post("/api/users", json=other)
    assert r.status_code == 409 and "20260099" in r.json()["detail"]  # same student number
    missing = dict(new, email="x@campus.example.com", student_number=None)
    r = client.post("/api/users", json=missing)
    assert r.status_code == 422 and "student_number is required" in r.json()["detail"]


def test_search_and_deactivate(client, data):  # REQ-USER-03/05
    login(client, "admin@campus.example.com")
    found = client.get("/api/users", params={"q": "student one"}).json()
    assert [u["email"] for u in found] == ["student1@campus.example.com"]
    r = client.patch(f"/api/users/{data['s1'].user_id}", json={"is_active": False})
    assert r.status_code == 200 and r.json()["is_active"] is False
    client.post("/api/auth/logout")
    r = client.post("/api/auth/login", json={"email": "student1@campus.example.com", "password": "Password123"})
    assert r.status_code == 401 and "deactivated" in r.json()["detail"]


def test_admin_cannot_deactivate_self(client, data):
    login(client, "admin@campus.example.com")
    assert client.patch(f"/api/users/{data['admin'].user_id}", json={"is_active": False}).status_code == 400
