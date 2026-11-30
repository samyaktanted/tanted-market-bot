"""A nicer 'premium' slide template: vertical gradient background, a soft accent
glow, a kicker chip, rounded content cards, and a footer with page numbers.

Built on top of render.py's font helpers so it shares the brand fonts."""
import os
from typing import List, Optional, Tuple

from PIL import Image, ImageDraw, ImageFilter

import config
import icons
import render

W, H, MARGIN = render.W, render.H, render.MARGIN
font = render.font
_wrap = render._wrap

_LOGO_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                          "assets", "logo.png")
_logo_cache = {}


def _logo_badge(size: int) -> Optional[Image.Image]:
    """Return the brand logo as a rounded-square RGBA badge, or None if missing."""
    if size in _logo_cache:
        return _logo_cache[size]
    if not os.path.exists(_LOGO_PATH):
        _logo_cache[size] = None
        return None
    im = Image.open(_LOGO_PATH).convert("RGBA").resize((size, size), Image.LANCZOS)
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, size, size],
                                           radius=int(size * 0.18), fill=255)
    im.putalpha(mask)
    _logo_cache[size] = im
    return im

# Palette derived from config, with a couple of template-only shades.
GRAD_TOP = config.COLOR_BG          # navy
GRAD_BOTTOM = "#07152A"             # darker navy for the gradient bottom
CARD_FILL = "#12324F"              # slightly lighter card surface
CARD_FILL_ALT = "#173A5C"


def _hex(h: str) -> Tuple[int, int, int]:
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _lerp(a: int, b: int, t: float) -> int:
    return int(a + (b - a) * t)


def canvas(page: int = 0, total: int = 0) -> Tuple[Image.Image, ImageDraw.ImageDraw]:
    top, bot = _hex(GRAD_TOP), _hex(GRAD_BOTTOM)
    img = Image.new("RGB", (W, H), GRAD_TOP)
    draw = ImageDraw.Draw(img)
    # Vertical gradient (one line per row — fast).
    for y in range(H):
        t = y / (H - 1)
        draw.line([(0, y), (W, y)],
                  fill=(_lerp(top[0], bot[0], t),
                        _lerp(top[1], bot[1], t),
                        _lerp(top[2], bot[2], t)))
    # Soft accent glow, top-right: draw a gold disc on an overlay, blur it into a
    # soft radial glow, then composite. Blurring is what makes it read as a glow
    # rather than a flat blob.
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    ac = _hex(config.COLOR_ACCENT)
    od.ellipse([W - 340, -220, W + 180, 300], fill=(ac[0], ac[1], ac[2], 120))
    overlay = overlay.filter(ImageFilter.GaussianBlur(110))
    img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    draw = ImageDraw.Draw(img)
    _chrome(img, draw, page, total)
    return img, draw


def _chrome(img: Image.Image, draw: ImageDraw.ImageDraw, page: int, total: int) -> None:
    """Top accent bar + footer (logo, handle, page number)."""
    # Top accent bar.
    draw.rectangle([0, 0, W, 12], fill=config.COLOR_ACCENT)

    # Footer: divider + small logo + handle (left) + page number (right).
    fy = H - 96
    draw.line([(MARGIN, fy), (W - MARGIN, fy)], fill="#24466B", width=2)
    handle_x = MARGIN
    badge = _logo_badge(52)
    if badge is not None:
        img.paste(badge, (MARGIN, fy + 18), badge)
        handle_x = MARGIN + 68
    draw.text((handle_x, fy + 28), config.BRAND_HANDLE, font=font(28, True),
              fill=config.COLOR_MUTED)
    if total:
        pg = f"{page}/{total}"
        draw.text((W - MARGIN - draw.textlength(pg, font=font(30, True)), fy + 28),
                  pg, font=font(30, True), fill=config.COLOR_MUTED)


# ---------------------------------------------------------------------------
# Photo layer (Pexels). One topic query per post (set by posts.build via
# set_topic); each slide picks a different result for that topic. Every helper
# is a no-op when there's no key / no photo, so slides fall back to the
# gradient-only look.
# ---------------------------------------------------------------------------
_TOPIC = {"query": None}
FOOTER_TOP = H - 96


def set_topic(query: Optional[str]) -> None:
    _TOPIC["query"] = query


