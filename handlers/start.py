from aiogram import Router, F
from aiogram.filters import CommandStart
from aiogram.types import Message

from database import add_user, get_user_bookings
from keyboards import main_menu_kb, links_kb
from config import SERVICES, SITE_LINK, CHANNEL_LINK

router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message):
    user = message.from_user

    await add_user(
        user.id,
        user.username,
        user.full_name,
    )

    await message.answer(
        "Здравствуйте! Я помогу записаться на консультацию.\n"
        "Выберите нужный пункт в меню ниже.",
        reply_markup=main_menu_kb(),
    )


@router.message(F.text == "Цены")
async def show_prices(message: Message):
    lines = ["<b>Стоимость консультаций:</b>"]

    for service in SERVICES.values():
        lines.append(
            f"• {service['title']}: {service['price']}"
        )

    await message.answer("\n".join(lines))


@router.message(F.text == "Контакты")
async def show_contacts(message: Message):
    markup = links_kb()

    if markup:
        await message.answer(
            "Контактная информация находится по ссылкам ниже.",
            reply_markup=markup,
        )
    else:
        await message.answer(
            "Контактные ссылки пока не настроены."
        )


@router.message(F.text == "Сайт")
async def show_site(message: Message):
    if SITE_LINK:
        await message.answer(SITE_LINK)
    else:
        await message.answer(
            "Ссылка на сайт пока не настроена."
        )


@router.message(F.text == "Канал")
async def show_channel(message: Message):
    if CHANNEL_LINK:
        await message.answer(CHANNEL_LINK)
    else:
        await message.answer(
            "Ссылка на канал пока не настроена."
        )


@router.message(F.text == "Мои записи")
async def my_bookings(message: Message):
    bookings = await get_user_bookings(
        message.from_user.id
    )

    if not bookings:
        await message.answer("У вас пока нет записей.")
        return

    status_names = {
        "pending": "ожидает оплаты",
        "payment_submitted": "оплата отправлена на проверку",
        "confirmed": "подтверждена",
        "cancelled": "отменена",
    }

    lines = ["<b>Ваши записи:</b>"]

    for item in bookings:
        status = status_names.get(
            item["status"],
            item["status"],
        )

        lines.append(
            f"№{item['id']} — "
            f"{item['booking_date']} в "
            f"{item['booking_time']}; "
            f"{item['client_name']}; {status}"
        )

    await message.answer("\n".join(lines))
