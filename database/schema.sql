-- CampusNest simplified relational schema (MySQL 8.4).
-- Execute against a newly created database.
CREATE DATABASE IF NOT EXISTS campusnest CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE campusnest;

CREATE TABLE hostels (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	name VARCHAR(100) NOT NULL, 
	gender_policy ENUM('BOYS','GIRLS','ALL') NOT NULL, 
	address VARCHAR(255), 
	is_active BOOL NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (name)
);

CREATE TABLE menu_items (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	name VARCHAR(120) NOT NULL, 
	meal_type ENUM('BREAKFAST','LUNCH','SNACKS','DINNER') NOT NULL, 
	serving_date DATE NOT NULL, 
	description TEXT, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_menu_serving UNIQUE (serving_date, meal_type, name)
);

CREATE TABLE users (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	full_name VARCHAR(120) NOT NULL, 
	email VARCHAR(150) NOT NULL, 
	password_hash VARCHAR(255) NOT NULL, 
	`role` ENUM('STUDENT','WARDEN','MESS_MANAGER','ADMIN') NOT NULL, 
	is_active BOOL NOT NULL, 
	activation_token VARCHAR(128), 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (activation_token)
);

CREATE TABLE rooms (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	hostel_id INTEGER NOT NULL, 
	room_number VARCHAR(20) NOT NULL, 
	capacity INTEGER NOT NULL, 
	monthly_fee NUMERIC(10, 2) NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_hostel_room UNIQUE (hostel_id, room_number), 
	CHECK (capacity > 0), 
	CHECK (monthly_fee >= 0), 
	FOREIGN KEY(hostel_id) REFERENCES hostels (id)
);

CREATE TABLE students (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	user_id INTEGER NOT NULL, 
	enrollment_no VARCHAR(30) NOT NULL, 
	department VARCHAR(100) NOT NULL, 
	gender VARCHAR(20), 
	phone VARCHAR(20), 
	academic_year INTEGER NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (user_id), 
	FOREIGN KEY(user_id) REFERENCES users (id), 
	UNIQUE (enrollment_no)
);

CREATE TABLE complaints (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	student_id INTEGER NOT NULL, 
	category ENUM('PLUMBING','ELECTRICAL','CLEANING','WIFI','FOOD','OTHER') NOT NULL, 
	description TEXT NOT NULL, 
	status ENUM('OPEN','ASSIGNED','IN_PROGRESS','RESOLVED','CLOSED') NOT NULL, 
	assigned_staff_id INTEGER, 
	created_at DATETIME NOT NULL, 
	resolved_at DATETIME, 
	PRIMARY KEY (id), 
	FOREIGN KEY(student_id) REFERENCES students (id), 
	FOREIGN KEY(assigned_staff_id) REFERENCES users (id)
);

CREATE TABLE feedback (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	student_id INTEGER NOT NULL, 
	menu_item_id INTEGER NOT NULL, 
	rating INTEGER NOT NULL, 
	comments VARCHAR(1000), 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_student_menu_feedback UNIQUE (student_id, menu_item_id), 
	CONSTRAINT ck_feedback_rating_range CHECK (rating >= 1 AND rating <= 5), 
	FOREIGN KEY(student_id) REFERENCES students (id), 
	FOREIGN KEY(menu_item_id) REFERENCES menu_items (id)
);

CREATE TABLE room_allocations (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	student_id INTEGER NOT NULL, 
	room_id INTEGER NOT NULL, 
	start_date DATE NOT NULL, 
	end_date DATE, 
	status ENUM('ACTIVE','ENDED') NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(student_id) REFERENCES students (id), 
	FOREIGN KEY(room_id) REFERENCES rooms (id)
);

CREATE INDEX ix_menu_items_serving_date ON menu_items (serving_date);
CREATE UNIQUE INDEX ix_users_email ON users (email);
CREATE INDEX ix_users_id ON users (id);
CREATE INDEX ix_complaints_status ON complaints (status);
CREATE INDEX ix_complaints_student_id ON complaints (student_id);
CREATE INDEX ix_room_allocations_room_id ON room_allocations (room_id);
CREATE INDEX ix_room_allocations_student_id ON room_allocations (student_id);

