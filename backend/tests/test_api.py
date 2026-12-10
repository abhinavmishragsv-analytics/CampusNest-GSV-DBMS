def login(client, email="student@gsv.ac.in", password="StudentDemo123!"):
    r=client.post("/api/auth/login",json={"email":email,"password":password})
    assert r.status_code==200, r.text
    return {"Authorization":f"Bearer {r.json()['access_token']}"}

def test_health(client):
    assert client.get("/api/health").json()["status"]=="ok"

def test_login_and_dashboard(client):
    headers=login(client)
    response=client.get("/api/student/dashboard",headers=headers)
    assert response.status_code==200
    assert response.json()["room"]["room_number"]=="H-301"

def test_wrong_password_rejected(client):
    response=client.post("/api/auth/login",json={"email":"student@gsv.ac.in","password":"wrong"})
    assert response.status_code==401

def test_student_can_create_complaint(client):
    headers=login(client)
    response=client.post("/api/complaints",headers=headers,json={"category":"WIFI","description":"Wi-Fi is not working in the study area."})
    assert response.status_code==201
    assert response.json()["status"]=="OPEN"

def test_student_cannot_access_admin_analytics(client):
    headers=login(client)
    response=client.get("/api/admin/analytics",headers=headers)
    assert response.status_code==403

def test_student_dashboard_includes_common_mess(client):
    headers=login(client)
    response=client.get("/api/student/dashboard",headers=headers)
    assert response.status_code==200
    assert response.json()["common_mess"] == {"included": True, "status": "ACTIVE"}

def test_menu_requires_auth(client):
    assert client.get("/api/mess/menu").status_code==401


def test_non_gsv_email_rejected(client):
    response=client.post("/api/auth/login",json={"email":"student@gmail.com","password":"anything"})
    assert response.status_code==401

def test_student_signup_requires_matching_imported_record(client):
    from app.database import SessionLocal
    from app.models import User, Student
    from app.auth import hash_password
    db = SessionLocal()
    try:
        pending = User(full_name="Pending Student", email="pending@gsv.ac.in", password_hash=hash_password("temporary-long-password"), role="STUDENT", is_active=False)
        db.add(pending); db.flush()
        db.add(Student(user_id=pending.id, enrollment_no="24AI999", department="AI & Data Science", academic_year=2))
        db.commit()
    finally:
        db.close()
    response = client.post("/api/auth/signup", json={"email":"pending@gsv.ac.in", "enrollment_no":"24AI999", "password":"StudentNewPass123"})
    assert response.status_code == 201, response.text
    assert client.post("/api/auth/login", json={"email":"pending@gsv.ac.in", "password":"StudentNewPass123"}).status_code == 200
    from app.database import SessionLocal
    from app.models import Student
    db=SessionLocal()
    try:
        assert db.query(Student).filter_by(enrollment_no="24AI999").one().enrollment_no == "24AI999"
    finally:
        db.close()

def test_student_signup_rejects_email_enrollment_mismatch(client):
    response = client.post("/api/auth/signup", json={"email":"student@gsv.ac.in", "enrollment_no":"24AI999", "password":"StudentNewPass123"})
    assert response.status_code == 404

def test_mess_manager_only_sees_food_complaints(client):
    student_headers = login(client)
    client.post("/api/complaints", headers=student_headers, json={"category":"FOOD", "description":"The lunch item was undercooked."})
    client.post("/api/complaints", headers=student_headers, json={"category":"PLUMBING", "description":"The bathroom tap is leaking."})
    manager_headers = login(client, "manager@gsv.ac.in", "ManagerDemo123!")
    response = client.get("/api/complaints", headers=manager_headers)
    assert response.status_code == 200
    assert response.json()
    assert all(row["category"] == "FOOD" for row in response.json())

def test_mess_manager_cannot_update_residence_complaint(client):
    student_headers = login(client)
    created = client.post("/api/complaints", headers=student_headers, json={"category":"PLUMBING", "description":"The bathroom tap is leaking."})
    manager_headers = login(client, "manager@gsv.ac.in", "ManagerDemo123!")
    response = client.patch(f"/api/complaints/{created.json()['id']}", headers=manager_headers, json={"status":"RESOLVED"})
    assert response.status_code == 403

def test_student_can_rate_menu_item_and_update_rating(client):
    from datetime import date
    from app.database import SessionLocal
    from app.models import MenuItem, Feedback
    db = SessionLocal()
    try:
        item = MenuItem(name="Poha", meal_type="BREAKFAST", serving_date=date.today())
        db.add(item); db.commit(); db.refresh(item)
        item_id = item.id
    finally:
        db.close()
    student_headers = login(client)
    first = client.post("/api/feedback", headers=student_headers, json={"menu_item_id":item_id,"rating":4,"comments":"Good taste."})
    assert first.status_code == 201, first.text
    second = client.post("/api/feedback", headers=student_headers, json={"menu_item_id":item_id,"rating":5,"comments":"Excellent."})
    assert second.status_code == 201, second.text
    db = SessionLocal()
    try:
        assert db.query(Feedback).filter_by(menu_item_id=item_id).count() == 1
        assert db.query(Feedback).filter_by(menu_item_id=item_id).one().rating == 5
    finally:
        db.close()
    manager_headers = login(client, "manager@gsv.ac.in", "ManagerDemo123!")
    reviews = client.get("/api/mess/reviews", headers=manager_headers)
    assert reviews.status_code == 200
    assert reviews.json()[0]["item_name"] == "Poha"
    assert reviews.json()[0]["rating"] == 5

def test_student_cannot_view_mess_reviews(client):
    headers = login(client)
    assert client.get("/api/mess/reviews", headers=headers).status_code == 403


def test_warden_only_sees_non_food_complaints(client):
    student_headers = login(client)
    client.post("/api/complaints", headers=student_headers, json={"category":"FOOD", "description":"The lunch item was undercooked."})
    client.post("/api/complaints", headers=student_headers, json={"category":"PLUMBING", "description":"The bathroom tap is leaking."})
    warden_headers = login(client, "warden@gsv.ac.in", "WardenDemo123!")
    response = client.get("/api/complaints", headers=warden_headers)
    assert response.status_code == 200
    assert response.json()
    assert all(row["category"] != "FOOD" for row in response.json())


def test_admin_can_view_all_complaint_categories(client):
    student_headers = login(client)
    client.post("/api/complaints", headers=student_headers, json={"category":"FOOD", "description":"The lunch item was undercooked."})
    client.post("/api/complaints", headers=student_headers, json={"category":"PLUMBING", "description":"The bathroom tap is leaking."})
    admin_headers = login(client, "admin@gsv.ac.in", "AdminDemo123!")
    response = client.get("/api/complaints", headers=admin_headers)
    assert response.status_code == 200
    assert {row["category"] for row in response.json()} >= {"FOOD", "PLUMBING"}


def test_meal_attendance_endpoint_is_not_part_of_campusnest(client):
    headers = login(client)
    response = client.post("/api/mess/attendance?menu_item_id=1", headers=headers)
    assert response.status_code == 404
