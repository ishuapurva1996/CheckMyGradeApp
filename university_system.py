import time
import statistics as stats_lib

from db_manager import DatabaseManager
from models import Student, Professor, Course, Grade
from auth_service import AuthService
from report_generator import ReportGenerator


class UniversitySystem:
    def __init__(self, db: DatabaseManager):
        self.db = db
        self.students: dict[int, Student] = {}
        self.professors: dict[int, Professor] = {}
        self.courses: dict[str, Course] = {}
        self.report_generator = ReportGenerator(db)
        self.auth_service = AuthService(db)

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------

    def load_all_data(self) -> None:
        """Load all DB rows into in-memory dicts at startup."""
        self.students.clear()
        self.professors.clear()
        self.courses.clear()

        for r in self.db.execute_query("SELECT * FROM students", None):
            self.students[r["student_id"]] = Student(
                r["student_id"], r["first_name"], r["last_name"], r["email_address"]
            )

        for r in self.db.execute_query("SELECT * FROM professors", None):
            self.professors[r["professor_id"]] = Professor(
                r["professor_id"], r["first_name"], r["last_name"], r["email_address"], r["title"]
            )

        for r in self.db.execute_query("SELECT * FROM courses", None):
            course = Course(r["course_id"], r["course_name"], r["professor_id"])
            self.courses[r["course_id"]] = course
            prof = self.professors.get(r["professor_id"])
            if prof:
                prof.courses.append(course)

        for r in self.db.execute_query("SELECT * FROM enrollments", None):
            student = self.students.get(r["student_id"])
            course = self.courses.get(r["course_id"])
            if student and course:
                student.courses.append(course)

        for r in self.db.execute_query("SELECT * FROM grades", None):
            student = self.students.get(r["student_id"])
            if student:
                student.grades.append(Grade(r["student_id"], r["course_id"], r["grade_value"]))

    def save_all_data(self) -> None:
        """Re-sync in-memory state from DB (all writes are immediate, so this is a refresh)."""
        self.load_all_data()

    # ------------------------------------------------------------------
    # Student CRUD
    # ------------------------------------------------------------------

    def addStudent(self, first_name: str, last_name: str, email: str, course_id: str = None) -> Student:
        self.db.execute_write(
            "INSERT INTO students (first_name, last_name, email_address) VALUES (%s, %s, %s)",
            (first_name, last_name, email),
        )
        rows = self.db.execute_query(
            "SELECT student_id FROM students WHERE email_address = %s", (email,)
        )
        student_id = rows[0]["student_id"]
        student = Student(student_id, first_name, last_name, email)
        self.students[student_id] = student

        if course_id:
            self._enroll_student(student, course_id)

        return student

    def deleteStudent(self, student_id: int) -> bool:
        if student_id not in self.students:
            return False
        self.db.execute_write("DELETE FROM students WHERE student_id = %s", (student_id,))
        del self.students[student_id]
        return True

    def modifyStudent(self, student_id: int, **kwargs) -> bool:
        student = self.students.get(student_id)
        if not student:
            return False
        allowed = {"first_name", "last_name", "email_address"}
        updates = {k: v for k, v in kwargs.items() if k in allowed}
        if not updates:
            return False
        set_clause = ", ".join(f"{col} = %s" for col in updates)
        values = list(updates.values()) + [student_id]
        self.db.execute_write(f"UPDATE students SET {set_clause} WHERE student_id = %s", values)
        for col, val in updates.items():
            setattr(student, col, val)
        return True

    def getStudentById(self, student_id: int) -> Student | None:
        return self.students.get(student_id)

    # ------------------------------------------------------------------
    # Professor CRUD
    # ------------------------------------------------------------------

    def add_professor(self, first_name: str, last_name: str, email: str, title: str, course_id: str = None) -> Professor:
        self.db.execute_write(
            "INSERT INTO professors (first_name, last_name, email_address, title) VALUES (%s, %s, %s, %s)",
            (first_name, last_name, email, title),
        )
        rows = self.db.execute_query(
            "SELECT professor_id FROM professors WHERE email_address = %s", (email,)
        )
        professor_id = rows[0]["professor_id"]
        professor = Professor(professor_id, first_name, last_name, email, title)
        self.professors[professor_id] = professor

        if course_id and course_id in self.courses:
            self.db.execute_write(
                "UPDATE courses SET professor_id = %s WHERE course_id = %s",
                (professor_id, course_id),
            )
            course = self.courses[course_id]
            course.professor_id = professor_id
            professor.courses.append(course)

        return professor

    def delete_professor(self, professor_id: int) -> bool:
        if professor_id not in self.professors:
            return False
        self.db.execute_write("DELETE FROM professors WHERE professor_id = %s", (professor_id,))
        del self.professors[professor_id]
        return True

    def modify_professor(self, professor_id: int, **kwargs) -> bool:
        professor = self.professors.get(professor_id)
        if not professor:
            return False
        allowed = {"first_name", "last_name", "email_address", "title"}
        updates = {k: v for k, v in kwargs.items() if k in allowed}
        if not updates:
            return False
        set_clause = ", ".join(f"{col} = %s" for col in updates)
        values = list(updates.values()) + [professor_id]
        self.db.execute_write(f"UPDATE professors SET {set_clause} WHERE professor_id = %s", values)
        for col, val in updates.items():
            setattr(professor, col, val)
        return True

    def getProfessorById(self, professor_id: int) -> Professor | None:
        return self.professors.get(professor_id)

    # ------------------------------------------------------------------
    # Course CRUD
    # ------------------------------------------------------------------

    def add_course(self, course_id: str, course_name: str, professor_id: int) -> Course:
        self.db.execute_write(
            "INSERT INTO courses (course_id, course_name, professor_id) VALUES (%s, %s, %s)",
            (course_id, course_name, professor_id),
        )
        course = Course(course_id, course_name, professor_id)
        self.courses[course_id] = course
        prof = self.professors.get(professor_id)
        if prof:
            prof.courses.append(course)
        return course

    def delete_course(self, course_id: str) -> bool:
        if course_id not in self.courses:
            return False
        self.db.execute_write("DELETE FROM courses WHERE course_id = %s", (course_id,))
        del self.courses[course_id]
        return True

    def modify_course(self, course_id: str, **kwargs) -> bool:
        course = self.courses.get(course_id)
        if not course:
            return False
        allowed = {"course_name", "professor_id"}
        updates = {k: v for k, v in kwargs.items() if k in allowed}
        if not updates:
            return False
        set_clause = ", ".join(f"{col} = %s" for col in updates)
        values = list(updates.values()) + [course_id]
        self.db.execute_write(f"UPDATE courses SET {set_clause} WHERE course_id = %s", values)
        for col, val in updates.items():
            setattr(course, col, val)
        return True

    def getCourseById(self, course_id: str) -> Course | None:
        return self.courses.get(course_id)

    # ------------------------------------------------------------------
    # Enrollment & Grades
    # ------------------------------------------------------------------

    def _enroll_student(self, student: Student, course_id: str) -> None:
        course = self.courses.get(course_id)
        if not course:
            return
        self.db.execute_write(
            "INSERT INTO enrollments (student_id, course_id) VALUES (%s, %s) ON CONFLICT DO NOTHING",
            (student.student_id, course_id),
        )
        if course not in student.courses:
            student.courses.append(course)

    def enroll_student(self, student_id: int, course_id: str) -> bool:
        student = self.students.get(student_id)
        if not student or course_id not in self.courses:
            return False
        self._enroll_student(student, course_id)
        return True

    def assignGrade(self, professor_id: int, student_id: int, course_id: str, grade_value: float) -> bool:
        # Verify professor teaches this course
        course = self.courses.get(course_id)
        if not course or course.professor_id != professor_id:
            return False
        student = self.students.get(student_id)
        if not student:
            return False

        grade = Grade(student_id, course_id, grade_value)

        self.db.execute_write(
            """
            INSERT INTO grades (student_id, course_id, grade_value, grade_letter)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (student_id, course_id)
            DO UPDATE SET grade_value = EXCLUDED.grade_value, grade_letter = EXCLUDED.grade_letter
            """,
            (student_id, course_id, grade_value, grade.grade_letter),
        )

        # Update in-memory grade list (replace if exists)
        student.grades = [g for g in student.grades if g.course_id != course_id]
        student.grades.append(grade)
        return True

    # ------------------------------------------------------------------
    # Search & Sort (with timing)
    # ------------------------------------------------------------------

    def searchStudents(self, query: str) -> list[Student]:
        start = time.perf_counter()
        query_lower = query.lower()
        results = [
            s for s in self.students.values()
            if query_lower in s.first_name.lower()
            or query_lower in s.last_name.lower()
            or query_lower in s.email_address.lower()
        ]
        elapsed = time.perf_counter() - start
        print(f"Search completed in {elapsed:.6f}s  - {len(results)} result(s) found.")
        return results

    def sortStudents(self, by: str = "name", order: str = "asc") -> list[Student]:
        start = time.perf_counter()
        reverse = order == "desc"
        if by == "name":
            sorted_list = sorted(self.students.values(), key=lambda s: s.get_full_name(), reverse=reverse)
        elif by == "grade":
            sorted_list = sorted(self.students.values(), key=lambda s: s.get_gpa(), reverse=reverse)
        elif by == "email":
            sorted_list = sorted(self.students.values(), key=lambda s: s.email_address.lower(), reverse=reverse)
        else:
            sorted_list = list(self.students.values())
        elapsed = time.perf_counter() - start
        print(f"Sort by '{by}' ({order}) completed in {elapsed:.6f}s.")
        return sorted_list

    # ------------------------------------------------------------------
    # Statistics
    # ------------------------------------------------------------------

    def statistics(self, course_id: str) -> dict:
        rows = self.db.execute_query(
            """
            SELECT
                AVG(grade_value) AS avg_grade,
                PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY grade_value) AS median_grade
            FROM grades
            WHERE course_id = %s
            """,
            (course_id,),
        )
        if not rows or rows[0]["avg_grade"] is None:
            return {}
        return rows[0]

    def student_statistics(self, student_id: int) -> dict:
        rows = self.db.execute_query(
            """
            SELECT c.course_name, g.grade_value
            FROM grades g
            JOIN courses c ON g.course_id = c.course_id
            WHERE g.student_id = %s
            """,
            (student_id,),
        )
        if not rows:
            return {}
        values = [r["grade_value"] for r in rows if r["grade_value"] is not None]
        sorted_rows = sorted(rows, key=lambda r: r["grade_value"])
        return {
            "avg": sum(values) / len(values),
            "median": stats_lib.median(values),
            "highest_course": sorted_rows[-1]["course_name"],
            "highest_grade": sorted_rows[-1]["grade_value"],
            "lowest_course": sorted_rows[0]["course_name"],
            "lowest_grade": sorted_rows[0]["grade_value"],
        }
