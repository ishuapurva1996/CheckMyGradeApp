# CheckMyGrade

A university grade management system built with Python and PostgreSQL for SJSU DATA 200.

## Features

- Role-based authentication (admin, professor, student) with bcrypt password hashing
- Full CRUD operations for students, professors, and courses
- Student enrollment and grade assignment with professor-course ownership validation
- Search and sort across 1000+ student records with sub-millisecond in-memory performance
- Course and student statistics (average, median, highest, lowest)
- Reports by course, student, and professor
- Letter grade auto-computation from numeric values

## Project Structure

```
main.py                 # CLI entry point and menu handlers
models.py               # Data models (Person, Student, Professor, Course, Grade, LoginUser)
university_system.py    # Core business logic (CRUD, search, sort, stats)
report_generator.py     # Report generation (by course, student, professor)
auth_service.py         # Authentication and user registration
db_manager.py           # PostgreSQL connection and query execution
config.py               # Database configuration
schema.sql              # Database schema (DDL)
seeds/
  seed_admin.py         # Creates the admin user
  seed_test_data.py     # Populates 1000 students, 10 professors, 10 courses, ~3000 grades
tests/
  test_lab1_requirements.py   # Graded test suite (32 tests)
  test_checkmygrade.py        # Full test suite (unit + integration)
```

## Prerequisites

- Python 3.13+
- PostgreSQL

## Setup

1. Clone the repository:

```bash
git clone https://github.com/ishuapurva1996/CheckMyGradeApp.git
cd CheckMyGradeApp
```

2. Create and activate a virtual environment:

```bash
python3 -m venv venv
source venv/bin/activate
```

3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Create the PostgreSQL database and tables:

```bash
createdb checkmygrade
psql -d checkmygrade -f schema.sql
```

5. Update `config.py` with your database credentials if needed.

6. Seed the database:

```bash
python seeds/seed_admin.py
python seeds/seed_test_data.py
```

## Usage

```bash
python main.py
```

Login with the admin account:
- Username: `user_admin`
- Password: `admin123`

## Running Tests

```bash
# Graded requirements (32 tests)
python -m unittest tests/test_lab1_requirements.py -v

# Full suite
python -m pytest tests/ -v
```

## Architecture

- **Database Layer**: PostgreSQL with relational tables, foreign key constraints, and cascading deletes
- **In-Memory Caching**: All data loaded on startup for fast search/sort; writes update both DB and cache
- **Authentication**: bcrypt-hashed passwords with role-based menu access
