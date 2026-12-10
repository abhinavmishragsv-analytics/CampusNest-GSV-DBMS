from datetime import date, datetime
from decimal import Decimal
from fastapi import FastAPI, Depends, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import func, inspect, text
from openpyxl import load_workbook
from io import BytesIO
import secrets
import re
from .config import settings
from .database import Base, engine, get_db
from . import models
from .models import User, Student, Hostel, Room, RoomAllocation, MenuItem, Complaint, Feedback
from .schemas import LoginIn, ComplaintIn, ComplaintStatusIn, FeedbackIn, MenuCreate, MenuUpdate, StudentSignupIn, StaffCreateIn, StaffSignupIn
from .auth import verify_password, hash_password, create_access_token, get_current_user, require_roles
from .seed import seed_demo

app = FastAPI(title=settings.app_name, version="1.0.0", description="Campus hostel and mess operations API")
app.add_middleware(CORSMiddleware, allow_origins=[x.strip() for x in settings.cors_origins.split(",") if x.strip()], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)
    # Lightweight forward-compatible additions for existing local MySQL volumes.
    inspector = inspect(engine)
    if "students" in inspector.get_table_names():
        columns = {c["name"] for c in inspector.get_columns("students")}
        with engine.begin() as conn:
            if "gender" not in columns:
                conn.execute(text("ALTER TABLE students ADD COLUMN gender VARCHAR(20) NULL"))
            if "phone" not in columns:
                conn.execute(text("ALTER TABLE students ADD COLUMN phone VARCHAR(20) NULL"))
    user_columns = {c["name"] for c in inspector.get_columns("users")} if "users" in inspector.get_table_names() else set()
    if "users" in inspector.get_table_names() and "activation_token" not in user_columns:
        with engine.begin() as conn:
            conn.execute(text("ALTER TABLE users ADD COLUMN activation_token VARCHAR(128) NULL"))
    if "menu_items" in inspector.get_table_names():
        menu_columns = {c["name"]: c for c in inspector.get_columns("menu_items")}
        description_col = menu_columns.get("description")
        if engine.dialect.name == "mysql" and description_col and getattr(description_col["type"], "length", None):
            with engine.begin() as conn:
                conn.execute(text("ALTER TABLE menu_items MODIFY description TEXT NULL"))
    with next(get_db()) as db:
        seed_demo(db, settings.bootstrap_admin_email, settings.bootstrap_admin_password)

@app.get("/api/health")
def health(): return {"status":"ok", "service":"CampusNest API"}

@app.post("/api/auth/login")
def login(payload: LoginIn, db: Session = Depends(get_db)):
    if not payload.email.lower().endswith("@gsv.ac.in"):
        raise HTTPException(status_code=401, detail="Only verified GSV email accounts are permitted")
    user = db.query(User).filter(func.lower(User.email) == payload.email.lower()).first()
    if not user or not user.is_active or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    return {"access_token": create_access_token(user), "token_type":"bearer", "user":{"id":user.id,"full_name":user.full_name,"email":user.email,"role":user.role}}

@app.post("/api/auth/signup", status_code=201)
def student_signup(payload: StudentSignupIn, db: Session = Depends(get_db)):
    email = payload.email.lower().strip()
    if not email.endswith("@gsv.ac.in"):
        raise HTTPException(400, "Use your official @gsv.ac.in email address")
    enrollment = payload.enrollment_no.strip().upper()
    student = db.query(Student).filter(func.upper(Student.enrollment_no) == enrollment).first()
    if not student:
        raise HTTPException(404, "Student record not found. Ask the CampusNest administrator to import the GSV student workbook.")
    account = db.get(User, student.user_id)
    if not account or account.email.lower() != email:
        raise HTTPException(400, "The email and enrollment number do not match the imported GSV student record")
    if account.is_active:
        raise HTTPException(409, "This student account is already registered. Please sign in.")
    account.password_hash = hash_password(payload.password)
    account.is_active = True
    account.activation_token = None
    db.commit()
    return {"message": "Student account created successfully. You can now sign in.", "role": "STUDENT"}

