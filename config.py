import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
ADMIN_ID = int(os.getenv("ADMIN_ID", "0") or "0")

PAYMENT_PHONE = os.getenv(
    "PAYMENT_PHONE", "Укажите номер для оплаты"
)
PAYMENT_NAME = os.getenv(
    "PAYMENT_NAME", "Укажите имя получателя"
)
PAYMENT_COMMENT = os.getenv(
    "PAYMENT_COMMENT",
    "После оплаты нажмите кнопку «Я оплатил».",
)

TELEGRAM_LINK = os.getenv("TELEGRAM_LINK", "")
SITE_LINK = os.getenv("SITE_LINK", "")
CHANNEL_LINK = os.getenv("CHANNEL_LINK", "")

PRICE_ONLINE = os.getenv("PRICE_ONLINE", "Уточняется")
PRICE_OFFLINE = os.getenv("PRICE_OFFLINE", "Уточняется")

WORK_DAYS = [
    int(x.strip())
    for x in os.getenv("WORK_DAYS", "1,2,3,4,5").split(",")
    if x.strip().isdigit()
]

AVAILABLE_TIMES = [
    x.strip()
    for x in os.getenv(
        "AVAILABLE_TIMES",
        "10:00,11:00,12:00,14:00,15:00,16:00,17:00,18:00"
    ).split(",")
    if x.strip()
]

DAYS_AHEAD = int(os.getenv("DAYS_AHEAD", "14"))
TIMEZONE = os.getenv("TIMEZONE", "Europe/Moscow")

SERVICES = {
    "online": {
        "title": "Онлайн-консультация",
        "price": PRICE_ONLINE,
    },
    "offline": {
        "title": "Очная консультация",
        "price": PRICE_OFFLINE,
    },
}
