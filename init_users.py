from backend.database import SessionLocal
from backend.models import User
from backend.auth import hash_password

users_data = [
    {
        "username": "employee",
        "password": "123456",
        "email": "employee@company.ru",
        "role": "employee"
    },
    {
        "username": "manager",
        "password": "123456",
        "email": "manager@company.ru",
        "role": "manager"
    },
    {
        "username": "chief",
        "password": "123456",
        "email": "chief@company.ru",
        "role": "chief"
    },
    {
        "username": "admin",
        "password": "admin123",
        "email": "admin@company.ru",
        "role": "admin"
    },
]

db = SessionLocal()

# Удаляем старых пользователей (опционально)
deleted = db.query(User).delete()
print(f"Удалено старых пользователей: {deleted}")

for u in users_data:
    user = User(
        username=u["username"],
        password_hash=hash_password(u["password"]),
        email=u["email"],
        role=u["role"]
    )
    db.add(user)
    print(f"✅ Создан: {u['username']} / {u['password']} (роль: {u['role']})")

db.commit()
db.close()

print("\n" + "="*50)
print("=== ПОЛЬЗОВАТЕЛИ СОЗДАНЫ ===")
print("="*50)
print("📄 СОТРУДНИК: employee / 123456")
print("👔 РУКОВОДИТЕЛЬ: manager / 123456")
print("⭐ НАЧАЛЬНИК: chief / 123456")
print("🔧 АДМИНИСТРАТОР: admin / admin123")
print("="*50)