def _photo(size: Tuple[int, int], pick: int = 0,
           query: Optional[str] = None) -> Optional[Image.Image]:
    q = query or _TOPIC["query"]
    if not q or not config.PEXELS_API_KEY:
        return None
    import stock
    w, h = size
    path = stock.get_photo(q, "portrait" if h >= w else "landscape", pick=pick)
    if not path:
        return None
    try:
        im = Image.open(path).convert("RGB")
        scale = max(w / im.width, h / im.height)
        im = im.resize((int(im.width * scale) + 1, int(im.height * scale) + 1),
                       Image.LANCZOS)
        l, t = (im.width - w) // 2, (im.height - h) // 2
        return im.crop((l, t, l + w, t + h))
    except Exception:
        return None


def _tint(im: Image.Image, alpha: int = 60) -> Image.Image:
    """Light navy wash so photos sit inside the brand palette."""
    wash = Image.new("RGB", im.size, _hex(GRAD_TOP))
    return Image.blend(im, wash, alpha / 255)


def photo_panel(img: Image.Image, box: Tuple[int, int, int, int], pick: int = 0,
                query: Optional[str] = None, radius: int = 32) -> bool:
    """Rounded photo with a thin gold frame. Returns True if drawn."""
    x0, y0, x1, y1 = box
    ph = _photo((x1 - x0, y1 - y0), pick, query)
    if ph is None:
        return False
    ph = _tint(ph, 45)
    mask = Image.new("L", ph.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, ph.width, ph.height],
                                           radius=radius, fill=255)
    img.paste(ph, (x0, y0), mask)
    ImageDraw.Draw(img).rounded_rectangle(box, radius=radius,
                                          outline=config.COLOR_ACCENT, width=3)
    return True


def photo_circle(img: Image.Image, cx: int, cy: int, r: int, pick: int = 0,
                 query: Optional[str] = None) -> bool:
    ph = _photo((2 * r, 2 * r), pick, query)
    if ph is None:
        return False
    ph = _tint(ph, 35)
    mask = Image.new("L", ph.size, 0)
    ImageDraw.Draw(mask).ellipse([0, 0, 2 * r, 2 * r], fill=255)
    img.paste(ph, (cx - r, cy - r), mask)
    d = ImageDraw.Draw(img)
    d.ellipse([cx - r - 6, cy - r - 6, cx + r + 6, cy + r + 6],
              outline=config.COLOR_ACCENT, width=4)
    return True


def fill_space(img: Image.Image, y_top: int, pick: int, min_h: int = 190) -> None:
    """Fill leftover space under a slide's content with a photo panel."""
    y0, y1 = y_top + 34, FOOTER_TOP - 34
    if y1 - y0 >= min_h:
        photo_panel(img, (MARGIN, y0, W - MARGIN, min(y1, y0 + 520)), pick=pick)


