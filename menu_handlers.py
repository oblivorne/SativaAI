# menu_handlers.py

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import ContextTypes

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query

    keyboard = [
        [InlineKeyboardButton("Premium Ol", callback_data='premium')],
        [InlineKeyboardButton("Yardım", callback_data='help')],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    if query:
        await query.answer()
        await query.edit_message_text("Menüden bir seçenek seçin:", reply_markup=reply_markup)
    else:
        await update.message.reply_text("Menüden bir seçenek seçin:", reply_markup=reply_markup)
