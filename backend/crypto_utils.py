from cryptography.fernet import Fernet

# Ключ должен быть 32 байта в base64
FERNET_KEY = b'G6kZcI8YtXcQf3vPjV7O2x5vPqNhGfZyp5C-j1l3F0E='

fernet = Fernet(FERNET_KEY)

def encrypt_file(data: bytes) -> bytes:
    """Шифрует данные"""
    if not data:
        raise ValueError("No data to encrypt")
    return fernet.encrypt(data)

def decrypt_file(encrypted_data: bytes) -> bytes:
    """Расшифровывает данные"""
    if isinstance(encrypted_data, str):
        encrypted_data = encrypted_data.encode()
    return fernet.decrypt(encrypted_data)

# Проверка ключа
print(f"Fernet key valid: {fernet}")