# -*- coding: utf-8 -*-
"""Bot sozlamalari.

Qiymatlar qayerdan olinadi (ustuvorlik tartibida):
  1) Hosting Environment Variables (Render va h.k.): BOT_TOKEN, PASSWORD, SHUFFLE_QUESTIONS
  2) Loyiha papkasidagi .env fayli (lokal kompyuter uchun, gitga qo'shilmaydi)

.env namunasi:
    BOT_TOKEN=123456:ABC...
    PASSWORD=<kuchli_parol>
    SHUFFLE_QUESTIONS=0
"""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def _load_dotenv(path: str) -> None:
    """Oddiy .env faylini o'qib, muhit o'zgaruvchilariga qo'shadi (mavjudlarini o'zgartirmaydi)."""
    if not os.path.exists(path):
        return
    try:
        with open(path, "r", encoding="utf-8-sig") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, value = line.split("=", 1)
                key = key.strip()
                value = value.strip().strip('"').strip("'")
                if key and key not in os.environ:
                    os.environ[key] = value
    except OSError:
        pass


_load_dotenv(os.path.join(BASE_DIR, ".env"))

# @BotFather dan olingan token. Hech kimga bermang!
BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()

# /start bosilganda so'raladigan parol (katta-kichik harf farqlanadi).
# Kodda saqlanmaydi: Render Environment Variables yoki lokal .env faylidan olinadi.
PASSWORD = os.getenv("PASSWORD", "").strip()

# Test savollarining tartibi har safar aralashtirilib berilsinmi?
SHUFFLE_QUESTIONS = os.getenv("SHUFFLE_QUESTIONS", "0").strip().lower() in (
    "1",
    "true",
    "yes",
    "ha",
)

# Sertifikat QR kodi va tekshiruv sahifasi uchun tashqi manzil.
# Render o'zi RENDER_EXTERNAL_URL ni beradi; lokalda PUBLIC_BASE_URL ni qo'yish mumkin.
PUBLIC_BASE_URL = (
    os.getenv("PUBLIC_BASE_URL", "").strip()
    or os.getenv("RENDER_EXTERNAL_URL", "").strip()
    or "https://legend-917-bot.onrender.com"
).rstrip("/")
