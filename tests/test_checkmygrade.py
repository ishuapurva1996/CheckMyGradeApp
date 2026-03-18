"""
CheckMyGrade  - Test Suite
SJSU DATA 200 Lab 1

Two tiers:
  1. Unit tests   - pure Python, no database required
  2. Integration tests  - require a live PostgreSQL connection
     (skipped automatically if DB is unreachable)

Run all:        python -m pytest tests/ -v
Run unit only:  python -m pytest tests/ -v -k "not Integration"
"""

import sys
import os
import unittest
from unittest.mock import MagicMock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from models import Grade, Student, Professor, Course, LoginUser
from auth_service import AuthService
from university_system import UniversitySystem

# ---------------------------------------------------------------------------
# DB availability probe  - used to gate integration tests
# ---------------------------------------------------------------------------
DB_AVAILABLE = False
try:
    from db_manager import DatabaseManager
    _probe = DatabaseManager()
    _probe.connect()
    _probe.disconnect()
    DB_AVAILABLE = True
except Exception:
    pass


def make_mock_db(query_return=None):
    """Return a MagicMock that stands in for DatabaseManager."""
    db = MagicMock()
    db.execute_query.return_value = query_return if query_return is not None else []
    db.execute_write.return_value = None
    return db


# ===========================================================================
# UNIT TESTS  - Pure Python, no DB
# ===========================================================================

class TestGradeComputeLetter(unittest.TestCase):
    """Grade.compute_grade_letter() boundary and midpoint values."""

    def test_A_at_boundary(self):
        self.assertEqual(Grade(1, "CS101", 90.0).grade_letter, "A")

    def test_A_above_boundary(self):
        self.assertEqual(Grade(1, "CS101", 99.0).grade_letter, "A")

    def test_B_at_boundary(self):
        self.assertEqual(Grade(1, "CS101", 80.0).grade_letter, "B")

    def test_B_just_below_A(self):
        self.assertEqual(Grade(1, "CS101", 89.9).grade_letter, "B")

    def test_C_at_boundary(self):
        self.assertEqual(Grade(1, "CS101", 70.0).grade_letter, "C")

    def test_C_just_below_B(self):
        self.assertEqual(Grade(1, "CS101", 79.9).grade_letter, "C")

    def test_D_at_boundary(self):
        self.assertEqual(Grade(1, "CS101", 60.0).grade_letter, "D")

    def test_D_just_below_C(self):
        self.assertEqual(Grade(1, "CS101", 69.9).grade_letter, "D")

    def test_F_just_below_D(self):
        self.assertEqual(Grade(1, "CS101", 59.9).grade_letter, "F")

    def test_F_at_zero(self):
        self.assertEqual(Grade(1, "CS101", 0.0).grade_letter, "F")


class TestStudentGPA(unittest.TestCase):
    """Student.get_gpa() across empty, single, and multiple grade scenarios."""

    def setUp(self):
        self.student = Student(1, "Alice", "Johnson", "alice@sjsu.edu")

    def test_no_grades_returns_zero(self):
        self.assertEqual(self.student.get_gpa(), 0.0)

    def test_single_grade(self):
        self.student.grades = [Grade(1, "CS101", 88.0)]
        self.assertAlmostEqual(self.student.get_gpa(), 88.0)

    def test_two_grades_average(self):
        self.student.grades = [Grade(1, "CS101", 90.0), Grade(1, "CS202", 80.0)]
        self.assertAlmostEqual(self.student.get_gpa(), 85.0)

    def test_three_grades_average(self):
        self.student.grades = [
            Grade(1, "CS101", 91.0),
            Grade(1, "CS202", 75.0),
            Grade(1, "CS303", 82.0),
        ]
        expected = (91.0 + 75.0 + 82.0) / 3
        self.assertAlmostEqual(self.student.get_gpa(), expected, places=5)


class TestStudentCourses(unittest.TestCase):
    """Student.add_course() and get_courses()."""

    def setUp(self):
        self.student = Student(1, "Alice", "Johnson", "alice@sjsu.edu")
        self.course = Course("CS101", "Intro to CS", 1)

    def test_get_courses_empty(self):
        self.assertEqual(self.student.get_courses(), [])

    def test_add_course_appears_in_list(self):
        self.student.add_course(self.course)
        self.assertIn(self.course, self.student.get_courses())

    def test_add_multiple_courses(self):
        c2 = Course("CS202", "Data Structures", 1)
        self.student.add_course(self.course)
        self.student.add_course(c2)
        self.assertEqual(len(self.student.get_courses()), 2)


