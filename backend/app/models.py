from datetime import datetime, date
from sqlalchemy import String, Text, Boolean, Date, DateTime, ForeignKey, Integer, Numeric, Enum, UniqueConstraint, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .database import Base

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(150), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(Enum("STUDENT", "WARDEN", "MESS_MANAGER", "ADMIN", name="user_role"), default="STUDENT", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    activation_token: Mapped[str | None] = mapped_column(String(128), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    student: Mapped["Student"] = relationship(back_populates="user", uselist=False)

class Student(Base):
    __tablename__ = "students"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), unique=True, nullable=False)
    enrollment_no: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    department: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    gender: Mapped[str | None] = mapped_column(String(20))
    phone: Mapped[str | None] = mapped_column(String(20))
    academic_year: Mapped[int] = mapped_column(Integer, nullable=False, default=2)
    user: Mapped[User] = relationship(back_populates="student")

class Hostel(Base):
    __tablename__ = "hostels"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    gender_policy: Mapped[str] = mapped_column(Enum("BOYS", "GIRLS", "ALL", name="gender_policy"), default="ALL")
    address: Mapped[str | None] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    rooms: Mapped[list["Room"]] = relationship(back_populates="hostel")

class Room(Base):
    __tablename__ = "rooms"
    __table_args__ = (UniqueConstraint("hostel_id", "room_number", name="uq_hostel_room"), CheckConstraint("capacity > 0"), CheckConstraint("monthly_fee >= 0"))
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    hostel_id: Mapped[int] = mapped_column(ForeignKey("hostels.id"), nullable=False)
    room_number: Mapped[str] = mapped_column(String(20), nullable=False)
    capacity: Mapped[int] = mapped_column(Integer, nullable=False)
    monthly_fee: Mapped[float] = mapped_column(Numeric(10,2), nullable=False)
    hostel: Mapped[Hostel] = relationship(back_populates="rooms")

class RoomAllocation(Base):
    __tablename__ = "room_allocations"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"), nullable=False, index=True)
    room_id: Mapped[int] = mapped_column(ForeignKey("rooms.id"), nullable=False, index=True)
    start_date: Mapped[date] = mapped_column(Date, nullable=False, default=date.today)
    end_date: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(Enum("ACTIVE", "ENDED", name="allocation_status"), default="ACTIVE", nullable=False)

class MenuItem(Base):
    __tablename__ = "menu_items"
    __table_args__ = (UniqueConstraint("serving_date", "meal_type", "name", name="uq_menu_serving"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    meal_type: Mapped[str] = mapped_column(Enum("BREAKFAST", "LUNCH", "SNACKS", "DINNER", name="meal_type"), nullable=False)
    serving_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text)

class Complaint(Base):
    __tablename__ = "complaints"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"), nullable=False, index=True)
    category: Mapped[str] = mapped_column(Enum("PLUMBING", "ELECTRICAL", "CLEANING", "WIFI", "FOOD", "OTHER", name="complaint_category"), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(Enum("OPEN", "ASSIGNED", "IN_PROGRESS", "RESOLVED", "CLOSED", name="complaint_status"), default="OPEN", nullable=False, index=True)
    assigned_staff_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime)

class Feedback(Base):
    __tablename__ = "feedback"
    __table_args__ = (UniqueConstraint("student_id", "menu_item_id", name="uq_student_menu_feedback"), CheckConstraint("rating >= 1 AND rating <= 5", name="ck_feedback_rating_range"))
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"), nullable=False)
    menu_item_id: Mapped[int] = mapped_column(ForeignKey("menu_items.id"), nullable=False)
    rating: Mapped[int] = mapped_column(Integer, nullable=False)
    comments: Mapped[str | None] = mapped_column(String(1000))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
