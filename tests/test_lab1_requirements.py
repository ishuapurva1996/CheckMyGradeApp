"""
CheckMyGrade  - Lab 1 Graded Test Requirements
SJSU DATA 200 Lab 1

All tests hit the real PostgreSQL database directly.

Covers all five required test scenarios:
  1. Student records add / delete / modify  (1000+ records)
  2. Load data and search with timing
  3. Sort by grade and email with timing  (asc + desc)
  4. Course add / delete / modify
  5. Professor add / delete / modify

Prerequisites:
  1. PostgreSQL must be running and configured in config.py
  2. Run seed scripts once before executing points 1-3:
         python seeds/seed_test_data.py

Run all:
    python -m unittest tests/test_lab1_requirements.py -v
"""

import sys
import os
import time
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from db_manager import DatabaseManager
from university_system import UniversitySystem

# ---------------------------------------------------------------------------
# DB availability probe
# ---------------------------------------------------------------------------
DB_AVAILABLE = False
try:
    _probe = DatabaseManager()
    _probe.connect()
    _probe.disconnect()
    DB_AVAILABLE = True
except Exception:
    pass

skip_if_no_db = unittest.skipUnless(DB_AVAILABLE, "PostgreSQL not available  - skipping")


def _seed_available(us):
    """Return True if at least 1000 test students are loaded in memory."""
    return sum(
        1 for s in us.students.values()
        if s.email_address.endswith("@test.edu")
    ) >= 1000


# ===========================================================================
# POINT 1  - Student add / delete / modify  (1000+ records)
# ===========================================================================

@skip_if_no_db
class TestStudentCRUD(unittest.TestCase):
    """
    Student CRUD tested against a live DB with 1000+ seeded students.
    Requires: python seeds/seed_test_data.py
    """

    @classmethod
    def setUpClass(cls):
        cls.db = DatabaseManager()
        cls.db.connect()
        cls.us = UniversitySystem(cls.db)
        cls.us.load_all_data()
        if not _seed_available(cls.us):
            raise unittest.SkipTest(
                "Fewer than 1000 test students found  - run: python seeds/seed_test_data.py"
            )

    @classmethod
    def tearDownClass(cls):
        cls.db.disconnect()

    def setUp(self):
        self.db.connection.rollback()
        self.us.load_all_data()

    def test_seeded_student_count_at_least_1000(self):
        test_students = [
            s for s in self.us.students.values()
            if s.email_address.endswith("@test.edu")
        ]
        self.assertGreaterEqual(len(test_students), 1000)

    def test_add_student_appears_in_registry(self):
        s = self.us.addStudent("New", "Student", "new.student.req@test.edu")
        try:
            self.assertIn(s.student_id, self.us.students)
            self.assertEqual(self.us.students[s.student_id].first_name, "New")
        finally:
            self.us.deleteStudent(s.student_id)

    def test_add_student_increments_count(self):
        before = len(self.us.students)
        s = self.us.addStudent("Count", "Test", "count.test.req@test.edu")
        try:
            self.assertEqual(len(self.us.students), before + 1)
        finally:
            self.us.deleteStudent(s.student_id)

    def test_delete_student_removes_from_registry(self):
        s = self.us.addStudent("Del", "Student", "del.student.req@test.edu")
        sid = s.student_id
        before = len(self.us.students)
        self.us.deleteStudent(sid)
        self.assertNotIn(sid, self.us.students)
        self.assertEqual(len(self.us.students), before - 1)

    def test_delete_nonexistent_student_returns_false(self):
        self.assertFalse(self.us.deleteStudent(999999))

    def test_modify_student_last_name(self):
        s = self.us.addStudent("Mod", "Student", "mod.student.req@test.edu")
        try:
            result = self.us.modifyStudent(s.student_id, last_name="Modified")
            self.assertTrue(result)
            self.assertEqual(self.us.students[s.student_id].last_name, "Modified")
        finally:
            self.us.deleteStudent(s.student_id)

    def test_modify_student_email(self):
        s = self.us.addStudent("Mod", "Email", "mod.email.req@test.edu")
        try:
            result = self.us.modifyStudent(s.student_id, email_address="mod.email.updated@test.edu")
            self.assertTrue(result)
            self.assertEqual(self.us.students[s.student_id].email_address, "mod.email.updated@test.edu")
        finally:
            self.us.deleteStudent(s.student_id)

    def test_modify_student_invalid_field_returns_false(self):
        s = self.us.addStudent("Inv", "Field", "inv.field.req@test.edu")
        try:
            self.assertFalse(self.us.modifyStudent(s.student_id, nonexistent_field="x"))
        finally:
            self.us.deleteStudent(s.student_id)


# ===========================================================================
# POINT 2  - Load data and search with timing
# ===========================================================================