class TestPersonFullName(unittest.TestCase):
    """Person.get_full_name() via Student (Person is abstract)."""

    def test_full_name_concatenation(self):
        s = Student(1, "Alice", "Johnson", "alice@sjsu.edu")
        self.assertEqual(s.get_full_name(), "Alice Johnson")

    def test_full_name_professor(self):
        p = Professor(1, "Jane", "Doe", "jane@sjsu.edu", "Associate Professor")
        self.assertEqual(p.get_full_name(), "Jane Doe")


class TestLoginUser(unittest.TestCase):
    """LoginUser.set_password() and verify_password()."""

    def setUp(self):
        self.user = LoginUser("alice", "", "student")
        self.user.set_password("secret123")

    def test_correct_password_accepted(self):
        self.assertTrue(self.user.verify_password("secret123"))

    def test_wrong_password_rejected(self):
        self.assertFalse(self.user.verify_password("wrongpassword"))

    def test_empty_password_rejected(self):
        self.assertFalse(self.user.verify_password(""))

    def test_password_stored_as_hash(self):
        self.assertNotEqual(self.user.password, "secret123")

    def test_hash_starts_with_bcrypt_prefix(self):
        self.assertTrue(self.user.password.startswith("$2b$"))


class TestAuthServiceUnit(unittest.TestCase):
    """
    AuthService login/register/change_password without a DB.
    _load_users() returns [] from the mock, then we seed _user_table directly.
    """

    def setUp(self):
        db = make_mock_db()
        self.auth = AuthService(db)
        user = LoginUser("alice", "", "student")
        user.set_password("secret123")
        self.auth._user_table["alice"] = user

    def test_login_valid_credentials(self):
        result = self.auth.login("alice", "secret123")
        self.assertIsNotNone(result)
        self.assertEqual(result.username, "alice")
        self.assertEqual(result.role, "student")

    def test_login_wrong_password(self):
        self.assertIsNone(self.auth.login("alice", "wrongpass"))

    def test_login_unknown_user(self):
        self.assertIsNone(self.auth.login("unknown", "secret123"))

    def test_register_new_user_succeeds(self):
        result = self.auth.register_user("bob", "pass123", "professor")
        self.assertTrue(result)
        self.assertIn("bob", self.auth._user_table)
        self.assertEqual(self.auth._user_table["bob"].role, "professor")

    def test_register_duplicate_username_fails(self):
        result = self.auth.register_user("alice", "newpass", "admin")
        self.assertFalse(result)

    def test_change_password_success(self):
        result = self.auth.change_password("alice", "secret123", "newpass456")
        self.assertTrue(result)
        self.assertTrue(self.auth._user_table["alice"].verify_password("newpass456"))

    def test_change_password_wrong_old_password_fails(self):
        result = self.auth.change_password("alice", "wrongold", "newpass456")
        self.assertFalse(result)

    def test_change_password_unknown_user_fails(self):
        result = self.auth.change_password("nobody", "secret123", "newpass456")
        self.assertFalse(result)


