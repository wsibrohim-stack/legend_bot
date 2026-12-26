# -*- coding: utf-8 -*-
"""Meros Bilim uchun sertifikat rasmini (PNG) generatsiya qiladi.

Sertifikat asosi — `assets/certificate_base.png` (Meros Bilim dizayni).
Ustiga o'quvchining ismi, sana, imzo, rasmiy muhr (pechat), QR kod va
sertifikat raqami qo'shiladi.
"""
from __future__ import annotations

import hashlib
import io
import math
import os
import re
from functools import lru_cache
from pathlib import Path
from urllib.parse import quote

import qrcode
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import config
from names import format_full_name

BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "assets"
FONT_DIR = ASSETS_DIR / "fonts"
TEMPLATE_PATH = ASSETS_DIR / "certificate_base.png"
SIGNATURE_PATH = ASSETS_DIR / "signature.png"

FONT_SERIF_BOLD = FONT_DIR / "DejaVuSerif-Bold.ttf"
FONT_SANS_BOLD = FONT_DIR / "DejaVuSans-Bold.ttf"

# Sana — "SANA / DATE" yozuvi ostida, asl serif uslubida (shrift va ko'rinish
# o'zgarmaydi). Har bir sertifikat raqami uchun joyi biroz o'ngga yoki chapga
# suriladi, lekin chiziq va bezaklar ichida qoladi.
DATE_CENTER = (713.0, 948.0)
DATE_DX_RANGE = (-24.0, 24.0)
DATE_DY_RANGE = (-2.0, 2.0)

# Rasmiy muhr (pechat) — imzo yonida, pastki o'ng tomonda, ko'k muhr bo'yog'ida.
SEAL_RADIUS = 80
SEAL_CENTER = (1380, 772)
SEAL_INK = (24, 58, 138)
SEAL_ANGLE_RANGE = (-8.0, 8.0)

NAVY = (13, 28, 60)
GOLD_DEEP = (126, 92, 26)
CARD_BG = (252, 250, 245)
CARD_BORDER = (218, 174, 87)
DEFAULT_BASE_URL = "https://legend-917-bot.onrender.com"


def _public_base_url() -> str:
    base = (
        os.getenv("PUBLIC_BASE_URL")
        or getattr(config, "PUBLIC_BASE_URL", "")
        or os.getenv("RENDER_EXTERNAL_URL")
        or DEFAULT_BASE_URL
    )
    return base.rstrip("/")


def verify_url(cert_no: str) -> str:
    """Sertifikatni tekshirish sahifasining to'liq havolasi."""
    return f"{_public_base_url()}/verify?code={quote(cert_no, safe='')}"


def _clean_name(name: str, max_len: int = 32) -> str:
    # Turli apostrof belgilarini oddiy ' ga keltiramiz (serif shrift ularni chizadi).
    text = (name or "").replace("‘", "'").replace("’", "'").replace("ʻ", "'").replace("ʼ", "'")
    text = re.sub(r"[^\w\s'.\-]", "", text, flags=re.UNICODE)
    text = re.sub(r"\s+", " ", text).strip(" .-")
    # Hurmat uchun ism-familiya bosh harflari doim katta yoziladi.
    text = format_full_name(text)
    if not text:
        return "O'quvchi"
    if len(text) > max_len:
        text = text[: max_len - 1].rstrip() + "…"
    return text


def _fit_font(
    path: Path, text: str, max_w: int, max_h: int, start: int, minimum: int, step: int = 2
) -> tuple[ImageFont.FreeTypeFont, tuple[int, int, int, int]]:
    """Matn ink bbox'i max_w x max_h ga sig'adigan eng katta shriftni topadi."""
    size = start
    while size > minimum:
        font = ImageFont.truetype(str(path), size)
        bbox = font.getbbox(text)
        if (bbox[2] - bbox[0]) <= max_w and (bbox[3] - bbox[1]) <= max_h:
            return font, bbox
        size -= step
    font = ImageFont.truetype(str(path), minimum)
    return font, font.getbbox(text)