@app.post("/api/auth/staff-signup", status_code=201)
def staff_signup(payload: StaffSignupIn, db: Session = Depends(get_db)):
    email = payload.email.lower().strip()
    if not email.endswith("@gsv.ac.in"):
        raise HTTPException(400, "Use an official @gsv.ac.in email address")
    account = db.query(User).filter(func.lower(User.email) == email).first()
    if not account or account.role not in {"MESS_MANAGER", "WARDEN"} or not account.activation_token:
        raise HTTPException(400, "No pending staff invitation exists for this email")
    if not secrets.compare_digest(account.activation_token, payload.activation_code.strip()):
        raise HTTPException(400, "Invalid staff invitation code")
    account.password_hash = hash_password(payload.password)
    account.activation_token = None
    account.is_active = True
    db.commit()
    return {"message": "Staff account activated. You can now sign in.", "role": account.role}

@app.get("/api/auth/me")
def me(user: User = Depends(get_current_user)):
    return {"id":user.id,"full_name":user.full_name,"email":user.email,"role":user.role}

def get_student(db: Session, user: User):
    student = db.query(Student).filter_by(user_id=user.id).first()
    if not student: raise HTTPException(status_code=400, detail="This account is not linked to a student profile")
    return student

@app.get("/api/student/dashboard")
def student_dashboard(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if user.role != "STUDENT": raise HTTPException(status_code=403, detail="Student account required")
    student = get_student(db,user)
    allocation = db.query(RoomAllocation).filter_by(student_id=student.id,status="ACTIVE").first()
    room_info = None
    if allocation:
        room = db.get(Room, allocation.room_id); hostel = db.get(Hostel, room.hostel_id) if room else None
        room_info = {"hostel":hostel.name if hostel else "Unknown", "room_number":room.room_number if room else "—", "monthly_fee":float(room.monthly_fee) if room else 0}
    # The GSV common mess is mandatory for all imported hostel residents.
    # There are no selectable plans or opt-out choices in CampusNest.
    complaint_count = db.query(Complaint).filter(Complaint.student_id==student.id, Complaint.status.in_(["OPEN","ASSIGNED","IN_PROGRESS"])).count()
    return {"student":{"name":user.full_name,"enrollment_no":student.enrollment_no,"department":student.department,"academic_year":student.academic_year},"room":room_info,"common_mess":{"included":True,"status":"ACTIVE"},"open_complaints":complaint_count}

@app.get("/api/hostels")
def list_hostels(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Return hostel occupancy and expandable room rosters for authorized staff.

    Student callers receive room/capacity information only; private resident names
    and enrollment numbers are never exposed to other students.
    """
    hostels = db.query(Hostel).filter_by(is_active=True).order_by(Hostel.name).all()
    out = []
    can_view_residents = user.role in {"ADMIN", "WARDEN"}
    for h in hostels:
        rooms = db.query(Room).filter_by(hostel_id=h.id).order_by(Room.room_number).all()
        room_rows = []
        occupied_total = 0
        total_beds = 0
        for room in rooms:
            allocations = (db.query(RoomAllocation, Student, User)
                .join(Student, RoomAllocation.student_id == Student.id)
                .join(User, Student.user_id == User.id)
                .filter(RoomAllocation.room_id == room.id, RoomAllocation.status == "ACTIVE")
                .order_by(User.full_name).all())
            residents = [{"student_id": student.id, "name": account.full_name,
                          "enrollment_no": student.enrollment_no,
                          "department": student.department}
                         for allocation, student, account in allocations] if can_view_residents else []
            occupied = len(allocations)
            occupied_total += occupied
            total_beds += room.capacity
            room_rows.append({"id": room.id, "room_number": room.room_number,
                              "capacity": room.capacity, "occupied_beds": occupied,
                              "available_beds": max(0, room.capacity - occupied),
                              "students": residents if can_view_residents else None})
        out.append({"id": h.id, "name": h.name, "gender_policy": h.gender_policy,
                    "address": h.address, "total_beds": total_beds,
                    "occupied_beds": occupied_total,
                    "available_beds": max(0, total_beds - occupied_total),
                    "rooms": room_rows})
    return out

@app.get("/api/mess/menu")
def get_menu(start_date: date | None = None, end_date: date | None = None,
             day: date | None = None, db: Session = Depends(get_db),
             user: User = Depends(get_current_user)):
    # Backwards-compatible day parameter plus date-range queries for week/month views.
    first = day or start_date or date.today()
    last = day or end_date or first
    if last < first or (last - first).days > 370:
        raise HTTPException(422, "Invalid menu date range")
    items = db.query(MenuItem).filter(
        MenuItem.serving_date >= first, MenuItem.serving_date <= last
    ).order_by(MenuItem.serving_date, MenuItem.meal_type, MenuItem.id).all()
    return [{"id": x.id, "name": x.name, "meal_type": x.meal_type,
             "serving_date": x.serving_date.isoformat(), "description": x.description}
            for x in items]

@app.post("/api/mess/menu", status_code=201)
def create_menu(payload: MenuCreate, db: Session = Depends(get_db),
                user: User = Depends(require_roles("MESS_MANAGER", "ADMIN"))):
    if payload.meal_type not in {"BREAKFAST", "LUNCH", "SNACKS", "DINNER"}:
        raise HTTPException(422, "Invalid meal type")
    item = MenuItem(**payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return {"id": item.id, "name": item.name, "meal_type": item.meal_type,
            "serving_date": item.serving_date.isoformat()}

@app.patch("/api/mess/menu/{item_id}")
def update_menu(item_id: int, payload: MenuUpdate, db: Session = Depends(get_db),
                user: User = Depends(require_roles("MESS_MANAGER", "ADMIN"))):
    if payload.meal_type not in {"BREAKFAST", "LUNCH", "SNACKS", "DINNER"}:
        raise HTTPException(422, "Invalid meal type")
    item = db.get(MenuItem, item_id)
    if not item:
        raise HTTPException(404, "Menu item not found")
    for key, value in payload.model_dump().items():
        setattr(item, key, value)
    db.commit()
    return {"id": item.id, "message": "Menu item updated"}

@app.delete("/api/mess/menu/{item_id}")
def delete_menu(item_id: int, db: Session = Depends(get_db),
                user: User = Depends(require_roles("MESS_MANAGER", "ADMIN"))):
    item = db.get(MenuItem, item_id)
    if not item:
        raise HTTPException(404, "Menu item not found")
    db.delete(item)
    db.commit()
    return {"message": "Menu item deleted"}

@app.post("/api/mess/menu/import-monthly")
async def import_monthly_menu(file: UploadFile = File(...), month: str = "2026-12",
                              db: Session = Depends(get_db),
                              user: User = Depends(require_roles("MESS_MANAGER", "ADMIN"))):
    if not file.filename or not file.filename.lower().endswith(".xlsx"):
        raise HTTPException(400, "Upload the monthly mess menu as an .xlsx file")
    try:
        year, month_number = [int(part) for part in month.split("-")]
        month_start = date(year, month_number, 1)
        month_end = date(year + (month_number == 12), 1 if month_number == 12 else month_number + 1, 1)
        workbook = load_workbook(BytesIO(await file.read()), data_only=True, read_only=True)
        ws = workbook.active
    except Exception:
        raise HTTPException(400, "Invalid month or Excel workbook")
    weekday_rows = {}
    for row in ws.iter_rows(min_row=5, max_row=11, min_col=1, max_col=6, values_only=True):
        if not row or not row[0]:
            continue
        weekday = str(row[0]).strip().lower()
        if weekday in {"monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"}:
            weekday_rows[weekday] = row[1:6]
    if len(weekday_rows) != 7:
        raise HTTPException(422, "Workbook must contain Monday-to-Sunday rows in columns A-F")
    # Rows below the weekday table contain general service notes/inclusions.
    # Keep those out of every meal card: only the dedicated dinner-sweet column
    # is attached to a meal item, preventing long repeated paragraphs in the UI.
    meals = [("BREAKFAST", 0), ("LUNCH", 1), ("SNACKS", 2), ("DINNER", 3)]
    created, updated = 0, 0
    current = month_start
    while current < month_end:
        values = weekday_rows[current.strftime("%A").lower()]
        for meal_type, col in meals:
            dish = str(values[col] or "").strip()
            if not dish:
                continue
            description = f"Sweet: {str(values[4]).strip()}" if meal_type == "DINNER" and values[4] else None
            existing = db.query(MenuItem).filter_by(serving_date=current, meal_type=meal_type).first()
            if existing:
                existing.name = dish
                existing.description = description
                updated += 1
            else:
                db.add(MenuItem(name=dish[:120], meal_type=meal_type,
                                serving_date=current, description=description))
                created += 1
        current += __import__("datetime").timedelta(days=1)
    db.commit()
    return {"month": month, "created": created, "updated": updated,
            "message": "Monthly menu published to the common mess menu for all hostels."}

@app.get("/api/complaints")
def list_complaints(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    q = db.query(Complaint)
    # Strict role-based routing: mess staff only see FOOD complaints; wardens
    # only see residence/campus complaints; admins retain the full view.
    if user.role == "STUDENT":
        q = q.filter(Complaint.student_id == get_student(db, user).id)
    elif user.role == "MESS_MANAGER":
        q = q.filter(Complaint.category == "FOOD")
    elif user.role == "WARDEN":
        q = q.filter(Complaint.category != "FOOD")
    rows = q.order_by(Complaint.created_at.desc()).limit(200).all()
    return [{"id":x.id,"student_id":x.student_id,"category":x.category,"description":x.description,"status":x.status,"assigned_staff_id":x.assigned_staff_id,"created_at":x.created_at.isoformat()} for x in rows]

@app.post("/api/complaints", status_code=201)
def create_complaint(payload: ComplaintIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if user.role!="STUDENT": raise HTTPException(403,"Student account required")
    allowed={"PLUMBING","ELECTRICAL","CLEANING","WIFI","FOOD","OTHER"}
    if payload.category not in allowed: raise HTTPException(422,"Invalid complaint category")
    row=Complaint(student_id=get_student(db,user).id,category=payload.category,description=payload.description.strip())
    db.add(row); db.commit(); db.refresh(row)
    return {"id":row.id,"status":row.status,"message":"Complaint submitted"}

@app.patch("/api/complaints/{complaint_id}")
def update_complaint(complaint_id: int, payload: ComplaintStatusIn, db: Session = Depends(get_db), user: User = Depends(require_roles("WARDEN","MESS_MANAGER","ADMIN"))):
    allowed={"OPEN","ASSIGNED","IN_PROGRESS","RESOLVED","CLOSED"}
    if payload.status not in allowed: raise HTTPException(422,"Invalid status")
    row=db.get(Complaint,complaint_id)
    if not row: raise HTTPException(404,"Complaint not found")
    if user.role == "MESS_MANAGER" and row.category != "FOOD":
        raise HTTPException(403, "Mess managers can only update food-related complaints")
    if user.role == "WARDEN" and row.category == "FOOD":
        raise HTTPException(403, "Wardens cannot update mess-related complaints")
    row.status=payload.status
    if payload.assigned_staff_id is not None:
        staff=db.get(User,payload.assigned_staff_id)
        if not staff or staff.role not in {"WARDEN","ADMIN","MESS_MANAGER"}: raise HTTPException(422,"Assigned user must be a staff account")
        if row.category == "FOOD" and staff.role not in {"MESS_MANAGER","ADMIN"}:
            raise HTTPException(422, "Food complaints must be assigned to the mess manager or admin")
        if row.category != "FOOD" and staff.role == "MESS_MANAGER":
            raise HTTPException(422, "Residence complaints cannot be assigned to the mess manager")
        row.assigned_staff_id=staff.id
    if payload.status in {"RESOLVED","CLOSED"}: row.resolved_at=datetime.utcnow()
    db.commit(); return {"id":row.id,"status":row.status}

@app.post("/api/feedback", status_code=201)
def create_feedback(payload: FeedbackIn, db: Session=Depends(get_db), user: User=Depends(get_current_user)):
    if user.role!="STUDENT": raise HTTPException(403,"Student account required")
    if payload.menu_item_id is None:
        raise HTTPException(422, "Food reviews must be linked to a specific published menu item")
    item = db.get(MenuItem, payload.menu_item_id)
    if not item: raise HTTPException(404,"Menu item not found")
    if item.serving_date > date.today():
        raise HTTPException(400, "You can rate a food item on or after its serving date")
    student_id = get_student(db,user).id
    # One review per student per menu item. A student may edit their rating later.
    row = db.query(Feedback).filter(Feedback.student_id==student_id, Feedback.menu_item_id==item.id).first()
    if row:
        row.rating = payload.rating
        row.comments = payload.comments
        row.created_at = datetime.utcnow()
        message = "Your food rating has been updated."
    else:
        row=Feedback(student_id=student_id,menu_item_id=item.id,rating=payload.rating,comments=payload.comments)
        db.add(row)
        message = "Thank you for rating this food item."
    db.commit()
    return {"message": message, "menu_item_id": item.id, "rating": row.rating}

@app.get("/api/mess/reviews")
def list_mess_reviews(db: Session=Depends(get_db), user: User=Depends(require_roles("MESS_MANAGER","ADMIN"))):
    rows = (db.query(Feedback, MenuItem, Student, User)
            .join(MenuItem, Feedback.menu_item_id==MenuItem.id)
            .join(Student, Feedback.student_id==Student.id)
            .join(User, Student.user_id==User.id)
            .order_by(Feedback.created_at.desc()).limit(500).all())
    return [{"id":f.id,"menu_item_id":m.id,"item_name":m.name,"meal_type":m.meal_type,
             "serving_date":m.serving_date.isoformat(),"rating":f.rating,"comments":f.comments,
             "student_name":u.full_name,"created_at":f.created_at.isoformat()} for f,m,st,u in rows]

@app.post("/api/admin/import-students")
async def import_students(file: UploadFile = File(...), db: Session = Depends(get_db),
                          user: User = Depends(require_roles("ADMIN"))):
    if not file.filename or not file.filename.lower().endswith(".xlsx"):
        raise HTTPException(400, "Upload an .xlsx workbook")
    try:
        workbook = load_workbook(BytesIO(await file.read()), data_only=True, read_only=True)
    except Exception:
        raise HTTPException(400, "Could not read the Excel workbook")
    sheet_map = {
        "Girls Hostel 2026-2027": ("Pahune (Girls)", "GIRLS", 2),
        "Boys Double 2026-27": ("Mehmaan", "BOYS", 2),
        "Boys Triple 2026-27": ("Highspeed (NHSRCL)", "BOYS", 3),
    }
    imported, skipped, errors = 0, 0, []
    for sheet_name, (hostel_name, gender, capacity) in sheet_map.items():
        if sheet_name not in workbook.sheetnames:
            errors.append(f"Missing sheet: {sheet_name}")
            continue
        hostel = db.query(Hostel).filter_by(name=hostel_name).first()
        if not hostel:
            hostel = Hostel(name=hostel_name, gender_policy=gender, address="Gati Shakti Vishwavidyalaya")
            db.add(hostel); db.flush()
        ws = workbook[sheet_name]
        current_room = None
        header_row = None
        headers = {}
        for row_no, row in enumerate(ws.iter_rows(values_only=True), start=1):
            vals = list(row)
            if header_row is None:
                normalized = [str(v).strip().lower() if v is not None else "" for v in vals]
                if "roll no." in normalized and "name" in normalized and "email id" in normalized:
                    header_row = row_no
                    headers = {name: i for i, name in enumerate(normalized)}
                continue
            def cell(label):
                i = headers.get(label)
                return vals[i] if i is not None and i < len(vals) else None
            name = str(cell("name") or "").strip()
            roll = str(cell("roll no.") or "").strip()
            email = str(cell("email id") or "").strip().lower()
            room_val = cell("room no.")
            if room_val:
                current_room = str(room_val).strip()
            if not name or not roll or not email or email in {"#n/a", "none"}:
                if any(v is not None and str(v).strip() for v in vals):
                    skipped += 1
                continue
            if not email.endswith("@gsv.ac.in"):
                skipped += 1
                continue
            existing_student = db.query(Student).filter(func.lower(Student.enrollment_no) == roll.lower()).first()
            existing_user = db.query(User).filter(func.lower(User.email) == email).first()
            if existing_student or existing_user:
                skipped += 1
                continue
            user_row = User(full_name=name[:120], email=email,
                            password_hash=hash_password(secrets.token_urlsafe(32)),
                            role="STUDENT", is_active=False, activation_token=secrets.token_urlsafe(32))
            db.add(user_row); db.flush()
            raw_phone = cell("phone no.")
            phone = re.sub(r"\D", "", str(raw_phone).split(".")[0]) if raw_phone is not None else None
            student = Student(user_id=user_row.id, enrollment_no=roll[:30],
                              department=str(cell("programme") or "")[:100],
                              gender=gender, phone=phone, academic_year=2026)
            db.add(student); db.flush()
            if current_room:
                room = db.query(Room).filter_by(hostel_id=hostel.id, room_number=current_room).first()
                if not room:
                    room = Room(hostel_id=hostel.id, room_number=current_room,
                                capacity=capacity, monthly_fee=0)
                    db.add(room); db.flush()
                db.add(RoomAllocation(student_id=student.id, room_id=room.id,
                                      start_date=date.today(), status="ACTIVE"))
            imported += 1
        db.flush()
    db.commit()
    return {"imported": imported, "skipped": skipped, "errors": errors,
            "note": "Imported student and hostel records are ready for student self-signup using matching GSV email and enrollment number. Stanza, day scholars and other sheets are not imported."}

@app.post("/api/admin/staff", status_code=201)
def create_staff(payload: StaffCreateIn, db: Session = Depends(get_db),
                 user: User = Depends(require_roles("ADMIN"))):
    email = payload.email.lower().strip()
    if not email.endswith("@gsv.ac.in"):
        raise HTTPException(400, "Staff accounts must use a @gsv.ac.in email")
    if payload.role not in {"MESS_MANAGER", "WARDEN"}:
        raise HTTPException(422, "Only MESS_MANAGER or WARDEN roles can be provisioned here")
    if db.query(User).filter(func.lower(User.email) == email).first():
        raise HTTPException(409, "An account with this email already exists")
    activation_code = secrets.token_urlsafe(32)
    account = User(full_name=payload.full_name.strip(), email=email,
                   password_hash=hash_password(secrets.token_urlsafe(32)),
                   role=payload.role, is_active=False, activation_token=activation_code)
    db.add(account); db.commit(); db.refresh(account)
    return {"id": account.id, "name": account.full_name, "email": account.email,
            "role": account.role, "activation_code": activation_code,
            "message": "Staff account invitation created. The staff member must activate it using the invitation code on the shared signup page."}


@app.get("/api/admin/analytics")
def analytics(db: Session=Depends(get_db), user: User=Depends(require_roles("WARDEN","MESS_MANAGER","ADMIN"))):
    total_beds=db.query(func.coalesce(func.sum(Room.capacity),0)).join(Hostel, Room.hostel_id==Hostel.id).filter(Hostel.is_active==True).scalar() or 0
    occupied=db.query(RoomAllocation).join(Room, RoomAllocation.room_id==Room.id).join(Hostel, Room.hostel_id==Hostel.id).filter(RoomAllocation.status=="ACTIVE", Hostel.is_active==True).count()
    complaints_q=db.query(Complaint).filter(Complaint.status.in_(["OPEN","ASSIGNED","IN_PROGRESS"]))
    if user.role == "MESS_MANAGER":
        complaints_q=complaints_q.filter(Complaint.category=="FOOD")
    elif user.role == "WARDEN":
        complaints_q=complaints_q.filter(Complaint.category!="FOOD")
    open_complaints=complaints_q.count()
    published_menu_days=db.query(func.count(func.distinct(MenuItem.serving_date))).scalar() or 0
    return {"total_beds":int(total_beds),"occupied_beds":occupied,"available_beds":max(0,int(total_beds)-occupied),"occupancy_percent":round((occupied/int(total_beds)*100) if total_beds else 0,1),"open_complaints":open_complaints,"published_menu_days":published_menu_days}

@app.get("/api/admin/students")
def admin_students(db: Session=Depends(get_db), user: User=Depends(require_roles("WARDEN","ADMIN"))):
    rows=db.query(Student,User).join(User,Student.user_id==User.id).filter(User.email.like("%@gsv.ac.in")).order_by(User.full_name).all()
    return [{"student_id":s.id,"name":u.full_name,"email":u.email,"enrollment_no":s.enrollment_no,"department":s.department,"academic_year":s.academic_year,"gender":s.gender,"is_active":u.is_active} for s,u in rows]
