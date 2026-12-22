# -*- coding: utf-8 -*-
"""Bilim Testi uchun sertifikat rasmini (PNG) generatsiya qiladi."""
from __future__ import annotations

import io
import re
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

BASE_DIR = Path(__file__).resolve().parent
FONT_DIR = BASE_DIR / "assets" / "fonts"

W, H = 1600, 1130
S = 2  # supersampling

GOLD = (245, 215, 146, 255)
GOLD_LIGHT = (255, 241, 201, 255)
GOLD_DEEP = (201, 152, 66, 255)
CREAM = (250, 247, 238, 255)
MUTED = (184, 196, 224, 255)
DARK = (4, 9, 24, 255)

FONT_SANS = FONT_DIR / "DejaVuSans.ttf"
FONT_SANS_BOLD = FONT_DIR / "DejaVuSans-Bold.ttf"
FONT_SERIF_BOLD = FONT_DIR / "DejaVuSerif-Bold.ttf"


def _sc(v: float) -> int:
    return int(round(v * S))


def _font(path: Path, size: float) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(path), _sc(size))


def _clean_name(name: str, max_len: int = 32) -> str:
    text = re.sub(r"[^\w\s'‘’ʻʼ.\-]", "", name or "", flags=re.UNICODE)
    text = re.sub(r"\s+", " ", text).strip(" .-")
    if not text:
        return "O'quvchi"
    if len(text) > max_len:
        text = text[: max_len - 1].rstrip() + "…"
    return text


def _background() -> Image.Image:
    cw, ch = W * S, H * S
    # vertikal gradient (kichik o'lchamda hisoblanadi)
    grad = Image.new("RGB", (1, H), (0, 0, 0))
    px = grad.load()
    top = (14, 31, 78)
    bottom = (4, 9, 24)
    for y in range(H):
        t = y / (H - 1)
        px[0, y] = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
    bg = grad.resize((cw, ch), Image.Resampling.BICUBIC)

    # markaziy iliq-ko'k yorug'lik (kichik o'lchamda blur qilinadi)
    sw, sh = W // 4, H // 4
    glow = Image.new("RGB", (sw, sh), (0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse(
        [int(sw * 0.14), int(sh * 0.02), int(sw * 0.86), int(sh * 0.82)],
        fill=(34, 66, 148),
    )
    gd.ellipse(
        [int(sw * 0.33), int(sh * 0.14), int(sw * 0.67), int(sh * 0.56)],
        fill=(128, 92, 34),
    )
    glow = glow.filter(ImageFilter.GaussianBlur(42))
    glow = glow.resize((cw, ch), Image.Resampling.BICUBIC)
    # ikki qatlam qo'shish yumshoqroq nur beradi
    bg = ImageChops.add(bg, glow)
    return bg.convert("RGBA")


def _star4(cx: float, cy: float, size: float, inner: float = 0.32) -> list[tuple[float, float]]:
    import math

    pts: list[tuple[float, float]] = []
    for i in range(8):
        ang = math.radians(i * 45 - 90)
        r = size if i % 2 == 0 else size * inner
        pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    return pts


def _measure(draw: ImageDraw.ImageDraw, text: str, font, tracking: float) -> float:
    return sum(draw.textlength(ch, font=font) for ch in text) + tracking * max(0, len(text) - 1)


def _tracked_mask(text: str, font, tracking: float, center_x: float, top_y: float) -> Image.Image:
    mask = Image.new("L", (W * S, H * S), 0)
    d = ImageDraw.Draw(mask)
    widths = [d.textlength(ch, font=font) for ch in text]
    total = sum(widths) + tracking * max(0, len(text) - 1)
    probe = Image.new("L", (10, 10), 0)
    pd = ImageDraw.Draw(probe)
    bb = pd.textbbox((0, 0), text, font=font)
    x = center_x * S - total / 2
    y = top_y * S - bb[1]
    for ch, w in zip(text, widths):
        d.text((x, y), ch, font=font, fill=255)
        x += w + tracking
    return mask


def _paste_gradient_text(
    base: Image.Image,
    text: str,
    font,
    tracking: float,
    center_x: float,
    top_y: float,
    shadow_alpha: int = 150,
    glow_alpha: int = 0,
) -> None:
    mask = _tracked_mask(text, font, tracking, center_x, top_y)

    if glow_alpha:
        g = mask.filter(ImageFilter.GaussianBlur(_sc(12)))
        glow = Image.new("RGBA", base.size, (0, 0, 0, 0))
        glow.paste((255, 196, 96, 255), (0, 0), g.point(lambda v: int(v * glow_alpha / 255)))
        base.alpha_composite(glow)

    if shadow_alpha:
        sh = Image.new("RGBA", base.size, (0, 0, 0, 0))
        sh.paste((0, 0, 0, 255), (0, _sc(5)), mask.point(lambda v: int(v * shadow_alpha / 255)))
        sh = sh.filter(ImageFilter.GaussianBlur(_sc(5)))
        base.alpha_composite(sh)

    # oltin gradient
    grad = Image.new("RGB", (1, H * S), (0, 0, 0))
    gp = grad.load()
    a = (255, 241, 190)
    b = (246, 207, 118)
    c = (199, 146, 62)
    n = H * S
    for yy in range(n):
        t = yy / (n - 1)
        if t < 0.5:
            k = t * 2
            col = tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))
        else:
            k = (t - 0.5) * 2
            col = tuple(int(b[i] + (c[i] - b[i]) * k) for i in range(3))
        gp[0, yy] = col
    grad = grad.resize((W * S, H * S), Image.Resampling.BILINEAR)
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    layer.paste(grad, (0, 0), mask)
    base.alpha_composite(layer)


