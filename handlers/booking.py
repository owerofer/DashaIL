from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from keyboards import (
    services_kb, dates_kb, times_kb, confirm_booking_kb,
    payment_kb, main_menu, admin_confirm_kb
)
from database import (
    create_booking, is_slot_free, get_booking,
    update_booking_status, get_user_bookings
)
from config import (
    PRICE_SINGLE, PRICE_ABONEMENT, PAYMENT_PHONE,
    PAYMENT_NAME, ADMIN_ID, AVAILABLE_TIMES
)

router = Router()


class BookingStates(StatesGroup):
    waiting_name = State()


@router.message(F.text == "📅 Записаться")
async def start_booking(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Выберите формат консультации:", reply_markup=services_kb())


@router.callback_query(F.data.startswith("book:"))
async def choose_service(callback: CallbackQuery, state: FSMContext):
    service = callback.data.split(":")[1]
    price = PRICE_SINGLE if service == "single" else PRICE_ABONEMENT
    service_name = "1 сессия" if service == "single" else "Абонемент ×4"
    await state.update_data(service=service, price=price, service_name=service_name)
    await callback.message.edit_text(
        f"Вы выбрали: <b>{service_name}</b> — {price:,} ₽\n\nТеперь выберите удобную дату:",
        reply_markup=dates_kb(),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data == "back_services")
async def back_services(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text("Выберите формат консультации:", reply_markup=services_kb())
    await callback.answer()


@router.callback_query(F.data == "back_dates")
async def back_dates(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    await callback.message.edit_text(
        f"Вы выбрали: <b>{data.get('service_name')}</b> — {data.get('price'):,} ₽\n\nВыберите удобную дату:",
        reply_markup=dates_kb(),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data.startswith("date:"))
async def choose_date(callback: CallbackQuery, state: FSMContext):
    date = callback.data.split(":")[1]
    free_times = []
    for t in AVAILABLE_TIMES:
        if await is_slot_free(date, t):
            free_times.append(t)
    if not free_times:
        await callback.answer("На эту дату нет свободного времени 😔", show_alert=True)
        return
    await state.update_data(date=date)
    display_date = date[8:10] + "." + date[5:7] + "." + date[0:4]
    await callback.message.edit_text(
        f"Дата: <b>{display_date}</b>\n\nВыберите удобное время:",
        reply_markup=times_kb(date, free_times),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data.startswith("time:"))
async def choose_time(callback: CallbackQuery, state: FSMContext):
    _, date, time = callback.data.split(":")
    await state.update_data(time=time)
    data = await state.get_data()
    display_date = date[8:10] + "." + date[5:7] + "." + date[0:4]
    await callback.message.edit_text(
        f"Отлично!\n\n"
        f"📅 Дата: <b>{display_date}</b>\n"
        f"🕐 Время: <b>{time}</b>\n"
        f"💼 Услуга: <b>{data['service_name']}</b>\n"
        f"💰 Сумма: <b>{data['price']:,} ₽</b>\n\n"
        "Как вас зовут? Напишите имя:",
        parse_mode="HTML"
    )
    await state.set_state(BookingStates.waiting_name)
    await callback.answer()


@router.message(BookingStates.waiting_name)
async def get_name(message: Message, state: FSMContext):
    name = message.text.strip()
    if len(name) < 2:
        await message.answer("Пожалуйста, введите корректное имя.")
        return
    await state.update_data(client_name=name)
    data = await state.get_data()
    display_date = data["date"][8:10] + "." + data["date"][5:7] + "." + data["date"][0:4]
    text = (
        "<b>Проверьте данные записи:</b>\n\n"
        f"👤 Имя: <b>{name}</b>\n"
        f"📅 Дата: <b>{display_date}</b>\n"
        f"🕐 Время: <b>{data['time']}</b>\n"
        f"💼 Услуга: <b>{data['service_name']}</b>\n"
        f"💰 К оплате: <b>{data['price']:,} ₽</b>\n\n"
        "Всё верно?"
    )
    await message.answer(text, reply_markup=confirm_booking_kb(), parse_mode="HTML")


@router.callback_query(F.data == "confirm_booking")
async def go_to_payment(callback: CallbackQuery, state: FSMContext, bot: Bot):
    data = await state.get_data()
    if not await is_slot_free(data["date"], data["time"]):
        await callback.message.edit_text("Это время уже заняли. Выберите другое.", reply_markup=services_kb())
        await state.clear()
        await callback.answer()
        return

    booking_id = await create_booking(
        user_id=callback.from_user.id,
        service_type=data["service"],
        price=data["price"],
        date=data["date"],
        time=data["time"],
        client_name=data["client_name"]
    )
    display_date = data["date"][8:10] + "." + data["date"][5:7] + "." + data["date"][0:4]

    payment_text = (
        f"<b>Запись №{booking_id} создана!</b>\n\n"
        f"👤 {data['client_name']}\n"
        f"📅 {display_date} в {data['time']}\n"
        f"💼 {data['service_name']}\n"
        f"💰 <b>{data['price']:,} ₽</b>\n\n"
        "━━━━━━━━━━━━━━━━━━\n"
        "<b>Как оплатить через СБП:</b>\n\n"
        f"1. Откройте приложение банка\n"
        f"2. Выберите «Перевод по СБП»\n"
        f"3. Номер: <code>{PAYMENT_PHONE}</code>\n"
        f"4. Получатель: <b>{PAYMENT_NAME}</b>\n"
        f"5. Сумма: <b>{data['price']:,} ₽</b>\n"
        f"6. В комментарии: <code>запись {booking_id}</code>\n\n"
        "После перевода нажмите «Я оплатил» 👇"
    )
    await callback.message.edit_text(payment_text, reply_markup=payment_kb(booking_id), parse_mode="HTML")
    await state.clear()
    await callback.answer()

    try:
        await bot.send_message(
            ADMIN_ID,
            f"🆕 <b>Новая запись №{booking_id}</b>\n\n"
            f"Клиент: {data['client_name']} (@{callback.from_user.username or '—'})\n"
            f"ID: <code>{callback.from_user.id}</code>\n"
            f"Дата: {display_date} {data['time']}\n"
            f"Услуга: {data['service_name']}\n"
            f"Сумма: {data['price']:,} ₽\n"
            f"Статус: ожидает оплаты",
            parse_mode="HTML"
        )
    except:
        pass


@router.callback_query(F.data.startswith("paid:"))
async def client_paid(callback: CallbackQuery, bot: Bot):
    booking_id = int(callback.data.split(":")[1])
    booking = await get_booking(booking_id)
    if not booking or booking["status"] != "pending":
        await callback.answer("Запись не найдена или уже обработана", show_alert=True)
        return

    await update_booking_status(booking_id, "paid")
    display_date = booking["date"][8:10] + "." + booking["date"][5:7] + "." + booking["date"][0:4]
    service_name = "1 сессия" if booking["service_type"] == "single" else "Абонемент ×4"

    await callback.message.edit_text(
        f"✅ Спасибо! Мы получили уведомление.\n\n"
        f"Запись №{booking_id}\n📅 {display_date} в {booking['time']}\n\n"
        "Дарья проверит перевод и подтвердит запись.",
        parse_mode="HTML"
    )
    await callback.answer()

    try:
        await bot.send_message(
            ADMIN_ID,
            f"💳 <b>Клиент сообщил об оплате!</b>\n\n"
            f"Запись №{booking_id}\n"
            f"Клиент: {booking['client_name']}\n"
            f"ID: <code>{booking['user_id']}</code>\n"
            f"Дата: {display_date} {booking['time']}\n"
            f"Услуга: {service_name}\n"
            f"Сумма: {booking['price']:,} ₽\n\n"
            f"Проверьте поступление на {PAYMENT_PHONE}\n"
            f"Комментарий: запись {booking_id}",
            reply_markup=admin_confirm_kb(booking_id),
            parse_mode="HTML"
        )
    except:
        pass


@router.callback_query(F.data.startswith("cancel:"))
async def cancel_booking(callback: CallbackQuery):
    booking_id = int(callback.data.split(":")[1])
    booking = await get_booking(booking_id)
    if not booking or booking["user_id"] != callback.from_user.id:
        await callback.answer("Запись не найдена", show_alert=True)
        return
    if booking["status"] in ("confirmed", "cancelled"):
        await callback.answer("Уже нельзя отменить", show_alert=True)
        return
    await update_booking_status(booking_id, "cancelled")
    await callback.message.edit_text(f"Запись №{booking_id} отменена.")
    await callback.answer()


@router.message(F.text == "📋 Мои записи")
async def my_bookings(message: Message):
    bookings = await get_user_bookings(message.from_user.id)
    if not bookings:
        await message.answer("У вас пока нет активных записей.")
        return
    status_map = {
        "pending": "⏳ ожидает оплаты",
        "paid": "💳 ожидает подтверждения",
        "confirmed": "✅ подтверждена",
        "cancelled": "❌ отменена"
    }
    lines = ["<b>Ваши записи:</b>\n"]
    for b in bookings:
        display_date = b["date"][8:10] + "." + b["date"][5:7] + "." + b["date"][0:4]
        service = "1 сессия" if b["service_type"] == "single" else "Абонемент ×4"
        status = status_map.get(b["status"], b["status"])
        lines.append(f"№{b['id']} — {display_date} {b['time']}\n{service} • {b['price']:,} ₽ • {status}\n")
    await message.answer("\n".join(lines), parse_mode="HTML")
