# -*- coding: utf-8 -*-
"""Meros Bilim — Telegram test yechish boti.

Ishga tushirish:
    pip install -r requirements.txt
    python main.py
"""
from __future__ import annotations

import asyncio
import html
import io
import json
import logging
import os
import random
import re
import secrets
import sqlite3
import sys
import threading
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Iterator

from telegram import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    InputFile,
    Update,
)
from telegram.constants import ParseMode
from telegram.error import BadRequest
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

import config
from names import format_full_name

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "bot.db"
TESTS_PATH = BASE_DIR / "tests.json"

logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    level=logging.INFO,
)
logging.getLogger("httpx").setLevel(logging.WARNING)
log = logging.getLogger("legend_bot")


# --------------------------------------------------------------------------
# Test bazasi (tests.json)
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class Question:
    id: str
    savol: str
    variantlar: tuple[str, ...]
    togri: int
    izoh: str
    kalit_sozlar: tuple[str, ...]


@dataclass(frozen=True)
class Subject:
    id: str
    nomi: str
    savollar: tuple[Question, ...]


SUBJECTS: dict[str, Subject] = {}
QUESTIONS: dict[tuple[str, str], Question] = {}

_ID_RE = re.compile(r"^[a-z0-9_-]{1,20}$")


def load_tests(path: Path) -> None:
    """tests.json faylini o'qib, SUBJECTS va QUESTIONS ga yuklaydi."""
    if not path.exists():
        raise ValueError(f"{path.name} fayli topilmadi.")

    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise ValueError(
            f"{path.name}: JSON xatosi ({e.lineno}-satr, {e.colno}-ustun): {e.msg}"
        ) from e

    if not isinstance(raw, dict) or not isinstance(raw.get("testlar"), list):
        raise ValueError('Eng yuqori daraja {"testlar": [...]} ko\'rinishida bo\'lishi kerak.')

    subjects: dict[str, Subject] = {}
    questions: dict[tuple[str, str], Question] = {}

    for si, s in enumerate(raw["testlar"], start=1):
        joy = f"{si}-fan"
        if not isinstance(s, dict):
            raise ValueError(f"{joy}: obyekt bo'lishi kerak.")

        sid = s.get("id")
        if not isinstance(sid, str) or not _ID_RE.match(sid):
            raise ValueError(
                f'{joy}: "id" 1-20 ta belgidan iborat bo\'lishi kerak (a-z, 0-9, _ va -).'
            )
        if sid in subjects:
            raise ValueError(f'{joy}: "{sid}" id takrorlangan.')

        nomi = s.get("nomi")
        if not isinstance(nomi, str) or not nomi.strip():
            raise ValueError(f'{joy} ({sid}): "nomi" bo\'sh bo\'lmasligi kerak.')

        savollar_xom = s.get("savollar")
        if not isinstance(savollar_xom, list) or not savollar_xom:
            raise ValueError(f'{joy} ({sid}): "savollar" bo\'sh bo\'lmagan ro\'yxat bo\'lishi kerak.')

        savollar: list[Question] = []
        ko_rilgan: set[str] = set()
        for qi, q in enumerate(savollar_xom, start=1):
            qjoy = f"{nomi} — {qi}-savol"
            if not isinstance(q, dict):
                raise ValueError(f"{qjoy}: obyekt bo'lishi kerak.")

            qid = q.get("id")
            if not isinstance(qid, str) or not _ID_RE.match(qid):
                raise ValueError(
                    f'{qjoy}: "id" 1-20 ta belgi (a-z, 0-9, _ va -) bo\'lishi kerak.'
                )
            if qid in ko_rilgan:
                raise ValueError(f'{qjoy}: "{qid}" id fan ichida takrorlangan.')
            ko_rilgan.add(qid)

            savol = q.get("savol")
            if not isinstance(savol, str) or not savol.strip():
                raise ValueError(f'{qjoy}: "savol" bo\'sh bo\'lmasligi kerak.')

            variantlar = q.get("variantlar")
            if (
                not isinstance(variantlar, list)
                or not (2 <= len(variantlar) <= 10)
                or not all(isinstance(v, str) and v.strip() for v in variantlar)
            ):
                raise ValueError(
                    f'{qjoy}: "variantlar" 2 tadan 10 tagacha bo\'sh bo\'lmagan matnlardan iborat bo\'lishi kerak.'
                )

            togri_xom = q.get("togri")
            if (
                isinstance(togri_xom, str)
                and len(togri_xom.strip()) == 1
                and togri_xom.strip().isalpha()
                and togri_xom.strip().isascii()
            ):
                togri = ord(togri_xom.strip().upper()) - ord("A")
            elif isinstance(togri_xom, int) and not isinstance(togri_xom, bool):
                togri = togri_xom
            else:
                raise ValueError(
                    f'{qjoy}: "togri" raqam (0 dan boshlab) yoki harf (A, B, C...) bo\'lishi kerak.'
                )
            if not (0 <= togri < len(variantlar)):
                raise ValueError(
                    f'{qjoy}: "togri" variantlar soniga mos emas (0..{len(variantlar) - 1}).'
                )

            izoh = q.get("izoh", "")
            if not isinstance(izoh, str):
                raise ValueError(f'{qjoy}: "izoh" matn bo\'lishi kerak.')

            kws = q.get("kalit_sozlar", [])
            if not isinstance(kws, list) or not all(isinstance(k, str) for k in kws):
                raise ValueError(f'{qjoy}: "kalit_sozlar" matnlar ro\'yxati bo\'lishi kerak.')

            savollar.append(
                Question(
                    id=qid,
                    savol=savol.strip(),
                    variantlar=tuple(v.strip() for v in variantlar),
                    togri=togri,
                    izoh=izoh.strip(),
                    kalit_sozlar=tuple(k.strip() for k in kws if k.strip()),
                )
            )
            questions[(sid, qid)] = savollar[-1]

        subjects[sid] = Subject(id=sid, nomi=nomi.strip(), savollar=tuple(savollar))

    SUBJECTS.clear()
    SUBJECTS.update(subjects)
    QUESTIONS.clear()
    QUESTIONS.update(questions)


# --------------------------------------------------------------------------
# Matn bilan ishlash
# --------------------------------------------------------------------------
def esc(text: object) -> str:
    return html.escape(str(text), quote=False)


def highlight(text: str, keywords: tuple[str, ...] | list[str]) -> str:
    """Matn ichidagi kalit so'zlarni qalin (bold) qilib ajratib beradi."""
    kws = sorted({k.strip() for k in keywords if k and k.strip()}, key=len, reverse=True)
    if not kws:
        return esc(text)

    pattern = re.compile("|".join(re.escape(k) for k in kws), re.IGNORECASE)
    parts: list[str] = []
    pos = 0
    for m in pattern.finditer(text):
        parts.append(esc(text[pos:m.start()]))
        parts.append(f"<b>{esc(m.group(0))}</b>")
        pos = m.end()
    parts.append(esc(text[pos:]))
    return "".join(parts)


def qisqa(matn: str, limit: int = 60) -> str:
    matn = " ".join(str(matn).split())
    return matn if len(matn) <= limit else matn[: limit - 1].rstrip() + "…"


def harf(i: int) -> str:
    """0 -> 'A', 1 -> 'B', ..."""
    return chr(ord("A") + i)


