from __future__ import annotations

import os


class Settings:
    def __init__(self) -> None:
        self.merchant_bot_token = os.getenv("MERCHANT_BOT_TOKEN", "")
        self.trader_bot_token = os.getenv("TRADER_BOT_TOKEN", "")
        self.merchant_api_base_url = os.getenv("MERCHANT_API_BASE_URL", "")
        self.merchant_api_key = os.getenv("MERCHANT_API_KEY", "")


settings = Settings()
