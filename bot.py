import os
import logging
from telegram import Update
from telegram.ext import Application, MessageHandler, CommandHandler, filters, ContextTypes

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

AUTO_REPLY = "سلام👋🏻من دستیار پرهام هستم به محض آنلاین شدن پرهام او به شما پیام میدهد✨"

is_enabled = True

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "ربات دستیار پرهام فعال است ✅\n"
        "دستورات:\n"
        "/enable - روشن کردن پاسخ خودکار\n"
        "/disable - خاموش کردن پاسخ خودکار\n"
        "/status - وضعیت فعلی"
    )

async def enable(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global is_enabled
    is_enabled = True
    await update.message.reply_text("پاسخ خودکار روشن شد ✅")

async def disable(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global is_enabled
    is_enabled = False
    await update.message.reply_text("پاسخ خودکار خاموش شد ❌")

async def status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    status_text = "روشن ✅" if is_enabled else "خاموش ❌"
    await update.message.reply_text(f"وضعیت پاسخ خودکار: {status_text}")

async def auto_reply(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_enabled:
        return

    if update.message and update.message.chat.type == "private":
        await update.message.reply_text(AUTO_REPLY)

def main():
    token = os.getenv("BOT_TOKEN")
    if not token:
        raise ValueError("BOT_TOKEN پیدا نشد! لطفاً توکن رو تنظیم کن.")

    app = Application.builder().token(token).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("enable", enable))
    app.add_handler(CommandHandler("disable", disable))
    app.add_handler(CommandHandler("status", status))

    app.add_handler(MessageHandler(filters.TEXT & \~filters.COMMAND, auto_reply))

    print("ربات در حال اجراست...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
