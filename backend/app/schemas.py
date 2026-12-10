from datetime import date, datetime
from pydantic import BaseModel, ConfigDict, EmailStr, Field

class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: dict

class ComplaintIn(BaseModel):
    category: str
    description: str = Field(min_length=8, max_length=3000)

class ComplaintStatusIn(BaseModel):
    status: str
    assigned_staff_id: int | None = None

class FeedbackIn(BaseModel):
    menu_item_id: int | None = None
    rating: int = Field(ge=1, le=5)
    comments: str | None = Field(default=None, max_length=1000)

class MenuCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    meal_type: str
    serving_date: date
    description: str | None = None

class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class StudentSignupIn(BaseModel):
    email: EmailStr
    enrollment_no: str = Field(min_length=3, max_length=30)
    password: str = Field(min_length=10, max_length=128)

class MenuUpdate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    meal_type: str
    serving_date: date
    description: str | None = None


class StaffCreateIn(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    role: str


class StaffSignupIn(BaseModel):
    email: EmailStr
    activation_code: str = Field(min_length=16, max_length=128)
    password: str = Field(min_length=10, max_length=128)
