#!/usr/bin/env python3
"""Render the Dec 6, 2026 world-news image for make.fun.

Build-time tool: draws a 1024x1024 front-page style image summarising six
verified stories from Sunday 6 December 2026 and writes assets/entry.png.

Deterministic: fixed palette, fixed fonts, no randomness, no timestamps,
no network. Running it twice produces identical bytes.

Layout: a masthead naming the day, then a 2x3 grid of story cards, each
with a coloured kicker, a headline, a short factual line and a small
hand-drawn glyph, then a one-line sources footer.
"""

import hashlib
import os
import sys
from PIL import Image, ImageDraw, ImageFont

SIZE = 1024
MARGIN = 28

INK = (13, 27, 42)          # page background
CARD = (19, 42, 62)         # story card background
CREAM = (245, 241, 230)     # headline text
BODY = (195, 206, 218)      # body text
MUTED = (148, 163, 178)     # footer text
GOLD = (217, 164, 65)       # rules and masthead date

# kicker, headline, body, fact strip, accent colour, glyph
STORIES = [
    (
        "STRAIT OF HORMUZ \u00b7 ENERGY",
        "Five oil tankers ablaze in the Strait",
        "Iran's Revolutionary Guard says five tankers caught fire; "
        "maritime monitors logged four incidents. Cause unclear.",
        "5 tankers ablaze \u00b7 unverified",
        (232, 112, 58),
        "tanker",
    ),
    (
        "AUSTRALIA \u00b7 HEATWAVE",
        "Eastern Australia bakes at 47\u00b0C",
        "Extreme heat and fire-danger warnings across the east as "
        "Maree hits 47\u00b0C and Birdsville 45\u00b0C.",
        "40\u00b0C+ \u00b7 extreme fire danger",
        (242, 183, 5),
        "sun",
    ),
    (
        "AUSTRALIA \u00b7 NAROOMA",
        "Surfer killed in shark attack",
        "A surfer in his 20s died at Handkerchief Beach on Sunday "
        "morning; remains and part of a board were found.",
        "Handkerchief Beach \u00b7 ~7:40 a.m.",
        (79, 168, 201),
        "shark",
    ),
    (
        "UKRAINE \u00b7 TVER, RUSSIA",
        "Missiles hit Russian chemical plant",
        "Monitoring channels report overnight strikes on the Redkino "
        "plant, which makes cruise-missile fuel.",
        "10+ explosions reported overnight",
        (214, 69, 69),
        "factory",
    ),
    (
        "WALL STREET \u00b7 MARKETS",
        "US stocks start trading 23 hours a day",
        "Nasdaq and NYSE Arca open overnight sessions from 9 p.m. "
        "Sunday \u2014 a market that barely sleeps.",
        "9 p.m. ET Sunday \u00b7 23 hours, 5 days",
        (63, 166, 106),
        "chart",
    ),
    (
        "NEW YORK \u00b7 JUSTICE",
        "Thousands march for slain chef",
        "Crowds cross the Brooklyn Bridge for Liang Jiecai, 42, "
        "beaten to death on the subway; a hate-crime probe is urged.",
        "~10,000 marchers \u00b7 Brooklyn Bridge",
        (142, 124, 195),
        "bridge",
    ),
]

SOURCES = ("Sources: CDS News \u00b7 ByteEU \u00b7 Xinhua \u00b7 "
           "The Kyiv Independent \u00b7 Fast Company \u00b7 USA Today")


def load_font(bold, size):
    """DejaVu from the system font dir, falling back to PIL's default."""
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    path = os.path.join("/usr/share/fonts/truetype/dejavu", name)
    try:
        return ImageFont.truetype(path, size)
    except (OSError, IOError):
        return ImageFont.load_default()


def wrap(draw, text, font, max_width):
    """Greedy word wrap returning a list of lines that fit max_width."""
    lines = []
    for paragraph in text.split("\n"):
        words = paragraph.split()
        if not words:
            lines.append("")
            continue
        current = words[0]
        for word in words[1:]:
            trial = current + " " + word
            if draw.textlength(trial, font=font) <= max_width:
                current = trial
            else:
                lines.append(current)
                current = word
        lines.append(current)
    return lines


