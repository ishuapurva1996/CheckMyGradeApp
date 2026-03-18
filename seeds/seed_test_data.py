"""
Seed script  - populates the database with test data:
  - 10 professors
  - 10 courses  (one per professor)
  - 1000 students
  - ~3000 enrollments (each student enrolled in 3 courses)
  - ~3000 grades      (one grade per enrollment)

Full setup order (run from project root):
    1. python seeds/seed_admin.py       # one-time admin user setup
    2. python seeds/seed_test_data.py   # test dataset (re-runnable)

Safe to re-run  - cleans up existing test data first.
All test records use the '@test.edu' email domain and 'TSEED' course prefix.
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from db_manager import DatabaseManager
from models import Grade

# ---------------------------------------------------------------------------
# Source data
# ---------------------------------------------------------------------------

PROFESSORS = [
    ("Alan",    "Turing",    "alan.turing@test.edu",     "Professor",           "TSEED01", "Algorithms"),
    ("Grace",   "Hopper",    "grace.hopper@test.edu",    "Associate Professor", "TSEED02", "Compilers"),
    ("Donald",  "Knuth",     "donald.knuth@test.edu",    "Professor",           "TSEED03", "Data Structures"),
    ("Barbara", "Liskov",    "barbara.liskov@test.edu",  "Professor",           "TSEED04", "Software Engineering"),
    ("Edsger",  "Dijkstra",  "edsger.dijkstra@test.edu", "Professor",           "TSEED05", "Operating Systems"),
    ("John",    "McCarthy",  "john.mccarthy@test.edu",   "Lecturer",            "TSEED06", "Artificial Intelligence"),
    ("Linus",   "Torvalds",  "linus.torvalds@test.edu",  "Lecturer",            "TSEED07", "Systems Programming"),
    ("Tim",     "Berners",   "tim.berners@test.edu",     "Associate Professor", "TSEED08", "Web Technologies"),
    ("Vint",    "Cerf",      "vint.cerf@test.edu",       "Professor",           "TSEED09", "Computer Networks"),
    ("Claude",  "Shannon",   "claude.shannon@test.edu",  "Professor",           "TSEED10", "Information Theory"),
]

# 10 human-readable first names  - cycle across 1000 students
FIRST_NAMES = [
    "Alice", "Bob", "Carol", "Dave", "Eve",
    "Frank", "Grace", "Henry", "Iris", "Jack",
]

# Predictable grade: cycles through 55-100 so all letter grades appear
def grade_for(student_index, course_index):
    raw = 55 + ((student_index * 7 + course_index * 13) % 46)  # range 55-100
    return round(raw * 1.0, 1)

# Each student is enrolled in 3 courses based on their index
def courses_for_student(index, course_ids):
    start = index % len(course_ids)
    return [
        course_ids[start % len(course_ids)],
        course_ids[(start + 1) % len(course_ids)],
        course_ids[(start + 2) % len(course_ids)],
    ]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def cleanup(db):
    print("Cleaning up existing test data...")
    db.execute_write("DELETE FROM grades       WHERE course_id     LIKE 'TSEED%'", None)
    db.execute_write("DELETE FROM enrollments  WHERE course_id     LIKE 'TSEED%'", None)
    db.execute_write("DELETE FROM courses      WHERE course_id     LIKE 'TSEED%'", None)
    db.execute_write("DELETE FROM students     WHERE email_address LIKE '%@test.edu'", None)
    db.execute_write("DELETE FROM professors   WHERE email_address LIKE '%@test.edu'", None)


def seed_professors(db):
    print("Inserting 10 professors...")
    professor_ids = {}
    for first, last, email, title, course_id, course_name in PROFESSORS:
        db.execute_write(
            "INSERT INTO professors (first_name, last_name, email_address, title) VALUES (%s, %s, %s, %s)",
            (first, last, email, title),
        )
        rows = db.execute_query(
            "SELECT professor_id FROM professors WHERE email_address = %s", (email,)
        )
        professor_ids[course_id] = rows[0]["professor_id"]
    return professor_ids


def seed_courses(db, professor_ids):
    print("Inserting 10 courses...")
    for first, last, email, title, course_id, course_name in PROFESSORS:
        db.execute_write(
            "INSERT INTO courses (course_id, course_name, professor_id) VALUES (%s, %s, %s)",
            (course_id, course_name, professor_ids[course_id]),
        )
    return [row[4] for row in PROFESSORS]  # list of course_ids


def seed_students(db):
    print("Inserting 1000 students...")
    student_ids = []
    for i in range(1000):
        first = FIRST_NAMES[i % len(FIRST_NAMES)]
        last  = f"Last{i:03d}"
        email = f"{first.lower()}.last{i:03d}@test.edu"
        db.execute_write(
            "INSERT INTO students (first_name, last_name, email_address) VALUES (%s, %s, %s)",
            (first, last, email),
        )
        rows = db.execute_query(
            "SELECT student_id FROM students WHERE email_address = %s", (email,)
        )
        student_ids.append(rows[0]["student_id"])
    return student_ids


def seed_enrollments_and_grades(db, student_ids, course_ids):
    print("Inserting enrollments and grades (~3000 each)...")
    for i, student_id in enumerate(student_ids):
        enrolled_courses = courses_for_student(i, course_ids)
        for j, course_id in enumerate(enrolled_courses):
            db.execute_write(
                "INSERT INTO enrollments (student_id, course_id) VALUES (%s, %s)",
                (student_id, course_id),
            )
            grade_value  = grade_for(i, j)
            grade_letter = Grade(student_id, course_id, grade_value).grade_letter
            db.execute_write(
                "INSERT INTO grades (student_id, course_id, grade_value, grade_letter) VALUES (%s, %s, %s, %s)",
                (student_id, course_id, grade_value, grade_letter),
            )


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    db = DatabaseManager()
    db.connect()

    cleanup(db)
    professor_ids = seed_professors(db)
    course_ids    = seed_courses(db, professor_ids)
    student_ids   = seed_students(db)
    seed_enrollments_and_grades(db, student_ids, course_ids)

    # Verify counts
    counts = {
        "professors":  db.execute_query("SELECT COUNT(*) AS n FROM professors  WHERE email_address LIKE '%@test.edu'", None)[0]["n"],
        "courses":     db.execute_query("SELECT COUNT(*) AS n FROM courses     WHERE course_id     LIKE 'TSEED%'",    None)[0]["n"],
        "students":    db.execute_query("SELECT COUNT(*) AS n FROM students    WHERE email_address LIKE '%@test.edu'", None)[0]["n"],
        "enrollments": db.execute_query("SELECT COUNT(*) AS n FROM enrollments WHERE course_id     LIKE 'TSEED%'",    None)[0]["n"],
        "grades":      db.execute_query("SELECT COUNT(*) AS n FROM grades      WHERE course_id     LIKE 'TSEED%'",    None)[0]["n"],
    }

    print("\nSeed complete:")
    for table, count in counts.items():
        print(f"  {table:<15} {count}")

    db.disconnect()


if __name__ == "__main__":
    main()
