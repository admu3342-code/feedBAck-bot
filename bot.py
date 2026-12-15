import logging
import re
from urllib.parse import urlsplit

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)
from config import (
    BOT_MODE,
    BOT_TOKEN,
    OWNER_ID,
    WEBHOOK_LISTEN,
    WEBHOOK_PATH,
    WEBHOOK_PORT,
    WEBHOOK_SECRET,
    WEBHOOK_URL,
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)

logging.getLogger("httpx").setLevel(logging.WARNING)
logger = logging.getLogger(__name__)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.pop("waiting_for_feedback", None)
    await update.message.reply_text(
        "👋 እንኳን ወደ እኛ ቦት መጡ \n\n"
        "Send /feedback.\n"
        "Send /help to see available commands."
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.pop("waiting_for_feedback", None)
    await update.message.reply_text(
        "Available commands:\n\n"
        "/start - Start the bot\n"
        "/feedback - Submit feedback\n"
        "/cancel - Cancel feedback submission\n"
        "/help - Show help"
    )


async def feedback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["waiting_for_feedback"] = True
    await update.message.reply_text(
        "📝 እባኮትን ያሎትን አስተያየት ወይም ጥያቄ   ይፃፉልን."
    )


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.pop("waiting_for_feedback", None)
    await update.message.reply_text("Feedback submission cancelled.")


async def receive_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    message = update.effective_message

    if context.user_data.get("waiting_for_feedback"):
        context.user_data.pop("waiting_for_feedback", None)

        username = f"@{user.username}" if user.username else "Not set"
        owner_message = (
            "📩 NEW FEEDBACK\n\n"
            f"Name: {user.full_name}\n"
            f"Username: {username}\n\n"
        )

        try:
            await message.forward(chat_id=OWNER_ID)
        except Exception:
            logger.exception("Could not forward feedback")
            await message.reply_text(
                "ይቅርታ, አስተያየቶ ሊደርሰን  አልቻለም. እባኮትን ቆይተው ደግመው ይሞክሩ::"
            )
            return

        try:
            await context.bot.send_message(
                chat_id=OWNER_ID,
                text=owner_message,
            )
        except Exception:
            logger.exception("Could not send feedback metadata")

        await message.reply_text(
            "✅ ስለ ሰጡን አስተያየት እናመሰግናለን."
        )
        return

    await message.reply_text(
        "Please use /feedback to submit your feedback."
    )


async def unknown_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.pop("waiting_for_feedback", None)
    await update.message.reply_text(
        "Feedback submission cancelled. Use /feedback to try again."
    )


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE):
    logger.error(
        "An error occurred while processing an update.",
        exc_info=context.error,
    )


def main():
    if not BOT_TOKEN or OWNER_ID == 0:
        raise RuntimeError("BOT_TOKEN or OWNER_ID is missing.")

    if BOT_MODE not in {"polling", "webhook"}:
        raise RuntimeError("BOT_MODE must be either 'polling' or 'webhook'.")

    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("feedback", feedback))
    app.add_handler(CommandHandler("cancel", cancel))
    app.add_handler(MessageHandler(filters.COMMAND, unknown_command))
    app.add_handler(
        MessageHandler(filters.ALL & ~filters.COMMAND, receive_message)
    )

    app.add_error_handler(error_handler)

    if BOT_MODE == "webhook":
        parsed_url = urlsplit(WEBHOOK_URL)
        if parsed_url.scheme != "https" or not parsed_url.netloc or parsed_url.path:
            raise RuntimeError(
                "WEBHOOK_URL must be an HTTPS origin, such as "
                "'https://bot.example.com', without a path."
            )
        if not WEBHOOK_PATH:
            raise RuntimeError("WEBHOOK_PATH must not be empty.")
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,256}", WEBHOOK_SECRET):
            raise RuntimeError(
                "WEBHOOK_SECRET must be 1-256 characters using only "
                "letters, digits, underscores, or hyphens."
            )
        if not 1 <= WEBHOOK_PORT <= 65535:
            raise RuntimeError("WEBHOOK_PORT must be between 1 and 65535.")

        webhook_url = f"{WEBHOOK_URL}/{WEBHOOK_PATH}"
        logger.info("Feedback bot is starting in webhook mode...")
        app.run_webhook(
            listen=WEBHOOK_LISTEN,
            port=WEBHOOK_PORT,
            url_path=WEBHOOK_PATH,
            webhook_url=webhook_url,
            secret_token=WEBHOOK_SECRET,
            allowed_updates=Update.ALL_TYPES,
        )
    else:
        logger.info("Feedback bot is starting in polling mode...")
        app.run_polling()


if __name__ == "__main__":
    main()
