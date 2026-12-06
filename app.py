import os
import threading
import asyncio
from flask import Flask
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes

TOKEN = os.environ.get('TELEGRAM_TOKEN')
app = Flask(__name__)
muted_users = set()

@app.route('/')
def home():
    return "Bot is running"

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text('Бот-модератор работает!')

async def mute(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Если это бизнес-сообщение (личка)
    if update.business_message:
        print(f"ПОЛУЧЕНА КОМАНДА /MUTE В ЛИЧКЕ ОТ: {update.business_message.from_user.id}")
        if not update.business_message.reply_to_message:
            await context.bot.send_message(chat_id=update.business_message.chat_id, text="Ответьте на сообщение, чтобы замутить.")
            return
        
        user_to_mute = update.business_message.reply_to_message.from_user.id
        muted_users.add(user_to_mute)
        await context.bot.send_message(chat_id=update.business_message.chat_id, text=f"Пользователь замучен в бизнес-чате.")
        return

    # Для обычных групп
    if update.effective_chat.type in ['group', 'supergroup']:
        member = await update.effective_chat.get_member(update.effective_user.id)
        if member.status not in ['administrator', 'creator']:
            await update.message.reply_text("У вас нет прав.")
            return

    if not update.message.reply_to_message:
        await update.message.reply_text("Ответьте на сообщение, чтобы замутить.")
        return

    user_to_mute = update.message.reply_to_message.from_user.id
    muted_users.add(user_to_mute)
    await update.message.reply_text(f"Пользователь замучен.")

async def unmute(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.business_message:
        if update.business_message.reply_to_message:
            user_to_unmute = update.business_message.reply_to_message.from_user.id
            muted_users.discard(user_to_unmute)
            await context.bot.send_message(chat_id=update.business_message.chat_id, text="Пользователь размучен в бизнес-чате.")
        return

    if not update.message.reply_to_message:
        return
    user_to_unmute = update.message.reply_to_message.from_user.id
    if user_to_unmute in muted_users:
        muted_users.remove(user_to_unmute)
        await update.message.reply_text("Пользователь размучен.")

async def delete_muted_messages(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message and update.message.from_user.id in muted_users:
        try:
            await update.message.delete()
        except Exception as e:
            print(f"Ошибка удаления в группе: {e}")

async def delete_business_messages(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.business_message:
        print(f"ПОЛУЧЕНО БИЗНЕС-СООБЩЕНИЕ: {update.business_message.text}")
        if update.business_message.from_user.id in muted_users:
            try:
                await context.bot.delete_business_messages(
                    business_connection_id=update.business_message.business_connection_id,
                    message_ids=[update.business_message.message_id]
                )
                print("Бизнес-сообщение успешно удалено!")
            except Exception as e:
                print(f"ОШИБКА при удалении в бизнес-чате: {e}")

def run_bot():
    asyncio.set_event_loop(asyncio.new_event_loop())
    application = ApplicationBuilder().token(TOKEN).build()

    # Явно указываем боту, какие типы обновлений мы хотим получать (важная правка)
    allowed_updates = ["message", "business_message", "business_connection"]

    # Команды для групп
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("mute", mute))
    application.add_handler(CommandHandler("unmute", unmute))

    # Команды для бизнес-чатов
    application.add_handler(CommandHandler("mute", mute, filters=filters.UpdateType.BUSINESS_MESSAGE))
    application.add_handler(CommandHandler("unmute", unmute, filters=filters.UpdateType.BUSINESS_MESSAGE))

    # Ловим обычные сообщения (группы)
    application.add_handler(MessageHandler(filters.ALL & ~filters.UpdateType.BUSINESS_MESSAGE, delete_muted_messages))
    
    # Ловим бизнес-сообщения (лички)
    application.add_handler(MessageHandler(filters.UpdateType.BUSINESS_MESSAGE, delete_business_messages))

    # Запускаем с указанием разрешенных обновлений
    application.run_polling(stop_signals=None, allowed_updates=allowed_updates)

if __name__ == '__main__':
    threading.Thread(target=run_bot).start()
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
