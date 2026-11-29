from datetime import datetime, timedelta

import pytz

from aiogram.types import (
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    ReplyKeyboardMarkup,
    KeyboardButton,
)

from config import (
    SERVICES,
    WORK_DAYS,
    AVAILABLE_TIMES,
    DAYS_AHEAD,
    TIMEZONE,
    TELEGRAM_LINK,
    SITE_LINK,
    CHANNEL_LINK,
)


def main_menu_kb():
    rows = [
        [KeyboardButton(text="Записаться на консультацию")],
        [
            KeyboardButton(text="Мои записи"),
            KeyboardButton(text="Цены"),
        ],
        [KeyboardButton(text="Контакты")],
    ]

    if SITE_LINK:
        rows.append([KeyboardButton(text="Сайт")])

    if CHANNEL_LINK:
        rows.append([KeyboardButton(text="Канал")])

    return ReplyKeyboardMarkup(
        keyboard=rows,
        resize_keyboard=True,
    )


def services_kb():
    rows = []

    for key, item in SERVICES.items():
        rows.append([
            InlineKeyboardButton(
                text=f"{item['title']} — {item['price']}",
                callback_data=f"service:{key}",
            )
        ])

    return InlineKeyboardMarkup(inline_keyboard=rows)


def dates_kb():
    tz = pytz.timezone(TIMEZONE)
    today = datetime.now(tz).date()

    rows = []

    for offset in range(1, DAYS_AHEAD + 1):
        day = today + timedelta(days=offset)

        if day.weekday() in WORK_DAYS:
            rows.append([
                InlineKeyboardButton(
                    text=day.strftime("%d.%m.%Y"),
                    callback_data=f"date:{day.isoformat()}",
                )
            ])

    return InlineKeyboardMarkup(inline_keyboard=rows)


def times_kb(booking_date):
    rows = [
        [
            InlineKeyboardButton(
                text=time,
                callback_data=f"time:{time}",
            )
        ]
        for time in AVAILABLE_TIMES
    ]

    rows.append([
        InlineKeyboardButton(
            text="Назад к датам",
            callback_data="back:dates",
        )
    ])

    return InlineKeyboardMarkup(inline_keyboard=rows)


def confirm_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="Подтвердить запись",
                callback_data="booking:confirm",
            )
        ],
        [
            InlineKeyboardButton(
                text="Отменить",
                callback_data="booking:cancel",
            )
        ],
    ])


def payment_kb(booking_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="Я оплатил",
                callback_data=f"payment:sent:{booking_id}",
            )
        ],
        [
            InlineKeyboardButton(
                text="Отменить запись",
                callback_data=f"payment:cancel:{booking_id}",
            )
        ],
    ])


def admin_review_kb(booking_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="Подтвердить оплату",
                callback_data=f"admin:ok:{booking_id}",
            ),
            InlineKeyboardButton(
                text="Отклонить",
                callback_data=f"admin:no:{booking_id}",
            ),
        ]
    ])


def links_kb():
    rows = []

    if TELEGRAM_LINK:
        rows.append([
            InlineKeyboardButton(
                text="Telegram",
                url=TELEGRAM_LINK,
            )
        ])

    if SITE_LINK:
        rows.append([
            InlineKeyboardButton(
                text="Сайт",
                url=SITE_LINK,
            )
        ])

    if CHANNEL_LINK:
        rows.append([
            InlineKeyboardButton(
                text="Канал",
                url=CHANNEL_LINK,
            )
        ])

    if not rows:
        return None

    return InlineKeyboardMarkup(inline_keyboard=rows)
