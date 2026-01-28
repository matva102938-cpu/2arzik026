# Telegram processing bots

Два бота (мерч и трейдер) для базового обмена заявками. Подключите вашу API мерча через `MERCHANT_API_BASE_URL`.

## Быстрый старт

1. Установите зависимости:
   ```bash
   pip install -r requirements.txt
   ```
2. Задайте переменные окружения:
   ```bash
   export MERCHANT_BOT_TOKEN="..."
   export TRADER_BOT_TOKEN="..."
   export MERCHANT_API_BASE_URL="https://merchant.example/api"
   export MERCHANT_API_KEY="token"
   ```
3. Запуск:
   ```bash
   python -m bots.main
   ```

## Команды

### Мерч бот
- `/start` — инструкция.
- `/request <amount> <currency> <description>` — создать заявку.

### Трейдер бот
- `/start` — инструкция.
- `/set_requisites <text>` — задать реквизиты.
- `/next` — получить следующую заявку.
- `/accept <request_id>` — принять заявку.

После `/start` трейдер получает меню с кнопками (включение/отключение реквизитов, апелляции, сделки, выплаты, баланс).

## Интеграция с API мерча

Клиент находится в `bots/merchant_api.py`:
- `GET /requests` — получить список заявок.
- `POST /requests/{request_id}/assign` — уведомить мерча о выбранном трейдере.

При необходимости расширьте этот клиент под вашу схему API.
