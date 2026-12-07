import logging
import os

from openai import AsyncOpenAI
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

logging.basicConfig(
    format="%(asctime)s - %(levelname)s - %(name)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger("parham_telegram_assistant")

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip()
OWNER_USER_ID = os.getenv("OWNER_USER_ID", "").strip()

SYSTEM_PROMPT = os.getenv(
    "SYSTEM_PROMPT",
    "You are Parham's AI assistant. Reply in the same language as the incoming "
    "message, be friendly and concise, and do not pretend to be Parham. Make it "
    "clear when appropriate that you are an automated assistant. Never invent "
    "personal details, promises, availability, or decisions on Parham's behalf. "
    "If the message needs Parham's personal input, say he will respond himself "
    "when available.",
)

auto_reply_enabled = True
ai_client = None


def is_owner(update: Update) -> bool:
    user = update.effective_user
    return bool(OWNER_USER_ID and user and str(user.id) == OWNER_USER_ID)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.effective_message
    user = update.effective_user
    if message:
        user_id = user.id if user else "نامشخص"
        await message.reply_text(
            "دستیار تلگرام پرهام فعال است.\n"
            f"شناسه عددی تلگرام شما: {user_id}\n\n"
            "برای مدیریت پاسخ خودکار از دستورهای /status، /pause و /resume استفاده کن. "
            "مدیریت فقط برای شناسه‌ای که در OWNER_USER_ID تنظیم شده فعال است."
        )


async def status(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.effective_message
    if not message:
        return
    if not is_owner(update):
        await message.reply_text("این دستور فقط برای مدیر ربات فعال است.")
        return
    await message.reply_text(
        "وضعیت پاسخ خودکار: " + ("روشن ✅" if auto_reply_enabled else "خاموش ⏸️")
    )


async def pause(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    global auto_reply_enabled
    message = update.effective_message
    if not message:
        return
    if not is_owner(update):
        await message.reply_text("اجازه انجام این کار را نداری.")
        return
    auto_reply_enabled = False
    await message.reply_text("پاسخ خودکار متوقف شد. ⏸️")


async def resume(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    global auto_reply_enabled
    message = update.effective_message
    if not message:
        return
    if not is_owner(update):
        await message.reply_text("اجازه انجام این کار را نداری.")
        return
    auto_reply_enabled = True
    await message.reply_text("پاسخ خودکار فعال شد. ✅")


async def make_ai_reply(incoming_text: str) -> str:
    if ai_client is None:
        return (
            "سلام! پیام شما دریافت شد. من دستیار خودکار پرهام هستم؛ "
            "پرهام وقتی آنلاین شود خودش پاسخ می‌دهد. ✨"
        )

    response = await ai_client.chat.completions.create(
        model=OPENAI_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": incoming_text},
        ],
        max_tokens=220,
        temperature=0.6,
    )
    answer = response.choices[0].message.content
    return (answer or "پیامت دریافت شد؛ پرهام در اولین فرصت پاسخ می‌دهد.").strip()


async def handle_business_message(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    message = update.business_message
    if message is None or not message.business_connection_id:
        return
    if message.chat.type != "private" or not message.text:
        return
    if not auto_reply_enabled:
        return

    # Ignore messages sent by the connected account itself.
    sender = message.from_user
    if OWNER_USER_ID and sender and str(sender.id) == OWNER_USER_ID:
        return

    try:
        answer = await make_ai_reply(message.text)
        await context.bot.send_message(
            chat_id=message.chat_id,
            text=answer[:4000],
            business_connection_id=message.business_connection_id,
        )
    except Exception:
        logger.exception("Failed to reply to a Telegram Business message")


def main() -> None:
    global ai_client

    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN تنظیم نشده است.")

    if OPENAI_API_KEY:
        ai_client = AsyncOpenAI(api_key=OPENAI_API_KEY)
    else:
        logger.warning(
            "OPENAI_API_KEY is not set; the assistant will send a fixed fallback reply."
        )

    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("status", status))
    app.add_handler(CommandHandler("pause", pause))
    app.add_handler(CommandHandler("resume", resume))
    app.add_handler(MessageHandler(filters.ALL, handle_business_message))

    logger.info("Parham Telegram Business assistant is starting")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
