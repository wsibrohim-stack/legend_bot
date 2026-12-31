# -*- coding: utf-8 -*-
"""Meros Bilim sertifikatlarini tekshirish veb-sayti.

Sayt bot bilan bir jarayonda, `PORT` muhit o'zgaruvchisi berilgan portda
ishlaydi. Sertifikat ma'lumotlari faqat sertifikat kodini kiritish yoki
sertifikatdagi QR kodni skanerlash orqali ko'rsatiladi.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import html
import json
import os
import re
import sqlite3
import threading
import time
import urllib.error
import urllib.request
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit

import config
from names import format_full_name
from web_i18n import (
    DEFAULT_LANG,
    LANG_LABELS,
    LANG_NAMES,
    LANGS,
    MONTHS,
    missing_text,
    normalize_lang,
    text as tr,
)

BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "assets"
LOGO_PATH = ASSETS_DIR / "logo_web.png"
FALLBACK_LOGO_PATH = ASSETS_DIR / "avatar.png"

TZ_UZ = timezone(timedelta(hours=5))
DEMO_CODE = "MB-NAMUN-A0001"
VERIFY_JS_PATH = ASSETS_DIR / "verify.js"
VERIFY_JS_URL = "/static/verify.js?v=4"  # JS o'zgarganda versiyani oshiring (brauzer keshi uchun)
CERT_PREVIEW_PATH = ASSETS_DIR / "certificate_preview.jpg"
CERT_PREVIEW_URL = "/static/certificate-preview.jpg"
SITE_CSS_PATH = ASSETS_DIR / "site.css"
# IndexNow (Bing, Yandex, Seznam, Naver): kalit ochiq matn fayli sifatida
# beriladi (/<kalit>.txt); Google bu protokoldan foydalanmaydi, u sitemap
# va Search Console orqali indekslanadi.
INDEXNOW_KEY = (os.getenv("INDEXNOW_KEY") or "merosbilim917legendbot2026key").strip()

# Kunduzgi/tungi rejim: sahifa chizilishidan oldin (FOUC bo'lmasligi uchun)
# mavzu atributini o'rnatadigan kichik inline skript. CSP'da uning aniq
# SHA-256 xeshi ruxsat etiladi (boshqa inline skriptlar taqiqlanadi).
THEME_INIT_JS = (
    "(function(){var t='dark';try{var v=window.localStorage.getItem('mb_theme');"
    "if(v==='light'||v==='dark'){t=v;}}catch(e){}"
    "document.documentElement.setAttribute('data-theme',t);"
    "var m=document.querySelector('meta[name=theme-color]');"
    "if(m){m.setAttribute('content',t==='light'?'#e9f1ff':'#05132d');}})();"
)
THEME_INIT_HASH = base64.b64encode(
    hashlib.sha256(THEME_INIT_JS.encode("utf-8")).digest()
).decode("ascii")


def _read_asset(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return ""


# Sayt uslublari alohida faylda (assets/site.css) — sahifaga inline joylanadi.
CSS = _read_asset(SITE_CSS_PATH)
CODE_RE = re.compile(r"^[A-Z0-9]{2,10}(?:-[A-Z0-9]{2,12}){1,4}$")
MB_BODY_LEN = 10

# Rasmiy havolalar
BOT_URL = "https://t.me/legend_917_bot"
BOT_HANDLE = "@legend_917_bot"
DEV_URL = "https://t.me/cs_legenda"
DEV_HANDLE = "@cs_legenda"
ABOUT_PATHS = ("/about", "/haqimizda", "/biz-haqimizda")
OG_LOCALES = {"uz": "uz_UZ", "ru": "ru_RU", "en": "en_US"}

SUBJECT_KEYS = {
    "ingliz": "subject_ingliz",
    "ingliz_48soat": "subject_ingliz_48soat",
    "dinshunoslik": "subject_dinshunoslik",
    "religiovedenie": "subject_religiovedenie",
    "amaliy_matematika": "subject_amaliy_matematika",
    "falsafa": "subject_falsafa",
    "filosofiya": "subject_filosofiya",
    "iakt": "subject_iakt",
    "iqtisodiyot": "subject_iqtisodiyot",
    "ekonomicheskaya": "subject_ekonomicheskaya",
    "random": "subject_random",
}
SUBJECT_ICONS = {
    "ingliz": "🇬🇧",
    "ingliz_48soat": "🇬🇧",
    "dinshunoslik": "🕌",
    "religiovedenie": "🕌",
    "amaliy_matematika": "🧮",
    "falsafa": "🦉",
    "filosofiya": "🦉",
    "iakt": "💻",
    "iqtisodiyot": "📈",
    "ekonomicheskaya": "📈",
    "random": "🎲",
}


# --------------------------------------------------------------------------
# Kodni tekshirish va bazadan o'qish
# --------------------------------------------------------------------------
def code_alnum(raw: str) -> str:
    """Koddagi barcha harf va raqamlarni katta harflarda qaytaradi."""
    return re.sub(r"[^A-Z0-9]", "", (raw or "").upper())


def format_mb_body(body: str) -> str:
    """10 belgili kod qismini MB-XXXXX-XXXXX ko'rinishiga keltiradi."""
    body = (body or "")[:MB_BODY_LEN]
    if not body:
        return "MB-"
    out = f"MB-{body[:5]}"
    if len(body) > 5:
        out += f"-{body[5:]}"
    return out


def normalize_code(raw: str) -> str:
    """Kodni bir xil ko'rinishga keltiradi: bo'sh joysiz, katta harflarda."""
    text = (raw or "").strip().upper()
    alnum = code_alnum(text)
    if alnum.startswith("MB") and len(alnum) == 2 + MB_BODY_LEN:
        return format_mb_body(alnum[2:])
    text = re.sub(r"\s+", "", text)
    text = text.replace("–", "-").replace("—", "-").replace("_", "-")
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


def admin_notify_key() -> str:
    """Admin bildirishnoma kaliti (Render'dagi ADMIN_KEY env o'zgaruvchisi)."""
    return (os.getenv("ADMIN_KEY") or "").strip()


