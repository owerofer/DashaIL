from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from datetime import datetime, timedelta
import pytz
from config import AVAILABLE_TIMES, DAYS_AHEAD, WORK_DAYS, TELEGRAM_LINK, SITE_LINK, CHANNEL_LINK

MOSCOW = pytz.timezone("Europe/Moscow")


def main_menu() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📅 Записаться"), KeyboardButton(text="💰 Цены")],
            [KeyboardButton(text="📋 Мои записи"), KeyboardButton(text="✍️ Написать психологу")],
            [KeyboardButton(text="🌐 Сайт"), KeyboardButton(text="📢 Канал")],
        ],
        resize_keyboard=True
    )


def prices_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="1 сессия — 5 000 ₽", callback_data="book:single"))
    builder.row(InlineKeyboardButton(text="Абонемент ×4 — 17 500 ₽", callback_data="book:abonement"))
    builder.row(InlineKeyboardButton(text="« Назад", callback_data="back_main"))
    return builder.as_markup()


def services_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="🔹 1 сессия — 5 000 ₽", callback_data="book:single"))
    builder.row(InlineKeyboardButton(text="🔹 Абонемент ×4 — 17 500 ₽", callback_data="book:abonement"))
    builder.row(InlineKeyboardButton(text="« Отмена", callback_data="back_main"))
    return builder.as_markup()


def dates_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    today = datetime.now(MOSCOW).date()
    for i in range(1, DAYS_AHEAD + 1):
        day = today + timedelta(days=i)
        if day.weekday() not in WORK_DAYS:
            continue
        date_str = day.strftime("%Y-%m-%d")
        display = day.strftime("%d.%m (%a)").replace("Mon", "Пн").replace("Tue", "Вт")\
            .replace("Wed", "Ср").replace("Thu", "Чт").replace("Fri", "Пт")\
            .replace("Sat", "Сб").replace("Sun", "Вс")
        builder.button(text=display, callback_data=f"date:{date_str}")
    builder.adjust(3)
    builder.row(InlineKeyboardButton(text="« Назад", callback_data="back_services"))
    return builder.as_markup()


def times_kb(date: str, free_times: list) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for t in free_times:
        builder.button(text=t, callback_data=f"time:{date}:{t}")
    builder.adjust(3)
    builder.row(InlineKeyboardButton(text="« Другая дата", callback_data="back_dates"))
    return builder.as_markup()


def confirm_booking_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="✅ Всё верно, к оплате", callback_data="confirm_booking"),
        InlineKeyboardButton(text="❌ Отменить", callback_data="back_main")
    )
    return builder.as_markup()


def payment_kb(booking_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="✅ Я оплатил", callback_data=f"paid:{booking_id}"))
    builder.row(InlineKeyboardButton(text="❌ Отменить запись", callback_data=f"cancel:{booking_id}"))
    return builder.as_markup()


def admin_confirm_kb(booking_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="✅ Подтвердить оплату", callback_data=f"admin_ok:{booking_id}"),
        InlineKeyboardButton(text="❌ Отклонить", callback_data=f"admin_no:{booking_id}")
    )
    return builder.as_markup()


def contact_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="✍️ Написать Дарье", url=TELEGRAM_LINK))
    builder.row(InlineKeyboardButton(text="🌐 Открыть сайт", url=SITE_LINK))
    return builder.as_markup()
