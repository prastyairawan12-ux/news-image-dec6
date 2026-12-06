#!/usr/bin/env python3
"""news-image-dec6 — Sum up 6 December's world news in one image.

Entry for the make.fun bounty ``news-image-20261206`` ($100, entries close
Tue 8 Dec 2026 07:00 WIB).

The poster is a one-page newspaper front page, masthead "THE WORLD IN ONE
DAY" / "SUNDAY, 6 DECEMBER 2026", summing up six stories from Sunday
6 December 2026:

1. F1 ABU DHABI FINALE — the season ends at Yas Marina tonight, 8 p.m.
   WIB. Rookie Hadjar starts from a maiden pole; Antonelli is already
   champion.
2. GAMBIA DECIDES — Gambians voted on Saturday; Barrow seeks a third
   term. Counting ran overnight and final results are expected tonight.
3. BITCOIN BELOW $42,000 — Bitcoin fell below $42,000 in the first hour
   of Sunday, down about 25% in a week after losing $50,000 and $45,000.
4. UKRAINE GOES DARK — after the massive overnight strike, grid operator
   Ukrenergo orders round-the-clock power cuts across most regions today.
5. DOHA FORUM, DAY TWO — the 24th Doha Forum continues into its second
   day, on 'Redefining Global Trust', with 6,750 guests from 126
   countries.
6. THE 200TH NORTH LONDON DERBY — Tottenham host Arsenal tonight at
   11:30 p.m. WIB in the 200th North London derby. Arsenal arrive as
   league leaders.

This program is fully deterministic: it draws the poster with PIL from
fixed text, fixed fonts and fixed colours, with no network access, no
randomness and no timestamps, and writes it to ``/output/entry.png``.
Before writing it validates the image (JPEG magic, 1024x1024 dimensions
read from the SOF marker, a trailing EOI marker, size at most 1 MiB) and after writing it
re-reads the file and checks the SHA-256 matches what was produced.
"""

import hashlib
import os

from PIL import Image, ImageDraw, ImageFont

W, H = 1024, 1024
NAVY = (31, 42, 68)
PAPER = (253, 248, 236)
WHITE = (255, 255, 255)
INK = (34, 34, 34)
MAX_BYTES = 1048576

SERIF_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
SANS_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def font(path, size):
    return ImageFont.truetype(path, size)


