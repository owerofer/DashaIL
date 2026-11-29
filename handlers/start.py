from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext

from keyboards import main_menu, prices_kb, contact_kb
from database import add_user
from config import TELEGRAM_LINK, SITE_LINK, CHANNEL_LINK, PRICE_SINGLE, PRICE_ABONEMENT

router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    await add_user(
        user_id=message.from_user.id,
        username=message.from_user.username,
        full_name=message.from_user.full_name
    )
    text = (
        f"Здравствуйте, {message.from_user.first_name}! 👋\n\n"
        "Я бот психолога <b>Дарьи Ильясовой</b>.\n\n"
        "Здесь вы можете:\n"
        "• посмотреть цены\n"
        "• записаться на консультацию\n"
        "• оплатить сессию через СБП\n"
        "• написать Дарье напрямую\n\n"
        "Выберите действие в меню ниже 👇"
    )
    await message.answer(text, reply_markup=main_menu(), parse_mode="HTML")


@router.message(F.text == "💰 Цены")
async def show_prices(message: Message):
    text = (
        "<b>Стоимость консультаций</b>\n\n"
        f"🔹 <b>Одна сессия</b> — {PRICE_SINGLE:,} ₽\n"
        "   Длительность: 55 минут\n"
        "   Формат: только онлайн\n\n"
        f"🔹 <b>Абонемент ×4</b> — {PRICE_ABONEMENT:,} ₽\n"
        "   Выгода: экономия 2 500 ₽\n\n"
        "Нажмите кнопку ниже, чтобы записаться 👇"
    )
    await message.answer(text, reply_markup=prices_kb(), parse_mode="HTML")


@router.message(F.text == "✍️ Написать психологу")
async def contact_psychologist(message: Message):
    text = "Вы можете написать Дарье напрямую в Telegram.\nОна ответит и поможет подобрать удобное время."
    await message.answer(text, reply_markup=contact_kb())


@router.message(F.text == "🌐 Сайт")
async def open_site(message: Message):
    await message.answer(f"Сайт психолога:\n{SITE_LINK}")


@router.message(F.text == "📢 Канал")
async def open_channel(message: Message):
    await message.answer(f"Telegram-канал Дарьи:\n{CHANNEL_LINK}")


@router.callback_query(F.data == "back_main")
async def back_to_main(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text("Главное меню. Выберите действие кнопками ниже 👇")
    await callback.message.answer("Меню:", reply_markup=main_menu())
    await callback.answer()