class TestUniversitySystemUnit(unittest.TestCase):
    """
    searchStudents() and sortStudents() operate entirely on in-memory dicts.
    UniversitySystem is seeded directly  - no DB calls made.
    """

    def setUp(self):
        db = make_mock_db()
        self.us = UniversitySystem(db)

        s1 = Student(1, "Alice", "Johnson", "alice@sjsu.edu")
        s1.grades = [Grade(1, "CS101", 91.0), Grade(1, "CS202", 75.0)]  # GPA 83.0

        s2 = Student(2, "Bob", "Li", "bob@sjsu.edu")
        s2.grades = [Grade(2, "CS101", 55.0)]                            # GPA 55.0

        s3 = Student(3, "Carol", "Wu", "carol@sjsu.edu")
        # No grades  - GPA 0.0

        self.us.students = {1: s1, 2: s2, 3: s3}

    # --- searchStudents ---

    def test_search_by_first_name(self):
        results = self.us.searchStudents("alice")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].student_id, 1)

    def test_search_by_last_name(self):
        results = self.us.searchStudents("johnson")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].student_id, 1)

    def test_search_by_email(self):
        results = self.us.searchStudents("carol@sjsu.edu")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].student_id, 3)

    def test_search_case_insensitive(self):
        self.assertEqual(len(self.us.searchStudents("ALICE")), 1)
        self.assertEqual(len(self.us.searchStudents("alice")), 1)

    def test_search_no_match(self):
        self.assertEqual(len(self.us.searchStudents("xyz_not_found")), 0)

    def test_search_returns_all_matches(self):
        # "sjsu.edu" is in every email
        results = self.us.searchStudents("sjsu.edu")
        self.assertEqual(len(results), 3)

    # --- sortStudents ---

    def test_sort_by_name_asc(self):
        results = self.us.sortStudents(by="name", order="asc")
        names = [s.get_full_name() for s in results]
        self.assertEqual(names, sorted(names))

    def test_sort_by_name_desc(self):
        results = self.us.sortStudents(by="name", order="desc")
        names = [s.get_full_name() for s in results]
        self.assertEqual(names, sorted(names, reverse=True))

    def test_sort_by_grade_asc(self):
        results = self.us.sortStudents(by="grade", order="asc")
        gpas = [s.get_gpa() for s in results]
        self.assertEqual(gpas, sorted(gpas))

    def test_sort_by_grade_desc(self):
        results = self.us.sortStudents(by="grade", order="desc")
        gpas = [s.get_gpa() for s in results]
        self.assertEqual(gpas, sorted(gpas, reverse=True))

    def test_sort_returns_all_students(self):
        self.assertEqual(len(self.us.sortStudents()), 3)

    # --- getStudentById ---

    def test_get_student_by_id_found(self):
        self.assertIsNotNone(self.us.getStudentById(1))
        self.assertEqual(self.us.getStudentById(1).first_name, "Alice")

    def test_get_student_by_id_not_found(self):
        self.assertIsNone(self.us.getStudentById(999))


class TestSortByEmail(unittest.TestCase):
    """sortStudents(by='email')  - asc, desc, and case-insensitive."""

    def setUp(self):
        db = make_mock_db()
        self.us = UniversitySystem(db)
        self.us.students = {
            1: Student(1, "Charlie", "Brown",  "charlie@sjsu.edu"),
            2: Student(2, "Alice",   "Smith",  "alice@sjsu.edu"),
            3: Student(3, "Eve",     "Garcia", "eve@sjsu.edu"),
            4: Student(4, "Bob",     "Jones",  "bob@sjsu.edu"),
            5: Student(5, "Dave",    "Wilson", "dave@sjsu.edu"),
        }

    def test_sort_by_email_asc(self):
        results = self.us.sortStudents(by="email", order="asc")
        emails = [s.email_address for s in results]
        self.assertEqual(emails, sorted(emails))

    def test_sort_by_email_desc(self):
        results = self.us.sortStudents(by="email", order="desc")
        emails = [s.email_address for s in results]
        self.assertEqual(emails, sorted(emails, reverse=True))

    def test_sort_by_email_case_insensitive(self):
        # Mix case in emails so sort would differ if case-sensitive
        self.us.students[1].email_address = "Charlie@sjsu.edu"
        self.us.students[2].email_address = "ALICE@sjsu.edu"
        self.us.students[3].email_address = "Eve@sjsu.edu"
        results = self.us.sortStudents(by="email", order="asc")
        emails_lower = [s.email_address.lower() for s in results]
        self.assertEqual(emails_lower, sorted(emails_lower))


# ===========================================================================
# INTEGRATION TESTS  - Require live PostgreSQL
# ===========================================================================

