from __future__ import annotations

import asyncio
import logging

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application,
    ApplicationBuilder,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
)

from bots.config import settings
from bots.merchant_api import MerchantApiClient
from bots.storage import store


logging.basicConfig(level=logging.INFO)

merchant_api = MerchantApiClient()


def _format_request(request_id: str, amount: str, currency: str, description: str) -> str:
    return (
        f"Заявка {request_id}\n"
        f"Сумма: {amount} {currency}\n"
        f"Описание: {description or '—'}"
    )


async def merchant_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message:
        return
    await update.message.reply_text(
        "Привет! Это бот мерча. Команда: /request <amount> <currency> <description>."
    )


async def merchant_request(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message:
        return
    if len(context.args) < 2:
        await update.message.reply_text(
            "Использование: /request <amount> <currency> <description>."
        )
        return
    amount = context.args[0]
    currency = context.args[1]
    description = " ".join(context.args[2:]) if len(context.args) > 2 else ""
    payment_request = store.create_request(
        amount=amount,
        currency=currency,
        description=description,
        merchant_chat_id=update.message.chat_id,
    )
    await update.message.reply_text(
        f"Заявка создана: {payment_request.request_id}. Ожидайте трейдера."
    )


def _trader_menu_keyboard(requisites_enabled: bool) -> InlineKeyboardMarkup:
    enable_label = "✅ Включить Реквизиты"
    disable_label = "❌ Отключить Реквизиты"
    rows = [
        [
            InlineKeyboardButton(
                enable_label, callback_data="trader:requisites:on"
            )
        ],
        [
            InlineKeyboardButton(
                disable_label, callback_data="trader:requisites:off"
            )
        ],
        [InlineKeyboardButton("⚒ Апелляции", callback_data="trader:appeals")],
        [InlineKeyboardButton("📄 Сделки", callback_data="trader:deals")],
        [InlineKeyboardButton("📬 Выплаты", callback_data="trader:payouts")],
        [InlineKeyboardButton("📦 Баланс", callback_data="trader:balance")],
        [InlineKeyboardButton("✂ Реквизиты", callback_data="trader:requisites:view")],
    ]
    return InlineKeyboardMarkup(rows)


def _format_trader_dashboard(profile) -> str:
    status = "Включены ✅" if profile.requisites_enabled else "Отключены ❌"
    return (
        "Приветствую p2p_9\n"
        "💱 Курс - 80.74\n\n"
        f"💰 Рабочий Депозит - {profile.balance_rub:.2f}RUB\n"
        f"🧊 Заморожено - {profile.frozen_rub:.2f}RUR\n"
        f"🧾 Зарезервировано - {profile.reserved_usdt:.2f}USDT\n"
        f"💎 Реферальный Баланс - {profile.referral_balance_usdt:.2f}USDT\n\n"
        f"⚙️ Реквизиты: {status}\n\n"
        f"⚙️ Оборот за Сегодня - {profile.turnover_day_rur:.2f}RUR\n"
        f"⚙️ Оборот за Неделю - {profile.turnover_week_rur:.2f}RUR\n"
        f"⚙️ Оборот за Месяц - {profile.turnover_month_rur:.2f}RUR\n"
        f"⚙️ Оборот за Все Время - {profile.turnover_all_time_rur:.2f}RUR"
    )


async def trader_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message:
        return
    profile = store.get_or_create_trader(update.message.from_user.id)
    await update.message.reply_text(
        _format_trader_dashboard(profile),
        reply_markup=_trader_menu_keyboard(profile.requisites_enabled),
    )


async def trader_set_requisites(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message:
        return
    if not context.args:
        await update.message.reply_text("Укажите реквизиты: /set_requisites <text>.")
        return
    requisites = " ".join(context.args)
    store.register_trader(update.message.from_user.id, requisites)
    await update.message.reply_text("Реквизиты сохранены.")


async def trader_next(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message:
        return
    payment_request = store.next_request_for_trader()
    if not payment_request:
        await update.message.reply_text("Нет доступных заявок.")
        return
    await update.message.reply_text(
        _format_request(
            payment_request.request_id,
            payment_request.amount,
            payment_request.currency,
            payment_request.description,
        )
    )


async def trader_accept(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message:
        return
    if not context.args:
        await update.message.reply_text("Укажите ID заявки: /accept <request_id>.")
        return
    request_id = context.args[0]
    payment_request = store.assign_trader(request_id, update.message.from_user.id)
    if not payment_request:
        await update.message.reply_text("Заявка не найдена.")
        return
    trader = store.get_trader(update.message.from_user.id)
    if not trader:
        await update.message.reply_text("Сначала задайте реквизиты: /set_requisites <text>.")
        return
    merchant_api.notify_trader_assigned(request_id, trader.trader_id, trader.requisites)
    await update.message.reply_text("Заявка принята. Мерч уведомлен.")
    await context.bot.send_message(
        chat_id=payment_request.merchant_chat_id,
        text=(
            f"Трейдер принял заявку {payment_request.request_id}.\n"
            f"Реквизиты: {trader.requisites}"
        ),
    )


async def trader_menu_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.callback_query:
        return
    query = update.callback_query
    await query.answer()
    trader_id = query.from_user.id
    profile = store.get_or_create_trader(trader_id)
    action = query.data or ""

    if action == "trader:requisites:on":
        store.toggle_requisites(trader_id, True)
        await query.edit_message_text(
            _format_trader_dashboard(profile),
            reply_markup=_trader_menu_keyboard(True),
        )
        return
    if action == "trader:requisites:off":
        store.toggle_requisites(trader_id, False)
        await query.edit_message_text(
            _format_trader_dashboard(profile),
            reply_markup=_trader_menu_keyboard(False),
        )
        return

    if action == "trader:appeals":
        await query.edit_message_text(
            "Апелляции: пока нет активных обращений.",
            reply_markup=_trader_menu_keyboard(profile.requisites_enabled),
        )
        return
    if action == "trader:deals":
        await query.edit_message_text(
            "Сделки: список сделок появится здесь.",
            reply_markup=_trader_menu_keyboard(profile.requisites_enabled),
        )
        return
    if action == "trader:payouts":
        await query.edit_message_text(
            "Выплаты: данные будут доступны после интеграции с мерчем.",
            reply_markup=_trader_menu_keyboard(profile.requisites_enabled),
        )
        return
    if action == "trader:balance":
        await query.edit_message_text(
            (
                "Баланс трейдера\n"
                f"Рабочий депозит: {profile.balance_rub:.2f} RUB\n"
                f"Заморожено: {profile.frozen_rub:.2f} RUR"
            ),
            reply_markup=_trader_menu_keyboard(profile.requisites_enabled),
        )
        return
    if action == "trader:requisites:view":
        requisites_text = profile.requisites or "Реквизиты не заданы."
        await query.edit_message_text(
            f"Реквизиты трейдера:\n{requisites_text}",
            reply_markup=_trader_menu_keyboard(profile.requisites_enabled),
        )
        return


async def _run_bot(token: str, handlers: list[CommandHandler]) -> Application:
    app = ApplicationBuilder().token(token).build()
    for handler in handlers:
        app.add_handler(handler)
    await app.initialize()
    await app.start()
    await app.updater.start_polling()
    return app


async def main() -> None:
    if not settings.merchant_bot_token or not settings.trader_bot_token:
        raise RuntimeError("Set MERCHANT_BOT_TOKEN and TRADER_BOT_TOKEN.")

    merchant_handlers = [
        CommandHandler("start", merchant_start),
        CommandHandler("request", merchant_request),
    ]
    trader_handlers = [
        CommandHandler("start", trader_start),
        CommandHandler("set_requisites", trader_set_requisites),
        CommandHandler("next", trader_next),
        CommandHandler("accept", trader_accept),
        CallbackQueryHandler(trader_menu_callback, pattern="^trader:"),
    ]

    merchant_app = await _run_bot(settings.merchant_bot_token, merchant_handlers)
    trader_app = await _run_bot(settings.trader_bot_token, trader_handlers)

    await asyncio.Event().wait()

    await merchant_app.stop()
    await trader_app.stop()


if __name__ == "__main__":
    asyncio.run(main())
