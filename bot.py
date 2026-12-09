import os
import telebot
from telebot import types
from excel_utils import append_to_excel
from datetime import datetime
import logging

BOT_TOKEN = os.environ["BOT_TOKEN"]
ADMIN_ID = int(os.environ["ADMIN_ID"])
XLSX_PATH = os.environ.get("XLSX_PATH", "orders.xlsx")
POLICY_URL = os.environ["POLICY_URL"]

bot = telebot.TeleBot(BOT_TOKEN)

# включаем логирование (по желанию)
logging.basicConfig(level=logging.INFO)

user_state = {}
user_data = {}

# ───────────────────────────────
# Команда /excel — присылает актуальный файл
# ───────────────────────────────
@bot.message_handler(commands=['excel'])
def send_excel(message):
    if message.chat.type != "private" or message.from_user.id != ADMIN_ID:
        bot.reply_to(message, "Выгрузка доступна только администратору в личном чате.")
        return

    try:
        with open(XLSX_PATH, 'rb') as f:
            bot.send_document(message.chat.id, f)
        logging.info(f"Пользователь {message.from_user.id} запросил Excel-файл.")
    except FileNotFoundError:
        bot.reply_to(message, "Заявок пока нет.")
    except OSError:
        bot.reply_to(message, "Не удалось открыть таблицу.")
        logging.exception("Не удалось открыть таблицу")

# ───────────────────────────────
# Этап 1. Старт + политика
# ───────────────────────────────
@bot.message_handler(commands=['start'])
def start(message):
    if message.chat.type != "private":
        return

    markup = types.InlineKeyboardMarkup()
    btn_agree = types.InlineKeyboardButton("✅ Согласен", callback_data="agree")
    btn_policy = types.InlineKeyboardButton("📄 Читать политику", url=POLICY_URL)
    markup.add(btn_agree, btn_policy)

    bot.send_message(
        message.chat.id,
        "Привет! 🐾 Перед оформлением заказа нужно подтвердить согласие "
        "на обработку персональных данных в соответствии с политикой конфиденциальности.",
        reply_markup=markup
    )

# ───────────────────────────────
# Этап 2. После согласия
# ───────────────────────────────
@bot.callback_query_handler(func=lambda call: call.message and call.message.chat.type == "private" and call.data == "agree")
def agreement(call):
    uid = call.from_user.id
    user_state[uid] = "awaiting_name"
    user_data[uid] = {}
    bot.send_message(
        call.message.chat.id,
        "Отлично! Напиши, пожалуйста, *имя* 👇",
        parse_mode="Markdown"
    )

# ───────────────────────────────
# Этап 3. Имя → фамилия → телефон → адрес
# ───────────────────────────────
@bot.message_handler(func=lambda msg: msg.chat.type == "private" and user_state.get(msg.from_user.id) == "awaiting_name")
def get_name(message):
    uid = message.from_user.id
    user_data[uid]["name"] = message.text.strip()
    user_state[uid] = "awaiting_surname"
    bot.send_message(message.chat.id, "Теперь введи *фамилию* 👇", parse_mode="Markdown")

@bot.message_handler(func=lambda msg: msg.chat.type == "private" and user_state.get(msg.from_user.id) == "awaiting_surname")
def get_surname(message):
    uid = message.from_user.id
    user_data[uid]["surname"] = message.text.strip()
    user_state[uid] = "awaiting_phone"
    bot.send_message(message.chat.id, "Укажи *номер телефона* 📞", parse_mode="Markdown")

@bot.message_handler(func=lambda msg: msg.chat.type == "private" and user_state.get(msg.from_user.id) == "awaiting_phone")
def get_phone(message):
    uid = message.from_user.id
    user_data[uid]["phone"] = message.text.strip()
    user_state[uid] = "awaiting_address"
    bot.send_message(
        message.chat.id,
        "Теперь напиши полный *адрес СДЭКа* — вместе с городом, "
        "даже если это Москва. "
        "Если это Московская область — 'МО, Реутов, адрес СДЭКа' 🏤",
        parse_mode="Markdown"
    )

@bot.message_handler(func=lambda msg: msg.chat.type == "private" and user_state.get(msg.from_user.id) == "awaiting_address")
def get_address(message):
    uid = message.from_user.id
    user_data[uid]["address"] = message.text.strip()

    append_to_excel(
        XLSX_PATH,
        [
            f"{user_data[uid].get('name', '')} {user_data[uid].get('surname', '')}",
            user_data[uid].get('phone', ''),
            user_data[uid].get('address', ''),
            datetime.now().strftime("%d.%m.%Y %H:%M")
        ]
    )

    user_state.pop(uid)
    user_data.pop(uid)
    bot.send_message(
        message.chat.id,
        "✅ Спасибо! Все данные получены.\n"
        "Я уже готовлю заявку для СДЭКа 🐕📦"
    )

if __name__ == "__main__":
    bot.polling(none_stop=True)
