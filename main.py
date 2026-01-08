import os
import logging
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

logging.basicConfig(level=logging.INFO)

BOT_TOKEN = os.environ["BOT_TOKEN"]
AUTHOR_1_ID = int(os.environ["AUTHOR_1_ID"])
AUTHOR_2_ID = int(os.environ["AUTHOR_2_ID"])
DEFAULT_PACK = os.environ.get("DEFAULT_PACK", "")

AUTHORS = {AUTHOR_1_ID, AUTHOR_2_ID}

def is_author(update: Update) -> bool:
    return update.effective_user and update.effective_user.id in AUTHORS

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_author(update):
        await update.message.reply_text("Not authorized.")
        return
    pack = context.application.bot_data.get("pack") or DEFAULT_PACK
    await update.message.reply_text(
        "Sticker Admin Bot ✅\n"
        "Commands:\n"
        "/setpack <pack_name>\n"
        "/pack\n\n"
        "To add (static) stickers:\n"
        "Send a PNG/WebP as a file with caption: 😀\n"
        "(emoji only for now)\n\n"
        f"Current pack: {pack if pack else '(not set)'}"
    )

async def setpack(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_author(update):
        await update.message.reply_text("Not authorized.")
        return
    if not context.args:
        await update.message.reply_text("Usage: /setpack <pack_name>")
        return
    context.application.bot_data["pack"] = context.args[0].strip()
    await update.message.reply_text(f"✅ Pack set: {context.application.bot_data['pack']}")

async def pack(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_author(update):
        await update.message.reply_text("Not authorized.")
        return
    p = context.application.bot_data.get("pack") or DEFAULT_PACK
    await update.message.reply_text(f"Current pack: {p if p else '(not set)'}")

async def add_sticker(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_author(update):
        await update.message.reply_text("Not authorized.")
        return

    pack_name = context.application.bot_data.get("pack") or DEFAULT_PACK
    if not pack_name:
        await update.message.reply_text("Set a pack first: /setpack <pack_name>")
        return

    emoji = (update.message.caption or "").strip()
    if not emoji:
        await update.message.reply_text("Add a caption with an emoji, e.g. 😀")
        return

    # Best on Telegram: send as a document/file (not "photo") so it stays PNG/WebP
    if not update.message.document:
        await update.message.reply_text("Please send the image as a FILE (document), not as a photo.")
        return

    if update.message.document.mime_type not in ("image/png", "image/webp"):
        await update.message.reply_text("File must be PNG or WebP.")
        return

    file = await context.bot.get_file(update.message.document.file_id)
    data = await file.download_as_bytearray()

    try:
        # Use raw HTTP call through PTB request layer (simple + works)
        files = {"png_sticker": bytes(data)}
        await context.bot.request.post(
            "addStickerToSet",
            data={"user_id": update.effective_user.id, "name": pack_name, "emojis": emoji},
            files=files,
        )
        await update.message.reply_text(f"✅ Added to {pack_name} with {emoji}")
    except Exception as e:
        await update.message.reply_text(
            "❌ Failed to add sticker.\n"
            f"{e}\n\n"
            "Common issue: the pack must be owned by this bot."
        )

def main():
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("setpack", setpack))
    app.add_handler(CommandHandler("pack", pack))
    app.add_handler(MessageHandler(filters.Document.ALL, add_sticker))
    app.run_polling()

if __name__ == "__main__":
    main()
