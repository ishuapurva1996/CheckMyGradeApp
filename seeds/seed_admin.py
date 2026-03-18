import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from db_manager import DatabaseManager
from models import LoginUser

db = DatabaseManager()
db.connect()
u = LoginUser("user_admin", "", "admin")
u.set_password("admin123")
db.execute_write(
    "INSERT INTO login_users (username, password, role) VALUES (%s, %s, %s) ON CONFLICT DO NOTHING",
    (u.username, u.password, u.role),
)
db.disconnect()
print("Admin user created.")