@skip_if_no_db
class TestSearchTiming(unittest.TestCase):
    """
    Search across 1000+ students. Prints time taken for each search case.
    Requires: python seeds/seed_test_data.py
    """

    @classmethod
    def setUpClass(cls):
        cls.db = DatabaseManager()
        cls.db.connect()
        cls.us = UniversitySystem(cls.db)
        cls.us.load_all_data()
        if not _seed_available(cls.us):
            raise unittest.SkipTest(
                "Fewer than 1000 test students found  - run: python seeds/seed_test_data.py"
            )
        cls.total_students = len(cls.us.students)

    @classmethod
    def tearDownClass(cls):
        cls.db.disconnect()

    def _timed_search(self, query):
        start = time.perf_counter()
        results = self.us.searchStudents(query)
        elapsed = time.perf_counter() - start
        print(
            f"\n  [Search] query='{query}' | "
            f"results={len(results)} | "
            f"total_students={self.total_students} | "
            f"time={elapsed:.6f}s"
        )
        return results, elapsed

    def test_search_by_first_name(self):
        results, elapsed = self._timed_search("Alice")
        self.assertGreater(len(results), 0)
        self.assertLess(elapsed, 1.0, "Search took longer than 1 second")

    def test_search_by_last_name_prefix(self):
        results, elapsed = self._timed_search("Last00")
        self.assertGreater(len(results), 0)
        self.assertLess(elapsed, 1.0)

    def test_search_by_email_domain(self):
        results, elapsed = self._timed_search("@test.edu")
        self.assertGreaterEqual(len(results), 1000)
        self.assertLess(elapsed, 1.0)

    def test_search_exact_email(self):
        results, elapsed = self._timed_search("alice.last000@test.edu")
        self.assertEqual(len(results), 1)
        self.assertLess(elapsed, 1.0)

    def test_search_no_match(self):
        results, elapsed = self._timed_search("zzz_no_match_xyz")
        self.assertEqual(len(results), 0)
        self.assertLess(elapsed, 1.0)


# ===========================================================================
# POINT 3  - Sort by grade and email with timing
# ===========================================================================

@skip_if_no_db
class TestSortTiming(unittest.TestCase):
    """
    Sort 1000+ students by grade and email (asc + desc). Prints time for each.
    Requires: python seeds/seed_test_data.py
    """

    @classmethod
    def setUpClass(cls):
        cls.db = DatabaseManager()
        cls.db.connect()
        cls.us = UniversitySystem(cls.db)
        cls.us.load_all_data()
        if not _seed_available(cls.us):
            raise unittest.SkipTest(
                "Fewer than 1000 test students found  - run: python seeds/seed_test_data.py"
            )
        cls.total_students = len(cls.us.students)

    @classmethod
    def tearDownClass(cls):
        cls.db.disconnect()

    def _timed_sort(self, by, order):
        start = time.perf_counter()
        results = self.us.sortStudents(by=by, order=order)
        elapsed = time.perf_counter() - start
        print(
            f"\n  [Sort] by='{by}' order='{order}' | "
            f"total_students={self.total_students} | "
            f"time={elapsed:.6f}s"
        )
        return results, elapsed

    def test_sort_by_grade_asc(self):
        results, elapsed = self._timed_sort("grade", "asc")
        gpas = [s.get_gpa() for s in results]
        self.assertEqual(gpas, sorted(gpas))
        self.assertLess(elapsed, 1.0, "Sort took longer than 1 second")

    def test_sort_by_grade_desc(self):
        results, elapsed = self._timed_sort("grade", "desc")
        gpas = [s.get_gpa() for s in results]
        self.assertEqual(gpas, sorted(gpas, reverse=True))
        self.assertLess(elapsed, 1.0)

    def test_sort_by_email_asc(self):
        results, elapsed = self._timed_sort("email", "asc")
        emails = [s.email_address.lower() for s in results]
        self.assertEqual(emails, sorted(emails))
        self.assertLess(elapsed, 1.0)

    def test_sort_by_email_desc(self):
        results, elapsed = self._timed_sort("email", "desc")
        emails = [s.email_address.lower() for s in results]
        self.assertEqual(emails, sorted(emails, reverse=True))
        self.assertLess(elapsed, 1.0)


# ===========================================================================
# POINT 4  - Course add / delete / modify
# ===========================================================================

