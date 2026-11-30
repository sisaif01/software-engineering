-- Smart Campus Management System – PostgreSQL schema
-- Generated from app/models.py. Create the database first:  createdb smart_campus
-- Then load this file:  psql -d smart_campus -f database/schema.sql

CREATE TABLE app_user (
	user_id SERIAL NOT NULL,
	email VARCHAR(255) NOT NULL,
	password_hash VARCHAR(255) NOT NULL,
	full_name VARCHAR(120) NOT NULL,
	role VARCHAR(20) NOT NULL,
	is_active BOOLEAN NOT NULL,
	created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT now() NOT NULL,
	PRIMARY KEY (user_id),
	CONSTRAINT ck_user_role CHECK (role IN ('student', 'faculty', 'admin'))
);
CREATE UNIQUE INDEX ix_app_user_email ON app_user (email);

CREATE TABLE building (
	building_id SERIAL NOT NULL,
	name VARCHAR(120) NOT NULL,
	floors INTEGER NOT NULL,
	description TEXT,
	map_x FLOAT,
	map_y FLOAT,
	PRIMARY KEY (building_id),
	UNIQUE (name)
);

CREATE TABLE department (
	dept_id SERIAL NOT NULL,
	name VARCHAR(120) NOT NULL,
	head VARCHAR(120),
	PRIMARY KEY (dept_id),
	UNIQUE (name)
);

CREATE TABLE announcement (
	announcement_id SERIAL NOT NULL,
	author_id INTEGER NOT NULL,
	title VARCHAR(200) NOT NULL,
	body TEXT NOT NULL,
	audience VARCHAR(20) NOT NULL,
	status VARCHAR(20) NOT NULL,
	published_at TIMESTAMP WITHOUT TIME ZONE DEFAULT now() NOT NULL,
	updated_at TIMESTAMP WITHOUT TIME ZONE,
	PRIMARY KEY (announcement_id),
	CONSTRAINT ck_announcement_audience CHECK (audience IN ('all', 'students', 'faculty')),
	CONSTRAINT ck_announcement_status CHECK (status IN ('published', 'withdrawn')),
	FOREIGN KEY(author_id) REFERENCES app_user (user_id)
);

CREATE TABLE audit_log (
	log_id SERIAL NOT NULL,
	user_id INTEGER,
	action VARCHAR(60) NOT NULL,
	detail VARCHAR(255) NOT NULL,
	created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT now() NOT NULL,
	PRIMARY KEY (log_id),
	FOREIGN KEY(user_id) REFERENCES app_user (user_id)
);

CREATE TABLE faculty (
	faculty_id SERIAL NOT NULL,
	user_id INTEGER NOT NULL,
	employee_id VARCHAR(20) NOT NULL,
	dept_id INTEGER,
	PRIMARY KEY (faculty_id),
	UNIQUE (user_id),
	FOREIGN KEY(user_id) REFERENCES app_user (user_id),
	UNIQUE (employee_id),
	FOREIGN KEY(dept_id) REFERENCES department (dept_id)
);

CREATE TABLE room (
	room_id SERIAL NOT NULL,
	building_id INTEGER NOT NULL,
	room_no VARCHAR(20) NOT NULL,
	type VARCHAR(20) NOT NULL,
	capacity INTEGER NOT NULL,
	latitude FLOAT,
	longitude FLOAT,
	PRIMARY KEY (room_id),
	CONSTRAINT uq_room UNIQUE (building_id, room_no),
	CONSTRAINT ck_room_type CHECK (type IN ('classroom', 'laboratory', 'hall', 'office')),
	CONSTRAINT ck_room_capacity CHECK (capacity > 0),
	FOREIGN KEY(building_id) REFERENCES building (building_id)
);

CREATE TABLE student (
	student_id SERIAL NOT NULL,
	user_id INTEGER NOT NULL,
	student_number VARCHAR(20) NOT NULL,
	dept_id INTEGER,
	rfid_tag VARCHAR(40),
	PRIMARY KEY (student_id),
	UNIQUE (user_id),
	FOREIGN KEY(user_id) REFERENCES app_user (user_id),
	UNIQUE (student_number),
	FOREIGN KEY(dept_id) REFERENCES department (dept_id),
	UNIQUE (rfid_tag)
);

CREATE TABLE applicant (
	applicant_id SERIAL NOT NULL,
	application_ref VARCHAR(20) NOT NULL,
	full_name VARCHAR(120) NOT NULL,
	email VARCHAR(255) NOT NULL,
	dept_id INTEGER,
	status VARCHAR(20) NOT NULL,
	student_id INTEGER,
	created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT now() NOT NULL,
	PRIMARY KEY (applicant_id),
	CONSTRAINT ck_applicant_status CHECK (status IN ('submitted', 'under_review', 'accepted', 'rejected')),
	UNIQUE (application_ref),
	FOREIGN KEY(dept_id) REFERENCES department (dept_id),
	UNIQUE (student_id),
	FOREIGN KEY(student_id) REFERENCES student (student_id)
);

