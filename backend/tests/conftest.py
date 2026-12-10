import os
os.environ["DATABASE_URL"] = "sqlite:///./test_campusnest.db"
os.environ["JWT_SECRET"] = "test-only-secret-change-me"
os.environ["CORS_ORIGINS"] = "http://localhost:5173"
os.environ.pop("BOOTSTRAP_ADMIN_EMAIL", None)
os.environ.pop("BOOTSTRAP_ADMIN_PASSWORD", None)

import pytest
from datetime import date
from fastapi.testclient import TestClient
from app.main import app
from app.database import Base, engine, SessionLocal
from app.models import User, Student, Hostel, Room, RoomAllocation
from app.auth import hash_password

@pytest.fixture(scope="session", autouse=True)
def prepare_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db=SessionLocal()
    try:
        student_user=User(full_name="Test Student",email="student@gsv.ac.in",password_hash=hash_password("StudentDemo123!"),role="STUDENT",is_active=True)
        admin_user=User(full_name="Test Admin",email="admin@gsv.ac.in",password_hash=hash_password("AdminDemo123!"),role="ADMIN",is_active=True)
        manager_user=User(full_name="Test Manager",email="manager@gsv.ac.in",password_hash=hash_password("ManagerDemo123!"),role="MESS_MANAGER",is_active=True)
        warden_user=User(full_name="Test Warden",email="warden@gsv.ac.in",password_hash=hash_password("WardenDemo123!"),role="WARDEN",is_active=True)
        db.add_all([student_user,admin_user,manager_user,warden_user]); db.flush()
        student=Student(user_id=student_user.id,enrollment_no="24AI001",department="AI & Data Science",gender="Male",academic_year=2)
        hostel=Hostel(name="Highspeed (NHSRCL)",gender_policy="BOYS")
        db.add_all([student,hostel]); db.flush()
        room=Room(hostel_id=hostel.id,room_number="H-301",capacity=3,monthly_fee=0)
        db.add(room); db.flush()
        db.add(RoomAllocation(student_id=student.id,room_id=room.id,start_date=date.today(),status="ACTIVE"))
        db.commit()
    finally:
        db.close()
    yield
    Base.metadata.drop_all(bind=engine)

@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c