@skip_if_no_db
class TestCourseCRUD(unittest.TestCase):
    """Course CRUD against real PostgreSQL."""

    @classmethod
    def setUpClass(cls):
        cls.db = DatabaseManager()
        cls.db.connect()
        cls.us = UniversitySystem(cls.db)
        cls.us.load_all_data()
        # Create a dedicated professor for course tests
        cls.prof = cls.us.add_professor(
            "Course", "TestProf", "course.testprof@test.edu", "Lecturer"
        )

    @classmethod
    def tearDownClass(cls):
        cls.us.delete_professor(cls.prof.professor_id)
        cls.db.disconnect()

    def setUp(self):
        self.db.connection.rollback()
        self.us.load_all_data()

    def test_add_course_appears_in_registry(self):
        self.us.add_course("TREQ01", "Test Course 1", self.prof.professor_id)
        try:
            self.assertIn("TREQ01", self.us.courses)
            self.assertEqual(self.us.courses["TREQ01"].course_name, "Test Course 1")
        finally:
            self.us.delete_course("TREQ01")

    def test_add_course_linked_to_professor(self):
        self.us.add_course("TREQ02", "Test Course 2", self.prof.professor_id)
        try:
            course_ids = [c.course_id for c in self.us.professors[self.prof.professor_id].courses]
            self.assertIn("TREQ02", course_ids)
        finally:
            self.us.delete_course("TREQ02")

    def test_delete_course_removes_from_registry(self):
        self.us.add_course("TREQ03", "Test Course 3", self.prof.professor_id)
        result = self.us.delete_course("TREQ03")
        self.assertTrue(result)
        self.assertNotIn("TREQ03", self.us.courses)

    def test_delete_nonexistent_course_returns_false(self):
        self.assertFalse(self.us.delete_course("ZZZZ99"))

    def test_modify_course_updates_name(self):
        self.us.add_course("TREQ04", "Original Name", self.prof.professor_id)
        try:
            result = self.us.modify_course("TREQ04", course_name="Updated Name")
            self.assertTrue(result)
            self.assertEqual(self.us.courses["TREQ04"].course_name, "Updated Name")
        finally:
            self.us.delete_course("TREQ04")

    def test_modify_course_invalid_field_returns_false(self):
        self.us.add_course("TREQ05", "Test Course 5", self.prof.professor_id)
        try:
            self.assertFalse(self.us.modify_course("TREQ05", nonexistent_field="x"))
        finally:
            self.us.delete_course("TREQ05")

    def test_modify_nonexistent_course_returns_false(self):
        self.assertFalse(self.us.modify_course("ZZZZ99", course_name="x"))


# ===========================================================================
# POINT 5  - Professor add / delete / modify
# ===========================================================================

@skip_if_no_db
class TestProfessorCRUD(unittest.TestCase):
    """Professor CRUD against real PostgreSQL."""

    @classmethod
    def setUpClass(cls):
        cls.db = DatabaseManager()
        cls.db.connect()
        cls.us = UniversitySystem(cls.db)
        cls.us.load_all_data()

    @classmethod
    def tearDownClass(cls):
        cls.db.disconnect()

    def setUp(self):
        self.db.connection.rollback()
        self.us.load_all_data()

    def test_add_professor_appears_in_registry(self):
        p = self.us.add_professor("Add", "Prof", "add.prof.req@test.edu", "Lecturer")
        try:
            self.assertIn(p.professor_id, self.us.professors)
            self.assertEqual(self.us.professors[p.professor_id].first_name, "Add")
        finally:
            self.us.delete_professor(p.professor_id)

    def test_add_professor_stores_correct_fields(self):
        p = self.us.add_professor("Fields", "Prof", "fields.prof.req@test.edu", "Associate Professor")
        try:
            stored = self.us.professors[p.professor_id]
            self.assertEqual(stored.first_name, "Fields")
            self.assertEqual(stored.last_name, "Prof")
            self.assertEqual(stored.title, "Associate Professor")
        finally:
            self.us.delete_professor(p.professor_id)

    def test_delete_professor_removes_from_registry(self):
        p = self.us.add_professor("Del", "Prof", "del.prof.req@test.edu", "Lecturer")
        pid = p.professor_id
        result = self.us.delete_professor(pid)
        self.assertTrue(result)
        self.assertNotIn(pid, self.us.professors)

    def test_delete_nonexistent_professor_returns_false(self):
        self.assertFalse(self.us.delete_professor(999999))

    def test_modify_professor_title(self):
        p = self.us.add_professor("Mod", "Prof", "mod.prof.req@test.edu", "Lecturer")
        try:
            result = self.us.modify_professor(p.professor_id, title="Full Professor")
            self.assertTrue(result)
            self.assertEqual(self.us.professors[p.professor_id].title, "Full Professor")
        finally:
            self.us.delete_professor(p.professor_id)

    def test_modify_professor_name(self):
        p = self.us.add_professor("Name", "Prof", "name.prof.req@test.edu", "Lecturer")
        try:
            result = self.us.modify_professor(p.professor_id, first_name="Renamed")
            self.assertTrue(result)
            self.assertEqual(self.us.professors[p.professor_id].first_name, "Renamed")
        finally:
            self.us.delete_professor(p.professor_id)

    def test_modify_professor_invalid_field_returns_false(self):
        p = self.us.add_professor("Inv", "Prof", "inv.prof.req@test.edu", "Lecturer")
        try:
            self.assertFalse(self.us.modify_professor(p.professor_id, nonexistent_field="x"))
        finally:
            self.us.delete_professor(p.professor_id)

    def test_modify_nonexistent_professor_returns_false(self):
        self.assertFalse(self.us.modify_professor(999999, title="x"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
