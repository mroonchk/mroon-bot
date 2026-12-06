import os
import threading
import asyncio
from flask import Flask
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes

# Получаем токен
TOKEN = os.environ.get('TELEGRAM_TOKEN')

# Веб-сервер для Render
app = Flask(__name__)

@app.route('/')
def home():
    return "Bot is running"

# Список замученных пользователей (хранится в памяти)
muted_users = set()

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text('Бот-модератор работает! Чтобы замутить, ответьте на сообщение командой /mute')

async def mute(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Проверка прав (только для групп)
    if update.effective_chat.type in ['group', 'supergroup']:
        member = await update.effective_chat.get_member(update.effective_user.id)
        if member.status not in ['administrator', 'creator']:
            await update.message.reply_text("У вас нет прав для этой команды.")
            return

    # Проверка, что команда дана ответом на сообщение
    if not update.message.reply_to_message:
        await update.message.reply_text("Чтобы замутить, ответьте этой командой на сообщение пользователя.")
        return

    user_to_mute = update.message.reply_to_message.from_user.id
    muted_users.add(user_to_mute)
    name = update.message.reply_to_message.from_user.first_name
    await update.message.reply_text(f"Пользователь {name} замучен. Его сообщения будут удаляться.")

async def unmute(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type in ['group', 'supergroup']:
        member = await update.effective_chat.get_member(update.effective_user.id)
        if member.status not in ['administrator', 'creator']:
            await update.message.reply_text("У вас нет прав для этой команды.")
            return

    if not update.message.reply_to_message:
        await update.message.reply_text("Чтобы размутить, ответьте этой командой на сообщение пользователя.")
        return

    user_to_unmute = update.message.reply_to_message.from_user.id
    if user_to_unmute in muted_users:
        muted_users.remove(user_to_unmute)
        await update.message.reply_text("Пользователь размучен.")
    else:
        await update.message.reply_text("Этот пользователь не в муте.")

# Обработчик для обычных сообщений (группы)
async def delete_muted_messages(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message and update.message.from_user.id in muted_users:
        try:
            await update.message.delete()
        except Exception as e:
            print(f"Ошибка удаления в группе: {e}")

# Обработчик для бизнес-сообщений (личные чаты)
async def
delete_business_messages(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.business_message and update.business_message.from_user.id in muted_users:
        try:
            await context.bot.delete_business_messages(
                business_connection_id=update.business_message.business_connection_id,
                message_ids=[update.business_message.message_id]
            )
            print("Бизнес-сообщение успешно удалено!")
        except Exception as e:
            print(f"ОШИБКА при удалении в бизнес-чате: {e}")

def run_bot():
    # Создаем цикл событий для фонового потока
    asyncio.set_event_loop(asyncio.new_event_loop())
    
    application = ApplicationBuilder().token(TOKEN).build()

    # Команды для обычных чатов (группы)
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("mute", mute))
    application.add_handler(CommandHandler("unmute", unmute))

# Команды для бизнес-чатов (личных сообщений)
    application.add_handler(CommandHandler("mute", mute, filters=filters.UpdateType.BUSINESS_MESSAGE))
    application.add_handler(CommandHandler("unmute", unmute, filters=filters.UpdateType.BUSINESS_MESSAGE))
    
    # Обработчик для групп
    application.add_handler(MessageHandler(filters.ALL & ~filters.UpdateType.BUSINESS_MESSAGE, delete_muted_messages))
    
    # Обработчик для бизнес-сообщений (личных чатов)
    application.add_handler(MessageHandler(filters.UpdateType.BUSINESS_MESSAGE, delete_business_messages))

    # Запуск
    application.run_polling(stop_signals=None)

if __name__ == '__main__':
    threading.Thread(target=run_bot).start()
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