def _draw_plain_centered(
    draw: ImageDraw.ImageDraw,
    text: str,
    font,
    fill: tuple[int, int, int, int],
    center_x: float,
    top_y: float,
    tracking: float = 0.0,
    shadow: bool = True,
) -> None:
    widths = [draw.textlength(ch, font=font) for ch in text]
    total = sum(widths) + tracking * max(0, len(text) - 1)
    probe = Image.new("L", (10, 10), 0)
    bb = draw.textbbox((0, 0), text, font=font)
    x = center_x * S - total / 2
    y = top_y * S - bb[1]
    if shadow:
        sh_x = x + _sc(1.5)
        sh_y = y + _sc(3)
        for ch, w in zip(text, widths):
            draw.text((sh_x, sh_y), ch, font=font, fill=(0, 0, 0, 120))
            sh_x += w + tracking
    for ch, w in zip(text, widths):
        draw.text((x, y), ch, font=font, fill=fill)
        x += w + tracking


def _draw_ornament(draw: ImageDraw.ImageDraw, cx: float, cy: float, half_len: float) -> None:
    y = _sc(cy)
    gap = _sc(22)
    left = _sc(cx - half_len)
    right = _sc(cx + half_len)
    line_col = (232, 193, 116, 170)
    draw.line([(left, y), (_sc(cx) - gap, y)], fill=line_col, width=max(1, _sc(1.6)))
    draw.line([(_sc(cx) + gap, y), (right, y)], fill=line_col, width=max(1, _sc(1.6)))
    r = _sc(8)
    draw.polygon(
        [(_sc(cx), y - r), (_sc(cx) + r, y), (_sc(cx), y + r), (_sc(cx) - r, y)],
        fill=GOLD,
    )
    for dx in (-half_len, half_len):
        rr = _sc(3.5)
        draw.polygon(
            [
                (_sc(cx + dx), y - rr),
                (_sc(cx + dx) + rr, y),
                (_sc(cx + dx), y + rr),
                (_sc(cx + dx) - rr, y),
            ],
            fill=(232, 193, 116, 210),
        )


