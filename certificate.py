# -*- coding: utf-8 -*-
"""Meros Bilim uchun sertifikat rasmini (PNG) generatsiya qiladi.

Sertifikat asosi — `assets/certificate_base.png` (Meros Bilim dizayni).
Ustiga o'quvchining ismi, sana, imzo, QR kod va sertifikat raqami qo'shiladi.
"""
from __future__ import annotations

import hashlib
import io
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

FONT_SCRIPT = FONT_DIR / "GreatVibes-Regular.ttf"
FONT_HAND = FONT_DIR / "Caveat-Variable.ttf"
FONT_SERIF_BOLD = FONT_DIR / "DejaVuSerif-Bold.ttf"
FONT_SANS_BOLD = FONT_DIR / "DejaVuSans-Bold.ttf"

# Sana — "SANA / DATE" yozuvi ostida, qo'lyozma ko'rinishida. Har bir sertifikat
# raqami uchun joylashuv biroz o'ngga yoki chapga suriladi, lekin chiziq va
# bezaklar ichida qoladi.
DATE_CENTER = (713.0, 948.0)
DATE_DX_RANGE = (-24.0, 24.0)
DATE_DY_RANGE = (-2.5, 2.5)
DATE_ANGLE_RANGE = (-3.0, 3.0)
DATE_SIZE_RANGE = (44, 48)
DATE_WEIGHT_RANGE = (560, 660)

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
    # Turli apostrof belgilarini oddiy ' ga keltiramiz (qo'lyozma shrift ularni chizadi).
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


def _name_uses_latin(name: str) -> bool:
    return all(ord(ch) < 0x250 for ch in name if ch.isalpha())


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
    angle: float = 0.0,
    alpha: int = 255,
) -> None:
    """Matnning ko'rinadigan ink qismini markazga joylashtiradi.

    `angle` — gradusda (musbat qiymat soat miliga teskari). Kichik burchak
    qo'lyozma satrini tabiiy ko'rsatadi.
    """
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    layer = Image.new("RGBA", (tw + 24, th + 24), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.text((12 - bbox[0], 12 - bbox[1]), text, font=font, fill=color + (alpha,))
    if angle:
        layer = layer.rotate(
            angle, resample=Image.Resampling.BICUBIC, expand=True
        )
    x = int(round(center[0] - layer.width / 2))
    y = int(round(center[1] - layer.height / 2))
    canvas.alpha_composite(layer, (x, y))


def _hand_font(size: int, weight: float) -> ImageFont.FreeTypeFont:
    """Caveat qo'lyozma shriftini kerakli qalinlikda qaytaradi."""
    font = ImageFont.truetype(str(FONT_HAND), int(size))
    try:
        font.set_variation_by_axes([float(weight)])
    except (AttributeError, OSError, TypeError, ValueError):
        pass
    return font


def _fit_hand_font(
    text: str, max_w: int, max_h: int, size: int, weight: float, minimum: int = 28
) -> tuple[ImageFont.FreeTypeFont, tuple[int, int, int, int]]:
    size = max(int(size), minimum)
    while True:
        font = _hand_font(size, weight)
        bbox = font.getbbox(text)
        fits = (bbox[2] - bbox[0]) <= max_w and (bbox[3] - bbox[1]) <= max_h
        if fits or size <= minimum:
            return font, bbox
        size -= 1


def _date_placement(cert_no: str) -> dict[str, float]:
    """Sertifikat raqamiga qarab sananing qo'lyozma joyini aniqlaydi.

    Bir xil sertifikat har doim bir xil ko'rinadi, turli sertifikatlarda esa
    sana biroz o'ngga yoki chapga suriladi, qiyshiqligi va qalinligi o'zgaradi.
    """
    key = (cert_no or "").strip().upper().encode("utf-8")
    digest = hashlib.sha256(key).digest()

    def unit(index: int) -> float:
        chunk = digest[index * 4 : index * 4 + 4]
        return int.from_bytes(chunk, "big") / 0xFFFFFFFF

    def between(index: int, bounds: tuple[float, float]) -> float:
        return bounds[0] + unit(index) * (bounds[1] - bounds[0])

    return {
        "dx": round(between(0, DATE_DX_RANGE), 2),
        "dy": round(between(1, DATE_DY_RANGE), 2),
        "angle": round(between(2, DATE_ANGLE_RANGE), 2),
        "size": int(round(between(3, DATE_SIZE_RANGE))),
        "weight": int(round(between(4, DATE_WEIGHT_RANGE))),
    }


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
    needed_fonts = (FONT_SCRIPT, FONT_HAND, FONT_SANS_BOLD, FONT_SERIF_BOLD)
    if not all(path.exists() for path in needed_fonts):
        raise FileNotFoundError("Sertifikat shriftlari topilmadi (assets/fonts).")

    name = _clean_name(name)
    cert_no = (cert_no or "").strip().upper()
    date_str = (date_str or "").strip() or "—"
    link = verify_link or verify_url(cert_no)

    canvas = Image.open(TEMPLATE_PATH).convert("RGBA")

    # 1) Ism-familiya — qo'lyozma shriftda, markazda.
    name_path = FONT_SCRIPT if _name_uses_latin(name) else FONT_SERIF_BOLD
    name_font, name_bbox = _fit_font(
        name_path, name, max_w=850, max_h=138, start=124, minimum=40
    )
    _draw_centered_text(canvas, name, name_font, name_bbox, NAVY, (987, 493))

    # 2) Sana — "SANA / DATE" yozuvi ostida, qo'lyozma shriftda.
    #    Har bir sertifikatda joy, burchak va qalinlik biroz farq qiladi.
    placement = _date_placement(cert_no)
    date_font, date_bbox = _fit_hand_font(
        date_str,
        max_w=232,
        max_h=42,
        size=int(placement["size"]),
        weight=placement["weight"],
    )
    date_center = (
        DATE_CENTER[0] + placement["dx"],
        DATE_CENTER[1] + placement["dy"],
    )
    _draw_centered_text(
        canvas,
        date_str,
        date_font,
        date_bbox,
        NAVY,
        date_center,
        angle=placement["angle"],
        alpha=246,
    )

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

    # 4) QR kod + sertifikat raqami kartasi (chap pastki qism).
    _draw_qr_card(canvas, cert_no, link)

    out = io.BytesIO()
    canvas.convert("RGB").save(out, format="PNG", optimize=True)
    return out.getvalue()
