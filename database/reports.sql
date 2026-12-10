-- CampusNest: sample DBMS queries (MySQL 8.4)
-- Run against a populated CampusNest database. Replace sample dates/statuses as needed.

-- Q1. Basic SELECT + WHERE: list active rooms in one hostel.
SELECT r.id, h.name AS hostel_name, r.room_number, r.capacity
FROM rooms AS r
JOIN hostels AS h ON h.id = r.hostel_id
WHERE h.name = 'Highspeed (NHSRCL)' AND h.is_active = TRUE
ORDER BY r.room_number;

-- Q2. Multi-table JOIN: students and their current room/hostel.
SELECT s.enrollment_no, u.full_name, h.name AS hostel_name,
       r.room_number, ra.start_date
FROM students AS s
JOIN users AS u ON u.id = s.user_id
JOIN room_allocations AS ra ON ra.student_id = s.id AND ra.status = 'ACTIVE'
JOIN rooms AS r ON r.id = ra.room_id
JOIN hostels AS h ON h.id = r.hostel_id
ORDER BY h.name, r.room_number, u.full_name;

-- Q3. Aggregate functions: room occupancy by hostel.
SELECT h.name AS hostel_name,
       SUM(r.capacity) AS total_beds,
       COUNT(DISTINCT CASE WHEN ra.status = 'ACTIVE' THEN ra.student_id END) AS occupied_beds,
       SUM(r.capacity) - COUNT(DISTINCT CASE WHEN ra.status = 'ACTIVE' THEN ra.student_id END) AS available_beds
FROM hostels AS h
JOIN rooms AS r ON r.hostel_id = h.id
LEFT JOIN room_allocations AS ra ON ra.room_id = r.id AND ra.status = 'ACTIVE'
WHERE h.is_active = TRUE
GROUP BY h.id, h.name
ORDER BY h.name;

-- Q4. Aggregate + JOIN: average rating and number of reviews per menu item.
SELECT m.name, m.meal_type, m.serving_date,
       ROUND(AVG(f.rating), 2) AS average_rating,
       COUNT(f.id) AS review_count
FROM menu_items AS m
LEFT JOIN feedback AS f ON f.menu_item_id = m.id
GROUP BY m.id, m.name, m.meal_type, m.serving_date
ORDER BY m.serving_date DESC, m.meal_type, m.name;

-- Q5. Nested query: menu items whose average rating is above the overall average.
SELECT m.id, m.name, m.meal_type, ROUND(AVG(f.rating), 2) AS average_rating
FROM menu_items AS m
JOIN feedback AS f ON f.menu_item_id = m.id
GROUP BY m.id, m.name, m.meal_type
HAVING AVG(f.rating) > (SELECT AVG(rating) FROM feedback)
ORDER BY average_rating DESC;

-- Q6. Complaint workload by category and status.
SELECT category, status, COUNT(*) AS complaint_count
FROM complaints
GROUP BY category, status
ORDER BY category, status;

-- Q7. UPDATE demonstration: resolve a disposable test complaint.
-- Use a known test complaint ID. The transaction is rolled back to preserve data.
START TRANSACTION;
UPDATE complaints SET status = 'RESOLVED', resolved_at = CURRENT_TIMESTAMP
WHERE id = -999999; -- replace with a disposable test row ID
SELECT id, category, status, resolved_at FROM complaints WHERE id = -999999;
ROLLBACK;

-- Q8. DELETE demonstration: delete a disposable test feedback row only.
-- The transaction is rolled back. Never run against a real student's feedback row.
START TRANSACTION;
DELETE FROM feedback WHERE id = -999999; -- replace with a disposable test feedback ID
SELECT ROW_COUNT() AS rows_deleted;
ROLLBACK;
