from db_manager import DatabaseManager


class ReportGenerator:
    def __init__(self, db: DatabaseManager):
        self.db = db

    def generateByCourse(self, course_id: str) -> None:
        rows = self.db.execute_query(
            """
            SELECT s.first_name, s.last_name, g.grade_value, g.grade_letter
            FROM enrollments e
            JOIN students s ON e.student_id = s.student_id
            LEFT JOIN grades g ON g.student_id = e.student_id AND g.course_id = e.course_id
            WHERE e.course_id = %s
            ORDER BY s.last_name, s.first_name
            """,
            (course_id,),
        )
        print(f"\n--- Report: Course {course_id} ---")
        if not rows:
            print("No enrollments found.")
            return
        print(f"{'Student':<25} {'Grade':>7} {'Letter':>7}")
        print("-" * 42)
        for r in rows:
            name = f"{r['first_name']} {r['last_name']}"
            grade = f"{r['grade_value']:.1f}" if r["grade_value"] is not None else "N/A"
            letter = r["grade_letter"] or "N/A"
            print(f"{name:<25} {grade:>7} {letter:>7}")

    def generateByStudent(self, student_id: int) -> None:
        rows = self.db.execute_query(
            """
            SELECT s.first_name, s.last_name, c.course_name,
                   g.grade_value, g.grade_letter
            FROM students s
            JOIN grades g ON s.student_id = g.student_id
            JOIN courses c ON g.course_id = c.course_id
            WHERE s.student_id = %s
            ORDER BY c.course_name
            """,
            (student_id,),
        )
        print(f"\n--- Report: Student ID {student_id} ---")
        if not rows:
            print("No grades found.")
            return
        first = rows[0]
        print(f"Student: {first['first_name']} {first['last_name']}\n")
        print(f"{'Course':<30} {'Grade':>7} {'Letter':>7}")
        print("-" * 47)
        for r in rows:
            grade = f"{r['grade_value']:.1f}" if r["grade_value"] is not None else "N/A"
            letter = r["grade_letter"] or "N/A"
            print(f"{r['course_name']:<30} {grade:>7} {letter:>7}")
        gpa = sum(r["grade_value"] for r in rows if r["grade_value"] is not None) / len(rows)
        print(f"\nGPA: {gpa:.2f}")

    def generateByProf(self, professor_id: int) -> None:
        rows = self.db.execute_query(
            """
            SELECT c.course_name, s.first_name, s.last_name,
                   g.grade_value, g.grade_letter
            FROM professors p
            JOIN courses c ON p.professor_id = c.professor_id
            JOIN enrollments e ON c.course_id = e.course_id
            JOIN students s ON e.student_id = s.student_id
            LEFT JOIN grades g ON g.student_id = s.student_id AND g.course_id = c.course_id
            WHERE p.professor_id = %s
            ORDER BY c.course_name, s.last_name, s.first_name
            """,
            (professor_id,),
        )
        print(f"\n--- Report: Professor ID {professor_id} ---")
        if not rows:
            print("No courses or students found.")
            return
        current_course = None
        for r in rows:
            if r["course_name"] != current_course:
                current_course = r["course_name"]
                print(f"\nCourse: {current_course}")
                print(f"  {'Student':<25} {'Grade':>7} {'Letter':>7}")
                print("  " + "-" * 42)
            name = f"{r['first_name']} {r['last_name']}"
            grade = f"{r['grade_value']:.1f}" if r["grade_value"] is not None else "N/A"
            letter = r["grade_letter"] or "N/A"
            print(f"  {name:<25} {grade:>7} {letter:>7}")
