from datetime import date

from aiogram import Router, F, Bot
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery

from config import (
    SERVICES,
    ADMIN_ID,
    PAYMENT_PHONE,
    PAYMENT_NAME,
    PAYMENT_COMMENT,
    AVAILABLE_TIMES,
)

from database import (
    create_booking,
    get_booking,
    is_slot_free,
    update_booking_status,
)

from keyboards import (
    main_menu_kb,
    services_kb,
    dates_kb,
    times_kb,
    confirm_kb,
    payment_kb,
    admin_review_kb,
)

router = Router()


class BookingState(StatesGroup):
    choosing_service = State()
    choosing_date = State()
    choosing_time = State()
    entering_name = State()
    confirming = State()


@router.message(F.text == "Записаться на консультацию")
async def start_booking(message: Message, state: FSMContext):
    await state.clear()

    await state.set_state(
        BookingState.choosing_service
    )

    await message.answer(
        "Выберите формат консультации:",
        reply_markup=services_kb(),
    )


@router.callback_query(
    BookingState.choosing_service,
    F.data.startswith("service:")
)
async def choose_service(
    callback: CallbackQuery,
    state: FSMContext,
):
    service_key = callback.data.split(":", 1)[1]

    if service_key not in SERVICES:
        await callback.answer(
            "Такой вариант не найден.",
            show_alert=True,
        )
        return

    await state.update_data(service=service_key)

    await state.set_state(
        BookingState.choosing_date
    )

    await callback.message.edit_text(
        "Выберите дату:",
        reply_markup=dates_kb(),
    )

    await callback.answer()


@router.callback_query(
    BookingState.choosing_date,
    F.data.startswith("date:")
)
async def choose_date(
    callback: CallbackQuery,
    state: FSMContext,
):
    selected = callback.data.split(":", 1)[1]

    try:
        date.fromisoformat(selected)
    except ValueError:
        await callback.answer(
            "Некорректная дата.",
            show_alert=True,
        )
        return

    await state.update_data(
        booking_date=selected
    )

    await state.set_state(
        BookingState.choosing_time
    )

    await callback.message.edit_text(
        "Выберите время:",
        reply_markup=times_kb(selected),
    )

    await callback.answer()


@router.callback_query(
    BookingState.choosing_time,
    F.data == "back:dates"
)
async def back_to_dates(
    callback: CallbackQuery,
    state: FSMContext,
):
    await state.set_state(
        BookingState.choosing_date
    )

    await callback.message.edit_text(
        "Выберите дату:",
        reply_markup=dates_kb(),
    )

    await callback.answer()


@router.callback_query(
    BookingState.choosing_time,
    F.data.startswith("time:")
)
async def choose_time(
    callback: CallbackQuery,
    state: FSMContext,
):
    selected_time = callback.data.split(":", 1)[1]

    if selected_time not in AVAILABLE_TIMES:
        await callback.answer(
            "Это время недоступно.",
            show_alert=True,
        )
        return

    data = await state.get_data()

    if not await is_slot_free(
        data["booking_date"],
        selected_time,
    ):
        await callback.answer(
            "Это время уже занято. Выберите другое.",
            show_alert=True,
        )
        return

    await state.update_data(
        booking_time=selected_time
    )

    await state.set_state(
        BookingState.entering_name
    )

    await callback.message.answer(
        "Напишите ваше имя, пожалуйста."
    )

    await callback.answer()


@router.message(BookingState.entering_name)
async def enter_name(
    message: Message,
    state: FSMContext,
):
    if not message.text or not message.text.strip():
        await message.answer(
            "Пожалуйста, отправьте имя текстом."
        )
        return

    client_name = message.text.strip()

    if len(client_name) > 100:
        await message.answer(
            "Имя слишком длинное. Напишите короче."
        )
        return

    await state.update_data(
        client_name=client_name
    )

    data = await state.get_data()
    service = SERVICES[data["service"]]

    await state.set_state(
        BookingState.confirming
    )

    await message.answer(
        "<b>Проверьте данные записи:</b>\n"
        f"Услуга: {service['title']}\n"
        f"Дата: {data['booking_date']}\n"
        f"Время: {data['booking_time']}\n"
        f"Имя: {client_name}\n"
        f"Стоимость: {service['price']}",
        reply_markup=confirm_kb(),
    )


