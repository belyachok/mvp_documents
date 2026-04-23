import uvicorn
import os

if __name__ == "__main__":
    # Убеждаемся что мы в правильной директории
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    
    print("=" * 60)
    print("Запуск СЭД - Система Электронного Документооборота")
    print("Сервер доступен по адресу: http://127.0.0.1:8000")
    print("=" * 60)
    print("\nНажмите Ctrl+C для остановки сервера\n")
    
    uvicorn.run(
        "backend.main:app",
        host="127.0.0.1",
        port=8000,
        reload=True
    )