# -*- coding: utf-8 -*-
"""Meros Bilim sertifikatlarini tekshirish veb-sayti.

Sayt bot bilan bir jarayonda, `PORT` muhit o'zgaruvchisi berilgan portda
ishlaydi. Sertifikat ma'lumotlari faqat sertifikat kodini kiritish yoki
sertifikatdagi QR kodni skanerlash orqali ko'rsatiladi.
"""
from __future__ import annotations

import html
import json
import os
import re
import sqlite3
import threading
import time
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
VERIFY_JS_URL = "/static/verify.js?v=3"  # JS o'zgarganda versiyani oshiring (brauzer keshi uchun)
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
    "dinshunoslik": "subject_dinshunoslik",
    "random": "subject_random",
}
SUBJECT_ICONS = {
    "ingliz": "🇬🇧",
    "dinshunoslik": "🕌",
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
    if path == "/about":
        return (
            f'<a class="top-link" href="{_e(_home_href(lang))}">'
            f'<span aria-hidden="true">←</span> {_e(tr(lang, "nav_home"))}</a>'
        )
    if indexable and path == "/":
        return (
            f'<a class="top-link" href="{_e(_about_href(lang))}">'
            f'{_e(tr(lang, "nav_about"))}</a>'
        )
    return ""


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
      <h2 class="support-title">{_e(tr(lang, "support_title"))}</h2>
      <p class="support-text">{_e(tr(lang, "support_text"))}</p>
      <a class="btn-tg" id="tg-support" href="{BOT_URL}" target="_blank" rel="noopener noreferrer">{tg_icon}<span>{_e(tr(lang, "support_btn"))}</span></a>
      <p class="support-hint">{_e(tr(lang, "support_hint"))}</p>
      <div class="dev-contact" id="dev-contact" hidden>
        <span class="dev-label">{_e(tr(lang, "dev_label"))}</span>
        <a class="btn-dev" id="dev-link" href="{DEV_URL}" target="_blank" rel="noopener noreferrer">{DEV_HANDLE}</a>
      </div>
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
  <style>{CSS}</style>
</head>
<body>
  <div class="backdrop" aria-hidden="true"></div>
  <main class="wrap">
    <div class="topbar">{_top_nav(lang, path, indexable)}{_lang_switch(lang, code, path=lang_path)}</div>
    <header class="brand">
      <a class="brand-logo" href="{_e(_about_href(lang))}" aria-label="{_e(tr(lang, "about_logo_aria"))}" title="{_e(tr(lang, "nav_about"))}">
        <img src="/static/logo.png" width="116" height="116" alt="{_e(tr(lang, "logo_alt"))}">
      </a>
      <div class="brand-text">
        <span class="brand-name">MEROS BILIM {badge}</span>
        <span class="brand-tag">{_e(tr(lang, "brand_tag"))}</span>
      </div>
    </header>
    {body}
    {_footer_html(lang)}
  </main>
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
    <section class="card hero">
      <div class="eyebrow"><span class="dot" aria-hidden="true"></span> {_e(tr(lang, "eyebrow"))}</div>
      <h1>{tr(lang, "h1")}</h1>
      <p class="lead">{_e(tr(lang, "lead"))}</p>
      {alert}
      {_form_html(code, lang=lang, field_error=field_error or "", input_error=bool(field_error))}
      <div class="security-note">
        <span class="note-icon" aria-hidden="true">◆</span>
        <span>{_e(tr(lang, "security_note"))}</span>
      </div>
    </section>
    <section class="info-grid" aria-label="{_e(tr(lang, "info_aria"))}">
      <article class="mini-card">
        <span class="num">01</span>
        <h2>{_e(tr(lang, "card1_title"))}</h2>
        <p>{_e(tr(lang, "card1_text"))}</p>
      </article>
      <article class="mini-card">
        <span class="num">02</span>
        <h2>{_e(tr(lang, "card2_title"))}</h2>
        <p>{_e(tr(lang, "card2_text"))}</p>
      </article>
      <article class="mini-card">
        <span class="num">03</span>
        <h2>{_e(tr(lang, "card3_title"))}</h2>
        <p>{_e(tr(lang, "card3_text"))}</p>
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
    <section class="card about-hero">
      <div class="eyebrow"><span class="dot" aria-hidden="true"></span> {_e(tr(lang, "about_eyebrow"))}</div>
      <h1>{tr(lang, "about_h1")}</h1>
      <p class="lead">{_e(tr(lang, "about_lead"))}</p>
      <div class="facts" aria-label="{_e(tr(lang, "about_facts_aria"))}">
{facts}
      </div>
    </section>
    <section class="card about-section">
      <h2>{_e(tr(lang, "about_who_title"))}</h2>
      <p>{_e(tr(lang, "about_who_p1"))}</p>
      <p>{_e(tr(lang, "about_who_p2"))}</p>
    </section>
    <section class="card about-section">
      <h2>{_e(tr(lang, "about_what_title"))}</h2>
      <ul class="about-list">
{offers}
      </ul>
    </section>
    <div class="about-two">
      <section class="card about-section">
        <h2>{_e(tr(lang, "about_cert_title"))}</h2>
        <p>{_e(tr(lang, "about_cert_p1"))}</p>
        <p>{_e(tr(lang, "about_cert_p2"))}</p>
      </section>
      <section class="card about-section">
        <h2>{_e(tr(lang, "about_verify_title"))}</h2>
        <p>{_e(tr(lang, "about_verify_p1"))}</p>
      </section>
    </div>
    <section class="card about-section">
      <h2>{_e(tr(lang, "about_security_title"))}</h2>
      <p>{_e(tr(lang, "about_security_p1"))}</p>
    </section>
    <section class="card about-section">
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
    <section class="card result">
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
    <section class="card result error-card">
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
.topbar {
  display: flex;
  justify-content: flex-end;
  margin-bottom: 10px;
}
.lang-switch {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px;
  border-radius: 999px;
  border: 1px solid rgba(212, 175, 55, 0.34);
  background: rgba(3, 16, 38, 0.72);
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.28), inset 0 1px 0 rgba(255, 255, 255, 0.05);
}
.lang-switch a {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 54px;
  height: 34px;
  padding: 0 13px;
  border-radius: 999px;
  color: #c4d2ec;
  font-size: 12px;
  font-weight: 800;
  letter-spacing: 0.12em;
  line-height: 1;
  text-decoration: none;
  transition: color 0.15s, background 0.15s, box-shadow 0.15s;
}
.lang-switch a:hover {
  color: #fffaf0;
  background: rgba(212, 175, 55, 0.14);
}
.lang-switch a.active {
  color: #07162f;
  background: linear-gradient(135deg, #fbe9b4 0%, #e3bd62 48%, #c99732 100%);
  box-shadow: 0 4px 12px rgba(201, 151, 50, 0.32), inset 0 1px 0 rgba(255, 255, 255, 0.5);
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
input[type="text"].input-error {
  border-color: #ff8585;
  background: rgba(64, 10, 18, 0.72);
  box-shadow: 0 0 0 4px rgba(255, 92, 92, 0.22);
}
input[type="text"].input-error:focus {
  border-color: #ff9c9c;
  box-shadow: 0 0 0 4px rgba(255, 92, 92, 0.3);
}
input[type="text"].input-error::placeholder { color: #ffb3b3; }
.verify-form.has-error label { color: #ffb3b3; }
.field-error {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 9px 0 0;
  color: #ffb3b3;
  font-size: 14px;
  font-weight: 700;
  line-height: 1.4;
}
.field-error::before {
  content: "!";
  flex: 0 0 20px;
  width: 20px;
  height: 20px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  background: rgba(255, 120, 120, 0.22);
  color: #ffd1d1;
  font-size: 13px;
  font-weight: 800;
}
[hidden] { display: none !important; }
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
.topbar { align-items: center; gap: 10px; }
.top-link {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 40px;
  padding: 0 16px;
  border-radius: 999px;
  border: 1px solid rgba(212, 175, 55, 0.34);
  background: rgba(3, 16, 38, 0.72);
  color: var(--gold-light);
  font-size: 12.5px;
  font-weight: 700;
  letter-spacing: 0.04em;
  text-decoration: none;
  transition: background 0.15s, color 0.15s;
}
.top-link:hover { background: rgba(212, 175, 55, 0.16); color: #fffaf0; }
.lang-switch { margin-left: auto; }
.brand-name {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
}
.verified-badge {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  color: var(--gold-light);
  filter: drop-shadow(0 2px 6px rgba(0, 0, 0, 0.45));
  flex: 0 0 auto;
}
/* Qo'llab-quvvatlash: Telegram tugmasi -> bot, so'ng ishlab chiqaruvchi */
.support {
  margin: 26px auto 20px;
  max-width: 640px;
  padding: 24px 22px 22px;
  border-radius: 22px;
  border: 1px solid rgba(212, 175, 55, 0.32);
  background: linear-gradient(180deg, rgba(10, 33, 74, 0.88), rgba(4, 17, 40, 0.94));
  box-shadow: 0 22px 50px rgba(0, 0, 0, 0.4), inset 0 1px 0 rgba(255, 255, 255, 0.05);
}
.support-title {
  margin: 0 0 8px;
  font-family: Georgia, "Times New Roman", serif;
  font-size: clamp(19px, 3.2vw, 23px);
  color: #fff6e2;
  letter-spacing: 0.03em;
}
.support-text { margin: 0 auto 18px; max-width: 520px; color: #b9c9e6; font-size: 13.5px; line-height: 1.6; }
a.btn-tg {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  height: 52px;
  padding: 0 30px;
  border-radius: 15px;
  color: #07162f;
  font-size: 16px;
  font-weight: 800;
  letter-spacing: 0.02em;
  text-decoration: none;
  background: linear-gradient(135deg, #fbe9b4 0%, #e3bd62 48%, #c99732 100%);
  box-shadow: 0 12px 28px rgba(201, 151, 50, 0.3), inset 0 1px 0 rgba(255, 255, 255, 0.55);
  transition: transform 0.12s ease, filter 0.12s ease;
}
a.btn-tg:hover { filter: brightness(1.05); transform: translateY(-1px); text-decoration: none; }
.btn-tg .tg-ico { flex: 0 0 auto; }
.support-hint { margin: 12px 0 0; color: #8fa5cc; font-size: 12px; line-height: 1.5; }
.dev-contact {
  margin-top: 18px;
  padding-top: 18px;
  border-top: 1px dashed rgba(212, 175, 55, 0.3);
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
  animation: devReveal 0.28s ease both;
}
.dev-contact[hidden] { display: none !important; }
@keyframes devReveal {
  from { opacity: 0; transform: translateY(6px); }
  to { opacity: 1; transform: translateY(0); }
}
.dev-label { color: var(--muted); font-size: 11.5px; font-weight: 700; letter-spacing: 0.14em; text-transform: uppercase; }
a.btn-dev {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  height: 48px;
  padding: 0 24px;
  border-radius: 14px;
  border: 1px solid rgba(212, 175, 55, 0.55);
  background: rgba(212, 175, 55, 0.08);
  color: var(--gold-light);
  font-size: 15px;
  font-weight: 800;
  letter-spacing: 0.02em;
  text-decoration: none;
  transition: background 0.15s;
}
a.btn-dev:hover { background: rgba(212, 175, 55, 0.18); text-decoration: none; }
.dev-noscript { margin: 14px 0 0; font-size: 13px; color: #c9d6ef; }
.dev-inline { color: var(--gold-light); font-weight: 700; }
.foot-nav { display: flex; justify-content: center; flex-wrap: wrap; gap: 8px; margin-bottom: 8px; font-size: 13px; }
.foot-nav a { color: #d9c58f; font-weight: 600; }
/* "Biz haqimizda" sahifasi */
.about-hero { margin-bottom: 16px; }
.about-hero .lead { margin-bottom: 22px; }
.facts { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; }
.fact {
  padding: 16px 12px;
  border-radius: 16px;
  border: 1px solid rgba(212, 175, 55, 0.25);
  background: rgba(3, 15, 36, 0.55);
  text-align: center;
}
.fact strong {
  display: block;
  font-family: Georgia, "Times New Roman", serif;
  font-size: clamp(22px, 3.6vw, 28px);
  color: var(--gold-light);
  line-height: 1.1;
  margin-bottom: 5px;
}
.fact span { display: block; color: #b9c9e6; font-size: 12px; line-height: 1.45; }
.about-section { margin-top: 16px; padding: clamp(22px, 4vw, 34px); }
.about-section h2 {
  margin: 0 0 12px;
  font-family: Georgia, "Times New Roman", serif;
  font-size: clamp(21px, 3.4vw, 27px);
  color: #fff6e2;
  line-height: 1.2;
}
.about-section p { margin: 0 0 12px; color: #c9d6ef; font-size: 15px; line-height: 1.7; }
.about-section p:last-child { margin-bottom: 0; }
.about-list { margin: 0; padding: 0; list-style: none; display: grid; gap: 10px; }
.about-list li {
  position: relative;
  padding: 12px 14px 12px 42px;
  border-radius: 13px;
  border: 1px solid rgba(212, 175, 55, 0.16);
  background: rgba(3, 15, 36, 0.45);
  color: #d6e1f6;
  font-size: 14.5px;
  line-height: 1.55;
}
.about-list li::before {
  content: "✓";
  position: absolute;
  left: 14px;
  top: 12px;
  color: var(--gold-light);
  font-weight: 800;
}
.about-two { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; margin-top: 16px; }
.about-two .about-section { margin-top: 0; }
.about-dl { margin: 0; border-top: 1px solid rgba(212, 175, 55, 0.24); }
.about-dl > div {
  display: flex;
  gap: 18px;
  justify-content: space-between;
  align-items: baseline;
  padding: 12px 4px;
  border-bottom: 1px solid rgba(212, 175, 55, 0.17);
}
.about-dl dt { color: var(--muted); font-size: 13px; flex: 0 0 auto; }
.about-dl dd { margin: 0; text-align: right; color: #fff8ea; font-size: 14.5px; overflow-wrap: anywhere; }
.about-dl a { color: var(--gold-light); text-decoration: none; }
.about-dl a:hover { text-decoration: underline; }
.about-actions { display: flex; flex-wrap: wrap; gap: 12px; margin-top: 22px; }
.btn-primary {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  height: 50px;
  padding: 0 24px;
  border-radius: 14px;
  color: #07162f;
  font-weight: 800;
  font-size: 15px;
  text-decoration: none;
  background: linear-gradient(135deg, #fbe9b4 0%, #e3bd62 48%, #c99732 100%);
  box-shadow: 0 10px 26px rgba(201, 151, 50, 0.28), inset 0 1px 0 rgba(255, 255, 255, 0.55);
  transition: transform 0.12s ease, filter 0.12s ease;
}
.btn-primary:hover { filter: brightness(1.05); transform: translateY(-1px); }
.about-actions .btn-ghost { height: 50px; }
@media (max-width: 720px) {
  .info-grid { grid-template-columns: 1fr; }
  .wrap { padding-top: 20px; }
  .topbar { margin-bottom: 6px; }
  .lang-switch a { min-width: 50px; height: 32px; padding: 0 10px; font-size: 11px; }
  .brand-logo img { width: 96px; height: 96px; }
  .brand-name { letter-spacing: 0.16em; }
  .brand-tag { letter-spacing: 0.22em; }
  .detail-row { flex-direction: column; gap: 3px; align-items: flex-start; }
  .detail-row dd { text-align: left; }
  .form-row { flex-direction: column; }
  button[type="submit"] { width: 100%; }
  .facts { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .about-two { grid-template-columns: 1fr; }
  .about-dl > div { flex-direction: column; gap: 3px; align-items: flex-start; }
  .about-dl dd { text-align: left; }
  .about-actions a { flex: 1 1 100%; }
}
@media (prefers-reduced-motion: reduce) {
  * { transition: none !important; animation: none !important; }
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


def _load_verify_js() -> bytes:
    try:
        return VERIFY_JS_PATH.read_bytes()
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
                "script-src 'self'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'",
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
