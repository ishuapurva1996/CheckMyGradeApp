from db_manager import DatabaseManager
from university_system import UniversitySystem


def get_int(prompt: str) -> int:
    while True:
        try:
            return int(input(prompt).strip())
        except ValueError:
            print("Please enter a valid number.")


def get_float(prompt: str) -> float:
    while True:
        try:
            return float(input(prompt).strip())
        except ValueError:
            print("Please enter a valid number.")


# ------------------------------------------------------------------
# Admin Menu
# ------------------------------------------------------------------

def admin_menu(us: UniversitySystem) -> None:
    while True:
        print("""
=== Admin Menu ===
 1. Add student           2. Delete student        3. Modify student
 4. Search students       5. Sort students
 6. Add professor         7. Delete professor      8. Modify professor
 9. Add course           10. Delete course        11. Modify course
12. Enroll student       13. Assign grade
14. Course statistics    15. Student statistics
16. Report by course     17. Report by student    18. Report by professor
19. Register user
 0. Logout
""")
        choice = input("Choice: ").strip()

        if choice == "1":
            fn = input("First name: ").strip()
            ln = input("Last name: ").strip()
            email = input("Email: ").strip()
            course_id = input("Course ID (leave blank to skip): ").strip() or None
            s = us.addStudent(fn, ln, email, course_id)
            print(f"Added: {s}")

        elif choice == "2":
            sid = get_int("Student ID: ")
            print("Deleted." if us.deleteStudent(sid) else "Student not found.")

        elif choice == "3":
            sid = get_int("Student ID: ")
            print("Fields: first_name, last_name, email_address")
            field = input("Field to update: ").strip()
            value = input("New value: ").strip()
            print("Updated." if us.modifyStudent(sid, **{field: value}) else "Failed  - invalid ID or field.")

        elif choice == "4":
            query = input("Search query: ").strip()
            results = us.searchStudents(query)
            for s in results:
                print(f"  {s}")

        elif choice == "5":
            by = input("Sort by (name/grade/email): ").strip() or "name"
            order = input("Order (asc/desc): ").strip() or "asc"
            results = us.sortStudents(by, order)
            for s in results:
                print(f"  {s}  - GPA: {s.get_gpa():.2f}")

        elif choice == "6":
            fn = input("First name: ").strip()
            ln = input("Last name: ").strip()
            email = input("Email: ").strip()
            title = input("Title (e.g. Assistant Professor): ").strip()
            course_id = input("Assign to course ID (leave blank to skip): ").strip() or None
            p = us.add_professor(fn, ln, email, title, course_id)
            print(f"Added: {p}")

        elif choice == "7":
            pid = get_int("Professor ID: ")
            print("Deleted." if us.delete_professor(pid) else "Professor not found.")

        elif choice == "8":
            pid = get_int("Professor ID: ")
            print("Fields: first_name, last_name, email_address, title")
            field = input("Field to update: ").strip()
            value = input("New value: ").strip()
            print("Updated." if us.modify_professor(pid, **{field: value}) else "Failed  - invalid ID or field.")

        elif choice == "9":
            course_id = input("Course ID: ").strip()
            name = input("Course name: ").strip()
            pid = get_int("Professor ID: ")
            c = us.add_course(course_id, name, pid)
            print(f"Added: {c}")

        elif choice == "10":
            course_id = input("Course ID: ").strip()
            print("Deleted." if us.delete_course(course_id) else "Course not found.")

        elif choice == "11":
            course_id = input("Course ID: ").strip()
            print("Fields: course_name, professor_id")
            field = input("Field to update: ").strip()
            value = input("New value: ").strip()
            if field == "professor_id":
                value = int(value)
            print("Updated." if us.modify_course(course_id, **{field: value}) else "Failed  - invalid ID or field.")

        elif choice == "12":
            sid = get_int("Student ID: ")
            course_id = input("Course ID: ").strip()
            print("Enrolled." if us.enroll_student(sid, course_id) else "Failed  - check student/course ID.")

        elif choice == "13":
            pid = get_int("Professor ID: ")
            sid = get_int("Student ID: ")
            course_id = input("Course ID: ").strip()
            value = get_float("Grade value (0-100): ")
            print("Grade assigned." if us.assignGrade(pid, sid, course_id, value) else "Failed  - check IDs or professor/course ownership.")

        elif choice == "14":
            course_id = input("Course ID: ").strip()
            stats = us.statistics(course_id)
            if stats:
                print(f"  Average: {stats['avg_grade']:.2f}  |  Median: {stats['median_grade']:.2f}")
            else:
                print("No grades found for this course.")

        elif choice == "15":
            sid = get_int("Student ID: ")
            stats = us.student_statistics(sid)
            if stats:
                print(f"  Average : {stats['avg']:.2f}")
                print(f"  Median  : {stats['median']:.2f}")
                print(f"  Highest : {stats['highest_course']} ({stats['highest_grade']:.1f})")
                print(f"  Lowest  : {stats['lowest_course']} ({stats['lowest_grade']:.1f})")
            else:
                print("No grades found for this student.")

        elif choice == "16":
            course_id = input("Course ID: ").strip()
            us.report_generator.generateByCourse(course_id)

        elif choice == "17":
            sid = get_int("Student ID: ")
            us.report_generator.generateByStudent(sid)

        elif choice == "18":
            pid = get_int("Professor ID: ")
            us.report_generator.generateByProf(pid)

        elif choice == "19":
            username = input("Username: ").strip()
            password = input("Password: ").strip()
            role = input("Role (student/professor/admin): ").strip()
            print("User registered." if us.auth_service.register_user(username, password, role) else "Username already exists.")

        elif choice == "0":
            print("Logged out.")
            break

        else:
            print("Invalid choice.")


