import os
import threading
from flask import Flask
from telegram.ext import Updater, CommandHandler

# Получаем токен из настроек Render (переменная окружения)
TOKEN = os.environ.get('TELEGRAM_TOKEN')

# Создаём веб-сервер для Render
app = Flask(__name__)

@app.route('/')
def home():
    return "Bot is running"

# Простая команда для проверки
def start(update, context):
    update.message.reply_text('Бот работает!')

def run_bot():
    updater = Updater(TOKEN, use_context=True)
    dp = updater.dispatcher
    dp.add_handler(CommandHandler("start", start))
    updater.start_polling()
    updater.idle(signals=())

# Запускаем бота в отдельном потоке, чтобы он не мешал серверу
threading.Thread(target=run_bot).start()

if __name__ == '__main__':
    # Render требует, чтобы приложение слушало порт
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)





