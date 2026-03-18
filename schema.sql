-- CheckMyGrade PostgreSQL Schema

CREATE TABLE IF NOT EXISTS students (
    student_id    SERIAL PRIMARY KEY,
    first_name    VARCHAR(100),
    last_name     VARCHAR(100),
    email_address VARCHAR(255) UNIQUE NOT NULL
);

CREATE TABLE IF NOT EXISTS professors (
    professor_id  SERIAL PRIMARY KEY,
    first_name    VARCHAR(100),
    last_name     VARCHAR(100),
    email_address VARCHAR(255) UNIQUE NOT NULL,
    title         VARCHAR(50)
);

CREATE TABLE IF NOT EXISTS courses (
    course_id    VARCHAR(20) PRIMARY KEY,
    course_name  VARCHAR(255),
    professor_id INT REFERENCES professors(professor_id)
);

CREATE TABLE IF NOT EXISTS enrollments (
    student_id INT REFERENCES students(student_id) ON DELETE CASCADE,
    course_id  VARCHAR(20) REFERENCES courses(course_id) ON DELETE CASCADE,
    PRIMARY KEY (student_id, course_id)
);

CREATE TABLE IF NOT EXISTS grades (
    grade_id     SERIAL PRIMARY KEY,
    student_id   INT REFERENCES students(student_id) ON DELETE CASCADE,
    course_id    VARCHAR(20) REFERENCES courses(course_id) ON DELETE CASCADE,
    grade_value  FLOAT,
    grade_letter VARCHAR(2),
    UNIQUE (student_id, course_id)
);

CREATE TABLE IF NOT EXISTS login_users (
    username  VARCHAR(255) PRIMARY KEY,
    password  VARCHAR(255) NOT NULL,
    role      VARCHAR(20)
);