@unittest.skipUnless(DB_AVAILABLE, "PostgreSQL not available  - skipping integration tests")
class TestIntegration(unittest.TestCase):
    """
    Full round-trip tests against a live PostgreSQL database.
    Each test creates its own records and cleans them up in a finally block.
    """

    @classmethod
    def setUpClass(cls):
        cls.db = DatabaseManager()
        cls.db.connect()
        # Wipe any leftover records from a previous crashed test run
        cls.db.execute_write("DELETE FROM courses WHERE course_id LIKE 'T%'", None)
        cls.db.execute_write("DELETE FROM students WHERE email_address LIKE '%@test.edu'", None)
        cls.db.execute_write("DELETE FROM professors WHERE email_address LIKE '%@test.edu'", None)
        cls.db.execute_write("DELETE FROM login_users WHERE username LIKE 'test_%'", None)
        cls.us = UniversitySystem(cls.db)
        cls.us.load_all_data()

    @classmethod
    def tearDownClass(cls):
        cls.db.disconnect()

    def setUp(self):
        # Rollback any aborted transaction left by a previous test failure,
        # then resync in-memory state
        self.db.connection.rollback()
        self.us.load_all_data()

    # --- helpers ---

    def _add_prof(self, suffix):
        return self.us.add_professor(
            "Test", f"Prof{suffix}", f"tprof_{suffix}@test.edu", "Lecturer"
        )

    def _add_student(self, suffix):
        return self.us.addStudent("Test", f"Student{suffix}", f"tstudent_{suffix}@test.edu")

    def _add_course(self, course_id, professor_id):
        return self.us.add_course(course_id, f"Test Course {course_id}", professor_id)

    # --- Student CRUD ---

    def test_add_student_appears_in_registry(self):
        s = self._add_student("add")
        try:
            self.assertIn(s.student_id, self.us.students)
            self.assertEqual(self.us.students[s.student_id].first_name, "Test")
        finally:
            self.us.deleteStudent(s.student_id)

    def test_delete_student_removes_from_registry(self):
        s = self._add_student("del")
        sid = s.student_id
        result = self.us.deleteStudent(sid)
        self.assertTrue(result)
        self.assertNotIn(sid, self.us.students)

    def test_delete_nonexistent_student_returns_false(self):
        self.assertFalse(self.us.deleteStudent(999999))

    def test_modify_student_updates_name(self):
        s = self._add_student("mod")
        try:
            result = self.us.modifyStudent(s.student_id, last_name="Modified")
            self.assertTrue(result)
            self.assertEqual(self.us.students[s.student_id].last_name, "Modified")
        finally:
            self.us.deleteStudent(s.student_id)

    def test_modify_student_invalid_field_returns_false(self):
        s = self._add_student("modinv")
        try:
            result = self.us.modifyStudent(s.student_id, nonexistent_field="x")
            self.assertFalse(result)
        finally:
            self.us.deleteStudent(s.student_id)

    # --- Professor CRUD ---

    def test_add_professor_appears_in_registry(self):
        p = self._add_prof("add")
        try:
            self.assertIn(p.professor_id, self.us.professors)
        finally:
            self.us.delete_professor(p.professor_id)

    def test_delete_professor_removes_from_registry(self):
        p = self._add_prof("del")
        pid = p.professor_id
        result = self.us.delete_professor(pid)
        self.assertTrue(result)
        self.assertNotIn(pid, self.us.professors)

    def test_delete_nonexistent_professor_returns_false(self):
        self.assertFalse(self.us.delete_professor(999999))

    # --- Course CRUD ---

    def test_add_course_appears_in_registry(self):
        p = self._add_prof("crs")
        try:
            c = self._add_course("TCRS01", p.professor_id)
            try:
                self.assertIn("TCRS01", self.us.courses)
                self.assertIn(c, self.us.professors[p.professor_id].courses)
            finally:
                self.us.delete_course("TCRS01")
        finally:
            self.us.delete_professor(p.professor_id)

    def test_delete_course_removes_from_registry(self):
        p = self._add_prof("drc")
        try:
            self._add_course("TDRC01", p.professor_id)
            result = self.us.delete_course("TDRC01")
            self.assertTrue(result)
            self.assertNotIn("TDRC01", self.us.courses)
        finally:
            self.us.delete_professor(p.professor_id)

    def test_delete_nonexistent_course_returns_false(self):
        self.assertFalse(self.us.delete_course("ZZZZ99"))

    # --- Enrollment ---

    def test_enroll_student_in_course(self):
        p = self._add_prof("enr")
        s = self._add_student("enr")
        try:
            self._add_course("TENR01", p.professor_id)
            try:
                result = self.us.enroll_student(s.student_id, "TENR01")
                self.assertTrue(result)
                course_ids = [c.course_id for c in self.us.students[s.student_id].courses]
                self.assertIn("TENR01", course_ids)
            finally:
                self.us.delete_course("TENR01")
        finally:
            self.us.deleteStudent(s.student_id)
            self.us.delete_professor(p.professor_id)

    def test_enroll_nonexistent_student_returns_false(self):
        p = self._add_prof("enrinv")
        try:
            self._add_course("TINV01", p.professor_id)
            try:
                result = self.us.enroll_student(999999, "TINV01")
                self.assertFalse(result)
            finally:
                self.us.delete_course("TINV01")
        finally:
            self.us.delete_professor(p.professor_id)

    # --- Grade Assignment ---

    def test_assign_grade_sets_value_and_letter(self):
        p = self._add_prof("grd")
        s = self._add_student("grd")
        try:
            self._add_course("TGRD01", p.professor_id)
            try:
                self.us.enroll_student(s.student_id, "TGRD01")
                result = self.us.assignGrade(p.professor_id, s.student_id, "TGRD01", 87.5)
                self.assertTrue(result)
                grade = next(
                    (g for g in self.us.students[s.student_id].grades if g.course_id == "TGRD01"),
                    None
                )
                self.assertIsNotNone(grade)
                self.assertAlmostEqual(grade.grade_value, 87.5)
                self.assertEqual(grade.grade_letter, "B")
            finally:
                self.us.delete_course("TGRD01")
        finally:
            self.us.deleteStudent(s.student_id)
            self.us.delete_professor(p.professor_id)

    def test_reassign_grade_overwrites_previous(self):
        p = self._add_prof("regrd")
        s = self._add_student("regrd")
        try:
            self._add_course("TREG01", p.professor_id)
            try:
                self.us.enroll_student(s.student_id, "TREG01")
                self.us.assignGrade(p.professor_id, s.student_id, "TREG01", 55.0)
                self.us.assignGrade(p.professor_id, s.student_id, "TREG01", 92.0)
                grades = [g for g in self.us.students[s.student_id].grades if g.course_id == "TREG01"]
                self.assertEqual(len(grades), 1)
                self.assertAlmostEqual(grades[0].grade_value, 92.0)
                self.assertEqual(grades[0].grade_letter, "A")
            finally:
                self.us.delete_course("TREG01")
        finally:
            self.us.deleteStudent(s.student_id)
            self.us.delete_professor(p.professor_id)

    def test_assign_grade_wrong_professor_returns_false(self):
        p1 = self._add_prof("own1")
        p2 = self._add_prof("own2")
        s = self._add_student("own")
        try:
            self._add_course("TOWN01", p1.professor_id)
            try:
                self.us.enroll_student(s.student_id, "TOWN01")
                result = self.us.assignGrade(p2.professor_id, s.student_id, "TOWN01", 80.0)
                self.assertFalse(result)
            finally:
                self.us.delete_course("TOWN01")
        finally:
            self.us.deleteStudent(s.student_id)
            self.us.delete_professor(p1.professor_id)
            self.us.delete_professor(p2.professor_id)

    # --- Statistics ---

    def test_course_statistics_avg_and_median(self):
        p = self._add_prof("stat")
        s1 = self._add_student("stat1")
        s2 = self._add_student("stat2")
        try:
            self._add_course("TSTAT1", p.professor_id)
            try:
                self.us.enroll_student(s1.student_id, "TSTAT1")
                self.us.enroll_student(s2.student_id, "TSTAT1")
                self.us.assignGrade(p.professor_id, s1.student_id, "TSTAT1", 80.0)
                self.us.assignGrade(p.professor_id, s2.student_id, "TSTAT1", 90.0)
                result = self.us.statistics("TSTAT1")
                self.assertAlmostEqual(result["avg_grade"], 85.0, places=1)
                self.assertAlmostEqual(result["median_grade"], 85.0, places=1)
            finally:
                self.us.delete_course("TSTAT1")
        finally:
            self.us.deleteStudent(s1.student_id)
            self.us.deleteStudent(s2.student_id)
            self.us.delete_professor(p.professor_id)

    def test_course_statistics_no_grades_returns_empty(self):
        result = self.us.statistics("ZZZZ_NONEXISTENT")
        self.assertEqual(result, {})

    def test_student_statistics_returns_correct_keys(self):
        p = self._add_prof("sstats")
        s = self._add_student("sstats")
        try:
            self._add_course("TSTS01", p.professor_id)
            self._add_course("TSTS02", p.professor_id)
            try:
                self.us.enroll_student(s.student_id, "TSTS01")
                self.us.enroll_student(s.student_id, "TSTS02")
                self.us.assignGrade(p.professor_id, s.student_id, "TSTS01", 70.0)
                self.us.assignGrade(p.professor_id, s.student_id, "TSTS02", 90.0)
                result = self.us.student_statistics(s.student_id)
                self.assertAlmostEqual(result["avg"], 80.0, places=1)
                self.assertAlmostEqual(result["median"], 80.0, places=1)
                self.assertAlmostEqual(result["highest_grade"], 90.0, places=1)
                self.assertAlmostEqual(result["lowest_grade"], 70.0, places=1)
            finally:
                self.us.delete_course("TSTS01")
                self.us.delete_course("TSTS02")
        finally:
            self.us.deleteStudent(s.student_id)
            self.us.delete_professor(p.professor_id)

    def test_student_statistics_no_grades_returns_empty(self):
        result = self.us.student_statistics(999999)
        self.assertEqual(result, {})


if __name__ == "__main__":
    unittest.main(verbosity=2)