# --------------------------------------------------------------------------
# Ma'lumotlar bazasi (data/bot.db)
# --------------------------------------------------------------------------
def _now() -> str:
    """Bazadagi vaqt — UTC (ko'rsatishda O'zbekiston vaqtiga o'giriladi)."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


@contextmanager
def db() -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with db() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id       INTEGER PRIMARY KEY,
                username      TEXT,
                first_name    TEXT,
                full_name     TEXT,
                registered_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS results (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id    INTEGER NOT NULL,
                subject_id TEXT    NOT NULL,
                correct    INTEGER NOT NULL,
                total      INTEGER NOT NULL,
                created_at TEXT    NOT NULL
            );
            CREATE TABLE IF NOT EXISTS mistakes (
                user_id      INTEGER NOT NULL,
                subject_id   TEXT    NOT NULL,
                question_id  TEXT    NOT NULL,
                wrong_count  INTEGER NOT NULL DEFAULT 1,
                updated_at   TEXT    NOT NULL,
                PRIMARY KEY (user_id, subject_id, question_id)
            );
            CREATE TABLE IF NOT EXISTS certificates (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     INTEGER NOT NULL,
                subject_id  TEXT    NOT NULL,
                correct     INTEGER NOT NULL,
                total       INTEGER NOT NULL,
                percent     INTEGER NOT NULL,
                cert_no     TEXT    NOT NULL DEFAULT '',
                full_name   TEXT    NOT NULL DEFAULT '',
                is_demo     INTEGER NOT NULL DEFAULT 0,
                created_at  TEXT    NOT NULL
            );
            CREATE TABLE IF NOT EXISTS daily_usage (
                user_id INTEGER NOT NULL,
                day     TEXT    NOT NULL,
                used    INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (user_id, day)
            );
            CREATE TABLE IF NOT EXISTS settings (
                key   TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            """
        )
        # Eski bazalarga full_name ustunini qo'shish
        columns = {
            row["name"] for row in conn.execute("PRAGMA table_info(users)").fetchall()
        }
        if "full_name" not in columns:
            conn.execute("ALTER TABLE users ADD COLUMN full_name TEXT")

        # Eski bazalarga sertifikat ustunlarini qo'shish
        cert_columns = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(certificates)").fetchall()
        }
        if "full_name" not in cert_columns:
            conn.execute(
                "ALTER TABLE certificates ADD COLUMN full_name TEXT NOT NULL DEFAULT ''"
            )
        if "is_demo" not in cert_columns:
            conn.execute(
                "ALTER TABLE certificates ADD COLUMN is_demo INTEGER NOT NULL DEFAULT 0"
            )

        # Sertifikat raqami takrorlanmasligi uchun (bo'sh qiymatlar hisobga olinmaydi)
        conn.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS idx_certificates_cert_no "
            "ON certificates(cert_no) WHERE cert_no <> ''"
        )

        # Tekshiruv sayti uchun bazaga oldindan qo'shiladigan sertifikatlar (QR/kodni sinab ko'rish uchun).
        # Saytda ular "Rasmiy sertifikat" sifatida ko'rsatiladi (namuna belgisi ishlatilmaydi).
        for namuna in NAMUNA_SERTIFIKATLAR:
            if conn.execute(
                "SELECT 1 FROM certificates WHERE cert_no = ?", (namuna["cert_no"],)
            ).fetchone():
                continue
            conn.execute(
                """
                INSERT INTO certificates
                    (user_id, subject_id, correct, total, percent, cert_no,
                     full_name, is_demo, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    0,
                    namuna["subject_id"],
                    namuna["correct"],
                    namuna["total"],
                    namuna["percent"],
                    namuna["cert_no"],
                    namuna["full_name"],
                    int(namuna.get("is_demo", 1)),
                    namuna["created_at"],
                ),
            )

    # Render qayta ishga tushganda baza fayli yangilanishi mumkin: admin chat ID
    # ni muhit o'zgaruvchisidan tiklaymiz (agar ADMIN_CHAT_ID berilgan bo'lsa).
    admin_chat = (os.getenv("ADMIN_CHAT_ID") or "").strip()
    if admin_chat:
        setting_set("admin_chat_id", admin_chat)


def setting_get(key: str) -> str | None:
    """settings jadvalidan qiymat o'qiydi (bo'lmasa None)."""
    with db() as conn:
        row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    return row["value"] if row else None


def setting_set(key: str, value: str) -> None:
    """settings jadvaliga qiymat yozadi (mavjud bo'lsa yangilaydi)."""
    with db() as conn:
        conn.execute(
            "INSERT INTO settings (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, value),
        )


def is_authorized(user_id: int) -> bool:
    with db() as conn:
        row = conn.execute("SELECT 1 FROM users WHERE user_id = ?", (user_id,)).fetchone()
    return row is not None


def authorize(
    user_id: int,
    username: str | None,
    first_name: str | None,
    full_name: str | None = None,
) -> None:
    if full_name is not None:
        full_name = format_full_name(full_name)
    with db() as conn:
        conn.execute(
            """
            INSERT INTO users (user_id, username, first_name, full_name, registered_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                username   = excluded.username,
                first_name = excluded.first_name,
                full_name  = COALESCE(excluded.full_name, users.full_name)
            """,
            (user_id, username, first_name, full_name, _now()),
        )


def get_user_full_name(user_id: int) -> str | None:
    with db() as conn:
        row = conn.execute(
            "SELECT full_name FROM users WHERE user_id = ?", (user_id,)
        ).fetchone()
    if row and row["full_name"]:
        return format_full_name(str(row["full_name"])) or None
    return None


def logout_user(user_id: int) -> None:
    with db() as conn:
        conn.execute("DELETE FROM users WHERE user_id = ?", (user_id,))


def add_mistake(user_id: int, subject_id: str, question_id: str) -> None:
    with db() as conn:
        conn.execute(
            """
            INSERT INTO mistakes (user_id, subject_id, question_id, wrong_count, updated_at)
            VALUES (?, ?, ?, 1, ?)
            ON CONFLICT(user_id, subject_id, question_id) DO UPDATE SET
                wrong_count = mistakes.wrong_count + 1,
                updated_at  = excluded.updated_at
            """,
            (user_id, subject_id, question_id, _now()),
        )


def remove_mistake(user_id: int, subject_id: str, question_id: str) -> None:
    with db() as conn:
        conn.execute(
            "DELETE FROM mistakes WHERE user_id = ? AND subject_id = ? AND question_id = ?",
            (user_id, subject_id, question_id),
        )


def mistake_counts(user_id: int) -> list[sqlite3.Row]:
    with db() as conn:
        return conn.execute(
            "SELECT subject_id, COUNT(*) AS n FROM mistakes WHERE user_id = ? GROUP BY subject_id",
            (user_id,),
        ).fetchall()


def mistake_ids(user_id: int, subject_id: str) -> list[str]:
    with db() as conn:
        rows = conn.execute(
            """
            SELECT question_id FROM mistakes
            WHERE user_id = ? AND subject_id = ?
            ORDER BY wrong_count DESC, updated_at DESC
            """,
            (user_id, subject_id),
        ).fetchall()
    return [r["question_id"] for r in rows]


def save_result(user_id: int, subject_id: str, correct: int, total: int) -> None:
    with db() as conn:
        conn.execute(
            "INSERT INTO results (user_id, subject_id, correct, total, created_at) VALUES (?, ?, ?, ?, ?)",
            (user_id, subject_id, correct, total, _now()),
        )


DEMO_SERTIFIKAT_KODI = "MB-NAMUN-A0001"
DEMO_SERTIFIKAT_SANASI = "2026-12-26 08:00:00"  # UTC (O'zbekistonda 26.12.2026, 13:00)
IBROHIM_SERTIFIKAT_KODI = "MB-SWVWD-S7M83"
MUHAMMAD_SERTIFIKAT_KODI = "MB-3HXXS-YNR7M"
MUHAMMAD_SERTIFIKAT_SANASI = "2026-12-26 09:14:27"  # UTC (O'zbekistonda 26.12.2026, 14:14)
# Saytda "Rasmiy sertifikat" sifatida ko'rsatiladigan, bazaga oldindan qo'shiladigan yozuvlar.
NAMUNA_SERTIFIKATLAR = (
    {
        "cert_no": DEMO_SERTIFIKAT_KODI,
        "full_name": "Aziz Karimov",
        "subject_id": "ingliz",
        "correct": 26,
        "total": 30,
        "percent": 87,
        "created_at": DEMO_SERTIFIKAT_SANASI,
    },
    {
        "cert_no": IBROHIM_SERTIFIKAT_KODI,
        "full_name": "Abdug'aniyev Ibrohim",
        "subject_id": "random",
        "correct": 17,
        "total": 20,
        "percent": 85,
        "created_at": DEMO_SERTIFIKAT_SANASI,
    },
    {
        # Oddiy (yakka fanli) test sertifikati — "Ingliz tili" fanidan 120/136 = 88%.
        "cert_no": MUHAMMAD_SERTIFIKAT_KODI,
        "full_name": "Abdug'aniyev Muhammad",
        "subject_id": "ingliz",
        "correct": 120,
        "total": 136,
        "percent": 88,
        "is_demo": 0,
        "created_at": MUHAMMAD_SERTIFIKAT_SANASI,
    },
)
SERTIFIKAT_KOD_ALIFBOSI = "ABCDEFGHJKMNPQRSTVWXYZ23456789"  # chalkashtiruvchi I/L/O/U/0/1 yo'q


def _yangi_sertifikat_kodi() -> str:
    """Taxmin qilib bo'lmaydigan kod: MB-XXXXX-XXXXX (30^10 ta variant)."""

    def blok() -> str:
        return "".join(secrets.choice(SERTIFIKAT_KOD_ALIFBOSI) for _ in range(5))

    return f"MB-{blok()}-{blok()}"


def save_certificate(
    user_id: int,
    subject_id: str,
    correct: int,
    total: int,
    percent: int,
    full_name: str | None = None,
) -> str:
    """Sertifikatni bazaga yozadi va noyob, taxmin qilib bo'lmaydigan kodini qaytaradi."""
    ism = (full_name if full_name is not None else get_user_full_name(user_id)) or ""
    ism = format_full_name(ism) or ism
    with db() as conn:
        for _ in range(25):
            cert_no = _yangi_sertifikat_kodi()
            try:
                conn.execute(
                    """
                    INSERT INTO certificates
                        (user_id, subject_id, correct, total, percent, cert_no,
                         full_name, is_demo, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?)
                    """,
                    (user_id, subject_id, correct, total, percent, cert_no, ism, _now()),
                )
                return cert_no
            except sqlite3.IntegrityError:
                continue
    raise RuntimeError("Noyob sertifikat kodi yaratib bo'lmadi")


def certificate_count(user_id: int) -> int:
    with db() as conn:
        row = conn.execute(
            "SELECT COUNT(*) AS n FROM certificates WHERE user_id = ?", (user_id,)
        ).fetchone()
    return int(row["n"]) if row else 0


SERTIFIKAT_CHEGARASI = 85
DAILY_LIMIT = 20
TZ_UZ = timezone(timedelta(hours=5))


def _today_uz() -> str:
    """O'zbekiston vaqti bo'yicha bugungi sana (kunlik limit shu sana bo'yicha)."""
    return datetime.now(TZ_UZ).strftime("%Y-%m-%d")


def daily_used(user_id: int) -> int:
    with db() as conn:
        row = conn.execute(
            "SELECT used FROM daily_usage WHERE user_id = ? AND day = ?",
            (user_id, _today_uz()),
        ).fetchone()
    return int(row["used"]) if row else 0


def add_daily_usage(user_id: int, count: int = 1) -> int:
    day = _today_uz()
    with db() as conn:
        conn.execute(
            """
            INSERT INTO daily_usage (user_id, day, used)
            VALUES (?, ?, ?)
            ON CONFLICT(user_id, day) DO UPDATE SET used = daily_usage.used + excluded.used
            """,
            (user_id, day, count),
        )
        row = conn.execute(
            "SELECT used FROM daily_usage WHERE user_id = ? AND day = ?",
            (user_id, day),
        ).fetchone()
    return int(row["used"]) if row else count


def daily_remaining(user_id: int) -> int:
    return max(0, DAILY_LIMIT - daily_used(user_id))


# --------------------------------------------------------------------------
# Sessiya (foydalanuvchining joriy testi, xotirada saqlanadi)
# --------------------------------------------------------------------------
@dataclass
class Session:
    subject_id: str
    mode: str  # "test", "xato", "random" yoki "daily"
    order: list[str]
    # Aralash (random) rejimlarda har bir savolning o'z fan ID si
    subject_ids: list[str] | None = None
    idx: int = 0
    correct: int = 0
    wrong: int = 0
    answered: bool = False

    def sid_at(self, index: int) -> str:
        if self.subject_ids is not None and 0 <= index < len(self.subject_ids):
            return self.subject_ids[index]
        return self.subject_id

    @property
    def mixed(self) -> bool:
        return self.subject_id == "random"


SESSIONS: dict[int, Session] = {}
# Parol to'g'ri kiritilgandan keyin ism-familiya so'ralayotgan foydalanuvchilar
PENDING_NAME: set[int] = set()


# --------------------------------------------------------------------------
# Xabarlar va klaviaturalar
# --------------------------------------------------------------------------
SUBJECT_IKONKALARI = {
    "ingliz": "🇬🇧",
    "dinshunoslik": "🕌",
}

PAROL_SORASH = (
    "🎓 <b>Meros Bilim</b>\n\n"
    "🔐 <b>Kirish</b>\n"
    "Parolni oddiy xabar qilib yuboring."
)

WELCOME = "✅ <b>Parol to'g'ri!</b>"

ISM_SORASH = (
    "✅ <b>Parol to'g'ri!</b>\n\n"
    "👤 <b>Ism va familyangizni kiriting</b>\n"
    "Sertifikat uchun to'liq ism-familiya kiritish <b>majburiy</b>.\n\n"
    "Ism va familyani bitta xabarda yozing.\n"
    "Masalan: <code>Aziz Karimov</code>"
)

YORDAM = (
    "ℹ️ <b>Yordam</b>\n\n"
    "<b>Qanday foydalaniladi?</b>\n"
    "1️⃣ /start — qaytadan kirish\n"
    "2️⃣ Parolni yuboring\n"
    "3️⃣ Ism va familyangizni kiriting (majburiy)\n"
    "4️⃣ Fan tanlang\n"
    "5️⃣ Javob variantini bosing\n"
    "6️⃣ Xato bo'lsa — izoh va kalit so'zlarni o'qing\n\n"
    "<b>Bo'limlar</b>\n"
    "📊 <b>Natijalarim</b> — statistika va o'rtacha natija\n"
    "📕 <b>Xatolarim</b> — xato savollarni qayta ishlash\n"
    "📅 <b>Kunlik test</b> — fan tanlab yoki random, kuniga 20 ta savol\n"
    "🎲 <b>Random</b> — har safar barcha fanlardan yangi 30 ta savol\n\n"
    "🎓 <b>Sertifikat:</b> testni 85% va undan yuqori natija bilan yakunlasangiz, sertifikat beriladi.\n"
    "🌐 <b>Tasdiqlash:</b> sertifikatdagi QR kod yoki kod orqali Meros Bilim saytida tekshiring.\n"
    "🌐 <b>Sayt:</b> https://legend-917-bot.onrender.com/\n"
    "👨‍💻 <b>Ishlab chiqaruvchi:</b> @cs_legenda\n\n"
    "<i>Savollar bazasi: <code>tests.json</code></i>"
)


def fan_ikonasi(subject: Subject) -> str:
    return SUBJECT_IKONKALARI.get(subject.id, "📚")


def progress_bar(foiz: int, kenglik: int = 10) -> str:
    foiz = max(0, min(100, int(foiz)))
    toldirilgan = round(foiz * kenglik / 100)
    if foiz > 0 and toldirilgan == 0:
        toldirilgan = 1
    return "▰" * toldirilgan + "▱" * (kenglik - toldirilgan)


def menyu_matni(ism: str | None = None) -> str:
    qatorlar = ["🏠 <b>Bosh menyu</b>"]
    if ism and ism.strip():
        qatorlar.append(f"👋 Salom, <b>{esc(qisqa(ism.strip(), 24))}</b>!")
    qatorlar.append("")
    if not SUBJECTS:
        qatorlar.append(
            "Hozircha testlar qo'shilmagan. <code>tests.json</code> fayliga savollar qo'shing."
        )
    else:
        qatorlar.append(
            "📚 <b>Fan tanlang</b>, <b>📅 Kunlik test</b> yoki <b>🎲 Random</b> ni bosing."
        )
    return "\n".join(qatorlar)


def menyu_klaviaturasi() -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    subjects = list(SUBJECTS.values())
    for i in range(0, len(subjects), 2):
        rows.append(
            [
                InlineKeyboardButton(
                    f"{fan_ikonasi(s)} {qisqa(s.nomi, 24)}",
                    callback_data=f"subj:{s.id}",
                )
                for s in subjects[i:i + 2]
            ]
        )
    rows.append(
        [
            InlineKeyboardButton("📊 Natijalarim", callback_data="results"),
            InlineKeyboardButton("📕 Xatolarim", callback_data="mistakes"),
        ]
    )
    rows.append(
        [
            InlineKeyboardButton("📅 Kunlik test", callback_data="daily"),
            InlineKeyboardButton("🎲 Random", callback_data="random"),
        ]
    )
    rows.append([InlineKeyboardButton("🚪 Chiqish", callback_data="logout")])
    return InlineKeyboardMarkup(rows)


def daily_menu_matni_va_klaviaturasi(uid: int) -> tuple[str, InlineKeyboardMarkup]:
    used = daily_used(uid)
    qolgan = max(0, DAILY_LIMIT - used)
    qatorlar = [
        "📅 <b>Kunlik test</b>",
        "",
        "Fan tanlang yoki <b>🎲 Random</b> ni bosing — savollar fanlarning istalgan joyidan aralashtirib olinadi. Har bir random urinish oldingisidan farq qiladi.",
        "",
        f"📊 Kunlik limit: <b>{DAILY_LIMIT}</b> ta savol",
        f"✅ Ishlatilgan: <b>{used}</b> ta",
        f"⏳ Qolgan: <b>{qolgan}</b> ta",
    ]
    if qolgan == 0:
        qatorlar.extend(["", "⛔ <b>Bugungi limit tugadi.</b> Ertaga qayta urinib ko'ring."])

    rows: list[list[InlineKeyboardButton]] = []
    subjects = list(SUBJECTS.values())
    for i in range(0, len(subjects), 2):
        rows.append(
            [
                InlineKeyboardButton(
                    f"{fan_ikonasi(s)} {qisqa(s.nomi, 24)}",
                    callback_data=f"dstart:{s.id}",
                )
                for s in subjects[i:i + 2]
            ]
        )
    rows.append([InlineKeyboardButton("🎲 Random", callback_data="dstart:random")])
    rows.append([InlineKeyboardButton("🏠 Bosh menyuga qaytish", callback_data="menu")])
    return "\n".join(qatorlar), InlineKeyboardMarkup(rows)


def savol_matni(
    subject: Subject, session: Session, q: Question, tanlangan: int | None = None
) -> str:
    total = len(session.order)
    foiz = round(100 * (session.idx + 1) / total) if total else 0
    qatorlar = [
        f"{fan_ikonasi(subject)} <b>{esc(subject.nomi)}</b>",
        f"<code>{progress_bar(foiz)}</code>  <b>{session.idx + 1}/{total}</b>",
    ]
    if session.mode == "xato":
        qatorlar.append("🔁 <i>Xatolar ustida ishlash</i>")
    elif session.mode == "random":
        qatorlar.append("🎲 <i>Random test</i>")
    elif session.mode == "daily":
        qatorlar.append("📅 <i>Kunlik test</i>")
    qatorlar.extend(["", f"<b>{esc(q.savol)}</b>", ""])

    if tanlangan is None:
        for i, v in enumerate(q.variantlar):
            qatorlar.append(f"<code>{harf(i)})</code>  {esc(v)}")
        qatorlar.extend(["", "<i>Javobni tanlang 👇</i>"])
    else:
        for i, v in enumerate(q.variantlar):
            if i == q.togri:
                qatorlar.append(f"✅ <b>{harf(i)}) {esc(v)}</b>")
            elif i == tanlangan:
                qatorlar.append(f"❌ <s>{harf(i)}) {esc(v)}</s>")
            else:
                qatorlar.append(f"▫️ {harf(i)}) {esc(v)}")
    return "\n".join(qatorlar)


def savol_klaviaturasi(sid: str, session: Session, q: Question) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    qator: list[InlineKeyboardButton] = []
    for i, _ in enumerate(q.variantlar):
        qator.append(
            InlineKeyboardButton(
                harf(i),
                callback_data=f"ans:{sid}:{session.idx}:{i}",
            )
        )
        if len(qator) == 5:
            rows.append(qator)
            qator = []
    if qator:
        rows.append(qator)
    rows.append([InlineKeyboardButton("⏹ Testni to'xtatish", callback_data="menu")])
    return InlineKeyboardMarkup(rows)


def natija_matni(q: Question, chosen: int) -> str:
    if chosen == q.togri:
        return "\n".join(["", "", "━━━━━━━━━━━━━━", "", "✅ <b>To'g'ri javob!</b>"])

    qatorlar = [
        "",
        "",
        "━━━━━━━━━━━━━━",
        "",
        "❌ <b>Xato javob</b>",
        "",
        f"👤 Sizning javobingiz: <s>{harf(chosen)}) {esc(q.variantlar[chosen])}</s>",
        f"✅ To'g'ri javob: <b>{harf(q.togri)}) {esc(q.variantlar[q.togri])}</b>",
        "",
        "💡 <b>Nega xato?</b>",
        "",
    ]
    if q.izoh:
        qatorlar.append(f"<blockquote>{highlight(q.izoh, q.kalit_sozlar)}</blockquote>")
    else:
        qatorlar.append("<blockquote>Bu savol uchun izoh qo'shilmagan.</blockquote>")
    if q.kalit_sozlar:
        qatorlar.append("")
        qatorlar.append(
            "🔑 <b>Kalit so'zlar:</b> "
            + " · ".join(f"<b>{esc(k)}</b>" for k in q.kalit_sozlar)
        )
    return "\n".join(qatorlar)


def keyingi_klaviaturasi(sid: str, session: Session) -> InlineKeyboardMarkup:
    oxirgi = session.idx + 1 >= len(session.order)
    label = "🏁 Natijani ko'rish" if oxirgi else "➡️ Keyingi savol"
    return InlineKeyboardMarkup(
        [[InlineKeyboardButton(label, callback_data=f"next:{sid}:{session.idx}")]]
    )


def foiz_hisobla(correct: int, total: int) -> int:
    return round(100 * correct / total) if total else 0


def baho(foiz: int) -> str:
    if foiz >= 90:
        return "Ajoyib natija! 🎉"
    if foiz >= 70:
        return "Yaxshi natija! 👍"
    if foiz >= 50:
        return "Yomon emas — yana mashq qiling! 💪"
    return "Xatolarni «Xatolarim» bo'limida takrorlang 📖"


def xatolar_matni_va_klaviatura(uid: int) -> tuple[str, InlineKeyboardMarkup]:
    rows: list[tuple[Subject, int]] = []
    jami = 0
    for r in mistake_counts(uid):
        sid = r["subject_id"]
        subject = SUBJECTS.get(sid)
        if subject is None:
            continue
        ids = [qid for qid in mistake_ids(uid, sid) if (sid, qid) in QUESTIONS]
        if not ids:
            continue
        rows.append((subject, len(ids)))
        jami += len(ids)

    if not rows:
        matn = (
            "📕 <b>Xatolarim</b>\n\n"
            "🎉 <b>Xatolaringiz yo'q!</b>\n"
            "Test yechayotganda xato qilsangiz, savollar shu bo'limga tushadi va ularni qayta ishlashingiz mumkin."
        )
        return matn, InlineKeyboardMarkup(
            [[InlineKeyboardButton("🏠 Bosh menyu", callback_data="menu")]]
        )

    matn = (
        "📕 <b>Xatolarim</b>\n\n"
        f"🎯 Qayta ishlash kerak: <b>{jami}</b> ta savol\n"
        "Fan tanlang — to'g'ri javob bersangiz, savol ro'yxatdan o'chadi."
    )
    tugmalar = [
        [
            InlineKeyboardButton(
                f"{fan_ikonasi(subject)} {qisqa(subject.nomi, 20)} · {n} ta",
                callback_data=f"mist:{subject.id}",
            )
        ]
        for subject, n in rows
    ]
    tugmalar.append([InlineKeyboardButton("🏠 Bosh menyu", callback_data="menu")])
    return matn, InlineKeyboardMarkup(tugmalar)


def natijalar_matni(uid: int) -> str:
    with db() as conn:
        umumiy = conn.execute(
            "SELECT COUNT(*) AS n, COALESCE(SUM(correct), 0) AS c, COALESCE(SUM(total), 0) AS t "
            "FROM results WHERE user_id = ?",
            (uid,),
        ).fetchone()
        fanlar = conn.execute(
            "SELECT subject_id, COUNT(*) AS n, SUM(correct) AS c, SUM(total) AS t, MAX(id) AS oxirgi "
            "FROM results WHERE user_id = ? GROUP BY subject_id ORDER BY oxirgi DESC",
            (uid,),
        ).fetchall()

    n, c, t = umumiy["n"], umumiy["c"], umumiy["t"]
    if n == 0:
        return (
            "📊 <b>Natijalarim</b>\n\n"
            "Hali birorta ham test yakunlanmagan.\n"
            "Fan tanlab, testni tugatganingizdan so'ng natijalar shu yerda paydo bo'ladi."
        )

    ortacha = foiz_hisobla(c, t)
    qatorlar = [
        "📊 <b>Natijalarim</b>",
        "",
        "🎯 <b>Umumiy natija</b>",
        f"<code>{progress_bar(ortacha)}</code>  <b>{ortacha}%</b>",
        "",
        f"✅ To'g'ri javoblar: <b>{c}</b>",
        f"❌ Xato javoblar: <b>{t - c}</b>",
        f"📝 Yakunlangan testlar: <b>{n}</b>",
    ]
    if fanlar:
        qatorlar.extend(["", "📚 <b>Fanlar bo'yicha</b>"])
    for r in fanlar:
        if r["subject_id"] == "random":
            icon, nomi = "🎲", "Random test"
        else:
            subject = SUBJECTS.get(r["subject_id"])
            icon = fan_ikonasi(subject) if subject else "📚"
            nomi = subject.nomi if subject else r["subject_id"]
        foiz = foiz_hisobla(r["c"], r["t"])
        qatorlar.append("")
        qatorlar.append(f"{icon} <b>{esc(nomi)}</b> — <b>{foiz}%</b>")
        qatorlar.append(
            f"<code>{progress_bar(foiz)}</code>  {r['n']} ta test · {r['c']}/{r['t']} to'g'ri"
        )
    sertifikatlar = certificate_count(uid)
    if sertifikatlar:
        qatorlar.extend(["", f"🎓 Sertifikatlar: <b>{sertifikatlar}</b> ta"])
    return "\n".join(qatorlar)


# --------------------------------------------------------------------------
# Telegram yordamchilari
# --------------------------------------------------------------------------
async def edit_or_send(
    query, text: str, keyboard: InlineKeyboardMarkup | None = None
) -> None:
    try:
        await query.edit_message_text(
            text, reply_markup=keyboard, parse_mode=ParseMode.HTML
        )
        return
    except BadRequest as e:
        if "message is not modified" in str(e).lower():
            return
        log.warning("Xabarni tahrirlashda xatolik: %s", e)

    try:
        await query.message.chat.send_message(
            text, reply_markup=keyboard, parse_mode=ParseMode.HTML
        )
    except Exception:
        log.exception("Yangi xabar yuborishda xatolik")


async def ensure_authorized(query) -> bool:
    if is_authorized(query.from_user.id):
        return True
    await query.answer(
        "Avval /start buyruqni yuborib, parol va ism-familiyani kiriting.",
        show_alert=True,
    )
    return False


_ISM_SOZI_RE = re.compile(r"^[^\W\d_]+(?:[-'‘’ʻʼ][^\W\d_]+)*$", re.UNICODE)


def tozala_ism_familya(text: str | None) -> str | None:
    """To'liq ism-familiyani tekshiradi; noto'g'ri bo'lsa None qaytaradi."""
    raw = re.sub(r"\s+", " ", (text or "").strip())
    if not (4 <= len(raw) <= 60):
        return None
    parts = raw.split(" ")
    if not (2 <= len(parts) <= 5):
        return None
    if not all(_ISM_SOZI_RE.match(part) for part in parts):
        return None
    # Hurmat uchun ism va familyaning bosh harflari doim katta bo'ladi.
    return format_full_name(raw)


def foydalanuvchi_ismi(user) -> str:
    """Bazadagi to'liq ism-familiya, bo'lmasa Telegram ismi."""
    full_name = get_user_full_name(user.id)
    if full_name:
        return full_name
    raw = getattr(user, "full_name", None) or getattr(user, "first_name", None) or ""
    return format_full_name(raw) or "O'quvchi"


# --------------------------------------------------------------------------
# Handlerlar
# --------------------------------------------------------------------------
async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Har safar /start bosilganda parol qaytadan so'raladi."""
    user = update.effective_user
    SESSIONS.pop(user.id, None)
    PENDING_NAME.discard(user.id)
    logout_user(user.id)
    await update.message.reply_text(PAROL_SORASH, parse_mode=ParseMode.HTML)


async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(YORDAM, parse_mode=ParseMode.HTML)


async def cmd_admin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Admin bildirishnomalari uchun chat ID ni eslab qoladi (`/admin`).

    Sayt yoki bot muhim yangilik bo'lganda shu chatga xabar yuboradi.
    Faqat shaxsiy chatda ishlaydi; keyinroq yana /admin yuborilsa chat yangilanadi.
    """
    chat = update.effective_chat
    if chat is None or getattr(chat, "type", "") != "private":
        await update.message.reply_text("Bu buyruq faqat shaxsiy chatda ishlaydi.")
        return
    setting_set("admin_chat_id", str(chat.id))
    log.info("Admin chat ID: %s", chat.id)
    await update.message.reply_text(
        "✅ <b>Bildirishnomalar ulandi</b>\n\n"
        "Sayt haqidagi muhim yangiliklar shu chatga yuboriladi.",
        parse_mode=ParseMode.HTML,
    )


async def on_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    text = (update.message.text or "").strip()

    if not is_authorized(user.id):
        if text.startswith("/"):
            await update.message.reply_text(PAROL_SORASH, parse_mode=ParseMode.HTML)
            return

        # Parol to'g'ri bo'lgan, endi ism-familiya kutilayotgan holat
        if user.id in PENDING_NAME:
            full_name = tozala_ism_familya(text)
            if full_name is None:
                await update.message.reply_text(
                    "❌ <b>Ism va familyani to'liq kiriting</b>\n\n"
                    "Kamida ikkita so'z bo'lishi shart (ism va familya).\n"
                    "Masalan: <code>Aziz Karimov</code>\n\n"
                    "Faqat harflar, bo'sh joy, apostrof va chiziqchadan foydalaning.",
                    parse_mode=ParseMode.HTML,
                )
                return
            authorize(user.id, user.username, user.first_name, full_name)
            PENDING_NAME.discard(user.id)
            await update.message.reply_text(
                WELCOME + "\n\n" + menyu_matni(full_name),
                reply_markup=menyu_klaviaturasi(),
                parse_mode=ParseMode.HTML,
            )
            return

        if text == config.PASSWORD:
            PENDING_NAME.add(user.id)
            await update.message.reply_text(ISM_SORASH, parse_mode=ParseMode.HTML)
        else:
            await update.message.reply_text(
                "❌ <b>Parol xato</b>\n\nQaytadan urinib ko'ring.",
                parse_mode=ParseMode.HTML,
            )
        return

    if text.startswith("/"):
        await update.message.reply_text(
            menyu_matni(foydalanuvchi_ismi(user)),
            reply_markup=menyu_klaviaturasi(),
            parse_mode=ParseMode.HTML,
        )
    else:
        await update.message.reply_text(
            "💡 <b>Eslatma</b>\n\n"
            "Savollarga javob berish uchun tugmalardan foydalaning.\n"
            "Menyuni qayta ochish uchun /start ni bosing.",
            reply_markup=menyu_klaviaturasi(),
            parse_mode=ParseMode.HTML,
        )


async def on_answer(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if not await ensure_authorized(query):
        return

    uid = query.from_user.id
    try:
        _, sid, idx_s, opt_s = query.data.split(":")
        idx, opt = int(idx_s), int(opt_s)
    except ValueError:
        await query.answer("Noto'g'ri tugma.", show_alert=True)
        return

    session = SESSIONS.get(uid)
    if (
        session is None
        or session.subject_id != sid
        or session.idx != idx
        or session.answered
    ):
        await query.answer(
            "Bu savol eskirgan. /start orqali yangi test boshlang.", show_alert=True
        )
        return

    cur_sid = session.sid_at(idx)
    subject = SUBJECTS.get(cur_sid)
    q = QUESTIONS.get((cur_sid, session.order[idx]))
    if subject is None or q is None or not (0 <= opt < len(q.variantlar)):
        await query.answer("Bu savol eskirgan.", show_alert=True)
        return

    if session.mode == "daily" and daily_used(uid) >= DAILY_LIMIT:
        await query.answer(
            f"Bugungi kunlik limit ({DAILY_LIMIT} ta) tugadi. Ertaga davom eting.",
            show_alert=True,
        )
        SESSIONS.pop(uid, None)
        matn, kb = daily_menu_matni_va_klaviaturasi(uid)
        await edit_or_send(query, matn, kb)
        return

    await query.answer()
    session.answered = True

    if opt == q.togri:
        session.correct += 1
        if session.mode == "xato":
            remove_mistake(uid, cur_sid, q.id)
    else:
        session.wrong += 1
        add_mistake(uid, cur_sid, q.id)

    if session.mode == "daily":
        add_daily_usage(uid)

    matn = savol_matni(subject, session, q, opt) + natija_matni(q, opt)
    await edit_or_send(query, matn, keyingi_klaviaturasi(session.subject_id, session))


async def on_next(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if not await ensure_authorized(query):
        return

    uid = query.from_user.id
    try:
        _, sid, idx_s = query.data.split(":")
        idx = int(idx_s)
    except ValueError:
        await query.answer("Noto'g'ri tugma.", show_alert=True)
        return

    session = SESSIONS.get(uid)
    if (
        session is None
        or session.subject_id != sid
        or session.idx != idx
        or not session.answered
    ):
        await query.answer(
            "Bu tugma endi faol emas. /start orqali yangi test boshlang.",
            show_alert=True,
        )
        return

    await query.answer()

    if session.idx + 1 >= len(session.order):
        await yakunlash(query, session)
        return

    session.idx += 1
    session.answered = False
    cur_sid = session.sid_at(session.idx)
    subject = SUBJECTS.get(cur_sid)
    q = QUESTIONS.get((cur_sid, session.order[session.idx]))
    if subject is None or q is None:
        log.warning("Savol topilmadi: %s / %s", cur_sid, session.order[session.idx])
        SESSIONS.pop(uid, None)
        await edit_or_send(
            query, menyu_matni(foydalanuvchi_ismi(query.from_user)), menyu_klaviaturasi()
        )
        return
    await edit_or_send(
        query,
        savol_matni(subject, session, q),
        savol_klaviaturasi(session.subject_id, session, q),
    )


async def sertifikat_yuborish(
    query,
    subject_name: str,
    icon: str,
    correct: int,
    total: int,
    foiz: int,
    cert_no: str,
    ism: str,
    mix: bool = False,
) -> None:
    """85%+ natija uchun sertifikat rasmini (yoki zaxira matnini) yuboradi."""
    sana = datetime.now(TZ_UZ).strftime("%d.%m.%Y")
    ism = format_full_name(ism) or ism
    fan = esc(subject_name)
    ism_html = esc(ism)
    fan_ega = "bo'yicha" if mix else "fanidan"

    certificate = None
    tekshirish_havolasi = f"{config.PUBLIC_BASE_URL}/verify?code={cert_no}"
    try:
        import certificate as certificate_mod

        certificate = certificate_mod
        tekshirish_havolasi = certificate_mod.verify_url(cert_no)
    except Exception:
        log.exception("Sertifikat modulini yuklab bo'lmadi")

    caption = (
        f"🎓 <b>Tabriklaymiz, {ism_html}!</b>\n\n"
        f"Siz {icon} <b>{fan}</b> {fan_ega} <b>{foiz}%</b> natija bilan "
        "sertifikat qo'lga kiritdingiz!\n\n"
        f"✅ To'g'ri javoblar: <b>{correct}/{total}</b>\n"
        f"📜 Sertifikat raqami: <code>{esc(cert_no)}</code>\n"
        f"🔗 Tekshirish: {esc(config.PUBLIC_BASE_URL)} — kodni kiriting yoki QR kodni skanerlang."
    )

    png: bytes | None = None
    if certificate is not None:
        try:
            png = await asyncio.to_thread(
                certificate.generate_certificate_png,
                ism,
                subject_name,
                foiz,
                correct,
                total,
                cert_no,
                sana,
                verify_link=tekshirish_havolasi,
            )
        except Exception:
            log.exception("Sertifikat rasmini yaratib bo'lmadi")

    if png:
        try:
            await query.message.reply_photo(
                photo=InputFile(io.BytesIO(png), filename="sertifikat.png"),
                caption=caption,
                parse_mode=ParseMode.HTML,
            )
            return
        except Exception:
            log.exception("Sertifikat rasmini yuborib bo'lmadi")

    # Rasm yaratilmasa yoki yuborilmasa — chiroyli matnli sertifikat
    matn = (
        "🎓 <b>SERTIFIKAT</b>\n\n"
        f"<b>{ism_html}</b>\n\n"
        f"{icon} <b>{fan}</b> {fan_ega} testni <b>{foiz}%</b> natija bilan "
        "yakunlaganligi uchun taqdim etiladi.\n\n"
        f"✅ To'g'ri javoblar: <b>{correct}/{total}</b>\n"
        f"📅 Sana: <b>{sana}</b>\n"
        f"📜 Raqam: <code>{esc(cert_no)}</code>\n"
        f"🔗 Tekshirish: {esc(tekshirish_havolasi)}"
    )
    try:
        await query.message.reply_text(matn, parse_mode=ParseMode.HTML)
    except Exception:
        log.exception("Sertifikat xabarini yuborib bo'lmadi")


async def yakunlash(query, session: Session) -> None:
    uid = query.from_user.id
    mode = session.mode
    result_sid = session.subject_id
    total = len(session.order)
    correct = session.correct
    foiz = foiz_hisobla(correct, total)
    SESSIONS.pop(uid, None)

    sertifikat_bor = False
    cert_no = ""
    cert_subject = ""
    cert_mix = False

    if mode == "xato":
        sid = session.subject_id
        subject = SUBJECTS.get(sid)
        icon = fan_ikonasi(subject) if subject else "📚"
        nomi = subject.nomi if subject else sid
        qolgan = [qid for qid in mistake_ids(uid, sid) if (sid, qid) in QUESTIONS]
        qatorlar = [
            "🔁 <b>Xatolar ustida ishlash yakunlandi!</b>",
            "",
            f"{icon} <b>{esc(nomi)}</b>",
            f"<code>{progress_bar(foiz)}</code>  <b>{foiz}%</b>",
            "",
            f"✅ To'g'ri: <b>{correct}</b>",
            f"❌ Xato: <b>{total - correct}</b>",
            f"📝 Jami: <b>{total}</b>",
        ]
        if qolgan:
            qatorlar.extend(
                [
                    "",
                    f"📕 Qolgan xato savollar: <b>{len(qolgan)}</b> ta",
                    "Ularni yana takrorlashingiz mumkin.",
                ]
            )
            tugmalar = [
                [
                    InlineKeyboardButton(
                        f"🔁 Qolganlarini takrorlash ({len(qolgan)} ta)",
                        callback_data=f"mist:{sid}",
                    )
                ],
                [InlineKeyboardButton("🏠 Bosh menyu", callback_data="menu")],
            ]
        else:
            qatorlar.extend(["", "🎉 <b>Barcha xatolar tuzatildi!</b>"])
            tugmalar = [
                [InlineKeyboardButton("🏠 Bosh menyu", callback_data="menu")],
            ]
    else:
        save_result(uid, result_sid, correct, total)
        ism = get_user_full_name(uid) or getattr(
            query.from_user, "full_name", None
        ) or getattr(query.from_user, "first_name", None) or "O'quvchi"
        sertifikat_bor = total > 0 and foiz >= SERTIFIKAT_CHEGARASI
        if sertifikat_bor:
            cert_no = save_certificate(
                uid, result_sid, correct, total, foiz, full_name=ism
            )

        is_mixed = result_sid == "random"
        subject = SUBJECTS.get(result_sid)
        if mode == "random":
            title = "🎲 <b>Random test yakunlandi!</b>"
            icon = "🎲"
            nomi = "Random test"
        elif mode == "daily":
            title = "📅 <b>Kunlik test yakunlandi!</b>"
            if is_mixed:
                icon, nomi = "🎲", "Kunlik test · Random"
            else:
                icon = fan_ikonasi(subject) if subject else "📚"
                nomi = subject.nomi if subject else result_sid
        else:
            title = "🏁 <b>Test yakunlandi!</b>"
            icon = fan_ikonasi(subject) if subject else "📚"
            nomi = subject.nomi if subject else result_sid

        if is_mixed:
            cert_subject, cert_mix = "Aralash test", True
        else:
            cert_subject, cert_mix = nomi, False

        qatorlar = [
            title,
            "",
            f"{icon} <b>{esc(nomi)}</b>",
            f"<code>{progress_bar(foiz)}</code>  <b>{foiz}%</b>",
            "",
            f"✅ To'g'ri: <b>{correct}</b>",
            f"❌ Xato: <b>{total - correct}</b>",
            f"📝 Jami: <b>{total}</b>",
        ]
        if mode == "daily":
            used = min(daily_used(uid), DAILY_LIMIT)
            qatorlar.append(f"📊 Bugungi limit: <b>{used}/{DAILY_LIMIT}</b>")
        qatorlar.extend(["", f"💬 <i>{baho(foiz)}</i>", ""])

        if sertifikat_bor:
            qatorlar.extend(
                [
                    "🎓 <b>Sertifikat qo'lga kiritildi!</b>",
                    "Sertifikat rasmi pastda yuborildi. 👇",
                ]
            )
        else:
            qatorlar.append(
                f"🎓 Sertifikat uchun <b>{SERTIFIKAT_CHEGARASI}%</b> va undan yuqori natija kerak."
            )

        if mode == "random":
            tugmalar = [
                [InlineKeyboardButton("🔁 Yana random", callback_data="random")],
                [InlineKeyboardButton("🏠 Bosh menyu", callback_data="menu")],
            ]
        elif mode == "daily":
            tugmalar = [
                [InlineKeyboardButton("📅 Yana kunlik test", callback_data="daily")],
                [
                    InlineKeyboardButton("📕 Xatolarim", callback_data="mistakes"),
                    InlineKeyboardButton("🏠 Bosh menyu", callback_data="menu"),
                ],
            ]
        else:
            tugmalar = [
                [InlineKeyboardButton("🔁 Yana ishlash", callback_data=f"subj:{result_sid}")],
                [
                    InlineKeyboardButton("📕 Xatolarim", callback_data="mistakes"),
                    InlineKeyboardButton("🏠 Bosh menyu", callback_data="menu"),
                ],
            ]

    await edit_or_send(query, "\n".join(qatorlar), InlineKeyboardMarkup(tugmalar))

    if sertifikat_bor:
        await sertifikat_yuborish(
            query, cert_subject, icon, correct, total, foiz, cert_no, ism, mix=cert_mix
        )


async def on_subject(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if not await ensure_authorized(query):
        return

    uid = query.from_user.id
    sid = query.data.split(":", 1)[1]
    subject = SUBJECTS.get(sid)
    if subject is None:
        await query.answer("Bu fan topilmadi.", show_alert=True)
        SESSIONS.pop(uid, None)
        await edit_or_send(
            query,
            menyu_matni(foydalanuvchi_ismi(query.from_user)),
            menyu_klaviaturasi(),
        )
        return

    ids = [q.id for q in subject.savollar]
    if config.SHUFFLE_QUESTIONS and len(ids) > 1:
        random.shuffle(ids)

    session = Session(subject_id=sid, mode="test", order=ids)
    SESSIONS[uid] = session
    await query.answer()
    q = QUESTIONS[(sid, ids[0])]
    await edit_or_send(
        query,
        savol_matni(subject, session, q),
        savol_klaviaturasi(sid, session, q),
    )


async def on_mistake_subject(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if not await ensure_authorized(query):
        return

    uid = query.from_user.id
    sid = query.data.split(":", 1)[1]
    subject = SUBJECTS.get(sid)
    ids = [qid for qid in mistake_ids(uid, sid) if (sid, qid) in QUESTIONS]

    if subject is None or not ids:
        await query.answer("Bu fan bo'yicha xato savollar qolmagan.", show_alert=True)
        matn, kb = xatolar_matni_va_klaviatura(uid)
        await edit_or_send(query, matn, kb)
        return

    session = Session(subject_id=sid, mode="xato", order=ids)
    SESSIONS[uid] = session
    await query.answer()
    q = QUESTIONS[(sid, ids[0])]
    await edit_or_send(
        query,
        savol_matni(subject, session, q),
        savol_klaviaturasi(sid, session, q),
    )


RANDOM_TEST_SIZE = 30
# Har bir foydalanuvchining oldingi random testida chiqqan savollari:
# keyingi random test ularni takrorlamasligi uchun saqlanadi.
LAST_RANDOM: dict[int, set[tuple[str, str]]] = {}


def _aralash_savollar(
    limit: int | None = None,
    exclude: set[tuple[str, str]] | None = None,
) -> tuple[list[str], list[str]]:
    """Barcha fanlardan savollarni aralashtirib, (fan_idlar, savol_idlar) qaytaradi.

    Random tanlov fanlarning istalgan joyidan bo'ladi. `exclude` ichidagi
    savollar iloji boricha chiqarib tashlanadi — shunda har bir random test
    oldingisidan farq qiladi. Agar limit bir nechta fanni qamrab olishga
    yetarli bo'lsa (masalan, kunlik randomda 20 ta), har bir fandan kamida
    bitta savol tushishi kafolatlanadi.
    """
    all_pairs = [(s.id, q.id) for s in SUBJECTS.values() for q in s.savollar]
    pairs = [p for p in all_pairs if p not in exclude] if exclude else list(all_pairs)
    if limit is not None and len(pairs) < limit:
        # Yetarli yangi savol qolmasa, eski savollarni ham hisobga olamiz.
        pairs = list(all_pairs)
    if not pairs:
        return [], []

    by_subject: dict[str, list[str]] = {}
    for sid, qid in pairs:
        by_subject.setdefault(sid, []).append(qid)
    for ids in by_subject.values():
        random.shuffle(ids)

    if limit is None:
        pool = list(pairs)
        random.shuffle(pool)
    else:
        limit = max(0, limit)
        pool: list[tuple[str, str]] = []
        # Avval har bir mavjud fandan kamida bittasini kafolatlaymiz.
        for sid, ids in by_subject.items():
            if len(pool) >= limit:
                break
            pool.append((sid, ids.pop()))
        rest = [(sid, qid) for sid, ids in by_subject.items() for qid in ids]
        random.shuffle(rest)
        pool.extend(rest[: max(0, limit - len(pool))])
        random.shuffle(pool)
    return [sid for sid, _ in pool], [qid for _, qid in pool]


async def on_random(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """🎲 Random: har safar barcha fanlardan yangi 30 ta savol beriladi."""
    query = update.callback_query
    if not await ensure_authorized(query):
        return

    uid = query.from_user.id
    sids, order = _aralash_savollar(RANDOM_TEST_SIZE, exclude=LAST_RANDOM.get(uid))
    if not order:
        await query.answer("Hozircha savollar qo'shilmagan.", show_alert=True)
        return

    LAST_RANDOM[uid] = set(zip(sids, order))
    session = Session(
        subject_id="random", mode="random", order=order, subject_ids=sids
    )
    SESSIONS[uid] = session
    await query.answer("🎲 Random test boshlandi!")

    first_sid = session.sid_at(0)
    first_subject = SUBJECTS[first_sid]
    q = QUESTIONS[(first_sid, session.order[0])]
    await edit_or_send(
        query,
        savol_matni(first_subject, session, q),
        savol_klaviaturasi(session.subject_id, session, q),
    )


async def on_daily_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """📅 Kunlik test: fan tanlash ekrani (Random va Bosh menyu bilan)."""
    query = update.callback_query
    if not await ensure_authorized(query):
        return

    uid = query.from_user.id
    SESSIONS.pop(uid, None)
    await query.answer()
    matn, kb = daily_menu_matni_va_klaviaturasi(uid)
    await edit_or_send(query, matn, kb)


async def on_daily_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Kunlik testni boshlash: tanlangan fan yoki random, limit — 20 ta savol."""
    query = update.callback_query
    if not await ensure_authorized(query):
        return

    uid = query.from_user.id
    target = query.data.split(":", 1)[1]
    qolgan = daily_remaining(uid)

    if qolgan <= 0:
        await query.answer(
            f"Bugungi kunlik limit ({DAILY_LIMIT} ta) tugadi. Ertaga qayta urinib ko'ring.",
            show_alert=True,
        )
        matn, kb = daily_menu_matni_va_klaviaturasi(uid)
        await edit_or_send(query, matn, kb)
        return

    if target == "random":
        sids, order = _aralash_savollar(qolgan, exclude=LAST_RANDOM.get(uid))
        if not order:
            await query.answer("Hozircha savollar qo'shilmagan.", show_alert=True)
            return
        LAST_RANDOM[uid] = set(zip(sids, order))
        session = Session(
            subject_id="random", mode="daily", order=order, subject_ids=sids
        )
    else:
        subject = SUBJECTS.get(target)
        if subject is None:
            await query.answer("Bu fan topilmadi.", show_alert=True)
            matn, kb = daily_menu_matni_va_klaviaturasi(uid)
            await edit_or_send(query, matn, kb)
            return
        ids = [q.id for q in subject.savollar]
        random.shuffle(ids)
        ids = ids[:qolgan]
        if not ids:
            await query.answer("Bu fanda savollar yo'q.", show_alert=True)
            return
        session = Session(subject_id=target, mode="daily", order=ids)

    SESSIONS[uid] = session
    await query.answer("📅 Kunlik test boshlandi!")

    first_sid = session.sid_at(0)
    first_subject = SUBJECTS[first_sid]
    q = QUESTIONS[(first_sid, session.order[0])]
    await edit_or_send(
        query,
        savol_matni(first_subject, session, q),
        savol_klaviaturasi(session.subject_id, session, q),
    )


async def on_menu_buttons(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    data = query.data
    uid = query.from_user.id

    if data == "logout":
        SESSIONS.pop(uid, None)
        PENDING_NAME.discard(uid)
        logout_user(uid)
        await query.answer()
        await edit_or_send(
            query,
            "👋 <b>Siz chiqdingiz</b>\n\n"
            "Qayta kirish uchun /start buyrug'ini yuboring, parolni va ism-familiyani kiriting.",
            None,
        )
        return

    if not await ensure_authorized(query):
        return

    await query.answer()

    if data == "menu":
        SESSIONS.pop(uid, None)
        await edit_or_send(
            query, menyu_matni(foydalanuvchi_ismi(query.from_user)), menyu_klaviaturasi()
        )
    elif data == "results":
        await edit_or_send(
            query,
            natijalar_matni(uid),
            InlineKeyboardMarkup(
                [[InlineKeyboardButton("🏠 Bosh menyu", callback_data="menu")]]
            ),
        )
    elif data == "mistakes":
        matn, kb = xatolar_matni_va_klaviatura(uid)
        await edit_or_send(query, matn, kb)


async def on_error(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    log.error("Kutilmagan xatolik", exc_info=context.error)
    try:
        if isinstance(update, Update) and update.effective_chat is not None:
            await context.bot.send_message(
                chat_id=update.effective_chat.id,
                text="⚠️ Kutilmagan xatolik yuz berdi. Iltimos, /start buyrug'ini qayta yuboring.",
            )
    except Exception:
        log.exception("Xatolik haqida xabar yuborib bo'lmadi")


# --------------------------------------------------------------------------
# Render / hosting uchun health-check server
# --------------------------------------------------------------------------
def start_health_server() -> None:
    """Hosting PORT muhit o'zgaruvchisini bersa, veb-sayt va health-check ochadi.

    Render Web Service talab qiladi: ilova 0.0.0.0:$PORT da tinglashi kerak.
    Shu portda sertifikat tekshirish sayti ham ishlaydi.
    Lokal kompyuterda PORT bo'lmasa, server ochilmaydi.
    """
    port = os.getenv("PORT")
    if not port:
        return

    try:
        import web_verify

        web_verify.start_server(int(port), DB_PATH)
    except Exception as e:  # pragma: no cover
        log.warning("Veb server ishga tushmadi (PORT=%s): %s", port, e)
        return

    log.info("Veb server (sertifikat tekshirish) %s-portda ishlayapti", port)


# --------------------------------------------------------------------------
# Ishga tushirish
# --------------------------------------------------------------------------
def main() -> None:
    try:
        load_tests(TESTS_PATH)
    except ValueError as e:
        print(f"XATO: tests.json faylida xatolik: {e}")
        sys.exit(1)

    if not config.BOT_TOKEN or ":" not in config.BOT_TOKEN:
        print(
            "XATO: BOT_TOKEN topilmadi. .env fayliga (lokalda) yoki hostingning "
            "Environment Variables bo'limiga BOT_TOKEN ni kiriting."
        )
        sys.exit(1)

    if not config.PASSWORD:
        print(
            "XATO: PASSWORD topilmadi. .env fayliga (lokalda) yoki hostingning "
            "Environment Variables bo'limiga PASSWORD ni kiriting."
        )
        sys.exit(1)

    init_db()
    log.info("Testlar yuklandi: %d fan, %d savol", len(SUBJECTS), len(QUESTIONS))
    start_health_server()

    app = Application.builder().token(config.BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CommandHandler("admin", cmd_admin))
    app.add_handler(CallbackQueryHandler(on_answer, pattern=r"^ans:"))
    app.add_handler(CallbackQueryHandler(on_next, pattern=r"^next:"))
    app.add_handler(CallbackQueryHandler(on_subject, pattern=r"^subj:"))
    app.add_handler(CallbackQueryHandler(on_mistake_subject, pattern=r"^mist:"))
    app.add_handler(CallbackQueryHandler(on_random, pattern=r"^random$"))
    app.add_handler(CallbackQueryHandler(on_daily_menu, pattern=r"^daily$"))
    app.add_handler(CallbackQueryHandler(on_daily_start, pattern=r"^dstart:"))
    app.add_handler(
        CallbackQueryHandler(
            on_menu_buttons, pattern=r"^(menu|results|mistakes|logout)$"
        )
    )
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text))
    app.add_error_handler(on_error)

    log.info("Bot ishga tushdi. To'xtatish uchun Ctrl+C bosing.")
    app.run_polling()


if __name__ == "__main__":
    main()
