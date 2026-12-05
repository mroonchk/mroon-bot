import os
import threading
from flask import Flask
from telegram.ext import Updater, CommandHandler, MessageHandler, Filters

# Получаем токен из настроек Render
TOKEN = os.environ.get('TELEGRAM_TOKEN')

# Веб-сервер для Render
app = Flask(__name__)

@app.route('/')
def home():
    return "Bot is running"

# Список замученных пользователей
muted_users = set()

def start(update, context):
    update.message.reply_text('Бот-модератор работает! Чтобы замутить, ответьте на сообщение командой /mute')

def mute(update, context):
    # Проверка прав (только админы)
    if update.effective_chat.get_member(update.effective_user.id).status not in ['administrator', 'creator']:
        update.message.reply_text("У вас нет прав для этой команды.")
        return

    # Проверка, что команда дана ответом на сообщение
    if not update.message.reply_to_message:
        update.message.reply_text("Чтобы замутить, ответьте этой командой на сообщение пользователя.")
        return

    user_to_mute = update.message.reply_to_message.from_user.id
    muted_users.add(user_to_mute)
    update.message.reply_text(f"Пользователь {update.message.reply_to_message.from_user.first_name} замучен. Все его сообщения будут удаляться.")

def unmute(update, context):
    if update.effective_chat.get_member(update.effective_user.id).status not in ['administrator', 'creator']:
        update.message.reply_text("У вас нет прав для этой команды.")
        return

    if not update.message.reply_to_message:
        update.message.reply_text("Чтобы размутить, ответьте этой командой на сообщение пользователя.")
        return

    user_to_unmute = update.message.reply_to_message.from_user.id
    if user_to_unmute in muted_users:
        muted_users.remove(user_to_unmute)
        update.message.reply_text("Пользователь размучен.")
    else:
        update.message.reply_text("Этот пользователь не в муте.")

def delete_muted_messages(update, context):
    if update.message and update.message.from_user.id in muted_users:
        try:
            update.message.delete()
        except Exception as e:
            print(f"Не удалось удалить сообщение: {e}")

def run_bot():
    updater = Updater(TOKEN, use_context=True)
    dp = updater.dispatcher

    dp.add_handler(CommandHandler("start", start))
    dp.add_handler(CommandHandler("mute", mute))
    dp.add_handler(CommandHandler("unmute", unmute))
    
    # Ловим все сообщения для проверки на мут
    dp.add_handler(MessageHandler(Filters.all, delete_muted_messages))

    updater.start_polling()
    updater.idle()

threading.Thread(target=run_bot).start()

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)