# ------------------------------------------------------------------
# Professor Menu
# ------------------------------------------------------------------

def professor_menu(us: UniversitySystem, professor_id: int) -> None:
    prof = us.getProfessorById(professor_id)
    if not prof:
        print("Professor profile not found.")
        return
    print(f"\nWelcome, {prof.title} {prof.get_full_name()}")

    while True:
        print("""
=== Professor Menu ===
1. Assign grade
2. View my courses
3. Report by course
4. Course statistics
0. Logout
""")
        choice = input("Choice: ").strip()

        if choice == "1":
            sid = get_int("Student ID: ")
            course_id = input("Course ID: ").strip()
            value = get_float("Grade value (0-100): ")
            print("Grade assigned." if us.assignGrade(professor_id, sid, course_id, value) else "Failed  - check IDs or course ownership.")

        elif choice == "2":
            if not prof.courses:
                print("No courses assigned.")
            for c in prof.courses:
                print(f"  {c}")

        elif choice == "3":
            course_id = input("Course ID: ").strip()
            us.report_generator.generateByCourse(course_id)

        elif choice == "4":
            course_id = input("Course ID: ").strip()
            stats = us.statistics(course_id)
            if stats:
                print(f"  Average: {stats['avg_grade']:.2f}  |  Median: {stats['median_grade']:.2f}")
            else:
                print("No grades found for this course.")

        elif choice == "0":
            print("Logged out.")
            break

        else:
            print("Invalid choice.")


# ------------------------------------------------------------------
# Student Menu
# ------------------------------------------------------------------

def student_menu(us: UniversitySystem, student_id: int) -> None:
    student = us.getStudentById(student_id)
    if not student:
        print("Student profile not found.")
        return
    print(f"\nWelcome, {student.get_full_name()}")

    while True:
        print("""
=== Student Menu ===
1. View my grades
2. View my GPA
3. View my courses
4. My statistics
0. Logout
""")
        choice = input("Choice: ").strip()

        if choice == "1":
            if not student.grades:
                print("No grades yet.")
            for g in student.grades:
                print(f"  {g.course_id}  - {g.grade_value:.1f} ({g.grade_letter})")

        elif choice == "2":
            print(f"  GPA: {student.get_gpa():.2f}")

        elif choice == "3":
            if not student.courses:
                print("Not enrolled in any courses.")
            for c in student.courses:
                print(f"  {c}")

        elif choice == "4":
            stats = us.student_statistics(student_id)
            if stats:
                print(f"  Average : {stats['avg']:.2f}")
                print(f"  Median  : {stats['median']:.2f}")
                print(f"  Highest : {stats['highest_course']} ({stats['highest_grade']:.1f})")
                print(f"  Lowest  : {stats['lowest_course']} ({stats['lowest_grade']:.1f})")
            else:
                print("No grades found.")

        elif choice == "0":
            print("Logged out.")
            break

        else:
            print("Invalid choice.")


# ------------------------------------------------------------------
# Entry Point
# ------------------------------------------------------------------

def main() -> None:
    db = DatabaseManager()
    db.connect()

    us = UniversitySystem(db)
    us.load_all_data()

    print("=== CheckMyGrade ===")

    while True:
        print("\n--- Login ---")
        username = input("Username (or 'quit' to exit): ").strip()
        if username.lower() == "quit":
            break

        password = input("Password: ").strip()
        user = us.auth_service.login(username, password)

        if not user:
            print("Invalid username or password.")
            continue

        print(f"Login successful. Role: {user.role}")

        if user.role == "admin":
            admin_menu(us)

        elif user.role == "professor":
            pid = get_int("Enter your Professor ID: ")
            professor_menu(us, pid)

        elif user.role == "student":
            sid = get_int("Enter your Student ID: ")
            student_menu(us, sid)

        else:
            print(f"Unknown role: {user.role}")

    db.disconnect()
    print("Goodbye.")


if __name__ == "__main__":
    main()
