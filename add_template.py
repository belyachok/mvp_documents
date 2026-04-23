from backend.database import SessionLocal
from backend.models import Template
from backend.crypto_utils import encrypt_file

db = SessionLocal()

# Создаём простой шаблон
content = "ШАБЛОН ПРИКАЗА\n\nНазначаю [ФИО] ответственным за [проект]".encode()
encrypted = encrypt_file(content)

template = Template(
    name="Приказ",
    filename="prikaz.txt",
    encrypted_content=encrypted,
    created_by="admin"
)
db.add(template)
db.commit()

print("✅ Шаблон создан!")
db.close()