@router.callback_query(
    BookingState.confirming,
    F.data == "booking:confirm"
)
async def confirm_booking(
    callback: CallbackQuery,
    state: FSMContext,
    bot: Bot,
):
    data = await state.get_data()

    if not data:
        await callback.answer(
            "Сессия записи устарела. Начните заново.",
            show_alert=True,
        )
        await state.clear()
        return

    booking_id = await create_booking(
        user_id=callback.from_user.id,
        service=data["service"],
        booking_date=data["booking_date"],
        booking_time=data["booking_time"],
        client_name=data["client_name"],
    )

    if booking_id is None:
        await callback.answer(
            "Это время уже заняли. Выберите другое.",
            show_alert=True,
        )
        await state.clear()
        return

    await state.clear()

    await callback.message.edit_text(
        f"Запись №{booking_id} создана.\n\n"
        f"Получатель: {PAYMENT_NAME}\n"
        f"Номер для оплаты: {PAYMENT_PHONE}\n\n"
        f"{PAYMENT_COMMENT}\n"
        "После проверки администратор подтвердит запись.",
        reply_markup=payment_kb(booking_id),
    )

    await callback.answer("Запись создана")

    if ADMIN_ID:
        service = SERVICES[data["service"]]

        try:
            await bot.send_message(
                ADMIN_ID,
                f"Новая запись №{booking_id}\n"
                f"Пользователь: {callback.from_user.full_name}\n"
                f"Telegram ID: {callback.from_user.id}\n"
                f"Услуга: {service['title']}\n"
                f"Дата: {data['booking_date']} "
                f"в {data['booking_time']}\n"
                f"Имя клиента: {data['client_name']}\n"
                "Статус: ожидает оплаты.",
            )
        except Exception:
            pass


@router.callback_query(
    BookingState.confirming,
    F.data == "booking:cancel"
)
async def cancel_draft(
    callback: CallbackQuery,
    state: FSMContext,
):
    await state.clear()

    await callback.message.edit_text(
        "Создание записи отменено."
    )

    await callback.answer()


@router.callback_query(
    F.data.startswith("payment:sent:")
)
async def client_paid(
    callback: CallbackQuery,
    bot: Bot,
):
    booking_id = int(
        callback.data.rsplit(":", 1)[1]
    )

    booking = await get_booking(booking_id)

    if (
        not booking
        or booking["user_id"] != callback.from_user.id
    ):
        await callback.answer(
            "Эта запись вам недоступна.",
            show_alert=True,
        )
        return

    if booking["status"] != "pending":
        await callback.answer(
            "Эта запись уже отправлена на проверку "
            "или обработана.",
            show_alert=True,
        )
        return

    await update_booking_status(
        booking_id,
        "payment_submitted",
    )

    await callback.answer(
        "Уведомление отправлено администратору."
    )

    await callback.message.answer(
        "Спасибо! Уведомление об оплате отправлено администратору."
    )

    if ADMIN_ID:
        await bot.send_message(
            ADMIN_ID,
            f"Пользователь сообщил об оплате записи №{booking_id}.\n"
            f"Дата: {booking['booking_date']} "
            f"в {booking['booking_time']}\n"
            f"Имя: {booking['client_name']}",
            reply_markup=admin_review_kb(booking_id),
        )


@router.callback_query(
    F.data.startswith("payment:cancel:")
)
async def cancel_booking(
    callback: CallbackQuery,
):
    booking_id = int(
        callback.data.rsplit(":", 1)[1]
    )

    booking = await get_booking(booking_id)

    if (
        not booking
        or booking["user_id"] != callback.from_user.id
    ):
        await callback.answer(
            "Эта запись вам недоступна.",
            show_alert=True,
        )
        return

    if booking["status"] not in {
        "pending",
        "payment_submitted",
    }:
        await callback.answer(
            "Эту запись уже нельзя отменить кнопкой.",
            show_alert=True,
        )
        return

    await update_booking_status(
        booking_id,
        "cancelled",
    )

    await callback.message.answer(
        "Запись отменена.",
        reply_markup=main_menu_kb(),
    )

    await callback.answer()
