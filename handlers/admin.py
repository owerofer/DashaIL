from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery

from config import ADMIN_ID

from database import (
    get_booking,
    get_pending_bookings,
    update_booking_status,
)

router = Router()


def is_admin(user_id: int) -> bool:
    return (
        ADMIN_ID != 0
        and user_id == ADMIN_ID
    )


@router.message(Command("pending"))
async def pending_command(message: Message):
    if not is_admin(message.from_user.id):
        await message.answer(
            "У вас нет доступа к этой команде."
        )
        return

    bookings = await get_pending_bookings()

    if not bookings:
        await message.answer(
            "Нет записей, ожидающих проверки оплаты."
        )
        return

    for item in bookings:
        await message.answer(
            f"Запись №{item['id']}\n"
            f"Клиент: {item['client_name']}\n"
            f"Дата: {item['booking_date']} "
            f"в {item['booking_time']}\n"
            f"Telegram ID: {item['user_id']}\n"
            "Обработайте запись через кнопки "
            "в уведомлении об оплате."
        )


@router.callback_query(
    F.data.startswith("admin:ok:")
)
async def admin_confirm(
    callback: CallbackQuery,
):
    if not is_admin(callback.from_user.id):
        await callback.answer(
            "Нет доступа.",
            show_alert=True,
        )
        return

    booking_id = int(
        callback.data.rsplit(":", 1)[1]
    )

    booking = await get_booking(booking_id)

    if (
        not booking
        or booking["status"] != "payment_submitted"
    ):
        await callback.answer(
            "Запись не найдена или ещё не ожидает проверки оплаты.",
            show_alert=True,
        )
        return

    await update_booking_status(
        booking_id,
        "confirmed",
    )

    await callback.answer(
        "Запись подтверждена."
    )

    await callback.message.edit_reply_markup(
        reply_markup=None
    )

    try:
        await callback.bot.send_message(
            booking["user_id"],
            f"Ваша запись №{booking_id} подтверждена. Спасибо!",
        )
    except Exception:
        pass


@router.callback_query(
    F.data.startswith("admin:no:")
)
async def admin_reject(
    callback: CallbackQuery,
):
    if not is_admin(callback.from_user.id):
        await callback.answer(
            "Нет доступа.",
            show_alert=True,
        )
        return

    booking_id = int(
        callback.data.rsplit(":", 1)[1]
    )

    booking = await get_booking(booking_id)

    if (
        not booking
        or booking["status"] != "payment_submitted"
    ):
        await callback.answer(
            "Запись не найдена или уже обработана.",
            show_alert=True,
        )
        return

    await update_booking_status(
        booking_id,
        "cancelled",
    )

    await callback.answer(
        "Запись отменена."
    )

    await callback.message.edit_reply_markup(
        reply_markup=None
    )

    try:
        await callback.bot.send_message(
            booking["user_id"],
            f"По записи №{booking_id} оплата не подтверждена. "
            "Свяжитесь с администратором для уточнения.",
        )
    except Exception:
        pass
