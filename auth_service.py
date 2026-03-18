from db_manager import DatabaseManager
from models import LoginUser


class AuthService:
    def __init__(self, db: DatabaseManager):
        self.db = db
        self._user_table: dict[str, LoginUser] = {}
        self._load_users()

    def _load_users(self) -> None:
        rows = self.db.execute_query("SELECT username, password, role FROM login_users", None)
        for row in rows:
            self._user_table[row["username"]] = LoginUser(
                username=row["username"],
                password=row["password"],
                role=row["role"],
            )

    def login(self, username: str, password: str) -> LoginUser | None:
        user = self._user_table.get(username)
        if user and user.verify_password(password):
            return user
        return None

    def logout(self, username: str) -> None:
        pass  # stateless CLI  - placeholder for future session handling

    def register_user(self, username: str, password: str, role: str) -> bool:
        if username in self._user_table:
            return False
        user = LoginUser(username=username, password="", role=role)
        user.set_password(password)
        self.db.execute_write(
            "INSERT INTO login_users (username, password, role) VALUES (%s, %s, %s)",
            (user.username, user.password, user.role),
        )
        self._user_table[username] = user
        return True

    def change_password(self, username: str, old_pw: str, new_pw: str) -> bool:
        user = self._user_table.get(username)
        if not user or not user.verify_password(old_pw):
            return False
        user.set_password(new_pw)
        self.db.execute_write(
            "UPDATE login_users SET password = %s WHERE username = %s",
            (user.password, username),
        )
        return True
