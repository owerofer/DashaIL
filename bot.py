import os
import sqlite3
import logging
from datetime import datetime, date, timedelta
from zoneinfo import ZoneInfo

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler, ContextTypes
)

# All secrets and settings are supplied as environment variables.
BOT_TOKEN = os.environ["BOT_TOKEN"]
ADMIN_ID = int(os.environ["ADMIN_ID"])
TIMEZONE = os.getenv("TIMEZONE", "Europe/Moscow")
PAYMENT_DETAILS = os.getenv("PAYMENT_DETAILS", "Реквизиты уточняйте у психолога")
PAYMENT_URL = os.getenv("PAYMENT_URL", "").strip()
CONTACT_URL = os.getenv("CONTACT_URL", "https://t.me/dushadashapsy")
WEBSITE_URL = os.getenv(
    "WEBSITE_URL",
    "https://agent-6b0897b1210c014962b1ba65--iliasovadaria.netlify.app/"
)
PRICE_SINGLE = os.getenv("PRICE_SINGLE", "5000 ₽ / 55 минут")
PRICE_PACK = os.getenv("PRICE_PACK", "17 500 ₽ / 4 сессии")
DB_PATH = os.getenv("DB_PATH", "dari_bookings.sqlite3")

# DEMO availability. Replace with the psychologist's approved real schedule.
WORKING_SLOTS = ["10:00", "11:00", "12:00", "14:00", "15:00", "16:00", "17:00", "18:00"]
BOOKING_DAYS_AHEAD = 21

logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    level=logging.INFO,
)
log = logging.getLogger("dari_bot")


def now_local():
    return datetime.now(ZoneInfo(TIMEZONE))


