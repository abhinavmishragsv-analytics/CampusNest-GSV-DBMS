-- Synthetic/reference data only. No real student records or credentials are included.
-- Hostels are also seeded by the application on startup; INSERT IGNORE makes this safe to rerun.
USE campusnest;

INSERT IGNORE INTO hostels (name, gender_policy, address, is_active) VALUES
('Highspeed (NHSRCL)', 'BOYS', 'Gati Shakti Vishwavidyalaya', TRUE),
('Mehmaan', 'BOYS', 'Gati Shakti Vishwavidyalaya', TRUE),
('Pahune (Girls)', 'GIRLS', 'Gati Shakti Vishwavidyalaya', TRUE);

-- Example room inventory; change room numbers/capacities to match an approved demo dataset.
INSERT IGNORE INTO rooms (hostel_id, room_number, capacity, monthly_fee)
SELECT id, 'DEMO-101', 2, 0.00 FROM hostels WHERE name = 'Mehmaan';
INSERT IGNORE INTO rooms (hostel_id, room_number, capacity, monthly_fee)
SELECT id, 'DEMO-201', 3, 0.00 FROM hostels WHERE name = 'Highspeed (NHSRCL)';
INSERT IGNORE INTO rooms (hostel_id, room_number, capacity, monthly_fee)
SELECT id, 'DEMO-301', 2, 0.00 FROM hostels WHERE name = 'Pahune (Girls)';

-- Example common-mess menu items for a clearly marked synthetic date.
INSERT IGNORE INTO menu_items (name, meal_type, serving_date, description) VALUES
('Demo Poha', 'BREAKFAST', '2099-01-01', 'Synthetic sample menu item'),
('Demo Dal Rice', 'LUNCH', '2099-01-01', 'Synthetic sample menu item'),
('Demo Tea', 'SNACKS', '2099-01-01', 'Synthetic sample menu item'),
('Demo Paneer', 'DINNER', '2099-01-01', 'Synthetic sample menu item');
