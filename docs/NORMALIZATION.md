# CampusNest — Normalization Notes

The simplified relational design separates user identity, student attributes, hostel inventory, allocations, menu entries, complaints and food reviews into separate tables.

## First Normal Form (1NF)

Each table has a primary key, and each column stores a single atomic value. Repeating groups such as multiple rooms in a hostel or multiple menu dishes for a date are represented as separate rows and related through keys. A menu item represents one dish/meal entry rather than a comma-separated list of dishes.

## Second Normal Form (2NF)

All core tables use a single-column surrogate primary key (`id`), so there are no partial dependencies on part of a composite primary key. Additional uniqueness rules, such as `(hostel_id, room_number)` and `(student_id, menu_item_id)`, enforce business uniqueness without making those pairs the primary key.

## Third Normal Form (3NF)

Non-key attributes describe the entity identified by that table's key. For example:

- Student-specific attributes are stored in `students`; login identity and role are stored in `users`.
- Hostel names and policies are stored in `hostels`; room-specific attributes are stored in `rooms`.
- `room_allocations` stores the relationship and time period instead of duplicating room/hostel details in `students`.
- `menu_items` stores the published dish and its date; `feedback` stores the student's rating for that dish.
- `complaints` stores the issue, owner and workflow state; assigned staff is referenced by `users`.

This avoids update anomalies such as changing a hostel name in every room record or repeating a student's login details in every complaint.

## Integrity constraints supporting the design

- Primary keys identify each row.
- Foreign keys preserve references between related entities.
- Unique constraints prevent duplicate user emails, enrollment numbers, room numbers within a hostel, duplicate menu entries for the same date/meal/name, and multiple feedback rows for one student/menu-item pair.
- Check constraints enforce positive room capacity, nonnegative room fee and a feedback rating between 1 and 5.

The schema is designed to satisfy 3NF for the attributes and dependencies modeled in this application. The design does not claim that every possible future business rule is encoded as a database constraint; for example, enforcing room capacity under concurrent allocation would require transactional locking or another concurrency-control strategy.
