# CampusNest — Entity Relationship Design

The simplified CampusNest release contains eight relational entities. The diagram below matches the SQLAlchemy models in `backend/app/models.py`.

```mermaid
erDiagram
    USERS ||--o| STUDENTS : has_profile
    HOSTELS ||--o{ ROOMS : contains
    STUDENTS ||--o{ ROOM_ALLOCATIONS : receives
    ROOMS ||--o{ ROOM_ALLOCATIONS : assigned_to
    STUDENTS ||--o{ COMPLAINTS : raises
    USERS o|--o{ COMPLAINTS : assigned_staff
    STUDENTS ||--o{ FEEDBACK : submits
    MENU_ITEMS ||--o{ FEEDBACK : receives

    USERS {
      int id PK
      varchar full_name
      varchar email UK
      varchar password_hash
      enum role
      boolean is_active
      varchar activation_token UK
      datetime created_at
    }
    STUDENTS {
      int id PK
      int user_id FK_UK
      varchar enrollment_no UK
      varchar department
      varchar gender
      varchar phone
      int academic_year
    }
    HOSTELS {
      int id PK
      varchar name UK
      enum gender_policy
      varchar address
      boolean is_active
    }
    ROOMS {
      int id PK
      int hostel_id FK
      varchar room_number
      int capacity
      decimal monthly_fee
    }
    ROOM_ALLOCATIONS {
      int id PK
      int student_id FK
      int room_id FK
      date start_date
      date end_date
      enum status
    }
    MENU_ITEMS {
      int id PK
      varchar name
      enum meal_type
      date serving_date
      text description
    }
    COMPLAINTS {
      int id PK
      int student_id FK
      enum category
      text description
      enum status
      int assigned_staff_id FK
      datetime created_at
      datetime resolved_at
    }
    FEEDBACK {
      int id PK
      int student_id FK
      int menu_item_id FK
      int rating
      varchar comments
      datetime created_at
    }
```

## Relationship and cardinality notes

- One user account can have zero or one student profile. Staff accounts do not require a student profile.
- One hostel contains many rooms; each room belongs to exactly one hostel.
- A student and a room can participate in multiple historical room-allocation records. The application treats `status = 'ACTIVE'` as the current allocation.
- One student can raise many complaints. A complaint may optionally be assigned to one staff user.
- One student can submit feedback for many menu items, and each menu item can receive feedback from many students.
- A unique constraint on `(student_id, menu_item_id)` enforces one editable rating per student per menu item.

## Scope exclusions

Mess plans, subscriptions, billing, invoices, payments and meal-attendance/check-in are not part of this release. The university's separate attendance system remains authoritative for meal attendance. Every hostel resident is included in one common mess; no plan or opt-out entity is required.