CREATE TABLE booking (
	booking_id SERIAL NOT NULL,
	room_id INTEGER NOT NULL,
	user_id INTEGER NOT NULL,
	start_time TIMESTAMP WITHOUT TIME ZONE NOT NULL,
	end_time TIMESTAMP WITHOUT TIME ZONE NOT NULL,
	purpose VARCHAR(255) NOT NULL,
	status VARCHAR(20) NOT NULL,
	created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT now() NOT NULL,
	PRIMARY KEY (booking_id),
	CONSTRAINT ck_booking_times CHECK (end_time > start_time),
	CONSTRAINT ck_booking_status CHECK (status IN ('pending', 'approved', 'rejected', 'cancelled')),
	FOREIGN KEY(room_id) REFERENCES room (room_id),
	FOREIGN KEY(user_id) REFERENCES app_user (user_id)
);
CREATE INDEX ix_booking_room_id ON booking (room_id);

CREATE TABLE course (
	course_id SERIAL NOT NULL,
	code VARCHAR(20) NOT NULL,
	title VARCHAR(200) NOT NULL,
	credits INTEGER NOT NULL,
	dept_id INTEGER,
	faculty_id INTEGER,
	semester VARCHAR(20) NOT NULL,
	capacity INTEGER,
	is_active BOOLEAN NOT NULL,
	PRIMARY KEY (course_id),
	CONSTRAINT ck_course_credits CHECK (credits > 0),
	CONSTRAINT ck_course_capacity CHECK (capacity IS NULL OR capacity > 0),
	UNIQUE (code),
	FOREIGN KEY(dept_id) REFERENCES department (dept_id),
	FOREIGN KEY(faculty_id) REFERENCES faculty (faculty_id)
);
CREATE INDEX ix_course_semester ON course (semester);

CREATE TABLE application_status_history (
	history_id SERIAL NOT NULL,
	applicant_id INTEGER NOT NULL,
	status VARCHAR(20) NOT NULL,
	changed_by INTEGER NOT NULL,
	changed_at TIMESTAMP WITHOUT TIME ZONE DEFAULT now() NOT NULL,
	PRIMARY KEY (history_id),
	FOREIGN KEY(applicant_id) REFERENCES applicant (applicant_id),
	FOREIGN KEY(changed_by) REFERENCES app_user (user_id)
);

CREATE TABLE class_session (
	session_id SERIAL NOT NULL,
	course_id INTEGER NOT NULL,
	room_id INTEGER,
	start_time TIMESTAMP WITHOUT TIME ZONE NOT NULL,
	end_time TIMESTAMP WITHOUT TIME ZONE NOT NULL,
	is_open BOOLEAN NOT NULL,
	qr_secret VARCHAR(64) NOT NULL,
	opened_by INTEGER NOT NULL,
	PRIMARY KEY (session_id),
	CONSTRAINT ck_session_times CHECK (end_time > start_time),
	FOREIGN KEY(course_id) REFERENCES course (course_id),
	FOREIGN KEY(room_id) REFERENCES room (room_id),
	FOREIGN KEY(opened_by) REFERENCES app_user (user_id)
);

CREATE TABLE enrollment (
	enroll_id SERIAL NOT NULL,
	student_id INTEGER NOT NULL,
	course_id INTEGER NOT NULL,
	semester VARCHAR(20) NOT NULL,
	status VARCHAR(20) NOT NULL,
	grade VARCHAR(5),
	enrolled_at TIMESTAMP WITHOUT TIME ZONE DEFAULT now() NOT NULL,
	PRIMARY KEY (enroll_id),
	CONSTRAINT uq_enrollment UNIQUE (student_id, course_id, semester),
	CONSTRAINT ck_enrollment_status CHECK (status IN ('active', 'dropped')),
	FOREIGN KEY(student_id) REFERENCES student (student_id),
	FOREIGN KEY(course_id) REFERENCES course (course_id)
);

CREATE TABLE attendance (
	att_id SERIAL NOT NULL,
	session_id INTEGER NOT NULL,
	student_id INTEGER NOT NULL,
	check_in TIMESTAMP WITHOUT TIME ZONE NOT NULL,
	method VARCHAR(20) NOT NULL,
	status VARCHAR(20) NOT NULL,
	recorded_by INTEGER NOT NULL,
	PRIMARY KEY (att_id),
	CONSTRAINT uq_attendance UNIQUE (session_id, student_id),
	CONSTRAINT ck_attendance_status CHECK (status IN ('present', 'late', 'absent')),
	CONSTRAINT ck_attendance_method CHECK (method IN ('qr', 'qr_location', 'manual')),
	FOREIGN KEY(session_id) REFERENCES class_session (session_id),
	FOREIGN KEY(student_id) REFERENCES student (student_id),
	FOREIGN KEY(recorded_by) REFERENCES app_user (user_id)
);

CREATE TABLE attendance_correction (
	correction_id SERIAL NOT NULL,
	att_id INTEGER NOT NULL,
	changed_by INTEGER NOT NULL,
	old_status VARCHAR(20) NOT NULL,
	new_status VARCHAR(20) NOT NULL,
	reason VARCHAR(255) NOT NULL,
	changed_at TIMESTAMP WITHOUT TIME ZONE DEFAULT now() NOT NULL,
	PRIMARY KEY (correction_id),
	FOREIGN KEY(att_id) REFERENCES attendance (att_id),
	FOREIGN KEY(changed_by) REFERENCES app_user (user_id)
);