def title_photo(img: Image.Image, draw: ImageDraw.ImageDraw, title: str,
                size: int, y: int, pick: int) -> None:
    """Small circular photo top-right, only when the title leaves room for it."""
    if draw.textlength(title, font=font(size, True)) < W - 2 * MARGIN - 230:
        photo_circle(img, W - MARGIN - 85, y + size // 2 + 10, 85, pick=pick)


def _photo_cover_bg(img: Image.Image) -> bool:
    """Full-bleed topic photo with a navy fade, Canva-style hero cover."""
    ph = _photo((W, H), pick=0)
    if ph is None:
        return False
    fade = Image.new("L", (1, H))
    for y in range(H):
        t = y / (H - 1)
        # light at the top so the photo reads, solid navy behind the text block
        a = 70 if t < 0.25 else int(70 + 185 * min(1.0, (t - 0.25) / 0.33))
        fade.putpixel((0, y), a)
    fade = fade.resize((W, H))
    navy = Image.new("RGB", (W, H), _hex(GRAD_BOTTOM))
    img.paste(Image.composite(navy, ph, fade), (0, 0))
    return True


def chip(draw: ImageDraw.ImageDraw, x: int, y: int, text: str) -> int:
    """Rounded accent chip with dark text. Returns its bottom y."""
    f = font(34, True)
    tw = draw.textlength(text, font=f)
    pad_x, pad_y, h = 28, 16, 62
    draw.rounded_rectangle([x, y, x + tw + pad_x * 2, y + h], radius=h // 2,
                           fill=config.COLOR_ACCENT)
    draw.text((x + pad_x, y + pad_y), text, font=f, fill=GRAD_TOP)
    return y + h


def card(draw: ImageDraw.ImageDraw, x: int, y: int, w: int, title: str, body: str,
         fill: str = CARD_FILL, icon: Optional[str] = None) -> int:
    """Rounded card with a title, wrapped body, and either an accent side-bar or
    a circular icon badge on the left. Returns the bottom y for stacking."""
    inner_x = (x + 128) if icon else (x + 46)
    inner_w = w - (inner_x - x) - 40
    tf, bf = font(40, True), font(34)
    body_lines = _wrap(draw, body, bf, inner_w) if body else []
    title_h = 54 if title else 0
    body_h = len(body_lines) * 46
    pad = 34
    h = max(pad + title_h + (14 if title and body_lines else 0) + body_h + pad,
            (108 if icon else 0))

    draw.rounded_rectangle([x, y, x + w, y + h], radius=28, fill=fill)
    if icon:
        bcx, bcy, R = x + 66, y + h // 2, 40
        draw.ellipse([bcx - R, bcy - R, bcx + R, bcy + R], fill=GRAD_TOP)
        draw.ellipse([bcx - R, bcy - R, bcx + R, bcy + R], outline=config.COLOR_ACCENT,
                     width=3)
        icons.draw(draw, icon, bcx, bcy, R * 0.55, config.COLOR_ACCENT)
    else:
        draw.rounded_rectangle([x + 18, y + 22, x + 30, y + h - 22], radius=6,
                               fill=config.COLOR_ACCENT)
    cy = y + pad
    if title:
        draw.text((inner_x, cy), title, font=tf, fill=config.COLOR_TEXT)
        cy += title_h + (14 if body_lines else 0)
    for ln in body_lines:
        draw.text((inner_x, cy), ln, font=bf, fill=config.COLOR_MUTED)
        cy += 46
    return y + h


def cover(kicker: str, title_lines: List[str], subtitle: str,
          total: int, hero: Optional[str] = None) -> Image.Image:
    img, draw = canvas(page=1, total=total)
    if _photo_cover_bg(img):
        return _photo_cover(img, kicker, title_lines, subtitle, total, hero)
    # Brand logo badge, top-right.
    logo = _logo_badge(150)
    if logo is not None:
        img.paste(logo, (W - MARGIN - 150, 150), logo)
    y = 220
    y = chip(draw, MARGIN, y, kicker) + 70
    ts = _title_size(draw, title_lines)
    for line in title_lines:
        draw.text((MARGIN, y), line, font=font(ts, True), fill=config.COLOR_TEXT)
        y += int(ts * 1.17)
    if subtitle:
        y += 24
        for ln in _wrap(draw, subtitle, font(44), W - 2 * MARGIN):
            draw.text((MARGIN, y), ln, font=font(44), fill=config.COLOR_MUTED)
            y += 60
    # Hero graphic centred in the lower area.
    if hero:
        hcx, hcy, R = W // 2, 1000, 170
        draw.ellipse([hcx - R, hcy - R, hcx + R, hcy + R], fill=CARD_FILL)
        draw.ellipse([hcx - R, hcy - R, hcx + R, hcy + R], outline=config.COLOR_ACCENT,
                     width=4)
        icons.draw(draw, hero, hcx, hcy, R * 0.52, config.COLOR_ACCENT)
    return img


def _title_size(draw, lines, size=92, min_size=60) -> int:
    """Largest headline size (<= size) at which every line fits the width."""
    while size > min_size and any(
            draw.textlength(ln, font=font(size, True)) > W - 2 * MARGIN for ln in lines):
        size -= 4
    return size


def _photo_cover(img: Image.Image, kicker: str, title_lines: List[str],
                 subtitle: str, total: int, hero: Optional[str]) -> Image.Image:
    """Hero cover: full-bleed photo on top, hook text on the navy fade below."""
    draw = ImageDraw.Draw(img)
    _chrome(img, draw, 1, total)
    logo = _logo_badge(120)
    if logo is not None:
        img.paste(logo, (W - MARGIN - 120, 60), logo)
    sub_lines = _wrap(draw, subtitle, font(42), W - 2 * MARGIN) if subtitle else []
    ts = _title_size(draw, title_lines)
    lh = int(ts * 1.17)
    block = 62 + 40 + len(title_lines) * lh + (20 + len(sub_lines) * 58)
    y = max(560, FOOTER_TOP - 110 - block)
    y = chip(draw, MARGIN, y, kicker) + 40
    for line in title_lines:
        draw.text((MARGIN, y), line, font=font(ts, True), fill=config.COLOR_TEXT)
        y += lh
    y += 20
    for ln in sub_lines:
        draw.text((MARGIN, y), ln, font=font(42), fill=config.COLOR_MUTED)
        y += 58
    # Swipe cue, bottom-right above the footer.
    cue, cf = "Swipe", font(32, True)
    cw = draw.textlength(cue, font=cf)
    cx0, cy0 = W - MARGIN - cw - 104, FOOTER_TOP - 84
    draw.rounded_rectangle([cx0, cy0, W - MARGIN, cy0 + 58], radius=29,
                           fill=config.COLOR_ACCENT)
    draw.text((cx0 + 28, cy0 + 9), cue, font=cf, fill=GRAD_TOP)
    # Drawn arrow (Poppins has no → glyph).
    ax, ay = cx0 + 28 + cw + 16, cy0 + 29
    draw.line([(ax, ay), (ax + 30, ay)], fill=GRAD_TOP, width=5)
    draw.polygon([(ax + 22, ay - 11), (ax + 36, ay), (ax + 22, ay + 11)], fill=GRAD_TOP)
    return img


def section(title: str, cards: list, page: int, total: int) -> Image.Image:
    """A titled slide with a stack of cards. Each card is (title, body) or
    (title, body, icon_name)."""
    img, draw = canvas(page=page, total=total)
    title_photo(img, draw, title, 60, 150, pick=page)
    draw.text((MARGIN, 150), title, font=font(60, True), fill=config.COLOR_TEXT)
    y = 300
    alt = False
    for c in cards:
        c_title, c_body = c[0], c[1]
        c_icon = c[2] if len(c) > 2 else None
        y = card(draw, MARGIN, y, W - 2 * MARGIN, c_title, c_body,
                 fill=CARD_FILL_ALT if alt else CARD_FILL, icon=c_icon) + 26
        alt = not alt
    fill_space(img, y, pick=page + 7)
    return img


def text_block(kicker: str, title: str, body: str, page: int, total: int,
               body_size: int = 46) -> Image.Image:
    img, draw = canvas(page=page, total=total)
    y = 170
    if kicker:
        y = chip(draw, MARGIN, y, kicker) + 50
    for ln in _wrap(draw, title, font(60, True), W - 2 * MARGIN):
        draw.text((MARGIN, y), ln, font=font(60, True), fill=config.COLOR_TEXT)
        y += 78
    y += 30
    for ln in _wrap(draw, body, font(body_size), W - 2 * MARGIN):
        draw.text((MARGIN, y), ln, font=font(body_size), fill=config.COLOR_MUTED)
        y += int(body_size * 1.4)
    fill_space(img, y, pick=page)
    return img


def rows(title: str, quotes, page: int, total: int) -> Image.Image:
    """A market-data slide: name + value (left) and % change (right, coloured)."""
    img, draw = canvas(page=page, total=total)
    draw.text((MARGIN, 150), title, font=font(58, True), fill=config.COLOR_TEXT)
    y = 320
    for q in quotes:
        color = config.COLOR_UP if q.is_up else config.COLOR_DOWN
        draw.text((MARGIN, y), q.name, font=font(44, True), fill=config.COLOR_TEXT)
        draw.text((MARGIN, y + 56), f"{q.last:,.2f}", font=font(32),
                  fill=config.COLOR_MUTED)
        pct = f"{q.change_pct:+.2f}%"
        pf = font(52, True)
        px = W - MARGIN - draw.textlength(pct, font=pf)
        draw.text((px, y + 14), pct, font=pf, fill=color)
        # up/down triangle to the left of the percentage
        ax, ay, s = px - 46, y + 42, 16
        if q.is_up:
            draw.polygon([(ax, ay + s), (ax + 2 * s, ay + s), (ax + s, ay - s)], fill=color)
        else:
            draw.polygon([(ax, ay - s), (ax + 2 * s, ay - s), (ax + s, ay + s)], fill=color)
        draw.line([(MARGIN, y + 120), (W - MARGIN, y + 120)], fill="#1C3A5B", width=2)
        y += 158
    return img


def list_slide(title: str, items: List[Tuple[str, str]], page: int,
               total: int) -> Image.Image:
    """Numbered list: accent number chip + wrapped main text + muted sub."""
    img, draw = canvas(page=page, total=total)
    title_photo(img, draw, title, 58, 140, pick=page)
    draw.text((MARGIN, 140), title, font=font(58, True), fill=config.COLOR_TEXT)
    y = 300
    for i, (main, sub) in enumerate(items, start=1):
        # number chip
        draw.rounded_rectangle([MARGIN, y, MARGIN + 56, y + 56], radius=16,
                               fill=config.COLOR_ACCENT)
        num = str(i)
        draw.text((MARGIN + 28 - draw.textlength(num, font=font(34, True)) / 2, y + 8),
                  num, font=font(34, True), fill=GRAD_TOP)
        tx = MARGIN + 84
        lines = _wrap(draw, main, font(38, True), W - MARGIN - tx)
        for j, ln in enumerate(lines):
            draw.text((tx, y + j * 48), ln, font=font(38, True), fill=config.COLOR_TEXT)
        h = len(lines) * 48
        if sub:
            draw.text((tx, y + h), sub, font=font(30), fill=config.COLOR_MUTED)
            h += 42
        y += max(h, 56) + 34
    fill_space(img, y, pick=page + 7)
    return img


def versus(a: str, b: str, page: int, total: int) -> Image.Image:
    img, draw = canvas(page=page, total=total)
    draw.line([(0, H // 2 - 2), (W, H // 2 + 2)], fill=config.COLOR_ACCENT, width=4)
    for label, cy in ((a, H // 4 + 20), (b, 3 * H // 4 - 60)):
        w = draw.textlength(label, font=font(84, True))
        draw.text(((W - w) / 2, cy), label, font=font(84, True), fill=config.COLOR_TEXT)
    r = 54
    draw.ellipse([W // 2 - r, H // 2 - r, W // 2 + r, H // 2 + r], fill=config.COLOR_ACCENT)
    vs = "VS"
    draw.text((W // 2 - draw.textlength(vs, font=font(40, True)) / 2, H // 2 - 26),
              vs, font=font(40, True), fill=GRAD_TOP)
    return img


def outro(page: int, total: int) -> Image.Image:
    img, draw = canvas(page=page, total=total)
    photo_circle(img, W - MARGIN - 110, 300, 110, pick=page)
    y = 240
    y = chip(draw, MARGIN, y, "SAVE & SHARE") + 70
    draw.text((MARGIN, y), "Found this", font=font(74, True),
              fill=config.COLOR_TEXT)
    draw.text((MARGIN, y + 90), "useful?", font=font(74, True),
              fill=config.COLOR_TEXT)
    draw.text((MARGIN, y + 190), "Save it & send it to a friend.", font=font(40, True),
              fill=config.COLOR_ACCENT)
    y += 80
    y += 240
    draw.text((MARGIN, y), config.BRAND_HANDLE, font=font(52, True),
              fill=config.COLOR_ACCENT)
    draw.text((MARGIN, y + 74), config.BRAND_WEBSITE, font=font(40),
              fill=config.COLOR_MUTED)

    dy = y + 210
    draw.text((MARGIN, dy), "Disclaimer", font=font(34, True), fill=config.COLOR_MUTED)
    body = config.DISCLAIMER.split(":", 1)[-1].strip()
    dy += 48
    for ln in _wrap(draw, body, font(32), W - 2 * MARGIN):
        draw.text((MARGIN, dy), ln, font=font(32), fill=config.COLOR_MUTED)
        dy += 44
    return img


# ---------------------------------------------------------------------------
# Data slides: big number, bar chart, side-by-side comparison.
# ---------------------------------------------------------------------------
def stat_slide(kicker: str, big: str, caption: str, note: str, page: int,
               total: int) -> Image.Image:
    """One huge number with a short explanation (calculation posts)."""
    img, draw = canvas(page=page, total=total)
    y = chip(draw, MARGIN, 170, kicker) + 60
    for ln in _wrap(draw, caption, font(50, True), W - 2 * MARGIN):
        draw.text((MARGIN, y), ln, font=font(50, True), fill=config.COLOR_TEXT)
        y += 66
    y += 30
    size = 132
    while draw.textlength(big, font=font(size, True)) > W - 2 * MARGIN and size > 60:
        size -= 6
    draw.text((MARGIN, y), big, font=font(size, True), fill=config.COLOR_ACCENT)
    y += int(size * 1.25)
    if note:
        for ln in _wrap(draw, note, font(32), W - 2 * MARGIN):
            draw.text((MARGIN, y), ln, font=font(32), fill=config.COLOR_MUTED)
            y += 44
    fill_space(img, y, pick=page)
    return img


def bar_slide(title: str, bars: List[Tuple[str, float, str]], note: str,
              page: int, total: int) -> Image.Image:
    """Vertical bar chart. bars = (label, value, display_text). Negative values
    are drawn below the baseline in red."""
    img, draw = canvas(page=page, total=total)
    ty = 150
    for ln in _wrap(draw, title, font(56, True), W - 2 * MARGIN):
        draw.text((MARGIN, ty), ln, font=font(56, True), fill=config.COLOR_TEXT)
        ty += 72
    top, bot = ty + 90, FOOTER_TOP - 250
    vals = [b[1] for b in bars] or [1]
    vmax, vmin = max(max(vals), 0), min(min(vals), 0)
    span = (vmax - vmin) or 1
    base = top + (bot - top) * (vmax / span)
    n = len(bars)
    gap = 18 if n > 6 else 34
    bw = (W - 2 * MARGIN - gap * (n - 1)) / max(n, 1)
    lf = font(26 if n > 6 else 32, True)
    vf = font(24 if n > 6 else 32, True)
    draw.line([(MARGIN, base), (W - MARGIN, base)], fill="#2C5076", width=3)
    for i, (label, v, disp) in enumerate(bars):
        x0 = MARGIN + i * (bw + gap)
        h = (bot - top) * (abs(v) / span)
        color = config.COLOR_ACCENT if v >= 0 else config.COLOR_DOWN
        y0, y1 = (base - h, base) if v >= 0 else (base, base + h)
        draw.rounded_rectangle([x0, y0, x0 + bw, y1], radius=min(14, bw / 3), fill=color)
        dw = draw.textlength(disp, font=vf)
        dy = y0 - 40 if v >= 0 else y1 + 8
        draw.text((x0 + (bw - dw) / 2, dy), disp, font=vf, fill=config.COLOR_TEXT)
        lw = draw.textlength(label, font=lf)
        label_y = bot + 24 if vmin >= 0 else bot + 60
        draw.text((x0 + (bw - lw) / 2, label_y), label, font=lf,
                  fill=config.COLOR_MUTED)
    ny = FOOTER_TOP - 140
    for ln in _wrap(draw, note, font(28), W - 2 * MARGIN)[:3]:
        draw.text((MARGIN, ny), ln, font=font(28), fill=config.COLOR_MUTED)
        ny += 38
    return img


def compare_slide(a: str, b: str, rows: List[Tuple[str, str, str]], page: int,
                  total: int) -> Image.Image:
    """Two-column comparison table: aspect label, then A vs B values."""
    img, draw = canvas(page=page, total=total)
    col_w = (W - 2 * MARGIN - 24) // 2
    xa, xb = MARGIN, MARGIN + col_w + 24
    y = 150
    for x, label in ((xa, a), (xb, b)):
        draw.rounded_rectangle([x, y, x + col_w, y + 84], radius=24,
                               fill=config.COLOR_ACCENT)
        f = font(40, True)
        tw = draw.textlength(label, font=f)
        draw.text((x + (col_w - tw) / 2, y + 18), label, font=f, fill=GRAD_TOP)
    y += 118
    bf = font(31)
    for aspect, va, vb in rows:
        draw.text((MARGIN, y), aspect.upper(), font=font(26, True),
                  fill=config.COLOR_ACCENT)
        y += 40
        la = _wrap(draw, va, bf, col_w - 48)
        lb = _wrap(draw, vb, bf, col_w - 48)
        h = max(len(la), len(lb)) * 42 + 36
        for x, lines in ((xa, la), (xb, lb)):
            draw.rounded_rectangle([x, y, x + col_w, y + h], radius=20, fill=CARD_FILL)
            for j, ln in enumerate(lines):
                draw.text((x + 24, y + 18 + j * 42), ln, font=bf, fill=config.COLOR_TEXT)
        y += h + 26
    fill_space(img, y, pick=page)
    return img