def _draw_book_emblem(draw: ImageDraw.ImageDraw, cx: float, top_y: float) -> None:
    # kichik yulduzcha
    star_cx, star_cy = _sc(cx), _sc(top_y + 12)
    r = _sc(13)
    draw.polygon(_star4(star_cx, star_cy, r, 0.30), fill=GOLD_LIGHT)
    # ochiq kitob
    bx = cx
    by = top_y + 34
    lw = max(1, _sc(2.6))
    draw.line(
        [(_sc(bx), _sc(by + 6)), (_sc(bx), _sc(by + 30))],
        fill=GOLD,
        width=lw,
    )
    # chap varaq
    draw.line(
        [
            (_sc(bx), _sc(by + 6)),
            (_sc(bx - 20), _sc(by + 2)),
            (_sc(bx - 42), _sc(by + 10)),
            (_sc(bx - 42), _sc(by + 32)),
            (_sc(bx - 20), _sc(by + 26)),
            (_sc(bx), _sc(by + 30)),
        ],
        fill=GOLD,
        width=lw,
        joint="curve",
    )
    # o'ng varaq
    draw.line(
        [
            (_sc(bx), _sc(by + 6)),
            (_sc(bx + 20), _sc(by + 2)),
            (_sc(bx + 42), _sc(by + 10)),
            (_sc(bx + 42), _sc(by + 32)),
            (_sc(bx + 20), _sc(by + 26)),
            (_sc(bx), _sc(by + 30)),
        ],
        fill=GOLD,
        width=lw,
        joint="curve",
    )


