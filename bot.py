import logging
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)
from config import BOT_TOKEN, OWNER_ID

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)

logging.getLogger("httpx").setLevel(logging.WARNING)
logger = logging.getLogger(__name__)

waiting_for_feedback = set()


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 Welcome to our Feedback Bot!\n\n"
        "Send /feedback to share your feedback.\n"
        "Send /help to see available commands."
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Available commands:\n\n"
        "/start - Start the bot\n"
        "/feedback - Submit feedback\n"
        "/help - Show help"
    )


async def feedback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    waiting_for_feedback.add(update.effective_user.id)
    await update.message.reply_text(
        "📝 Please send your feedback in your next message."
    )


async def receive_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    message = update.effective_message

    if user.id in waiting_for_feedback:
        waiting_for_feedback.discard(user.id)

        username = f"@{user.username}" if user.username else "No username"

        owner_message = (
            "📩 NEW FEEDBACK\n\n"
            f"From: {user.full_name}\n"
            f"Username: {username}\n"
            f"User ID: {user.id}\n\n"
        )

        try:
            await context.bot.send_message(
                chat_id=OWNER_ID,
                text=owner_message,
            )
            await message.forward(chat_id=OWNER_ID)
            await message.reply_text(
                "✅ Thank you! Your feedback has been sent."
            )
        except Exception:
            logger.exception("Could not deliver feedback")
            await message.reply_text(
                "Sorry, your feedback could not be delivered. Please try again later."
            )
        return

    await message.reply_text(
        "Please use /feedback to submit your feedback."
    )


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE):
    logger.error(
        "An error occurred while processing an update.",
        exc_info=context.error,
    )


def main():
    if not BOT_TOKEN or OWNER_ID == 0:
        raise RuntimeError("BOT_TOKEN or OWNER_ID is missing.")

    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("feedback", feedback))
    app.add_handler(
        MessageHandler(filters.ALL & ~filters.COMMAND, receive_message)
    )

    app.add_error_handler(error_handler)

    logger.info("Feedback bot is starting...")
    app.run_polling()


if __name__ == "__main__":
    main()