def wrap_text(draw, text, fnt, max_width):
    """Wrap text to fit max_width pixels."""
    words = text.split()
    lines, cur = [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if draw.textlength(trial, font=fnt) <= max_width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def fit_font(draw, text, path, start_size, max_width):
    size = start_size
    while size > 14:
        fnt = font(path, size)
        if draw.textlength(text, font=fnt) <= max_width:
            return fnt
        size -= 1
    return font(path, 14)


def tint(color, f=0.72):
    return tuple(int(c * (1 - f) + 255 * f) for c in color)


# (headline, header colour, body, icon)
PANELS = [
    ("F1 ABU DHABI FINALE", (30, 58, 138),
     "The season ends at Yas Marina tonight, 8 p.m. WIB. Rookie Hadjar "
     "starts from a maiden pole; Antonelli is already champion.",
     "flag"),
    ("GAMBIA DECIDES", (27, 122, 61),
     "Gambians voted on Saturday; Barrow seeks a third term. Counting "
     "ran overnight and final results are expected tonight.",
     "marbles"),
    ("BITCOIN BELOW $42,000", (180, 83, 9),
     "Bitcoin fell below $42,000 in the first hour of Sunday, down about "
     "25% in a week after losing $50,000 and $45,000.",
     "chart"),
    ("UKRAINE GOES DARK", (139, 26, 26),
     "After the massive overnight strike, grid operator Ukrenergo orders "
     "round-the-clock power cuts across most regions today.",
     "bolt"),
    ("DOHA FORUM, DAY TWO", (15, 118, 110),
     "The 24th Doha Forum continues into its second day, on 'Redefining "
     "Global Trust', with 6,750 guests from 126 countries.",
     "columns"),
    ("THE 200TH NORTH LONDON DERBY", (29, 78, 216),
     "Tottenham host Arsenal tonight at 11:30 p.m. WIB in the 200th "
     "North London derby. Arsenal arrive as league leaders.",
     "ball"),
]


def draw_icon(d, kind, cx, cy, color=WHITE):
    """Small white line icon centred at (cx, cy) inside a header strip."""
    if kind == "marbles":
        for dx, dy, r in ((-14, 6, 7), (0, -6, 7), (14, 6, 7)):
            d.ellipse([cx + dx - r, cy + dy - r, cx + dx + r, cy + dy + r],
                      outline=color, width=3)
    elif kind == "columns":
        d.polygon([(cx - 18, cy - 4), (cx + 18, cy - 4), (cx, cy - 16)],
                  fill=color)
        for dx in (-13, 0, 13):
            d.line([cx + dx, cy - 2, cx + dx, cy + 16], fill=color, width=4)
        d.line([cx - 18, cy + 16, cx + 18, cy + 16], fill=color, width=3)
    elif kind == "chart":
        pts = [(cx - 18, cy - 12), (cx - 6, cy - 4), (cx + 4, cy - 8),
               (cx + 18, cy + 10)]
        d.line(pts, fill=color, width=3, joint="curve")
        d.polygon([(cx + 18, cy + 10), (cx + 18, cy + 2), (cx + 10, cy + 10)],
                  fill=color)
    elif kind == "flag":
        for r in range(2):
            for c in range(4):
                if (r + c) % 2 == 0:
                    d.rectangle([cx - 18 + c * 9, cy - 9 + r * 9,
                                 cx - 10 + c * 9, cy - 1 + r * 9],
                                fill=color)
        d.line([cx - 18, cy + 12, cx + 18, cy + 12], fill=color, width=3)
    elif kind == "ball":
        d.ellipse([cx - 13, cy - 13, cx + 13, cy + 13], outline=color,
                  width=3)
        d.line([cx - 13, cy, cx + 13, cy], fill=color, width=2)
        d.line([cx, cy - 13, cx, cy + 13], fill=color, width=2)
    elif kind == "bolt":
        d.polygon([(cx + 5, cy - 15), (cx - 9, cy + 3), (cx - 1, cy + 3),
                   (cx - 5, cy + 15), (cx + 10, cy - 4), (cx + 1, cy - 4)],
                  fill=color)


def draw_big_icon(d, kind, cx, cy, color):
    """Large light-tint motif in the empty lower half of a panel."""
    c = tint(color)
    if kind == "marbles":
        # drum
        d.rounded_rectangle([cx - 52, cy + 6, cx + 52, cy + 46], radius=8,
                            outline=c, width=4)
        d.line([cx - 52, cy + 18, cx + 52, cy + 18], fill=c, width=3)
        for dx, dy, r in ((-30, -14, 13), (0, -26, 13), (30, -14, 13)):
            d.ellipse([cx + dx - r, cy + dy - r, cx + dx + r, cy + dy + r],
                      outline=c, width=4)
    elif kind == "columns":
        d.polygon([(cx - 48, cy - 12), (cx + 48, cy - 12), (cx, cy - 42)],
                  fill=c)
        for dx in (-34, -12, 12, 34):
            d.line([cx + dx, cy - 8, cx + dx, cy + 38], fill=c, width=7)
        d.line([cx - 52, cy + 42, cx + 52, cy + 42], fill=c, width=5)
    elif kind == "chart":
        d.line([cx - 52, cy - 40, cx + 52, cy - 40], fill=c, width=3)
        pts = [(cx - 50, cy - 28), (cx - 18, cy - 10), (cx + 8, cy - 18),
               (cx + 50, cy + 28)]
        d.line(pts, fill=c, width=5, joint="curve")
        d.polygon([(cx + 50, cy + 28), (cx + 50, cy + 12), (cx + 34, cy + 28)],
                  fill=c)
    elif kind == "flag":
        d.line([cx - 52, cy - 40, cx - 52, cy + 44], fill=c, width=5)
        for r in range(3):
            for col in range(5):
                if (r + col) % 2 == 0:
                    d.rectangle([cx - 46 + col * 17, cy - 40 + r * 17,
                                 cx - 30 + col * 17, cy - 24 + r * 17],
                                fill=c)
    elif kind == "ball":
        d.ellipse([cx - 38, cy - 38, cx + 38, cy + 38], outline=c, width=5)
        d.polygon([(cx, cy - 16), (cx + 15, cy - 5), (cx + 9, cy + 13),
                   (cx - 9, cy + 13), (cx - 15, cy - 5)], fill=c)
        d.line([cx, cy - 38, cx, cy - 16], fill=c, width=3)
        d.line([cx + 32, cy - 20, cx + 15, cy - 5], fill=c, width=3)
        d.line([cx + 32, cy + 20, cx + 9, cy + 13], fill=c, width=3)
        d.line([cx - 32, cy + 20, cx - 9, cy + 13], fill=c, width=3)
        d.line([cx - 32, cy - 20, cx - 15, cy - 5], fill=c, width=3)
    elif kind == "bolt":
        d.polygon([(cx + 16, cy - 48), (cx - 29, cy + 10), (cx - 3, cy + 10),
                   (cx - 16, cy + 48), (cx + 32, cy - 13), (cx + 3, cy - 13)],
                  fill=c)


def draw_poster():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)

    # Outer border
    d.rectangle([8, 8, W - 9, H - 9], outline=NAVY, width=5)

    # Masthead
    mast = font(SERIF_BOLD, 62)
    title = "THE WORLD IN ONE DAY"
    tw = d.textlength(title, font=mast)
    d.text(((W - tw) / 2, 30), title, font=mast, fill=NAVY)
    d.line([24, 108, W - 24, 108], fill=NAVY, width=3)
    date_fnt = font(SANS_BOLD, 30)
    date = "SUNDAY, 6 DECEMBER 2026"
    tw = d.textlength(date, font=date_fnt)
    d.text(((W - tw) / 2, 122), date, font=date_fnt, fill=(139, 26, 26))
    d.line([24, 168, W - 24, 168], fill=NAVY, width=3)
    d.line([24, 174, W - 24, 174], fill=NAVY, width=1)

    # Grid: 2 cols x 3 rows
    GX, GY = 24, 190
    PW, PH, GUT = 481, 252, 14
    BODY = font(SANS, 20)

    for i, (headline, color, body, icon) in enumerate(PANELS):
        x = GX + (i % 2) * (PW + GUT)
        y = GY + (i // 2) * (PH + GUT)
        # Card
        d.rectangle([x, y, x + PW, y + PH], fill=WHITE, outline=NAVY,
                    width=2)
        # Header strip
        d.rectangle([x + 2, y + 2, x + PW - 2, y + 48], fill=color)
        hfnt = fit_font(d, headline, SANS_BOLD, 26, PW - 70)
        d.text((x + 12, y + 24), headline, font=hfnt, fill=WHITE,
               anchor="lm")
        draw_icon(d, icon, x + PW - 28, y + 25)
        # Body
        lines = wrap_text(d, body, BODY, PW - 24)
        ty = y + 62
        for ln in lines:
            d.text((x + 12, ty), ln, font=BODY, fill=INK)
            ty += 27
        # Large motif in the remaining space
        draw_big_icon(d, icon, x + PW // 2, y + 192, color)

    # Footer
    foot = font(SANS, 18)
    ft = "All six stories happened, or were first reported, on 6 December 2026."
    tw = d.textlength(ft, font=foot)
    d.text(((W - tw) / 2, 986), ft, font=foot, fill=NAVY)

    return img


def jpeg_dimensions(data):
    """Read (width, height) from a JPEG's SOF marker, no PIL needed."""
    if len(data) < 4 or data[0:2] != b"\xff\xd8":
        raise ValueError("not a JPEG (bad SOI marker)")
    pos = 2
    while pos + 2 <= len(data):
        if data[pos] != 0xFF:
            raise ValueError("bad JPEG marker at offset %d" % pos)
        # Skip 0xFF fill bytes that may legally precede a marker.
        while pos < len(data) and data[pos] == 0xFF:
            pos += 1
        if pos >= len(data):
            break
        marker = data[pos]
        pos += 1
        if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
            continue
        if pos + 2 > len(data):
            raise ValueError("truncated JPEG segment header")
        seg_len = (data[pos] << 8) | data[pos + 1]
        if seg_len < 2:
            raise ValueError("bad JPEG segment length %d" % seg_len)
        if pos + seg_len > len(data):
            raise ValueError("truncated JPEG segment")
        if marker == 0xDA:  # SOS: image data follows, no SOF after this
            raise ValueError("no SOF marker found before SOS")
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            if seg_len < 7:
                raise ValueError("truncated JPEG SOF segment")
            height = (data[pos + 3] << 8) | data[pos + 4]
            width = (data[pos + 5] << 8) | data[pos + 6]
            return width, height
        pos += seg_len
    raise ValueError("no SOF marker found")


def main():
    import io
    for path in (SERIF_BOLD, SANS, SANS_BOLD):
        if not os.path.isfile(path):
            raise ValueError("missing font file: %s" % path)
    img = draw_poster()
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=85, optimize=True)
    data = buf.getvalue()

    # Validate before writing.
    if len(data) > MAX_BYTES:
        raise ValueError("poster is %d bytes, over the 1 MiB limit"
                         % len(data))
    width, height = jpeg_dimensions(data)
    if (width, height) != (W, H):
        raise ValueError("poster is %dx%d, expected %dx%d"
                         % (width, height, W, H))
    if not data.endswith(b"\xff\xd9"):
        raise ValueError("poster is truncated (missing JPEG EOI marker)")

    os.makedirs("/output", exist_ok=True)
    out_path = "/output/entry.png"
    with open(out_path, "wb") as f:
        f.write(data)

    # Re-read and verify the written file byte-for-byte.
    with open(out_path, "rb") as f:
        written = f.read()
    if written != data:
        raise ValueError("written file differs from generated bytes")
    digest = hashlib.sha256(written).hexdigest()
    print("wrote %s (%d bytes, %dx%d, sha256 %s)"
          % (out_path, len(written), width, height, digest))


if __name__ == "__main__":
    main()