def fit_lines(draw, text, bold, start_size, max_width, max_lines, min_size=14):
    """Largest font size (from start_size down) whose wrap fits max_lines."""
    size = start_size
    while size > min_size:
        font = load_font(bold, size)
        lines = wrap(draw, text, font, max_width)
        if len(lines) <= max_lines:
            return font, lines
        size -= 1
    font = load_font(bold, min_size)
    return font, wrap(draw, text, font, max_width)[:max_lines]


def draw_glyph(draw, kind, box, colour):
    """Draw one small pictogram inside box (x0, y0, x1, y1)."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    cx, cy = x0 + w // 2, y0 + h // 2
    if kind == "tanker":
        # hull, containers, one clear flame above the stack
        draw.polygon([(x0 + 1, cy + 8), (x1 - 1, cy + 8),
                      (x1 - 9, cy + 20), (x0 + 9, cy + 20)], fill=colour)
        for i in range(3):
            bx = x0 + 5 + i * 14
            draw.rectangle([bx, cy - 6, bx + 11, cy + 6], fill=colour)
        draw.polygon([(cx - 7, cy - 6), (cx, cy - 24), (cx + 7, cy - 6)],
                     fill=colour)
    elif kind == "sun":
        r = 11
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=colour)
        for k in range(8):
            import math
            ang = math.pi * k / 4.0
            x_a = cx + int(math.cos(ang) * 15)
            y_a = cy + int(math.sin(ang) * 15)
            x_b = cx + int(math.cos(ang) * 22)
            y_b = cy + int(math.sin(ang) * 22)
            draw.line([x_a, y_a, x_b, y_b], fill=colour, width=3)
    elif kind == "shark":
        # tall dorsal fin over two rolling waves
        draw.polygon([(cx - 16, cy + 4), (cx - 2, cy - 22),
                      (cx + 14, cy + 4)], fill=colour)
        draw.polygon([(cx + 2, cy + 4), (cx + 10, cy - 6),
                      (cx + 16, cy + 4)], fill=colour)
        draw.arc([x0, cy + 6, x0 + 24, cy + 22], 180, 360, fill=colour, width=3)
        draw.arc([x0 + 24, cy + 10, x1, cy + 26], 180, 360, fill=colour, width=3)
    elif kind == "factory":
        draw.rectangle([x0 + 4, cy - 2, x1 - 4, cy + 18], fill=colour)
        draw.rectangle([x0 + 8, cy - 18, x0 + 16, cy - 2], fill=colour)
        draw.rectangle([x0 + 22, cy - 14, x0 + 30, cy - 2], fill=colour)
        # burst star above the roof
        for dx, dy in ((-14, -22), (0, -26), (14, -22), (-8, -14), (8, -14)):
            draw.line([cx + dx, cy + dy, cx, cy - 8], fill=colour, width=2)
    elif kind == "chart":
        bars = [10, 18, 14, 24, 30]
        bw = 7
        for i, bh in enumerate(bars):
            bx = x0 + 3 + i * 9
            draw.rectangle([bx, cy + 16 - bh, bx + bw, cy + 16], fill=colour)
        draw.line([x0 + 2, cy - 20, x1 - 2, cy - 26], fill=colour, width=3)
        draw.polygon([(x1 - 8, cy - 28), (x1 - 1, cy - 26), (x1 - 8, cy - 20)],
                     fill=colour)
    elif kind == "bridge":
        # suspension cable, hangers, deck, three marchers on it
        draw.arc([x0, cy - 20, x1, cy + 14], 180, 360, fill=colour, width=3)
        for fx in (0.25, 0.5, 0.75):
            hx = x0 + int(w * fx)
            draw.line([hx, cy - 16, hx, cy + 4], fill=colour, width=2)
        draw.line([x0, cy + 4, x1, cy + 4], fill=colour, width=3)
        for mx in (cx - 15, cx, cx + 15):
            draw.ellipse([mx - 3, cy + 8, mx + 3, cy + 14], fill=colour)
            draw.line([mx, cy + 14, mx, cy + 22], fill=colour, width=3)
            draw.line([mx - 4, cy + 22, mx + 4, cy + 22], fill=colour, width=3)


def draw_card(draw, story, x, y, w, h):
    kicker, headline, body, fact, accent, glyph = story
    draw.rounded_rectangle([x, y, x + w, y + h], radius=14, fill=CARD)
    # accent bar down the left edge
    draw.rounded_rectangle([x, y, x + 6, y + h], radius=3, fill=accent)
    pad = 18
    tx = x + pad + 8
    text_w = w - pad * 2 - 8
    icon = 52
    # kicker row, full width now the glyph has moved to the corner
    kicker_font = load_font(True, 18)
    draw.text((tx, y + 16), kicker, font=kicker_font, fill=accent)
    # headline, up to two lines
    head_font, head_lines = fit_lines(draw, headline, True, 27,
                                      text_w, 2)
    hy = y + 48
    for line in head_lines:
        draw.text((tx, hy), line, font=head_font, fill=CREAM)
        hy += head_font.size + 6
    # body, up to three lines, kept clear of the corner glyph
    body_w = text_w - icon - 8
    body_font, body_lines = fit_lines(draw, body, False, 19, body_w, 3)
    by = hy + 6
    for line in body_lines:
        draw.text((tx, by), line, font=body_font, fill=BODY)
        by += body_font.size + 5
    # fact strip along the bottom, glyph in the bottom-right corner.
    # The strip is measured and shrunk/truncated so it can never run
    # under the glyph.
    fact_max_w = text_w - icon - 12
    fact_size = 17
    fact_font = load_font(True, fact_size)
    while (draw.textlength(fact, font=fact_font) > fact_max_w
           and fact_size > 13):
        fact_size -= 1
        fact_font = load_font(True, fact_size)
    fact_text = fact
    while draw.textlength(fact_text, font=fact_font) > fact_max_w:
        fact_text = fact_text[:-2] + "\u2026"
    draw.text((tx, y + h - 38), fact_text, font=fact_font, fill=accent)
    draw_glyph(draw, glyph, (x + w - pad - icon, y + h - 16 - icon,
                             x + w - pad, y + h - 16), accent)
    return by


def build_image():
    img = Image.new("RGB", (SIZE, SIZE), INK)
    draw = ImageDraw.Draw(img)

    # ---- masthead ----
    title_font = load_font(True, 52)
    draw.text((MARGIN, 26), "THE WORLD IN ONE DAY",
              font=title_font, fill=CREAM)
    date_font = load_font(True, 26)
    draw.text((MARGIN, 92), "SUNDAY \u00b7 6 DECEMBER 2026",
              font=date_font, fill=GOLD)
    draw.line([(MARGIN, 136), (SIZE - MARGIN, 136)], fill=GOLD, width=3)

    # ---- story grid: 2 columns x 3 rows ----
    card_w, card_h = 474, 250
    gap_x, gap_y = 20, 16
    top = 152
    for i, story in enumerate(STORIES):
        col, row = i % 2, i // 2
        x = MARGIN + col * (card_w + gap_x)
        y = top + row * (card_h + gap_y)
        draw_card(draw, story, x, y, card_w, card_h)

    # ---- footer ----
    grid_bottom = top + 3 * card_h + 2 * gap_y
    draw.line([(MARGIN, grid_bottom + 12),
               (SIZE - MARGIN, grid_bottom + 12)], fill=GOLD, width=2)
    foot_font = load_font(False, 15)
    draw.text((MARGIN, grid_bottom + 24), SOURCES, font=foot_font, fill=MUTED)
    note_font = load_font(True, 15)
    note = "SIX STORIES \u00b7 ONE DAY"
    nw = draw.textlength(note, font=note_font)
    draw.text((SIZE - MARGIN - nw, grid_bottom + 24), note,
              font=note_font, fill=GOLD)
    return img


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    out_dir = os.path.join(here, "assets")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "entry.png")
    img = build_image()
    img.save(out_path, "PNG")
    digest = hashlib.sha256(open(out_path, "rb").read()).hexdigest()
    size = os.path.getsize(out_path)
    print("wrote %s (%dx%d, %d bytes, sha256 %s)"
          % (out_path, img.width, img.height, size, digest))
    return 0


if __name__ == "__main__":
    sys.exit(main())