def generate_certificate_png(
    name: str,
    subject: str,
    percent: int,
    correct: int,
    total: int,
    cert_no: str,
    date_str: str,
) -> bytes:
    """Sertifikat rasmini PNG baytlari sifatida qaytaradi."""
    if not all(p.exists() for p in (FONT_SANS, FONT_SANS_BOLD, FONT_SERIF_BOLD)):
        raise FileNotFoundError("Sertifikat shriftlari topilmadi (assets/fonts).")

    name = _clean_name(name)
    percent = max(0, min(100, int(percent)))

    canvas = _background()
    cw, ch = canvas.size  # W*S, H*S
    cx = W / 2

    # ---------- Fon bezaklari ----------
    deco = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    dd = ImageDraw.Draw(deco)

    # nozik doiralar
    for rr, alpha, width in [(330, 16, 1.5), (430, 12, 1.2)]:
        box = [_sc(1500 - rr), _sc(90 - rr), _sc(1500 + rr), _sc(90 + rr)]
        dd.ellipse(box, outline=(127, 168, 255, alpha), width=max(1, _sc(width)))
        box2 = [_sc(100 - rr), _sc(1040 - rr), _sc(100 + rr), _sc(1040 + rr)]
        dd.ellipse(box2, outline=(127, 168, 255, alpha), width=max(1, _sc(width)))

    # yulduzchalar
    for sx, sy, size, alpha in [
        (180, 170, 11, 95),
        (1420, 190, 9, 85),
        (170, 930, 8, 70),
        (1400, 985, 12, 85),
        (300, 120, 5, 70),
        (1310, 110, 6, 75),
        (120, 560, 6, 55),
        (1485, 540, 7, 60),
    ]:
        dd.polygon(_star4(_sc(sx), _sc(sy), _sc(size), 0.30), fill=(250, 222, 156, alpha))
        dd.ellipse(
            [_sc(sx - 1.8), _sc(sy - 1.8), _sc(sx + 1.8), _sc(sy + 1.8)],
            fill=(255, 246, 214, min(255, alpha + 70)),
        )

    # tashqi va ichki ramkalar
    dd.rounded_rectangle(
        [_sc(48), _sc(48), _sc(W - 48), _sc(H - 48)],
        radius=_sc(26),
        outline=(245, 210, 132, 235),
        width=_sc(3.2),
    )
    dd.rounded_rectangle(
        [_sc(63), _sc(63), _sc(W - 63), _sc(H - 63)],
        radius=_sc(18),
        outline=(245, 210, 132, 90),
        width=max(1, _sc(1.3)),
    )

    # burchaklardagi rombsimon bezaklar
    for ox, oy in [(63, 63), (W - 63, 63), (63, H - 63), (W - 63, H - 63)]:
        dd.polygon(
            [
                (_sc(ox), _sc(oy - 10)),
                (_sc(ox + 7), _sc(oy)),
                (_sc(ox), _sc(oy + 10)),
                (_sc(ox - 7), _sc(oy)),
            ],
            fill=(255, 232, 170, 245),
        )
        dd.polygon(
            [
                (_sc(ox), _sc(oy - 4)),
                (_sc(ox + 3), _sc(oy)),
                (_sc(ox), _sc(oy + 4)),
                (_sc(ox - 3), _sc(oy)),
            ],
            fill=DARK,
        )

    # yuqori va pastki markazdagi kichik romb
    for cy0 in (48, H - 48):
        dd.polygon(
            [
                (_sc(cx), _sc(cy0 - 12)),
                (_sc(cx + 8), _sc(cy0)),
                (_sc(cx), _sc(cy0 + 12)),
                (_sc(cx - 8), _sc(cy0)),
            ],
            fill=(250, 222, 156, 240),
        )

    canvas.alpha_composite(deco)
    del deco

    # ---------- Matnlar ----------
    title_font = _font(FONT_SERIF_BOLD, 128)
    _paste_gradient_text(
        canvas,
        "SERTIFIKAT",
        title_font,
        tracking=_sc(22),
        center_x=cx,
        top_y=242,
        shadow_alpha=160,
        glow_alpha=85,
    )

    texts = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    td = ImageDraw.Draw(texts)

    # emblem (kitob + yulduz)
    _draw_book_emblem(td, cx, 112)

    # BILIM TESTI
    font_brand = _font(FONT_SANS_BOLD, 24)
    _draw_plain_centered(
        td,
        "BILIM TESTI",
        font_brand,
        GOLD_LIGHT,
        cx,
        188,
        tracking=_sc(9),
        shadow=False,
    )

    # "Ushbu sertifikat"
    font_small = _font(FONT_SANS, 25)
    _draw_plain_centered(
        td,
        "Ushbu sertifikat",
        font_small,
        MUTED,
        cx,
        430,
        tracking=_sc(1.6),
        shadow=False,
    )

    # bezak chizig'i
    _draw_ornament(td, cx, 392, 250)

    # Ism — sig'guncha shrift kichrayadi
    name_font = _font(FONT_SANS_BOLD, 88)
    probe_draw = ImageDraw.Draw(Image.new("L", (10, 10), 0))
    for size in range(88, 43, -2):
        candidate = _font(FONT_SANS_BOLD, size)
        if _measure(probe_draw, name, candidate, 0) <= _sc(1240):
            name_font = candidate
            break
    else:
        name_font = _font(FONT_SANS_BOLD, 44)

    # Ism soyasi va matni
    _draw_plain_centered(td, name, name_font, (0, 0, 0, 150), cx, 484 + 3, shadow=False)
    _draw_plain_centered(td, name, name_font, CREAM, cx, 484, shadow=False)

    # kichik ajratuvchi chiziq
    line_y = 612
    td.line(
        [(_sc(cx - 75), _sc(line_y)), (_sc(cx + 75), _sc(line_y))],
        fill=(232, 193, 116, 150),
        width=max(1, _sc(1.5)),
    )
    td.polygon(
        [
            (_sc(cx), _sc(line_y - 6)),
            (_sc(cx + 6), _sc(line_y)),
            (_sc(cx), _sc(line_y + 6)),
            (_sc(cx - 6), _sc(line_y)),
        ],
        fill=GOLD,
    )

    # Tavsif matni
    desc1 = f"{subject} fanidan testni {percent}% natija bilan"
    desc2 = "yakunlaganligi uchun taqdim etiladi."
    desc_font = _font(FONT_SANS, 29)
    # uzun fan nomi uchun sig'ish tekshiruvi
    while _measure(probe_draw, desc1, desc_font, 0) > _sc(1280) and desc_font.size > _sc(20):
        desc_font = _font(FONT_SANS, desc_font.size / S - 1)
    _draw_plain_centered(td, desc1, desc_font, CREAM, cx, 664, tracking=_sc(0.4))
    _draw_plain_centered(td, desc2, desc_font, CREAM, cx, 708, tracking=_sc(0.4))

    # ---------- Pastki qism: sana, muhr, raqam ----------
    # sana (chap)
    font_label = _font(FONT_SANS_BOLD, 15)
    font_value = _font(FONT_SANS_BOLD, 28)
    _draw_plain_centered(td, "SANA", font_label, GOLD, 245, 902, tracking=_sc(4.2), shadow=False)
    _draw_plain_centered(td, date_str, font_value, CREAM, 245, 936, tracking=_sc(1.2))
    td.line(
        [(_sc(145), _sc(898)), (_sc(345), _sc(898))],
        fill=(232, 193, 116, 150),
        width=max(1, _sc(1.4)),
    )

    # sertifikat raqami (o'ng)
    _draw_plain_centered(
        td, "SERTIFIKAT RAQAMI", font_label, GOLD, 1355, 902, tracking=_sc(3.2), shadow=False
    )
    num_font = _font(FONT_SANS_BOLD, 26)
    while _measure(probe_draw, cert_no, num_font, _sc(0.6)) > _sc(290) and num_font.size > _sc(15):
        num_font = _font(FONT_SANS_BOLD, num_font.size / S - 1)
    _draw_plain_centered(td, cert_no, num_font, CREAM, 1355, 937, tracking=_sc(0.6))
    td.line(
        [(_sc(1205), _sc(898)), (_sc(1505), _sc(898))],
        fill=(232, 193, 116, 150),
        width=max(1, _sc(1.4)),
    )

    # markaziy muhr
    seal_cx, seal_cy = cx, 924
    for rr, width, col in [
        (96, 2.6, (245, 210, 132, 235)),
        (86, 1.3, (245, 210, 132, 130)),
        (78, 1.1, (245, 210, 132, 90)),
    ]:
        td.ellipse(
            [
                _sc(seal_cx - rr),
                _sc(seal_cy - rr),
                _sc(seal_cx + rr),
                _sc(seal_cy + rr),
            ],
            outline=col,
            width=max(1, _sc(width)),
        )
    # muhr ichidagi kichik yulduzchalar
    for ang in (-90, 0, 90, 180):
        import math

        rad = math.radians(ang)
        px = seal_cx + 64 * math.cos(rad)
        py = seal_cy + 64 * math.sin(rad)
        td.polygon(_star4(_sc(px), _sc(py), _sc(4.2), 0.30), fill=GOLD_LIGHT)

    percent_font = _font(FONT_SERIF_BOLD, 50)
    _draw_plain_centered(
        td, f"{percent}%", percent_font, GOLD_LIGHT, seal_cx, seal_cy - 38, shadow=False
    )
    font_seal = _font(FONT_SANS_BOLD, 13)
    _draw_plain_centered(
        td, "NATIJA", font_seal, GOLD, seal_cx, seal_cy + 30, tracking=_sc(3.4), shadow=False
    )
    font_score = _font(FONT_SANS, 14)
    _draw_plain_centered(
        td,
        f"{correct} / {total} to'g'ri javob",
        font_score,
        MUTED,
        seal_cx,
        1038,
        tracking=_sc(0.4),
        shadow=False,
    )

    canvas.alpha_composite(texts)
    del texts

    final = canvas.convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    final.save(buf, format="PNG", optimize=True)
    return buf.getvalue()
