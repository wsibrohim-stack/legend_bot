# -*- coding: utf-8 -*-
"""Meros Bilim sertifikatlarini tekshirish veb-sayti.

Sayt bot bilan bir jarayonda, `PORT` muhit o'zgaruvchisi berilgan portda
ishlaydi. Sertifikat ma'lumotlari faqat sertifikat kodini kiritish yoki
sertifikatdagi QR kodni skanerlash orqali ko'rsatiladi.
"""
from __future__ import annotations

import html
import re
import sqlite3
import threading
import time
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import config

BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "assets"
LOGO_PATH = ASSETS_DIR / "logo_web.png"
FALLBACK_LOGO_PATH = ASSETS_DIR / "avatar.png"

TZ_UZ = timezone(timedelta(hours=5))
DEMO_CODE = "MB-NAMUN-A0001"
CODE_RE = re.compile(r"^[A-Z0-9]{2,10}(?:-[A-Z0-9]{2,12}){1,4}$")
UZ_MONTHS = (
    "yanvar",
    "fevral",
    "mart",
    "aprel",
    "may",
    "iyun",
    "iyul",
    "avgust",
    "sentabr",
    "oktabr",
    "noyabr",
    "dekabr",
)

SUBJECT_NAMES = {
    "ingliz": "Ingliz tili",
    "dinshunoslik": "Dinshunoslik",
    "random": "Aralash test",
}
SUBJECT_ICONS = {
    "ingliz": "🇬🇧",
    "dinshunoslik": "🕌",
    "random": "🎲",
}


# --------------------------------------------------------------------------
# Kodni tekshirish va bazadan o'qish
# --------------------------------------------------------------------------
def normalize_code(raw: str) -> str:
    """Kodni bir xil ko'rinishga keltiradi: bo'sh joysiz, katta harflarda."""
    text = (raw or "").strip().upper()
    text = re.sub(r"\s+", "", text)
    text = text.replace("–", "-").replace("—", "-").replace("_", "-")
    # Foydalanuvchi chiziqchalarsiz yozsa: MBXXXXXXXXXX -> MB-XXXXX-XXXXX
    if re.fullmatch(r"MB[A-Z0-9]{10}", text):
        text = f"MB-{text[2:7]}-{text[7:12]}"
    return text


def valid_code_format(code: str) -> bool:
    return len(code) <= 40 and bool(CODE_RE.fullmatch(code))


def lookup_certificate(code: str, db_path: Path) -> dict | None:
    """Sertifikatni faqat aniq kod bo'yicha qidiradi."""
    if not db_path.exists():
        return None
    try:
        conn = sqlite3.connect(str(db_path), timeout=5)
        conn.row_factory = sqlite3.Row
        try:
            row = conn.execute(
                """
                SELECT c.cert_no,
                       c.user_id,
                       c.subject_id,
                       c.correct,
                       c.total,
                       c.percent,
                       c.created_at,
                       COALESCE(NULLIF(c.full_name, ''), u.full_name, '') AS full_name,
                       COALESCE(c.is_demo, 0) AS is_demo
                FROM certificates AS c
                LEFT JOIN users AS u ON u.user_id = c.user_id
                WHERE c.cert_no = ? COLLATE NOCASE
                LIMIT 1
                """,
                (code,),
            ).fetchone()
        finally:
            conn.close()
    except sqlite3.Error:
        return None
    return dict(row) if row else None


def subject_name(subject_id: str) -> str:
    return SUBJECT_NAMES.get(subject_id, subject_id or "Noma'lum")


def reason_text(record: dict) -> str:
    percent = int(record.get("percent") or 0)
    subject_id = str(record.get("subject_id") or "")
    if subject_id == "random":
        return (
            "Ingliz tili va dinshunoslik fanlari bo'yicha aralash testni "
            f"{percent}% natija bilan yakunlaganligi uchun berilgan."
        )
    return (
        f"{subject_name(subject_id)} fanidan testni {percent}% natija bilan "
        "yakunlaganligi uchun berilgan."
    )