def get_admin_chat_id(db_path: Path) -> str | None:
    """Bot `/admin` buyrug'i orqali saqlagan chat ID ni o'qiydi."""
    if not db_path.exists():
        return None
    try:
        conn = sqlite3.connect(str(db_path), timeout=5)
        try:
            row = conn.execute(
                "SELECT value FROM settings WHERE key = 'admin_chat_id'"
            ).fetchone()
        finally:
            conn.close()
    except sqlite3.Error:
        return None
    value = str(row[0]).strip() if row and row[0] else ""
    return value or None


def send_telegram_message(chat_id: str, text: str) -> tuple[bool, str]:
    """Telegram Bot API orqali xabar yuboradi: (muvaffaqiyat, izoh)."""
    token = (config.BOT_TOKEN or "").strip()
    if not token:
        return False, "no_token"
    data = urlencode(
        {
            "chat_id": chat_id,
            "text": text[:3900],
            "disable_web_page_preview": "true",
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/sendMessage",
        data=data,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            payload = json.loads(resp.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as exc:
        return False, f"telegram_http_{exc.code}"
    except Exception:
        return False, "telegram_unreachable"
    if payload.get("ok"):
        return True, "ok"
    return False, str(payload.get("description") or "telegram_error")[:120]


def subject_name(subject_id: str, lang: str = DEFAULT_LANG) -> str:
    key = SUBJECT_KEYS.get(subject_id)
    return tr(lang, key) if key else tr(lang, "unknown_subject")


def reason_text(record: dict, lang: str = DEFAULT_LANG) -> str:
    lang = normalize_lang(lang)
    percent = int(record.get("percent") or 0)
    subject_id = str(record.get("subject_id") or "")
    if subject_id == "random":
        return tr(lang, "reason_random").format(percent=percent)
    return tr(lang, "reason_subject").format(
        subject=subject_name(subject_id, lang), percent=percent
    )


def issued_parts(created_at: str, lang: str = DEFAULT_LANG) -> tuple[str, str]:
    """UTC vaqtdagi yozuvni O'zbekiston vaqtiga o'giradi."""
    lang = normalize_lang(lang)
    raw = str(created_at or "").strip()
    try:
        dt = datetime.strptime(raw[:19], "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
    except ValueError:
        return ("—", "")
    local = dt.astimezone(TZ_UZ)
    date_numeric = local.strftime("%d.%m.%Y")
    month = MONTHS[lang][local.month - 1]
    if lang == "ru":
        date_text = f"{local.day} {month} {local.year} г., {local:%H:%M}"
    elif lang == "en":
        date_text = f"{month} {local.day}, {local.year}, {local:%H:%M}"
    else:
        date_text = f"{local.day}-{month} {local.year}, {local:%H:%M}"
    return (date_numeric, date_text)


# --------------------------------------------------------------------------
# HTML sahifalar
# --------------------------------------------------------------------------
def _e(value: object) -> str:
    return html.escape(str(value), quote=True)


def _base_url() -> str:
    return str(getattr(config, "PUBLIC_BASE_URL", "") or "").rstrip("/")


def _home_href(lang: str) -> str:
    lang = normalize_lang(lang)
    return "/" if lang == DEFAULT_LANG else f"/?lang={lang}"


def _about_href(lang: str) -> str:
    lang = normalize_lang(lang)
    return "/about" if lang == DEFAULT_LANG else f"/about?lang={lang}"


def _page_url(path: str, lang: str) -> str:
    """Sayfaning to'liq (absolute) manzili — canonical, OG va sitemap uchun."""
    base = _base_url()
    lang = normalize_lang(lang)
    if path == "/":
        suffix = "/" if lang == DEFAULT_LANG else f"/?lang={lang}"
    elif path == "/about":
        suffix = "/about" if lang == DEFAULT_LANG else f"/about?lang={lang}"
    else:
        suffix = path
    return base + suffix


def _lang_href(lang: str, code: str = "", path: str = "/") -> str:
    lang = normalize_lang(lang)
    code = (code or "").strip()
    if path == "/verify":
        return "/verify?" + urlencode({"code": code, "lang": lang})
    if path == "/about":
        return "/about?" + urlencode({"lang": lang})
    return "/?" + urlencode({"lang": lang})


def _lang_switch(lang: str, code: str = "", path: str = "/") -> str:
    lang = normalize_lang(lang)
    items = []
    for item_lang in LANGS:
        active = item_lang == lang
        cls = ' class="active"' if active else ""
        aria = ' aria-current="true"' if active else ""
        title = LANG_NAMES[item_lang]
        items.append(
            f'<a href="{_e(_lang_href(item_lang, code, path))}" hreflang="{item_lang}" '
            f'lang="{item_lang}" title="{_e(title)}"{cls}{aria}>'
            f"{LANG_LABELS[item_lang]}</a>"
        )
    aria_label = _e(tr(lang, "lang_aria"))
    return f'<nav class="lang-switch" aria-label="{aria_label}">{"".join(items)}</nav>'


def _form_html(
    code: str = "",
    *,
    lang: str = DEFAULT_LANG,
    field_error: str = "",
    input_error: bool = False,
) -> str:
    lang = normalize_lang(lang)
    has_error = bool(field_error or input_error)
    form_class = "verify-form has-error" if has_error else "verify-form"
    input_class = ' class="input-error"' if has_error else ""
    aria_invalid = ' aria-invalid="true"' if has_error else ""
    described_by = "code-hint code-error" if has_error else "code-hint"
    error_attr = "" if has_error else " hidden"
    return f"""
    <form class="{form_class}" action="/verify" method="get" autocomplete="off" novalidate>
      <input type="hidden" name="lang" value="{lang}">
      <label for="code">{_e(tr(lang, "code_label"))}</label>
      <div class="form-row">
        <input id="code" name="code" type="text" value="{_e(code)}" placeholder="MB-XXXXX-XXXXX"
               maxlength="40" autocapitalize="characters" autocorrect="off" spellcheck="false"
               autocomplete="off" inputmode="text" required{input_class}{aria_invalid}
               aria-describedby="{described_by}">
        <button type="submit">{_e(tr(lang, "submit"))} <span aria-hidden="true">→</span></button>
      </div>
      <p class="field-error" id="code-error" role="alert"{error_attr}>{_e(field_error)}</p>
      <p class="hint" id="code-hint"{' hidden' if has_error else ''}>{_e(tr(lang, "hint"))}</p>
    </form>
    """


def _structured_data(lang: str, path: str = "/") -> str:
    """Google uchun JSON-LD: Meros Bilim tashkiloti, sayti va sahifa ma'lumotlari."""
    lang = normalize_lang(lang)
    base = _base_url()
    org_id = base + "/#organization"
    site_id = base + "/#website"
    description = tr(lang, "seo_description")
    graph: list[dict] = [
        {
            "@type": "EducationalOrganization",
            "@id": org_id,
            "name": "Meros Bilim",
            "alternateName": ["Meros Bilim bot", "Meros Bilim — sertifikat tekshiruvi"],
            "url": base + "/",
            "logo": {
                "@type": "ImageObject",
                "url": base + "/static/logo.png",
            },
            "image": base + "/static/logo.png",
            "description": description,
            "slogan": "Test • Oʻrgan • Yut",
            "sameAs": [BOT_URL, DEV_URL],
            "contactPoint": {
                "@type": "ContactPoint",
                "contactType": "customer support",
                "url": DEV_URL,
                "availableLanguage": ["uz", "ru", "en"],
            },
        },
        {
            "@type": "WebSite",
            "@id": site_id,
            "name": "Meros Bilim",
            "alternateName": ["Meros Bilim bot", "Meros Bilim sertifikat tekshiruvi"],
            "url": base + "/",
            "inLanguage": list(LANGS),
            "publisher": {"@id": org_id},
        },
    ]
    if path == "/about":
        graph.append(
            {
                "@type": "AboutPage",
                "@id": base + "/about#webpage",
                "url": _page_url("/about", lang),
                "name": tr(lang, "about_title"),
                "description": tr(lang, "about_meta_description"),
                "inLanguage": lang,
                "isPartOf": {"@id": site_id},
                "about": {"@id": org_id},
                "publisher": {"@id": org_id},
            }
        )
    else:
        graph.append(
            {
                "@type": "WebPage",
                "@id": base + "/#webpage",
                "url": _page_url("/", lang),
                "name": tr(lang, "landing_title"),
                "description": description,
                "inLanguage": lang,
                "isPartOf": {"@id": site_id},
                "about": {"@id": org_id},
            }
        )
    payload = {"@context": "https://schema.org", "@graph": graph}
    raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    return raw.replace("<", "\\u003c")


def _seo_head(lang: str, title: str, path: str, description: str) -> str:
    lang = normalize_lang(lang)
    base = _base_url()
    canonical = _page_url(path, lang)
    image = base + "/static/logo.png"
    alternates = [
        f'<link rel="alternate" hreflang="{l}" href="{_e(_page_url(path, l))}">'
        for l in LANGS
    ]
    alternates.append(
        f'<link rel="alternate" hreflang="x-default" href="{_e(_page_url(path, DEFAULT_LANG))}">'
    )
    verification = ""
    google_code = (os.getenv("GOOGLE_SITE_VERIFICATION") or "").strip()
    if google_code:
        verification = (
            f'\n  <meta name="google-site-verification" content="{_e(google_code)}">'
        )
    return f"""<link rel="canonical" href="{_e(canonical)}">
  {chr(10).join("  " + item for item in alternates)}
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="Meros Bilim">
  <meta property="og:locale" content="{OG_LOCALES[lang]}">
  <meta property="og:title" content="{_e(title)}">
  <meta property="og:description" content="{_e(description)}">
  <meta property="og:url" content="{_e(canonical)}">
  <meta property="og:image" content="{_e(image)}">
  <meta name="twitter:card" content="summary">
  <meta name="twitter:title" content="{_e(title)}">
  <meta name="twitter:description" content="{_e(description)}">
  <meta name="twitter:image" content="{_e(image)}">{verification}
  <script type="application/ld+json">{_structured_data(lang, path)}</script>"""


def _top_nav(lang: str, path: str, indexable: bool) -> str:
    """Yuqori paneldagi chap havola. Bo'sh bo'lsa ham .top-slot qoladi —
    grid ustunlari siljib ketmasligi uchun."""
    link = ""
    if path == "/about":
        link = (
            f'<a class="top-link" href="{_e(_home_href(lang))}">'
            f'<span aria-hidden="true">←</span> {_e(tr(lang, "nav_home"))}</a>'
        )
    elif indexable and path == "/":
        link = (
            f'<a class="top-link" href="{_e(_about_href(lang))}">'
            f'{_e(tr(lang, "nav_about"))}</a>'
        )
    return f'<div class="top-slot">{link}{_theme_button(lang, "theme-toggle", "", _ICO_SUN + _ICO_MOON)}</div>'


# --------------------------------------------------------------------------
# Inline SVG ikonkalar (tashqi so'rovlarsiz, CSP img-src 'self' bilan mos)
# --------------------------------------------------------------------------
_ICO_CHECK = (
    '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" '
    'stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" '
    'aria-hidden="true" focusable="false"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>'
)
_ICO_SHIELD = (
    '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" '
    'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" '
    'aria-hidden="true" focusable="false"><path d="M12 3l7 3v5.5c0 4.4-2.9 8.2-7 9.5-4.1-1.3-7-5.1-7-9.5V6z"/>'
    '<path d="M8.8 12.3l2.3 2.3 4.3-4.5"/></svg>'
)
_ICO_CALENDAR = (
    '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" '
    'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" '
    'aria-hidden="true" focusable="false"><rect x="3.5" y="5" width="17" height="15.5" rx="3"/>'
    '<path d="M8 3v4M16 3v4M3.5 10h17"/><path d="M8.5 14h3M8.5 17h6"/></svg>'
)
_ICO_QR = (
    '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" '
    'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" '
    'aria-hidden="true" focusable="false"><rect x="3.5" y="3.5" width="6.5" height="6.5" rx="1.4"/>'
    '<rect x="14" y="3.5" width="6.5" height="6.5" rx="1.4"/><rect x="3.5" y="14" width="6.5" height="6.5" rx="1.4"/>'
    '<path d="M14 14h3v3h-3zM19.5 14v.01M14 19.5h.01M17.5 17.5h3v3h-3z"/></svg>'
)
_ICO_HOME = (
    '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" '
    'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" '
    'aria-hidden="true" focusable="false"><path d="M3 10.5 12 3l9 7.5"/>'
    '<path d="M5.5 9.5V21h13V9.5"/><path d="M9.5 21v-6h5v6"/></svg>'
)
_ICO_INFO = (
    '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" '
    'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" '
    'aria-hidden="true" focusable="false"><circle cx="12" cy="12" r="9"/>'
    '<path d="M12 11v6"/><circle cx="12" cy="7.6" r=".7" fill="currentColor" stroke="none"/></svg>'
)
_ICO_SUN = (
    '<svg class="ico-sun" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" '
    'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" '
    'aria-hidden="true" focusable="false"><circle cx="12" cy="12" r="4.2"/>'
    '<path d="M12 2.6v2.2M12 19.2v2.2M2.6 12h2.2M19.2 12h2.2M5.4 5.4l1.5 1.5M17.1 17.1l1.5 1.5'
    'M18.6 5.4l-1.5 1.5M6.9 17.1l-1.5 1.5"/></svg>'
)
_ICO_MOON = (
    '<svg class="ico-moon" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" '
    'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" '
    'aria-hidden="true" focusable="false"><path d="M20.2 14.2A8.4 8.4 0 0 1 9.8 3.8 '
    'a8.4 8.4 0 1 0 10.4 10.4z"/></svg>'
)


def _theme_button(lang: str, cls: str, extra_cls: str, inner: str) -> str:
    """Kunduzgi/tungi rejim tugmasi. Bosilganda verify.js mavzuni almashtiradi
    va localStorage['mb_theme'] ga saqlaydi; data-label-* esa ekran o'quvchi
    uchun keyingi rejim nomini beradi."""
    to_light = _e(tr(lang, "theme_to_light"))
    to_dark = _e(tr(lang, "theme_to_dark"))
    classes = f"{cls} {extra_cls}".strip()
    return (
        f'<button type="button" class="{classes}" data-theme-toggle '
        f'data-label-light="{to_light}" data-label-dark="{to_dark}" '
        f'aria-label="{to_light}" title="{to_light}">{inner}</button>'
    )


def _dock_html(lang: str, path: str, code: str = "") -> str:
    """Faqat telefon/planshetda ko'rinadigan pastki dok (Liquid Glass Tab Bar).
    Desktopda CSS uni yashiradi; sahifa strukturasi o'zgarmaydi."""
    lang = normalize_lang(lang)
    home_href = _e(_home_href(lang))
    verify_href = _e(_home_href(lang) + "#code")
    about_href = _e(_about_href(lang))
    items = (
        (home_href, _ICO_HOME, tr(lang, "nav_home"), path == "/" and not code),
        (verify_href, _ICO_SHIELD, tr(lang, "dock_verify"), bool(code)),
        (about_href, _ICO_INFO, tr(lang, "dock_about"), path == "/about"),
    )
    links = []
    for href, icon, label, active in items:
        cls = "dock-item active" if active else "dock-item"
        aria = ' aria-current="page"' if active else ""
        links.append(f'<a class="{cls}" href="{href}"{aria}>{icon}<span>{_e(label)}</span></a>')
    theme_label = (
        f'<span class="theme-label theme-label-day">{_e(tr(lang, "theme_day"))}</span>'
        f'<span class="theme-label theme-label-night">{_e(tr(lang, "theme_night"))}</span>'
    )
    links.append(
        _theme_button(lang, "dock-item dock-theme", "", _ICO_SUN + _ICO_MOON + theme_label)
    )
    return (
        f'<nav class="dock" aria-label="{_e(tr(lang, "footer_nav_aria"))}">'
        + "".join(links)
        + "</nav>"
    )


def _support_html(lang: str) -> str:
    """Qo'llab-quvvatlash bloki: Telegram tugmasi avval botni ochadi, so'ng
    saytda ishlab chiqaruvchi bilan bog'lanish (@cs_legenda) ko'rinadi."""
    lang = normalize_lang(lang)
    tg_icon = (
        '<svg class="tg-ico" viewBox="0 0 24 24" width="20" height="20" '
        'aria-hidden="true" focusable="false"><path fill="currentColor" '
        'd="M21.6 3.4L2.9 10.6c-1 .4-1 1.7.1 2l4.5 1.4 1.7 5.2c.3.8 1.2 1 1.8.4l2.5-2.4 '
        '4.6 3.4c.7.5 1.7.1 1.9-.8l3.1-15c.2-1-.6-1.8-1.5-1.4zM8.6 13.6l9.5-6.8-7.7 7.7-.3 '
        '3.4-1.5-4.3z"/></svg>'
    )
    return f"""
    <section class="support" aria-label="{_e(tr(lang, "support_aria"))}">
      <div class="support-copy">
        <h2 class="support-title">{_e(tr(lang, "support_title"))}</h2>
        <p class="support-text">{_e(tr(lang, "support_text"))}</p>
      </div>
      <div class="support-action">
        <a class="btn-tg" id="tg-support" href="{BOT_URL}" target="_blank" rel="noopener noreferrer">{tg_icon}<span>{_e(tr(lang, "support_btn"))}</span></a>
        <div class="dev-contact" id="dev-contact" hidden>
          <span class="dev-label">{_e(tr(lang, "dev_label"))}</span>
          <a class="btn-dev" id="dev-link" href="{DEV_URL}" target="_blank" rel="noopener noreferrer">{DEV_HANDLE}</a>
        </div>
      </div>
      <p class="support-hint">{_e(tr(lang, "support_hint"))}</p>
      <noscript>
        <p class="dev-noscript"><span class="dev-label">{_e(tr(lang, "dev_label"))}</span> <a class="dev-inline" href="{DEV_URL}" target="_blank" rel="noopener noreferrer">{DEV_HANDLE}</a></p>
      </noscript>
    </section>"""


def _footer_html(lang: str) -> str:
    lang = normalize_lang(lang)
    return f"""
    {_support_html(lang)}
    <footer class="foot">
      <nav class="foot-nav" aria-label="{_e(tr(lang, "footer_nav_aria"))}">
        <a href="{_e(_home_href(lang))}">{_e(tr(lang, "nav_home"))}</a>
        <span aria-hidden="true">·</span>
        <a href="{_e(_about_href(lang))}">{_e(tr(lang, "nav_about"))}</a>
      </nav>
      <p>{_e(tr(lang, "footer_service"))}</p>
      <p class="foot-muted">Telegram: <a href="{BOT_URL}" target="_blank" rel="noopener noreferrer">{BOT_HANDLE}</a></p>
    </footer>"""


def _page(
    title: str,
    body: str,
    *,
    lang: str = DEFAULT_LANG,
    code: str = "",
    indexable: bool = False,
    path: str = "/",
    description: str | None = None,
) -> str:
    lang = normalize_lang(lang)
    code = (code or "").strip()
    lang_path = "/verify" if code else ("/about" if path == "/about" else "/")
    desc = description or tr(lang, "meta_description")
    robots = (
        '<meta name="robots" content="index, follow, max-image-preview:large">'
        if indexable
        else '<meta name="robots" content="noindex, nofollow, noarchive">'
    )
    seo = _seo_head(lang, title, path, desc) if indexable else ""
    badge = (
        '<span class="verified-badge" role="img" '
        f'aria-label="{_e(tr(lang, "verified_title"))}" title="{_e(tr(lang, "verified_title"))}">'
        '<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" focusable="false">'
        '<path fill="currentColor" d="M12 1.7l2.6 2 3.3-.3 1.1 3.1 3 1.4-.9 3.2.9 3.2-3 1.4-1.1 3.1-3.3-.3-2.6 2-2.6-2-3.3.3-1.1-3.1-3-1.4.9-3.2-.9-3.2 3-1.4L5 3.4l3.3.3z"/>'
        '<path fill="#07162f" d="M10.55 15.55l-3-3 1.3-1.3 1.7 1.7 4.55-4.55 1.3 1.3z"/></svg></span>'
    )
    return f"""<!doctype html>
<html lang="{lang}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#05132d">
  {robots}
  <meta name="description" content="{_e(desc)}">
  <title>{_e(title)}</title>
  {seo}
  <link rel="icon" type="image/png" href="/static/logo.png">
  <script>{THEME_INIT_JS}</script>
  <style>{CSS}</style>
</head>
<body>
  <div class="backdrop" aria-hidden="true"></div>
  <div class="wrap">
    <div class="topbar">
      {_top_nav(lang, path, indexable)}
      <div class="brand">
        <a class="brand-logo" href="{_e(_about_href(lang))}" aria-label="{_e(tr(lang, "about_logo_aria"))}" title="{_e(tr(lang, "nav_about"))}">
          <img src="/static/logo.png" width="36" height="36" alt="{_e(tr(lang, "logo_alt"))}">
        </a>
        <span class="brand-name">MEROS BILIM</span>
        {badge}
      </div>
      {_lang_switch(lang, code, path=lang_path)}
    </div>
    {body}
    {_footer_html(lang)}
  </div>
  {_dock_html(lang, path, code)}
  <script src="{VERIFY_JS_URL}" defer></script>
</body>
</html>"""


def render_landing(
    error: str | None = None,
    code: str = "",
    *,
    field_error: str | None = None,
    lang: str = DEFAULT_LANG,
    indexable: bool | None = None,
) -> str:
    lang = normalize_lang(lang)
    if indexable is None:
        # Xato bilan qayta ko'rsatilgan forma (400) indekslanmaydi.
        indexable = not (error or field_error or code)
    alert = (
        f'<div class="alert alert-error" role="alert"><span aria-hidden="true">!</span>{_e(error)}</div>'
        if error
        else ""
    )
    body = f"""
    <section class="hero">
      <div class="hero-copy">
        <div class="eyebrow"><span class="dot" aria-hidden="true"></span> {_e(tr(lang, "eyebrow"))}</div>
        <h1>{tr(lang, "h1")}</h1>
        <p class="lead">{_e(tr(lang, "lead"))}</p>
        <div class="verify-card">
          {alert}
          {_form_html(code, lang=lang, field_error=field_error or "", input_error=bool(field_error))}
          <div class="security-note">
            <span class="note-icon" aria-hidden="true">◆</span>
            <span>{_e(tr(lang, "security_note"))}</span>
          </div>
        </div>
      </div>
      <div class="hero-art">
        <div class="pass-preview">
          <img src="{CERT_PREVIEW_URL}" width="1100" height="733" alt="{_e(tr(lang, "preview_alt"))}" decoding="async">
        </div>
        <div class="pass-chip">
          <span class="chip-ico" aria-hidden="true">{_ICO_CHECK}</span>
          <span class="chip-text"><strong>{_e(tr(lang, "chip_title"))}</strong><span>{_e(tr(lang, "chip_text"))}</span></span>
        </div>
      </div>
    </section>
    <section class="info-grid" aria-label="{_e(tr(lang, "info_aria"))}">
      <article class="mini-card">
        <span class="ico" aria-hidden="true">{_ICO_SHIELD}</span>
        <div class="mini-text">
          <h2>{_e(tr(lang, "card1_title"))}</h2>
          <p>{_e(tr(lang, "card1_text"))}</p>
        </div>
      </article>
      <article class="mini-card">
        <span class="ico" aria-hidden="true">{_ICO_CALENDAR}</span>
        <div class="mini-text">
          <h2>{_e(tr(lang, "card2_title"))}</h2>
          <p>{_e(tr(lang, "card2_text"))}</p>
        </div>
      </article>
      <article class="mini-card">
        <span class="ico" aria-hidden="true">{_ICO_QR}</span>
        <div class="mini-text">
          <h2>{_e(tr(lang, "card3_title"))}</h2>
          <p>{_e(tr(lang, "card3_text"))}</p>
        </div>
      </article>
    </section>
    """
    return _page(
        tr(lang, "landing_title"),
        body,
        lang=lang,
        indexable=indexable,
        path="/",
        description=tr(lang, "seo_description"),
    )


def render_about(lang: str = DEFAULT_LANG) -> str:
    """MB logo bosilganda ochiladigan rasmiy "Biz haqimizda" sahifasi."""
    lang = normalize_lang(lang)
    base = _base_url()
    host = urlsplit(base).netloc or base
    facts = "\n".join(
        f'      <div class="fact"><strong>{_e(tr(lang, f"about_fact{i}_title"))}</strong>'
        f'<span>{_e(tr(lang, f"about_fact{i}_text"))}</span></div>'
        for i in range(1, 5)
    )
    offers = "\n".join(
        f'        <li>{_e(tr(lang, f"about_offer_{i}"))}</li>' for i in range(1, 6)
    )
    body = f"""
    <section class="about-hero">
      <div class="about-app">
        <div class="app-icon">
          <img src="/static/logo.png" width="108" height="108" alt="{_e(tr(lang, "logo_alt"))}" decoding="async">
        </div>
        <div class="about-app-text">
          <div class="eyebrow"><span class="dot" aria-hidden="true"></span> {_e(tr(lang, "about_eyebrow"))}</div>
          <h1>{tr(lang, "about_h1")}</h1>
          <p class="lead">{_e(tr(lang, "about_lead"))}</p>
        </div>
      </div>
      <div class="facts" aria-label="{_e(tr(lang, "about_facts_aria"))}">
{facts}
      </div>
    </section>
    <section class="glass about-section">
      <h2>{_e(tr(lang, "about_who_title"))}</h2>
      <p>{_e(tr(lang, "about_who_p1"))}</p>
      <p>{_e(tr(lang, "about_who_p2"))}</p>
    </section>
    <section class="glass about-section">
      <h2>{_e(tr(lang, "about_what_title"))}</h2>
      <ul class="about-list">
{offers}
      </ul>
    </section>
    <div class="about-two">
      <section class="glass about-section">
        <h2>{_e(tr(lang, "about_cert_title"))}</h2>
        <p>{_e(tr(lang, "about_cert_p1"))}</p>
        <p>{_e(tr(lang, "about_cert_p2"))}</p>
      </section>
      <section class="glass about-section">
        <h2>{_e(tr(lang, "about_verify_title"))}</h2>
        <p>{_e(tr(lang, "about_verify_p1"))}</p>
      </section>
    </div>
    <section class="glass about-section">
      <h2>{_e(tr(lang, "about_security_title"))}</h2>
      <p>{_e(tr(lang, "about_security_p1"))}</p>
    </section>
    <section class="glass about-section">
      <h2>{_e(tr(lang, "about_contacts_title"))}</h2>
      <dl class="about-dl">
        <div><dt>{_e(tr(lang, "about_c_org"))}</dt><dd>{_e(tr(lang, "about_c_org_v"))}</dd></div>
        <div><dt>{_e(tr(lang, "about_c_type"))}</dt><dd>{_e(tr(lang, "about_c_type_v"))}</dd></div>
        <div><dt>{_e(tr(lang, "about_c_bot"))}</dt><dd><a href="{BOT_URL}" target="_blank" rel="noopener noreferrer">{BOT_HANDLE}</a></dd></div>
        <div><dt>{_e(tr(lang, "about_c_site"))}</dt><dd><a href="{_e(base)}/">{_e(host)}</a></dd></div>
        <div><dt>{_e(tr(lang, "about_c_dev"))}</dt><dd><a href="{DEV_URL}" target="_blank" rel="noopener noreferrer">{DEV_HANDLE}</a></dd></div>
        <div><dt>{_e(tr(lang, "about_c_lang"))}</dt><dd>{_e(tr(lang, "about_c_lang_v"))}</dd></div>
      </dl>
      <div class="about-actions">
        <a class="btn-primary" href="{_e(_home_href(lang))}">{_e(tr(lang, "about_cta_verify"))}</a>
        <a class="btn-ghost" href="{BOT_URL}" target="_blank" rel="noopener noreferrer">{_e(tr(lang, "about_cta_bot"))}</a>
      </div>
    </section>
    """
    return _page(
        tr(lang, "about_title"),
        body,
        lang=lang,
        indexable=True,
        path="/about",
        description=tr(lang, "about_meta_description"),
    )


def render_robots_txt() -> str:
    base = _base_url()
    return "\n".join(
        [
            "User-agent: *",
            "Allow: /",
            "Disallow: /verify",
            "Disallow: /tekshirish",
            "Disallow: /sertifikat",
            "Disallow: /healthz",
            "Disallow: /admin",
            "",
            f"Sitemap: {base}/sitemap.xml",
            "",
        ]
    )


def render_sitemap() -> str:
    parts = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
        'xmlns:xhtml="http://www.w3.org/1999/xhtml">',
    ]
    for path in ("/", "/about"):
        for lang in LANGS:
            links = "".join(
                f'<xhtml:link rel="alternate" hreflang="{l}" href="{_e(_page_url(path, l))}"/>'
                for l in LANGS
            )
            links += (
                f'<xhtml:link rel="alternate" hreflang="x-default" '
                f'href="{_e(_page_url(path, DEFAULT_LANG))}"/>'
            )
            parts.append(f"<url><loc>{_e(_page_url(path, lang))}</loc>{links}</url>")
    parts.append("</urlset>")
    return "\n".join(parts) + "\n"


def render_certificate(record: dict, lang: str = DEFAULT_LANG) -> str:
    lang = normalize_lang(lang)
    code = str(record.get("cert_no") or "")
    raw_name = str(record.get("full_name") or "").strip()
    full_name = format_full_name(raw_name) or tr(lang, "unknown_name")
    subject_id = str(record.get("subject_id") or "")
    subject = subject_name(subject_id, lang)
    icon = SUBJECT_ICONS.get(subject_id, "📚")
    percent = int(record.get("percent") or 0)
    correct = int(record.get("correct") or 0)
    total = int(record.get("total") or 0)
    date_numeric, date_text = issued_parts(str(record.get("created_at") or ""), lang)
    reason = reason_text(record, lang)
    score_detail = tr(lang, "score_detail").format(correct=correct, total=total)
    body = f"""
    <section class="result">
      <div class="seal" aria-hidden="true"><span>✓</span></div>
      <div class="status-pill ok">{_e(tr(lang, "result_badge"))}</div>
      <p class="kicker">{_e(tr(lang, "holder_kicker"))}</p>
      <h1 class="holder">{_e(full_name)}</h1>
      <p class="lead small">{_e(tr(lang, "result_lead"))}</p>
      <div class="reason-box">
        <span class="reason-label">{_e(tr(lang, "reason_label"))}</span>
        <p>{_e(reason)}</p>
      </div>
      <dl class="details">
        <div class="detail-row">
          <dt>{_e(tr(lang, "detail_subject"))}</dt>
          <dd><span class="subject-ico" aria-hidden="true">{icon}</span> {_e(subject)}</dd>
        </div>
        <div class="detail-row">
          <dt>{_e(tr(lang, "detail_score"))}</dt>
          <dd><strong>{percent}%</strong> <span class="muted">{_e(score_detail)}</span></dd>
        </div>
        <div class="detail-row">
          <dt>{_e(tr(lang, "detail_date"))}</dt>
          <dd>{_e(date_numeric)} <span class="muted">&middot; {_e(date_text)} ({_e(tr(lang, "date_timezone"))})</span></dd>
        </div>
        <div class="detail-row">
          <dt>{_e(tr(lang, "detail_number"))}</dt>
          <dd><code>{_e(code)}</code></dd>
        </div>
        <div class="detail-row">
          <dt>{_e(tr(lang, "detail_status"))}</dt>
          <dd><span class="status-badge ok-badge">{_e(tr(lang, "status_value"))}</span></dd>
        </div>
      </dl>
      <div class="result-actions">
        <a class="btn-ghost" href="{_e(_home_href(lang))}">{_e(tr(lang, "back_other"))}</a>
      </div>
      <p class="fineprint">{_e(tr(lang, "fineprint"))}</p>
    </section>
    """
    return _page(tr(lang, "result_title"), body, lang=lang, code=code)


def render_error(
    title: str,
    message: str,
    *,
    retry_after: str | None = None,
    lang: str = DEFAULT_LANG,
) -> str:
    lang = normalize_lang(lang)
    retry = (
        f'<p class="hint center">{_e(retry_after)}</p>' if retry_after else ""
    )
    body = f"""
    <section class="result error-card">
      <div class="seal error-seal" aria-hidden="true"><span>×</span></div>
      <div class="status-pill err">{_e(tr(lang, "error_badge"))}</div>
      <h1 class="error-title">{_e(title)}</h1>
      <p class="lead small">{_e(message)}</p>
      {retry}
      {_form_html(lang=lang)}
      <div class="result-actions">
        <a class="btn-ghost" href="{_e(_home_href(lang))}">{_e(tr(lang, "back_home"))}</a>
      </div>
    </section>
    """
    return _page(f"{title} — Meros Bilim", body, lang=lang)


def render_404(lang: str = DEFAULT_LANG) -> str:
    lang = normalize_lang(lang)
    return render_error(
        tr(lang, "page404_title"),
        tr(lang, "page404_message"),
        lang=lang,
    )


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


def _load_verify_js() -> bytes:
    try:
        return VERIFY_JS_PATH.read_bytes()
    except OSError:
        return b""


def _load_cert_preview() -> bytes:
    try:
        return CERT_PREVIEW_PATH.read_bytes()
    except OSError:
        return b""


def _parse_query(query: str) -> dict[str, list[str]]:
    try:
        return parse_qs(query, keep_blank_values=True, max_num_fields=10)
    except ValueError:
        return {}


def make_handler(db_path: Path):
    db_path = Path(db_path)
    logo_bytes = _load_logo_bytes()
    verify_js = _load_verify_js()
    cert_preview = _load_cert_preview()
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
            indexable: bool = False,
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
            if not indexable:
                # Sertifikat natijalari va xato sahifalari qidiruv tizimlariga tushmaydi.
                self.send_header("X-Robots-Tag", "noindex, nofollow, noarchive")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'none'; img-src 'self'; style-src 'unsafe-inline'; "
                f"script-src 'self' 'sha256-{THEME_INIT_HASH}'; form-action 'self'; "
                "base-uri 'none'; frame-ancestors 'none'",
            )
            if not static:
                if indexable:
                    # Qidiruv tizimlari (Google/Bing) bosh sahifa va /about ni
                    # keshlashi mumkin; sertifikat natijalari esa hech qachon
                    # keshlanmaydi (maxfiy kod/ism).
                    self.send_header("Cache-Control", "public, max-age=0, must-revalidate")
                else:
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

        def _send_html(self, status: int, page: str, *, indexable: bool = False) -> None:
            self._send(
                status,
                page.encode("utf-8"),
                "text/html; charset=utf-8",
                indexable=indexable,
            )

        def _send_logo(self) -> None:
            if not logo_bytes:
                self._send_html(404, render_404())
                return
            self._send(200, logo_bytes, "image/png", static=True, indexable=True)

        def _send_verify_js(self) -> None:
            if not verify_js:
                self._send_html(404, render_404())
                return
            self._send(
                200,
                verify_js,
                "text/javascript; charset=utf-8",
                static=True,
                indexable=True,
            )

        def _send_cert_preview(self) -> None:
            if not cert_preview:
                self._send_html(404, render_404())
                return
            self._send(
                200,
                cert_preview,
                "image/jpeg",
                static=True,
                indexable=True,
            )

        def log_message(self, fmt, *args):  # noqa: D401
            # SO'ROVLARNI LOGGA YOZMAYMIZ: kodlar maxfiy bo'lishi kerak.
            return

        # -- marshrutlar --------------------------------------------------------
        def _dispatch(self) -> None:
            parsed = urlsplit(self.path)
            path = parsed.path
            params = _parse_query(parsed.query)
            lang = normalize_lang((params.get("lang") or [""])[0])

            if path == "/healthz":
                self._send(200, "Meros Bilim boti ishlayapti".encode("utf-8"), "text/plain; charset=utf-8")
                return
            if path == "/robots.txt":
                self._send(
                    200,
                    render_robots_txt().encode("utf-8"),
                    "text/plain; charset=utf-8",
                    static=True,
                    indexable=True,
                )
                return
            if INDEXNOW_KEY and path == f"/{INDEXNOW_KEY}.txt":
                self._send(
                    200,
                    INDEXNOW_KEY.encode("utf-8"),
                    "text/plain; charset=utf-8",
                    indexable=True,
                )
                return
            if path == "/sitemap.xml":
                self._send(
                    200,
                    render_sitemap().encode("utf-8"),
                    "application/xml; charset=utf-8",
                    static=True,
                    indexable=True,
                )
                return
            if path == "/favicon.ico":
                self._send(204, b"", "image/x-icon", indexable=True)
                return
            if path in ("/static/logo.png", "/assets/logo.png"):
                self._send_logo()
                return
            if path == "/static/verify.js":
                self._send_verify_js()
                return
            if path == "/static/certificate-preview.jpg":
                self._send_cert_preview()
                return
            if path == "/":
                self._send_html(200, render_landing(lang=lang), indexable=True)
                return
            if path in ABOUT_PATHS:
                self._send_html(200, render_about(lang=lang), indexable=True)
                return
            if path in ("/verify", "/tekshirish", "/sertifikat"):
                self._handle_verify(parsed.query)
                return
            self._send_html(404, render_404(lang))

        def _handle_verify(self, query: str) -> None:
            params = _parse_query(query)
            lang = normalize_lang((params.get("lang") or [""])[0])
            raw_code = (params.get("code") or [""])[0]
            ip = self._client_ip()

            if limiter.is_blocked(ip):
                self._send_html(
                    429,
                    render_error(
                        tr(lang, "rate_title"),
                        tr(lang, "rate_message"),
                        retry_after=tr(lang, "rate_retry"),
                        lang=lang,
                    ),
                )
                return

            alnum = code_alnum(raw_code)
            if not alnum.startswith("BT"):
                # Yangi kodlar: MB-XXXXX-XXXXX. Harflar yetmasa, qizil ogohlantirish.
                if alnum in ("", "M", "MB"):
                    body = ""
                elif alnum.startswith("MB"):
                    body = alnum[2:]
                else:
                    body = alnum

                if len(body) < MB_BODY_LEN:
                    missing = MB_BODY_LEN - len(body)
                    if body:
                        partial = format_mb_body(body)
                    elif alnum.startswith("M") or alnum == "MB":
                        partial = "MB-"
                    else:
                        partial = ""
                    self._send_html(
                        400,
                        render_landing(
                            code=partial,
                            field_error=missing_text(lang, missing),
                            lang=lang,
                        ),
                    )
                    return

                if len(body) > MB_BODY_LEN or len(raw_code) > 64:
                    limiter.add_failure(ip)
                    self._send_html(
                        400,
                        render_error(
                            tr(lang, "bad_format_title"),
                            tr(lang, "bad_format_message"),
                            lang=lang,
                        ),
                    )
                    return
                code = format_mb_body(body)
            else:
                # Eski BT-YYYYMMDD-NNNN ko'rinishidagi sertifikatlar uchun.
                code = normalize_code(raw_code)
                if len(raw_code) > 64 or not valid_code_format(code):
                    limiter.add_failure(ip)
                    self._send_html(
                        400,
                        render_error(
                            tr(lang, "bad_format_title"),
                            tr(lang, "bad_format_message"),
                            lang=lang,
                        ),
                    )
                    return

            record = lookup_certificate(code, db_path)
            if record is None:
                limiter.add_failure(ip)
                self._send_html(
                    404,
                    render_error(
                        tr(lang, "not_found_title"),
                        tr(lang, "not_found_message"),
                        lang=lang,
                    ),
                )
                return

            limiter.clear(ip)
            self._send_html(200, render_certificate(record, lang=lang))

        # -- HTTP metodlari -----------------------------------------------------
        def do_GET(self):  # noqa: N802
            self._dispatch()

        def do_HEAD(self):  # noqa: N802
            self._dispatch()

        def _send_json(self, status: int, payload: dict) -> None:
            self._send(
                status,
                json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                "application/json; charset=utf-8",
            )

        def _handle_admin_notify(self) -> None:
            """Ichki admin bildirishnomasi: POST {"text": "..."} + X-Admin-Key.

            Admin chat ID botda `/admin` buyrug'i bilan saqlanadi; xabar Telegram
            Bot API orqali shu chatga yuboriladi. Kalit noto'g'ri bo'lsa 403.
            """
            expected = admin_notify_key()
            provided = (self.headers.get("X-Admin-Key") or "").strip()
            if not expected or not provided or not hmac.compare_digest(provided, expected):
                self._send_json(403, {"ok": False, "error": "forbidden"})
                return
            try:
                length = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                length = 0
            if length <= 0 or length > 8000:
                self._send_json(400, {"ok": False, "error": "bad_request"})
                return
            try:
                data = json.loads(self.rfile.read(length).decode("utf-8"))
                text = str(data.get("text") or "").strip()
            except (ValueError, UnicodeDecodeError, AttributeError):
                self._send_json(400, {"ok": False, "error": "bad_json"})
                return
            if not text:
                self._send_json(400, {"ok": False, "error": "empty_text"})
                return
            chat_id = get_admin_chat_id(db_path)
            if not chat_id:
                self._send_json(409, {"ok": False, "error": "no_admin"})
                return
            sent, detail = send_telegram_message(chat_id, text)
            if not sent:
                self._send_json(
                    502, {"ok": False, "error": "telegram_failed", "detail": detail}
                )
                return
            self._send_json(200, {"ok": True})

        def do_POST(self):  # noqa: N802
            if urlsplit(self.path).path == "/admin/notify":
                self._handle_admin_notify()
                return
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
