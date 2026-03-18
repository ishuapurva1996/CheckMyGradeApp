from abc import ABC, abstractmethod
import bcrypt


class Person(ABC):
    def __init__(self, first_name: str, last_name: str, email_address: str):
        self.first_name = first_name
        self.last_name = last_name
        self.email_address = email_address

    def get_full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"

    @abstractmethod
    def __repr__(self) -> str:
        pass


class Course:
    def __init__(self, course_id: str, course_name: str, professor_id: int):
        self.course_id = course_id
        self.course_name = course_name
        self.professor_id = professor_id

    def getCourseInfo(self) -> dict:
        return {
            "course_id": self.course_id,
            "course_name": self.course_name,
            "professor_id": self.professor_id,
        }

    def __repr__(self) -> str:
        return f"Course({self.course_id}, {self.course_name})"


class Grade:
    def __init__(self, student_id: int, course_id: str, grade_value: float):
        self.student_id = student_id
        self.course_id = course_id
        self.grade_value = grade_value
        self.grade_letter = self.compute_grade_letter()

    def compute_grade_letter(self) -> str:
        if self.grade_value >= 90:
            return "A"
        elif self.grade_value >= 80:
            return "B"
        elif self.grade_value >= 70:
            return "C"
        elif self.grade_value >= 60:
            return "D"
        else:
            return "F"

    def __repr__(self) -> str:
        return f"Grade(student={self.student_id}, course={self.course_id}, value={self.grade_value})"


class Student(Person):
    def __init__(self, student_id: int, first_name: str, last_name: str, email_address: str):
        super().__init__(first_name, last_name, email_address)
        self.student_id = student_id
        self.courses: list[Course] = []
        self.grades: list[Grade] = []

    def add_course(self, course: Course) -> None:
        self.courses.append(course)

    def get_courses(self) -> list[Course]:
        return self.courses

    def get_gpa(self) -> float:
        if not self.grades:
            return 0.0
        return sum(g.grade_value for g in self.grades) / len(self.grades)

    def __repr__(self) -> str:
        return f"Student({self.student_id}, {self.get_full_name()})"


class Professor(Person):
    def __init__(self, professor_id: int, first_name: str, last_name: str, email_address: str, title: str):
        super().__init__(first_name, last_name, email_address)
        self.professor_id = professor_id
        self.title = title
        self.courses: list[Course] = []

    def __repr__(self) -> str:
        return f"Professor({self.professor_id}, {self.title} {self.get_full_name()})"


class LoginUser:
    def __init__(self, username: str, password: str, role: str):
        self.username = username
        self.password = password  # stored as bcrypt hash
        self.role = role

    def set_password(self, raw: str) -> None:
        self.password = bcrypt.hashpw(raw.encode(), bcrypt.gensalt()).decode()

    def verify_password(self, raw: str) -> bool:
        return bcrypt.checkpw(raw.encode(), self.password.encode())

    def __repr__(self) -> str:
        return f"LoginUser({self.username}, role={self.role})"