def connect_db():
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with connect_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                user_name TEXT NOT NULL,
                day TEXT NOT NULL,
                time TEXT NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL,
                UNIQUE(day, time)
            )
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_bookings_user
            ON bookings(user_id)
        """)


def menu_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📅 Запись", callback_data="book")],
        [
            InlineKeyboardButton("💳 Оплата", callback_data="payment"),
            InlineKeyboardButton("💰 Цены", callback_data="prices"),
        ],
        [InlineKeyboardButton("💬 Написать психологу", url=CONTACT_URL)],
        [InlineKeyboardButton("🌐 Сайт психолога", url=WEBSITE_URL)],
    ])


def payment_keyboard():
    rows = []
    if PAYMENT_URL:
        rows.append([InlineKeyboardButton("Открыть платёжную ссылку", url=PAYMENT_URL)])
    rows.append([InlineKeyboardButton("↩️ В меню", callback_data="menu")])
    return InlineKeyboardMarkup(rows)


def dates_keyboard():
    today = now_local().date()
    rows = []
    for offset in range(BOOKING_DAYS_AHEAD):
        day = today + timedelta(days=offset)
        # Display only dates that have not passed.
        label = day.strftime("%d.%m.%Y")
        rows.append([InlineKeyboardButton(label, callback_data=f"date:{day.isoformat()}")])
    rows.append([InlineKeyboardButton("↩️ В меню", callback_data="menu")])
    return InlineKeyboardMarkup(rows)


def get_free_slots(day_iso):
    with connect_db() as conn:
        busy = {
            row["time"] for row in conn.execute(
                """
                SELECT time FROM bookings
                WHERE day = ? AND status IN ('pending_payment', 'pending_review', 'confirmed')
                """,
                (day_iso,),
            ).fetchall()
        }
    return [slot for slot in WORKING_SLOTS if slot not in busy]


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.pop("booking_id", None)
    await update.message.reply_text(
        "Здравствуйте! 🌿\n"
        "Добро пожаловать в бот записи к психологу Дарье.\n\n"
        "Здесь можно узнать стоимость консультаций и выбрать дату и время.",
        reply_markup=menu_keyboard(),
    )


async def show_prices(message):
    await message.reply_text(
        "💰 Стоимость консультаций:\n\n"
        f"Индивидуальная консультация: {PRICE_SINGLE}\n"
        f"Абонемент: {PRICE_PACK}\n\n"
        "Пожалуйста, уточните у психолога актуальную стоимость перед переводом."
    )


async def show_payment(message):
    await message.reply_text(
        "💳 Оплата\n\n"
        f"Реквизиты для перевода:\n{PAYMENT_DETAILS}\n\n"
        "Если для оплаты используется ссылка, откройте её кнопкой ниже. "
        "После перевода сообщите об оплате в сообщении с вашей записью. "
        "Психолог проверит поступление денег вручную.",
        reply_markup=payment_keyboard(),
    )


async def on_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data
    user = query.from_user

    if data == "menu":
        context.user_data.pop("booking_id", None)
        await query.message.reply_text("Главное меню:", reply_markup=menu_keyboard())
        return

    if data == "prices":
        await show_prices(query.message)
        return

    if data == "payment":
        await show_payment(query.message)
        return

    if data == "book":
        await query.message.reply_text(
            "Выберите дату консультации:",
            reply_markup=dates_keyboard(),
        )
        return

    if data.startswith("date:"):
        day_iso = data.split(":", 1)[1]
        try:
            chosen_day = date.fromisoformat(day_iso)
        except ValueError:
            await query.message.reply_text("Не удалось распознать дату. Попробуйте ещё раз.")
            return

        if chosen_day < now_local().date() or chosen_day > now_local().date() + timedelta(days=BOOKING_DAYS_AHEAD - 1):
            await query.message.reply_text("Эта дата больше недоступна. Выберите дату из списка.")
            return

        slots = get_free_slots(day_iso)
        if not slots:
            await query.message.reply_text(
                "На эту дату свободного времени нет. Выберите другой день.",
                reply_markup=dates_keyboard(),
            )
            return

        keyboard = [
            [InlineKeyboardButton(slot, callback_data=f"time:{day_iso}:{slot}")]
            for slot in slots
        ]
        keyboard.append([InlineKeyboardButton("↩️ Выбрать другую дату", callback_data="book")])
        await query.message.reply_text(
            f"Свободное время на {chosen_day.strftime('%d.%m.%Y')}:",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return

    if data.startswith("time:"):
        _, day_iso, time_slot = data.split(":", 2)
        if time_slot not in WORKING_SLOTS:
            await query.message.reply_text("Такого времени нет в расписании. Выберите время заново.")
            return

        try:
            with connect_db() as conn:
                cursor = conn.execute(
                    """
                    INSERT INTO bookings
                    (user_id, user_name, day, time, status, created_at)
                    VALUES (?, ?, ?, ?, 'pending_payment', ?)
                    """,
                    (
                        user.id,
                        user.full_name,
                        day_iso,
                        time_slot,
                        now_local().isoformat(),
                    ),
                )
                booking_id = cursor.lastrowid
        except sqlite3.IntegrityError:
            await query.message.reply_text(
                "К сожалению, это время только что заняли. Выберите другой слот.",
                reply_markup=dates_keyboard(),
            )
            return

        context.user_data["booking_id"] = booking_id
        pretty_day = date.fromisoformat(day_iso).strftime("%d.%m.%Y")
        keyboard = []
        if PAYMENT_URL:
            keyboard.append([InlineKeyboardButton("Перейти к оплате", url=PAYMENT_URL)])
        keyboard.extend([
            [InlineKeyboardButton("✅ Я перевёл(а) деньги", callback_data=f"paid:{booking_id}")],
            [InlineKeyboardButton("↩️ В меню", callback_data="menu")],
        ])

        await query.message.reply_text(
            f"Ваша заявка на консультацию:\n"
            f"📅 {pretty_day}\n"
            f"🕒 {time_slot}\n"
            f"💰 {PRICE_SINGLE}\n\n"
            f"Реквизиты для перевода:\n{PAYMENT_DETAILS}\n\n"
            "После перевода нажмите «Я перевёл(а) деньги». "
            "Внимание: слот будет окончательно подтверждён только после проверки оплаты психологом.",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return

    if data.startswith("paid:"):
        booking_id = int(data.split(":", 1)[1])
        with connect_db() as conn:
            booking = conn.execute(
                "SELECT * FROM bookings WHERE id = ? AND user_id = ?",
                (booking_id, user.id),
            ).fetchone()
            if not booking:
                await query.message.reply_text("Не удалось найти вашу запись.")
                return
            if booking["status"] == "confirmed":
                await query.message.reply_text("Эта запись уже подтверждена.")
                return
            conn.execute(
                "UPDATE bookings SET status = 'pending_review' WHERE id = ?",
                (booking_id,),
            )

        await query.message.reply_text(
            "Спасибо! 🌿 Я отправил(а) уведомление психологу. "
            "Оплата будет проверена вручную, после чего вы получите подтверждение записи."
        )

        admin_keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("✅ Подтвердить оплату и запись", callback_data=f"admin:confirm:{booking_id}")],
            [InlineKeyboardButton("❌ Оплата не найдена", callback_data=f"admin:reject:{booking_id}")],
        ])
        await context.bot.send_message(
            ADMIN_ID,
            f"🔔 Клиент сообщил об оплате\n"
            f"Запись №{booking_id}\n"
            f"Клиент: {booking['user_name']}\n"
            f"Telegram ID: {booking['user_id']}\n"
            f"Дата: {booking['day']} в {booking['time']}\n"
            f"Проверьте поступление денег в банковском приложении.",
            reply_markup=admin_keyboard,
        )
        return

    if data.startswith("admin:"):
        if user.id != ADMIN_ID:
            await query.message.reply_text("Эта кнопка доступна только администратору.")
            return

        _, action, booking_id_text = data.split(":", 2)
        booking_id = int(booking_id_text)
        new_status = "confirmed" if action == "confirm" else "payment_rejected"

        with connect_db() as conn:
            booking = conn.execute(
                "SELECT * FROM bookings WHERE id = ?",
                (booking_id,),
            ).fetchone()
            if not booking:
                await query.message.reply_text("Запись не найдена.")
                return
            conn.execute(
                "UPDATE bookings SET status = ? WHERE id = ?",
                (new_status, booking_id),
            )

        if action == "confirm":
            await context.bot.send_message(
                booking["user_id"],
                f"✅ Оплата подтверждена!\n"
                f"Ваша запись оформлена:\n"
                f"📅 {booking['day']}\n"
                f"🕒 {booking['time']}\n\n"
                "Спасибо за запись. 🌿",
            )
            await query.message.reply_text(f"Запись №{booking_id} подтверждена.")
        else:
            await context.bot.send_message(
                booking["user_id"],
                "Пока не удалось подтвердить оплату. Пожалуйста, свяжитесь с психологом для уточнения.",
            )
            await query.message.reply_text(f"Для записи №{booking_id} оплата не подтверждена.")
        return


async def bookings_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("Команда доступна только администратору.")
        return

    with connect_db() as conn:
        rows = conn.execute(
            "SELECT * FROM bookings ORDER BY day, time"
        ).fetchall()

    if not rows:
        await update.message.reply_text("Записей пока нет.")
        return

    lines = ["📋 Список записей:"]
    for row in rows:
        lines.append(
            f"№{row['id']} | {row['day']} {row['time']} | "
            f"{row['user_name']} | {row['status']}"
        )
    await update.message.reply_text("\n".join(lines))


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Команды:\n/start — главное меню\n"
        "/bookings — список записей (только администратор)"
    )


def main():
    init_db()
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("bookings", bookings_command))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CallbackQueryHandler(on_button))
    log.info("DARI booking bot started")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
