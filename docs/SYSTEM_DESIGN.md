# CampusNest — System Design

## 1. Overview

CampusNest is a role-based hostel and common-mess management application for Gati Shakti Vishwavidyalaya. It centralizes resident/room information, a common date-wise mess menu, student food reviews and complaint handling. It does not replace the university's official meal-attendance process.

## 2. Technology stack

- Frontend: React, TypeScript, Vite and CSS.
- Backend: Python, FastAPI and SQLAlchemy ORM.
- Database: MySQL 8.4 (SQLite is used for automated API tests).
- Runtime: Docker Compose for local multi-container execution.
- Authentication: password hashing and JWT bearer tokens.

## 3. Roles and permissions

| Role | Main permissions |
|---|---|
| Student | View own dashboard and common menu; view hostel/room availability without other residents' personal details; submit and view own complaints; rate individual menu items. |
| Mess Manager | Publish/import/edit/delete common menu; view food-related complaints and food reviews; update food complaint status. |
| Warden | View hostel/room rosters and student directory; view and update non-food residence complaints. |
| Admin | Manage student imports and staff accounts; view all hostels, students, complaints, food reviews and operational summaries. |

Authorization is enforced by backend dependencies and endpoint-level checks. Frontend navigation is not treated as the security boundary.

## 4. Database entities

The eight entities are `users`, `students`, `hostels`, `rooms`, `room_allocations`, `menu_items`, `complaints` and `feedback`. The `users` table stores login identity and role. `students` stores student-specific attributes. Hostels contain rooms; room allocations connect students to rooms over time. Menu items represent a dish on a serving date and meal type. Complaints store student-raised issues and their workflow status. Feedback stores a student's 1–5 rating and optional comment for a specific menu item.

The detailed ER diagram is in `ER_DIAGRAM.md`; executable MySQL DDL is in `../database/schema.sql`.

## 5. Constraints and business rules

- User email and student enrollment number are unique.
- A student profile has one unique user reference.
- A room number is unique within its hostel.
- Room capacity must be positive; monthly fee cannot be negative.
- A menu item is unique by serving date, meal type and name.
- Feedback rating is constrained to 1–5; one row per student/menu-item pair is enforced by a unique constraint.
- Student users can access only their own complaints. Mess Managers can access only `FOOD` complaints; Wardens can access only non-food complaints; Admins can access all complaints.
- Food reviews are linked to an existing menu item and can be submitted only on or after its serving date.
- All hostel residents are included in the single common mess. No subscription or opt-out workflow exists.

## 6. Application flow

1. The administrator imports the authorized student/hostel workbook.
2. A student activates an account using the matching GSV email and enrollment number.
3. The user signs in; FastAPI issues a JWT.
4. The React client sends the JWT with protected API requests.
5. FastAPI checks the role and data ownership, then reads or writes MySQL through SQLAlchemy.
6. Students see the common menu and can rate individual dishes. Staff workflows are separated by role.

## 7. Analytics

The staff overview provides descriptive operational counts such as total beds, occupied/available beds, occupancy percentage, open complaints and dates with published menu entries. These are operational summaries, not predictive analytics. CampusNest does not claim to measure meal attendance.

## 8. Limitations

- No payment, invoice, mess-plan or subscription functionality.
- No meal attendance or check-in; the university's separate system is used for this.
- No production email delivery, password reset or push notifications.
- Room capacity under simultaneous allocation changes requires transaction-level locking if an allocation-write workflow is added.
- JWT storage in browser local storage is acceptable for this coursework prototype but should be replaced with hardened session handling for production.
- SQLAlchemy `create_all` is used for initial coursework setup; a production deployment should use versioned migrations such as Alembic.
