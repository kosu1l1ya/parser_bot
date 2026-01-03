import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")

if not BOT_TOKEN:
    print("❌ Ошибка: BOT_TOKEN не найден")
    print("Создайте файл .env с содержимым:")
    print("BOT_TOKEN=ваш_токен_здесь")
    exit(1)