def _draw_centered_text(
    canvas: Image.Image,
    text: str,
    font: ImageFont.FreeTypeFont,
    bbox: tuple[int, int, int, int],
    color: tuple[int, int, int],
    center: tuple[float, float],
    *,
    alpha: int = 255,
) -> None:
    """Matnning ko'rinadigan ink qismini markazga joylashtiradi."""
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    layer = Image.new("RGBA", (tw + 24, th + 24), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.text((12 - bbox[0], 12 - bbox[1]), text, font=font, fill=color + (alpha,))
    x = int(round(center[0] - layer.width / 2))
    y = int(round(center[1] - layer.height / 2))
    canvas.alpha_composite(layer, (x, y))


def _date_placement(cert_no: str) -> dict[str, float]:
    """Sertifikat raqamiga qarab sananing joyini aniqlaydi.

    Uslub (shrift, o'lcham, rang) o'zgarmaydi — faqat joyi biroz o'ngga
    yoki chapga suriladi. Bir xil sertifikat har doim bir xil ko'rinadi.
    """
    digest = hashlib.sha256(("date|" + (cert_no or "").strip().upper()).encode("utf-8")).digest()

    def unit(index: int) -> float:
        chunk = digest[index * 4 : index * 4 + 4]
        return int.from_bytes(chunk, "big") / 0xFFFFFFFF

    def between(index: int, bounds: tuple[float, float]) -> float:
        return bounds[0] + unit(index) * (bounds[1] - bounds[0])

    return {
        "dx": round(between(0, DATE_DX_RANGE), 2),
        "dy": round(between(1, DATE_DY_RANGE), 2),
    }


def _star_points(
    cx: float, cy: float, outer: float, inner: float, rotation: float = -90.0
) -> list[tuple[float, float]]:
    """Besh burchakli yulduz uchlari koordinatalari."""
    points = []
    for i in range(10):
        angle = math.radians(rotation + i * 36.0)
        radius = outer if i % 2 == 0 else inner
        points.append((cx + radius * math.cos(angle), cy + radius * math.sin(angle)))
    return points


def _draw_arc_text(
    layer: Image.Image,
    text: str,
    font: ImageFont.FreeTypeFont,
    center: tuple[float, float],
    radius: float,
    placement: str,
    fill: tuple[int, int, int, int],
    tracking: float = 0.0,
) -> None:
    """Matnni aylana yoyi bo'ylab chizadi (muhr yozuvlari uchun).

    `placement="top"` — harflar tepasi tashqariga qaragan (yuqori yoy);
    `placement="bottom"` — pastki yoyda o'qiladigan, harflar tepasi markazga.
    """
    widths = [font.getlength(ch) + tracking for ch in text]
    total = sum(widths) - (tracking if text else 0.0)
    cx, cy = center
    pad = 8
    cursor = -total / 2.0
    for ch, adv in zip(text, widths):
        char_w = adv - tracking
        offset = cursor + char_w / 2.0
        cursor += adv
        if not ch.strip():
            continue
        bbox = font.getbbox(ch)
        gw, gh = bbox[2] - bbox[0], bbox[3] - bbox[1]
        if gw <= 0 or gh <= 0:
            continue
        glyph = Image.new("RGBA", (gw + pad * 2, gh + pad * 2), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glyph)
        gd.text((pad - bbox[0], pad - bbox[1]), ch, font=font, fill=fill)
        deg = math.degrees(offset / radius)
        rad = math.radians(deg)
        px = cx + radius * math.sin(rad)
        if placement == "top":
            py = cy - radius * math.cos(rad)
            rotation = -deg
        else:
            py = cy + radius * math.cos(rad)
            rotation = deg
        glyph = glyph.rotate(rotation, resample=Image.Resampling.BICUBIC, expand=True)
        layer.alpha_composite(
            glyph,
            (int(round(px - glyph.width / 2)), int(round(py - glyph.height / 2))),
        )


@lru_cache(maxsize=64)
def _seal_layer(cert_no: str) -> Image.Image:
    """Meros Bilim rasmiy muhrini (pechat) tayyorlaydi.

    Muhr — ikki halqali, aylana yozuvli, markazda "MB" monogrammali ko'k
    muhr. Har bir sertifikat raqami uchun bir xil ko'rinadi, lekin biroz
    boshqa burchakka burilgan bo'ladi.
    """
    r = SEAL_RADIUS
    margin = 6
    size = 2 * (r + margin)
    c = size / 2.0
    layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    ink = SEAL_INK + (212,)

    # Tashqi va ichki halqalar
    draw.ellipse([c - r, c - r, c + r, c + r], outline=ink, width=5)
    draw.ellipse([c - r + 8, c - r + 8, c + r - 8, c + r - 8], outline=ink, width=2)
    inner_r = 47
    draw.ellipse(
        [c - inner_r, c - inner_r, c + inner_r, c + inner_r], outline=ink, width=2
    )

    # Aylana yozuvlar
    top_font = ImageFont.truetype(str(FONT_SERIF_BOLD), 20)
    bottom_font = ImageFont.truetype(str(FONT_SERIF_BOLD), 13)
    _draw_arc_text(
        layer, "MEROS BILIM", top_font, (c, c), radius=60.5,
        placement="top", fill=ink, tracking=1.6,
    )
    _draw_arc_text(
        layer, "RASMIY SERTIFIKAT", bottom_font, (c, c), radius=59.0,
        placement="bottom", fill=ink, tracking=0.8,
    )

    # Yon tomonlardagi yulduzchalar
    for sx in (c - 60.0, c + 60.0):
        draw.polygon(_star_points(sx, c, 6.5, 2.7), fill=ink)

    # Markaz: "MB" monogrammasi va kichik "TASDIQLANGAN" yozuvi
    mb_font = ImageFont.truetype(str(FONT_SERIF_BOLD), 40)
    mb_bbox = mb_font.getbbox("MB")
    _draw_centered_text(layer, "MB", mb_font, mb_bbox, SEAL_INK, (c, c - 7), alpha=212)
    small_font = ImageFont.truetype(str(FONT_SANS_BOLD), 8)
    small_text = "TASDIQLANGAN"
    sb = small_font.getbbox(small_text)
    _draw_centered_text(layer, small_text, small_font, sb, SEAL_INK, (c, c + 27), alpha=212)

    # Muhrning biroz qiyshiqligi — sertifikat raqamiga bog'liq
    digest = hashlib.sha256(("seal|" + (cert_no or "").strip().upper()).encode("utf-8")).digest()
    unit = int.from_bytes(digest[:4], "big") / 0xFFFFFFFF
    angle = round(SEAL_ANGLE_RANGE[0] + unit * (SEAL_ANGLE_RANGE[1] - SEAL_ANGLE_RANGE[0]), 2)
    if abs(angle) >= 0.05:
        layer = layer.rotate(angle, resample=Image.Resampling.BICUBIC)
    return layer


def _draw_seal(canvas: Image.Image, cert_no: str) -> None:
    """Rasmiy muhrni sertifikatga (imzo yoniga) bosadi."""
    seal = _seal_layer(cert_no)
    half = seal.width / 2
    canvas.alpha_composite(
        seal,
        (int(round(SEAL_CENTER[0] - half)), int(round(SEAL_CENTER[1] - half))),
    )


@lru_cache(maxsize=1)
def _signature_layer() -> Image.Image:
    """Imzo rasmidan oq fonni olib tashlab, tiniq RGBA qatlam qaytaradi."""
    if not SIGNATURE_PATH.exists():
        raise FileNotFoundError("Imzo rasmi topilmadi (assets/signature.png).")
    raw = Image.open(SIGNATURE_PATH).convert("RGB")
    w, h = raw.size
    # Pastdagi qora hoshiya va yuqoridagi mayda artefaktlarni kesib tashlaymiz.
    raw = raw.crop((0, 8, w, min(h, 104)))
    gray = raw.convert("L")

    def _alpha(p: int) -> int:
        if p >= 188:
            return 0
        return min(255, int((188 - p) * 255 / 150))

    alpha = gray.point(_alpha)
    bbox = alpha.getbbox()
    if bbox is None:
        raise ValueError("Imzo rasmi bo'sh.")
    pad = 2
    x0 = max(0, bbox[0] - pad)
    y0 = max(0, bbox[1] - pad)
    x1 = min(w, bbox[2] + pad)
    y1 = min(gray.height, bbox[3] + pad)
    alpha = alpha.crop((x0, y0, x1, y1))
    layer = Image.new("RGBA", alpha.size, (10, 22, 48, 0))
    layer.putalpha(alpha)
    return layer


def _qr_image(data: str) -> Image.Image:
    """QR kodni piksel aniq (nearest) module o'lchamida yasaydi."""
    qr = qrcode.QRCode(
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        border=2,
    )
    qr.add_data(data)
    qr.make(fit=True)
    matrix = qr.get_matrix()
    n = len(matrix)
    scale = max(3, 164 // n)
    size = n * scale
    img = Image.new("RGB", (size, size), "white")
    draw = ImageDraw.Draw(img)
    for r, row in enumerate(matrix):
        for c, value in enumerate(row):
            if value:
                draw.rectangle(
                    [c * scale, r * scale, (c + 1) * scale - 1, (r + 1) * scale - 1],
                    fill=(8, 16, 36),
                )
    return img


def _draw_qr_card(canvas: Image.Image, cert_no: str, link: str) -> None:
    card_x, card_y, card_w, card_h = 52, 746, 222, 234

    shadow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.rounded_rectangle(
        [card_x + 3, card_y + 5, card_x + card_w + 3, card_y + card_h + 5],
        radius=14,
        fill=(0, 0, 0, 130),
    )
    shadow = shadow.filter(ImageFilter.GaussianBlur(6))
    canvas.alpha_composite(shadow)

    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle(
        [card_x, card_y, card_x + card_w, card_y + card_h],
        radius=14,
        fill=CARD_BG + (255,),
        outline=CARD_BORDER + (255,),
        width=3,
    )

    q = _qr_image(link).convert("RGBA")
    qx = card_x + (card_w - q.width) // 2
    qy = card_y + 11
    canvas.alpha_composite(q, (qx, qy))

    label_font = ImageFont.truetype(str(FONT_SANS_BOLD), 12)
    label = "TASDIQLASH"
    lw = label_font.getlength(label)
    ly = qy + q.height + 6
    draw.text(
        (card_x + (card_w - lw) / 2, ly),
        label,
        font=label_font,
        fill=GOLD_DEEP + (255,),
    )

    code_font = ImageFont.truetype(str(FONT_SANS_BOLD), 12)
    while code_font.getlength(cert_no) > card_w - 18 and code_font.size > 8:
        code_font = ImageFont.truetype(str(FONT_SANS_BOLD), code_font.size - 1)
    cw = code_font.getlength(cert_no)
    cy = ly + 17
    draw.text(
        (card_x + (card_w - cw) / 2, cy),
        cert_no,
        font=code_font,
        fill=NAVY + (255,),
    )


def generate_certificate_png(
    name: str,
    subject: str,
    percent: int,
    correct: int,
    total: int,
    cert_no: str,
    date_str: str,
    verify_link: str | None = None,
) -> bytes:
    """Sertifikat rasmini PNG baytlari sifatida qaytaradi.

    `subject`, `percent`, `correct`, `total` — hozirgi dizaynda sertifikat
    yuzasida emas, veb-tekshiruv sahifasida ko'rsatiladi. Parametrlar API
    mosligi uchun saqlangan.
    """
    if not TEMPLATE_PATH.exists():
        raise FileNotFoundError("Sertifikat shabloni topilmadi (assets/certificate_base.png).")
    needed_fonts = (FONT_SANS_BOLD, FONT_SERIF_BOLD)
    if not all(path.exists() for path in needed_fonts):
        raise FileNotFoundError("Sertifikat shriftlari topilmadi (assets/fonts).")

    name = _clean_name(name)
    cert_no = (cert_no or "").strip().upper()
    date_str = (date_str or "").strip() or "—"
    link = verify_link or verify_url(cert_no)

    canvas = Image.open(TEMPLATE_PATH).convert("RGBA")

    # 1) Ism-familiya — aniq serif shriftda, markazda. Bosh harflar (A, M ...)
    #    yozuvda darhol ko'rinadigan katta harflar bo'lishi uchun shrift serif.
    name_font, name_bbox = _fit_font(
        FONT_SERIF_BOLD, name, max_w=850, max_h=120, start=112, minimum=40
    )
    _draw_centered_text(canvas, name, name_font, name_bbox, NAVY, (987, 493))

    # 2) Sana — "SANA / DATE" yozuvi ostida, asl serif uslubida.
    #    Uslub o'zgarmaydi; faqat joyi har sertifikatda biroz suriladi.
    placement = _date_placement(cert_no)
    date_font, date_bbox = _fit_font(
        FONT_SERIF_BOLD, date_str, max_w=250, max_h=34, start=23, minimum=14, step=1
    )
    date_center = (
        DATE_CENTER[0] + placement["dx"],
        DATE_CENTER[1] + placement["dy"],
    )
    _draw_centered_text(canvas, date_str, date_font, date_bbox, NAVY, date_center)

    # 3) Imzo — "IMZO / SIGNATURE" chizig'ining ustiga.
    sig = _signature_layer()
    max_w, max_h = 270, 104
    ratio = min(max_w / sig.width, max_h / sig.height)
    sig = sig.resize(
        (max(1, int(round(sig.width * ratio))), max(1, int(round(sig.height * ratio)))),
        Image.Resampling.LANCZOS,
    )
    sx = int(round(1242 - sig.width / 2))
    sy = 896 - sig.height
    canvas.alpha_composite(sig, (sx, sy))

    # 4) Rasmiy muhr (pechat) — imzo yonida, pastki o'ng tomonda.
    _draw_seal(canvas, cert_no)

    # 5) QR kod + sertifikat raqami kartasi (chap pastki qism).
    _draw_qr_card(canvas, cert_no, link)

    out = io.BytesIO()
    canvas.convert("RGB").save(out, format="PNG", optimize=True)
    return out.getvalue()