def issued_parts(created_at: str) -> tuple[str, str]:
    """UTC vaqtdagi yozuvni O'zbekiston vaqtiga o'giradi."""
    raw = str(created_at or "").strip()
    try:
        dt = datetime.strptime(raw[:19], "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
    except ValueError:
        return ("—", "")
    local = dt.astimezone(TZ_UZ)
    date_numeric = local.strftime("%d.%m.%Y")
    date_text = f"{local.day}-{UZ_MONTHS[local.month - 1]} {local.year}, {local:%H:%M}"
    return (date_numeric, date_text)


# --------------------------------------------------------------------------
# HTML sahifalar
# --------------------------------------------------------------------------
def _e(value: object) -> str:
    return html.escape(str(value), quote=True)


def _form_html(code: str = "") -> str:
    return f"""
    <form class="verify-form" action="/verify" method="get" autocomplete="off">
      <label for="code">Sertifikat kodi</label>
      <div class="form-row">
        <input id="code" name="code" type="text" value="{_e(code)}" placeholder="MB-XXXXX-XXXXX"
               maxlength="40" autocapitalize="characters" spellcheck="false"
               autocomplete="off" inputmode="text" required aria-describedby="code-hint">
        <button type="submit">Tekshirish <span aria-hidden="true">→</span></button>
      </div>
      <p class="hint" id="code-hint">Kod sertifikatning chap pastki qismida, QR kod ostida ko'rsatilgan.</p>
    </form>
    """


def _page(title: str, body: str) -> str:
    return f"""<!doctype html>
<html lang="uz">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#05132d">
  <meta name="robots" content="noindex, nofollow, noarchive">
  <meta name="description" content="Meros Bilim sertifikatlarini rasmiy tekshirish xizmati.">
  <title>{_e(title)}</title>
  <link rel="icon" type="image/png" href="/static/logo.png">
  <style>{CSS}</style>
</head>
<body>
  <div class="backdrop" aria-hidden="true"></div>
  <main class="wrap">
    <header class="brand">
      <a class="brand-logo" href="/" aria-label="Meros Bilim bosh sahifasi">
        <img src="/static/logo.png" width="116" height="116" alt="Meros Bilim logotipi">
      </a>
      <div class="brand-text">
        <span class="brand-name">MEROS BILIM</span>
        <span class="brand-tag">TEST &nbsp;•&nbsp; O'RGAN &nbsp;•&nbsp; YUT</span>
      </div>
    </header>
    {body}
    <footer class="foot">
      <p>Meros Bilim &middot; Rasmiy sertifikat tekshirish xizmati</p>
      <p class="foot-muted">Telegram: <a href="https://t.me/legend_917_bot" rel="noopener noreferrer">@legend_917_bot</a></p>
    </footer>
  </main>
</body>
</html>"""


def render_landing(error: str | None = None, code: str = "") -> str:
    alert = (
        f'<div class="alert alert-error" role="alert"><span aria-hidden="true">!</span>{_e(error)}</div>'
        if error
        else ""
    )
    body = f"""
    <section class="card hero">
      <div class="eyebrow"><span class="dot" aria-hidden="true"></span> RASMIY TEKSHIRUV</div>
      <h1>Sertifikatni <em>tasdiqlang</em></h1>
      <p class="lead">Meros Bilim tomonidan berilgan sertifikatning haqiqiyligini tekshiring.
      Sertifikatdagi kodni kiriting yoki QR kodni skanerlang.</p>
      {alert}
      {_form_html(code)}
      <div class="security-note">
        <span class="note-icon" aria-hidden="true">◆</span>
        <span>To'liq ma'lumot faqat to'g'ri sertifikat kodi yoki QR kod orqali ochiladi.</span>
      </div>
    </section>
    <section class="info-grid" aria-label="Tekshiruv imkoniyatlari">
      <article class="mini-card">
        <span class="num">01</span>
        <h2>Haqiqiylik</h2>
        <p>Sertifikat Meros Bilim rasmiy bazasida ro'yxatda borligini tasdiqlaydi.</p>
      </article>
      <article class="mini-card">
        <span class="num">02</span>
        <h2>Sabab va sana</h2>
        <p>Qaysi fan, qanday natija bilan va qachon berilgani ko'rsatiladi.</p>
      </article>
      <article class="mini-card">
        <span class="num">03</span>
        <h2>Tezkor QR</h2>
        <p>Telefon kamerasi bilan QR kodni skanerlash orqali darhol tekshiring.</p>
      </article>
    </section>
    """
    return _page("Sertifikatni tasdiqlash — Meros Bilim", body)


def render_certificate(record: dict) -> str:
    code = str(record.get("cert_no") or "")
    full_name = str(record.get("full_name") or "Noma'lum")
    subject_id = str(record.get("subject_id") or "")
    subject = subject_name(subject_id)
    icon = SUBJECT_ICONS.get(subject_id, "📚")
    percent = int(record.get("percent") or 0)
    correct = int(record.get("correct") or 0)
    total = int(record.get("total") or 0)
    date_numeric, date_text = issued_parts(str(record.get("created_at") or ""))
    reason = reason_text(record)
    is_demo = bool(record.get("is_demo"))
    badge = "NAMUNA SERTIFIKAT" if is_demo else "TASDIQLANGAN"
    pill_class = "demo" if is_demo else "ok"
    demo_notice = (
        '<div class="alert alert-demo" role="note"><span aria-hidden="true">i</span>'
        "Bu namunaviy sertifikat — haqiqiy o'quvchi natijasi emas. "
        "Sahifa QR kod va kod orqali tekshiruv qanday ishlashini ko'rsatadi.</div>"
        if is_demo
        else ""
    )
    status_value = (
        '<span class="status-badge demo-badge">Namuna</span>'
        if is_demo
        else '<span class="status-badge ok-badge">Tasdiqlangan</span>'
    )
    body = f"""
    <section class="card result">
      <div class="seal" aria-hidden="true"><span>✓</span></div>
      <div class="status-pill {pill_class}">{badge}</div>
      <p class="kicker">Sertifikat egasi</p>
      <h1 class="holder">{_e(full_name)}</h1>
      <p class="lead small">Ushbu sertifikat Meros Bilim ma'lumotlar bazasida ro'yxatga olingan.</p>
      {demo_notice}
      <div class="reason-box">
        <span class="reason-label">Nima uchun berilgan</span>
        <p>{_e(reason)}</p>
      </div>
      <dl class="details">
        <div class="detail-row">
          <dt>Fan</dt>
          <dd><span class="subject-ico" aria-hidden="true">{icon}</span> {_e(subject)}</dd>
        </div>
        <div class="detail-row">
          <dt>Natija</dt>
          <dd><strong>{percent}%</strong> <span class="muted">({correct}/{total} to'g'ri javob)</span></dd>
        </div>
        <div class="detail-row">
          <dt>Berilgan sana</dt>
          <dd>{_e(date_numeric)} <span class="muted">&middot; {_e(date_text)} (O'zbekiston vaqti)</span></dd>
        </div>
        <div class="detail-row">
          <dt>Sertifikat raqami</dt>
          <dd><code>{_e(code)}</code></dd>
        </div>
        <div class="detail-row">
          <dt>Holati</dt>
          <dd>{status_value}</dd>
        </div>
      </dl>
      <div class="result-actions">
        <a class="btn-ghost" href="/">Boshqa sertifikatni tekshirish</a>
      </div>
      <p class="fineprint">Ma'lumotlar Meros Bilimning rasmiy bazasidan olindi. Sertifikat haqiqiyligi shu sahifa orqali tasdiqlanadi.</p>
    </section>
    """
    return _page("Sertifikat tasdiqlandi — Meros Bilim", body)


def render_error(title: str, message: str, *, retry_after: str | None = None) -> str:
    retry = (
        f'<p class="hint center">{_e(retry_after)}</p>' if retry_after else ""
    )
    body = f"""
    <section class="card result error-card">
      <div class="seal error-seal" aria-hidden="true"><span>×</span></div>
      <div class="status-pill err">TEKSHIRUV NATIJASI</div>
      <h1 class="error-title">{_e(title)}</h1>
      <p class="lead small">{_e(message)}</p>
      {retry}
      {_form_html()}
      <div class="result-actions">
        <a class="btn-ghost" href="/">Bosh sahifaga qaytish</a>
      </div>
    </section>
    """
    return _page(f"{title} — Meros Bilim", body)


def render_404() -> str:
    return render_error(
        "Sahifa topilmadi",
        "Siz so'ragan sahifa mavjud emas. Sertifikatni tekshirish uchun bosh sahifaga qayting.",
    )


CSS = """
:root {
  --navy-0: #031026;
  --navy-1: #071b3d;
  --navy-2: #0b2a5b;
  --gold: #d4af37;
  --gold-light: #f6e0a2;
  --gold-deep: #b88928;
  --cream: #f7f3e8;
  --text: #eef3ff;
  --muted: #a9bbdc;
  --ok: #7fe0b0;
  --error: #ff9d9d;
}
* { box-sizing: border-box; }
html { -webkit-text-size-adjust: 100%; }
body {
  margin: 0;
  min-height: 100vh;
  color: var(--text);
  font-family: "Segoe UI", "Helvetica Neue", Arial, sans-serif;
  background:
    radial-gradient(900px 420px at 50% -8%, rgba(212, 175, 55, 0.20), transparent 65%),
    radial-gradient(800px 600px at 8% 22%, rgba(35, 84, 170, 0.34), transparent 62%),
    radial-gradient(760px 600px at 96% 82%, rgba(15, 61, 133, 0.42), transparent 62%),
    linear-gradient(160deg, #020c1e 0%, #051633 46%, #031026 100%);
  background-attachment: fixed;
  line-height: 1.55;
  overflow-x: hidden;
}
.backdrop {
  position: fixed;
  inset: 0;
  pointer-events: none;
  opacity: 0.32;
  background-image:
    linear-gradient(rgba(212, 175, 55, 0.10) 1px, transparent 1px),
    linear-gradient(90deg, rgba(212, 175, 55, 0.10) 1px, transparent 1px);
  background-size: 64px 64px;
  mask-image: radial-gradient(circle at 50% 25%, black 0%, transparent 72%);
  -webkit-mask-image: radial-gradient(circle at 50% 25%, black 0%, transparent 72%);
}
.wrap {
  position: relative;
  width: min(100% - 32px, 880px);
  margin: 0 auto;
  padding: 34px 0 36px;
}
.brand { text-align: center; margin-bottom: 24px; }
.brand-logo { display: inline-block; border-radius: 50%; line-height: 0; }
.brand-logo img {
  display: block;
  width: 116px;
  height: 116px;
  border-radius: 50%;
  border: 2px solid rgba(246, 224, 162, 0.85);
  box-shadow: 0 0 0 6px rgba(212, 175, 55, 0.12), 0 18px 45px rgba(0, 0, 0, 0.55);
  background: #04122b;
}
.brand-text { margin-top: 14px; display: flex; flex-direction: column; gap: 5px; }
.brand-name {
  font-family: Georgia, "Times New Roman", serif;
  font-size: clamp(22px, 4.5vw, 31px);
  font-weight: 700;
  letter-spacing: 0.22em;
  color: var(--gold-light);
  text-shadow: 0 2px 12px rgba(0, 0, 0, 0.5);
}
.brand-tag {
  font-size: 11px;
  letter-spacing: 0.34em;
  color: #c4d2ec;
  text-transform: uppercase;
}
.card {
  position: relative;
  overflow: hidden;
  padding: clamp(24px, 5vw, 46px);
  border-radius: 24px;
  border: 1px solid rgba(212, 175, 55, 0.58);
  background: linear-gradient(180deg, rgba(12, 38, 84, 0.92), rgba(4, 18, 43, 0.97));
  box-shadow: 0 30px 80px rgba(0, 0, 0, 0.5), inset 0 1px 0 rgba(255, 255, 255, 0.06);
}
.card::before {
  content: "";
  position: absolute;
  inset: 9px;
  border: 1px solid rgba(212, 175, 55, 0.16);
  border-radius: 16px;
  pointer-events: none;
}
.card > * { position: relative; }
.eyebrow {
  display: inline-flex;
  align-items: center;
  gap: 9px;
  padding: 7px 14px;
  border-radius: 999px;
  border: 1px solid rgba(212, 175, 55, 0.42);
  color: var(--gold-light);
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.22em;
  margin-bottom: 20px;
  background: rgba(212, 175, 55, 0.07);
}
.eyebrow .dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--gold-light);
  box-shadow: 0 0 10px rgba(246, 224, 162, 0.9);
}
h1 {
  margin: 0 0 14px;
  font-family: Georgia, "Times New Roman", serif;
  font-weight: 700;
  font-size: clamp(32px, 6vw, 52px);
  line-height: 1.08;
  letter-spacing: -0.01em;
  color: #fffaf0;
}
h1 em { font-style: italic; color: var(--gold-light); }
.lead { margin: 0 0 26px; color: #c9d6ef; font-size: clamp(15px, 2.4vw, 17px); max-width: 680px; }
.lead.small { font-size: 15px; margin-bottom: 24px; }
.verify-form { margin: 0 0 20px; }
.verify-form label {
  display: block;
  margin-bottom: 8px;
  color: var(--gold-light);
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.16em;
  text-transform: uppercase;
}
.form-row { display: flex; gap: 12px; flex-wrap: wrap; }
input[type="text"] {
  flex: 1 1 260px;
  min-width: 0;
  height: 56px;
  padding: 0 18px;
  border-radius: 14px;
  border: 1px solid rgba(212, 175, 55, 0.42);
  background: rgba(2, 13, 33, 0.78);
  color: #fffaf0;
  font-size: 18px;
  font-weight: 700;
  letter-spacing: 0.08em;
  outline: none;
  transition: border-color 0.15s, box-shadow 0.15s;
}
input[type="text"]::placeholder { color: #7f93b8; font-weight: 500; letter-spacing: 0.06em; }
input[type="text"]:focus {
  border-color: var(--gold-light);
  box-shadow: 0 0 0 4px rgba(212, 175, 55, 0.18);
}
button[type="submit"], .btn-ghost {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  height: 56px;
  padding: 0 26px;
  border: 0;
  border-radius: 14px;
  cursor: pointer;
  font: inherit;
  font-weight: 800;
  font-size: 16px;
  letter-spacing: 0.01em;
  text-decoration: none;
  white-space: nowrap;
  transition: transform 0.12s ease, filter 0.12s ease;
}
button[type="submit"] {
  color: #07162f;
  background: linear-gradient(135deg, #fbe9b4 0%, #e3bd62 48%, #c99732 100%);
  box-shadow: 0 10px 26px rgba(201, 151, 50, 0.28), inset 0 1px 0 rgba(255, 255, 255, 0.55);
}
button[type="submit"]:hover { filter: brightness(1.05); transform: translateY(-1px); }
button[type="submit"]:active { transform: translateY(0); }
button:focus-visible, a:focus-visible { outline: 3px solid var(--gold-light); outline-offset: 3px; }
.hint { margin: 10px 0 0; color: var(--muted); font-size: 13px; }
.hint.center { text-align: center; }
.security-note {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  margin-top: 22px;
  padding: 13px 16px;
  border-radius: 14px;
  border: 1px solid rgba(127, 224, 176, 0.25);
  background: rgba(127, 224, 176, 0.07);
  color: #c7ead8;
  font-size: 13px;
}
.note-icon { color: var(--ok); font-size: 12px; line-height: 1.5; }
.alert {
  display: flex;
  gap: 10px;
  align-items: flex-start;
  padding: 13px 16px;
  border-radius: 14px;
  margin-bottom: 20px;
  font-size: 14px;
  line-height: 1.5;
}
.alert > span:first-child {
  flex: 0 0 22px;
  width: 22px;
  height: 22px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  font-weight: 800;
  font-size: 13px;
}
.alert-error {
  border: 1px solid rgba(255, 157, 157, 0.35);
  background: rgba(255, 100, 100, 0.1);
  color: #ffd1d1;
}
.alert-error > span:first-child { background: rgba(255, 120, 120, 0.22); color: #ffc2c2; }
.alert-demo {
  border: 1px solid rgba(246, 224, 162, 0.35);
  background: rgba(212, 175, 55, 0.1);
  color: #f6e6bf;
}
.alert-demo > span:first-child { background: rgba(246, 224, 162, 0.2); color: var(--gold-light); }
.info-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 14px;
  margin-top: 16px;
}
.mini-card {
  padding: 20px 18px;
  border-radius: 18px;
  border: 1px solid rgba(212, 175, 55, 0.22);
  background: rgba(6, 24, 55, 0.7);
}
.mini-card .num {
  display: inline-block;
  font-family: Georgia, serif;
  color: var(--gold);
  font-size: 13px;
  letter-spacing: 0.14em;
  margin-bottom: 6px;
}
.mini-card h2 {
  margin: 0 0 6px;
  font-family: Georgia, "Times New Roman", serif;
  font-size: 18px;
  color: #fff6e2;
}
.mini-card p { margin: 0; color: var(--muted); font-size: 13px; line-height: 1.5; }
.result { text-align: center; }
.seal {
  width: 78px;
  height: 78px;
  margin: 0 auto 16px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  border: 2px solid var(--gold-light);
  background: radial-gradient(circle at 35% 25%, rgba(246, 224, 162, 0.28), rgba(212, 175, 55, 0.08));
  box-shadow: 0 0 0 7px rgba(212, 175, 55, 0.1), 0 12px 30px rgba(0, 0, 0, 0.35);
  color: var(--gold-light);
  font-size: 38px;
  font-weight: 800;
  line-height: 1;
}
.error-seal { border-color: rgba(255, 157, 157, 0.65); color: #ffc2c2; background: rgba(255, 100, 100, 0.08); box-shadow: 0 0 0 7px rgba(255, 120, 120, 0.07); }
.status-pill {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 7px 16px;
  margin-bottom: 20px;
  border-radius: 999px;
  border: 1px solid rgba(212, 175, 55, 0.42);
  font-size: 11px;
  font-weight: 800;
  letter-spacing: 0.2em;
  text-transform: uppercase;
}
.status-pill.ok { color: #b9f3d6; border-color: rgba(127, 224, 176, 0.45); background: rgba(127, 224, 176, 0.1); }
.status-pill.demo { color: var(--gold-light); background: rgba(212, 175, 55, 0.1); }
.status-pill.err { color: #ffd1d1; border-color: rgba(255, 157, 157, 0.4); background: rgba(255, 100, 100, 0.09); }
.kicker {
  margin: 0 0 4px;
  color: var(--muted);
  font-size: 12px;
  letter-spacing: 0.18em;
  text-transform: uppercase;
}
.holder {
  margin: 0 0 12px;
  font-family: Georgia, "Times New Roman", serif;
  font-size: clamp(32px, 6.4vw, 56px);
  font-style: italic;
  font-weight: 700;
  color: #fff7e6;
  line-height: 1.12;
  overflow-wrap: anywhere;
}
.result .lead { margin-left: auto; margin-right: auto; }
.reason-box {
  margin: 0 auto 24px;
  padding: 18px 20px;
  max-width: 700px;
  border-radius: 16px;
  border: 1px solid rgba(212, 175, 55, 0.32);
  background: linear-gradient(180deg, rgba(212, 175, 55, 0.10), rgba(212, 175, 55, 0.035));
  text-align: left;
}
.reason-label {
  display: block;
  color: var(--gold-light);
  font-size: 11px;
  font-weight: 800;
  letter-spacing: 0.18em;
  text-transform: uppercase;
  margin-bottom: 5px;
}
.reason-box p { margin: 0; color: #f3ead6; font-size: 16px; line-height: 1.55; }
.details {
  margin: 0 auto 26px;
  max-width: 700px;
  text-align: left;
  border-top: 1px solid rgba(212, 175, 55, 0.24);
}
.detail-row {
  display: flex;
  gap: 18px;
  align-items: baseline;
  justify-content: space-between;
  padding: 13px 4px;
  border-bottom: 1px solid rgba(212, 175, 55, 0.17);
}
.detail-row dt {
  flex: 0 0 auto;
  color: var(--muted);
  font-size: 13px;
  letter-spacing: 0.04em;
}
.detail-row dd { margin: 0; text-align: right; font-size: 15px; color: #fff8ea; overflow-wrap: anywhere; }
.detail-row dd strong { color: var(--gold-light); font-size: 18px; }
.muted { color: var(--muted); font-weight: 400; font-size: 13px; }
.subject-ico { margin-right: 4px; }
code {
  padding: 3px 8px;
  border-radius: 7px;
  border: 1px solid rgba(212, 175, 55, 0.28);
  background: rgba(2, 12, 30, 0.55);
  color: var(--gold-light);
  font-family: "Cascadia Code", "Consolas", "Courier New", monospace;
  font-size: 14px;
  letter-spacing: 0.04em;
}
.status-badge {
  display: inline-flex;
  padding: 4px 10px;
  border-radius: 999px;
  font-size: 12px;
  font-weight: 700;
}
.ok-badge { color: #b9f3d6; background: rgba(127, 224, 176, 0.13); border: 1px solid rgba(127, 224, 176, 0.34); }
.demo-badge { color: var(--gold-light); background: rgba(212, 175, 55, 0.13); border: 1px solid rgba(212, 175, 55, 0.34); }
.result-actions { margin-top: 4px; }
.btn-ghost {
  height: 48px;
  padding: 0 22px;
  color: var(--gold-light);
  border: 1px solid rgba(212, 175, 55, 0.48);
  background: rgba(212, 175, 55, 0.06);
  font-size: 14px;
}
.btn-ghost:hover { background: rgba(212, 175, 55, 0.14); }
.fineprint { margin: 22px auto 0; max-width: 600px; color: #8fa5cc; font-size: 12px; line-height: 1.55; }
.error-card .verify-form { max-width: 620px; margin: 8px auto 22px; text-align: left; }
.error-title { font-size: clamp(28px, 5vw, 42px); margin-bottom: 10px; }
.foot { text-align: center; margin-top: 24px; color: #b8c8e4; font-size: 12px; }
.foot p { margin: 4px 0; }
.foot-muted { color: #8499bd; }
.foot a { color: var(--gold-light); text-decoration: none; }
.foot a:hover { text-decoration: underline; }
@media (max-width: 720px) {
  .info-grid { grid-template-columns: 1fr; }
  .wrap { padding-top: 24px; }
  .brand-logo img { width: 96px; height: 96px; }
  .brand-name { letter-spacing: 0.16em; }
  .brand-tag { letter-spacing: 0.22em; }
  .detail-row { flex-direction: column; gap: 3px; align-items: flex-start; }
  .detail-row dd { text-align: left; }
  .form-row { flex-direction: column; }
  button[type="submit"] { width: 100%; }
}
@media (prefers-reduced-motion: reduce) {
  * { transition: none !important; }
}
"""


# --------------------------------------------------------------------------
# HTTP server
# --------------------------------------------------------------------------
class FailureLimiter:
    """Bir IP dan noto'g'ri urinishlarni cheklaydi (brute-force himoyasi)."""

    def __init__(self, max_failures: int = 12, window_seconds: int = 600):
        self.max_failures = max_failures
        self.window_seconds = window_seconds
        self._failures: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def _prune(self, ip: str, now: float) -> deque[float]:
        q = self._failures[ip]
        while q and (now - q[0]) > self.window_seconds:
            q.popleft()
        return q

    def is_blocked(self, ip: str) -> bool:
        now = time.monotonic()
        with self._lock:
            return len(self._prune(ip, now)) >= self.max_failures

    def add_failure(self, ip: str) -> None:
        now = time.monotonic()
        with self._lock:
            q = self._prune(ip, now)
            q.append(now)

    def clear(self, ip: str) -> None:
        with self._lock:
            self._failures.pop(ip, None)


def _load_logo_bytes() -> bytes:
    for path in (LOGO_PATH, FALLBACK_LOGO_PATH):
        try:
            return path.read_bytes()
        except OSError:
            continue
    return b""


def make_handler(db_path: Path):
    db_path = Path(db_path)
    logo_bytes = _load_logo_bytes()
    limiter = FailureLimiter()

    class VerifyHandler(BaseHTTPRequestHandler):
        server_version = "MerosBilim"
        sys_version = ""
        protocol_version = "HTTP/1.1"

        # -- yordamchi metodlar -------------------------------------------------
        def _client_ip(self) -> str:
            xff = self.headers.get("X-Forwarded-For", "")
            if xff:
                return xff.split(",")[0].strip() or "unknown"
            return self.client_address[0] if self.client_address else "unknown"

        def _send(
            self,
            status: int,
            body: bytes,
            content_type: str,
            *,
            static: bool = False,
            extra_headers: dict[str, str] | None = None,
        ) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
            self.send_header("Cross-Origin-Opener-Policy", "same-origin")
            self.send_header("Cross-Origin-Resource-Policy", "same-origin")
            self.send_header("X-Robots-Tag", "noindex, nofollow, noarchive")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'none'; img-src 'self'; style-src 'unsafe-inline'; "
                "form-action 'self'; base-uri 'none'; frame-ancestors 'none'",
            )
            if not static:
                self.send_header("Cache-Control", "no-store, max-age=0")
            else:
                self.send_header("Cache-Control", "public, max-age=86400")
            proto = self.headers.get("X-Forwarded-Proto", "").lower()
            if proto == "https":
                self.send_header("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
            if extra_headers:
                for k, v in extra_headers.items():
                    self.send_header(k, v)
            self.end_headers()
            if self.command != "HEAD":
                try:
                    self.wfile.write(body)
                except (BrokenPipeError, ConnectionResetError):
                    pass

        def _send_html(self, status: int, page: str) -> None:
            self._send(status, page.encode("utf-8"), "text/html; charset=utf-8")

        def _send_logo(self) -> None:
            if not logo_bytes:
                self._send_html(404, render_404())
                return
            self._send(200, logo_bytes, "image/png", static=True)

        def log_message(self, fmt, *args):  # noqa: D401
            # SO'ROVLARNI LOGGA YOZMAYMIZ: kodlar maxfiy bo'lishi kerak.
            return

        # -- marshrutlar --------------------------------------------------------
        def _dispatch(self) -> None:
            parsed = urlsplit(self.path)
            path = parsed.path

            if path == "/healthz":
                self._send(200, "Meros Bilim boti ishlayapti".encode("utf-8"), "text/plain; charset=utf-8")
                return
            if path == "/robots.txt":
                self._send(200, b"User-agent: *\nDisallow: /\n", "text/plain; charset=utf-8", static=True)
                return
            if path == "/favicon.ico":
                self._send(204, b"", "image/x-icon")
                return
            if path in ("/static/logo.png", "/assets/logo.png"):
                self._send_logo()
                return
            if path == "/":
                self._send_html(200, render_landing())
                return
            if path in ("/verify", "/tekshirish", "/sertifikat"):
                self._handle_verify(parsed.query)
                return
            self._send_html(404, render_404())

        def _handle_verify(self, query: str) -> None:
            params = parse_qs(query, keep_blank_values=True, max_num_fields=10)
            raw_code = (params.get("code") or [""])[0]
            code = normalize_code(raw_code)
            ip = self._client_ip()

            if not raw_code.strip():
                self._send_html(400, render_landing("Iltimos, sertifikat kodini kiriting."))
                return
            if limiter.is_blocked(ip):
                self._send_html(
                    429,
                    render_error(
                        "Juda ko'p urinish",
                        "Noto'g'ri kod bir necha marta kiritildi. Iltimos, birozdan so'ng qayta urinib ko'ring.",
                        retry_after="Xavfsizlik uchun bu manzildan tekshiruv vaqtincha cheklandi (10 daqiqa).",
                    ),
                )
                return
            if len(raw_code) > 64 or not valid_code_format(code):
                limiter.add_failure(ip)
                self._send_html(
                    400,
                    render_error(
                        "Kod formati noto'g'ri",
                        "Sertifikat kodi quyidagi ko'rinishda bo'lishi kerak: MB-XXXXX-XXXXX. "
                        "Kodni sertifikatning chap pastki qismidan topishingiz mumkin.",
                    ),
                )
                return

            record = lookup_certificate(code, db_path)
            if record is None:
                limiter.add_failure(ip)
                self._send_html(
                    404,
                    render_error(
                        "Sertifikat topilmadi",
                        "Bunday raqamli sertifikat Meros Bilim bazasida topilmadi. "
                        "Kodni xatosiz kiritganingizni tekshirib, qayta urinib ko'ring.",
                    ),
                )
                return

            limiter.clear(ip)
            self._send_html(200, render_certificate(record))

        # -- HTTP metodlari -----------------------------------------------------
        def do_GET(self):  # noqa: N802
            self._dispatch()

        def do_HEAD(self):  # noqa: N802
            self._dispatch()

        def do_POST(self):  # noqa: N802
            self._send(
                405,
                b"Method Not Allowed",
                "text/plain; charset=utf-8",
                extra_headers={"Allow": "GET, HEAD"},
            )

    return VerifyHandler


class VerificationServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True


def start_server(port: int, db_path: Path) -> VerificationServer:
    """Tekshiruv saytini alohida daemon oqimda ishga tushiradi."""
    server = VerificationServer(("0.0.0.0", int(port)), make_handler(Path(db_path)))
    thread = threading.Thread(target=server.serve_forever, name="verify-web", daemon=True)
    thread.start()
    return server
