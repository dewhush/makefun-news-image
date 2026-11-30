#!/usr/bin/env python3
"""
World in One Image - a stdlib-only news infographic renderer.

Writes ONE deterministic PNG (entry.png) summarising a day of world news.
No third-party libraries, no network. PNG bytes are encoded by hand
(zlib + struct + binascii.crc32) and all drawing is done on an RGB
pixel buffer with simple primitives and a tiny built-in 5x7 bitmap font.

Run:  python3 main.py          -> writes entry.png to /output
      (MAKEFUN_OUTPUT_DIR stands in for /output outside the grader;
      with neither writable it writes ./news.png beside this file)
The poster is drawn at 1280x1600, then downscaled to 819x1024 so the
file stays within the gate's 1024x1024 / 1 MiB limits.
Deterministic: same code + same data -> byte-identical PNG every run.
"""

import binascii
import os
import struct
import zlib

# =====================================================================
# EDITABLE DATA  *** VERIFIED 29 NOVEMBER 2026 HEADLINES ***
# =====================================================================
# Sources (checked 30 Nov 2026): Washington Post via NXplace Evening
# Edition 29 Nov (Black Friday $13.1B / Cyber Monday $15.1B forecast);
# AP via weather.com 29 Nov (El Nino floods Peru/Ecuador, 34 dead in
# Ecuador); NBC News / CNN via NXplace + The True Story (Nvidia CEO
# Jensen Huang House questioning over AI chips to China); Al Jazeera
# via NXplace (Ebola 6,025 dead / 12,254 infections, DR Congo);
# Deccan Herald / Gulf News via The True Story (Pakistan astronaut
# Zeeshan Ali returns from China's space station); BBC / NYT via
# NXplace + Euronews / Le Monde (Spain PM Sanchez concedes defeat to
# the right-wing bloc in the 29 Nov snap election).
# Keep headlines short (<= ~42 chars) and captions short (<= ~90 chars)
# so they fit the cards. 4-6 items render best; exactly 6 fill the grid.

EDITION_DATE = "29 NOVEMBER 2026"
MASTHEAD = "WORLD IN ONE IMAGE"
SUBTITLE = "THE DAY AT A GLANCE"
TICKER = "29 NOVEMBER 2026 - WORLD HEADLINES AT A GLANCE"
FOOTER = "RENDERED WITH PURE PYTHON STDLIB - NO NETWORK - DETERMINISTIC OUTPUT"

# category keys map to icon drawings + accent colours below.
# 46 stories of Sunday 29 November 2026 (hero + 45 grid), each tagged
# with its region. Sources checked 30 Nov 2026: BBC, AP, Reuters,
# Washington Post, NBC, Al Jazeera, El Pais, Sky Sports, WSJ, Times,
# Telegraph, Guardian, Politico, MacRumors, Eurogamer, SMH and the
# NXplace / Russell Record / Seven Lights 29 Nov editions.

HERO = {
    "region": "SPAIN",
    "category": "POLITICS",
    "headline": "Spain PM Sanchez concedes defeat as right bloc wins",
    "caption": "Right-wing bloc projected 178 seats; Sanchez out after 8 years in power. (BBC)",
}

NEWS_ITEMS = [
    {"region": "SWITZERLAND", "category": "POLITICS", "headline": "Swiss voters ease arms export rules", "caption": "54.3% back War Materiel Act change in referendum."},
    {"region": "UK", "category": "POLITICS", "headline": "Labour plans 1.6bn-pound streaming levy for BBC", "caption": "Telegraph: levy on streamers to fund the BBC."},
    {"region": "UK", "category": "TECHNOLOGY", "headline": "Minister warns of more cyberattacks after govt hack", "caption": "Expect more frequent attacks, minister says."},
    {"region": "UK", "category": "POLITICS", "headline": "Man charged over murder of girl, 16, in London", "caption": "Guardian: charge over Newham killing of teenager."},
    {"region": "UK", "category": "ECONOMY", "headline": "Chancellor urges households to lock in energy bills", "caption": "Times: fix bills before prices soar this winter."},
    {"region": "ALBANIA", "category": "POLITICS", "headline": "Violent protests rock Albania", "caption": "Clashes reported as unrest spreads."},
    {"region": "FRANCE", "category": "ECONOMY", "headline": "France credit outlook cut", "caption": "Outlook lowered amid fiscal worries."},
    {"region": "UK", "category": "CULTURE", "headline": "Harry Styles fan hurt in balcony fall at concert", "caption": "BBC: fan injured after fall from balcony."},
    {"region": "ISRAEL", "category": "POLITICS", "headline": "Netanyahu-Eisenkot unity talks end without deal", "caption": "AP: unity government prospect fizzles after meeting."},
    {"region": "SAUDI ARABIA", "category": "CONFLICT", "headline": "Pakistan sends troops to Saudi under defense pact", "caption": "AP: deployment after Houthi attacks on kingdom."},
    {"region": "GULF", "category": "CONFLICT", "headline": "US destroys IRGC sea drone mining Hormuz strait", "caption": "Drone was laying mines in shipping lane."},
    {"region": "GAZA", "category": "CONFLICT", "headline": "Israel approves intl force to disarm Hamas", "caption": "Security cabinet backs initial deployment to Gaza."},
    {"region": "IRAN", "category": "CONFLICT", "headline": "Iran says US drone hit fishing boat; one missing", "caption": "Reuters: boat struck off Sirik; two rescued."},
    {"region": "GULF", "category": "CONFLICT", "headline": "Tanker ablaze in Hormuz after striking naval mine", "caption": "Al Jazeera: tanker caught fire east of strait."},
    {"region": "US", "category": "POLITICS", "headline": "Congress faces Dec 11 government funding deadline", "caption": "Lawmakers must pass funding to avert lapse."},
    {"region": "US", "category": "CLIMATE", "headline": "Storms snarl Thanksgiving travel; 4,300 delays", "caption": "AP: 3M+ screenings expected Sunday."},
    {"region": "US", "category": "DISASTER", "headline": "5.0 quake off Los Angeles; 90+ aftershocks", "caption": "Mainshock offshore near Manhattan Beach."},
    {"region": "US", "category": "ECONOMY", "headline": "Black Friday online sales hit $13.1B", "caption": "Cyber Monday forecast a record $15.1B."},
    {"region": "US", "category": "TECHNOLOGY", "headline": "Congress to press Nvidia CEO on China AI chips", "caption": "Huang faces panels over chips reaching China."},
    {"region": "US", "category": "ECONOMY", "headline": "Trump family crypto token loses half its value", "caption": "Flagship token sinks amid backer attacks."},
    {"region": "US", "category": "CULTURE", "headline": "Hunger Games tops Thanksgiving box office", "caption": "Sunrise on the Reaping leads with $56.8M."},
    {"region": "US", "category": "CULTURE", "headline": "Mike Love, Beach Boys founder, dies at 85", "caption": "Co-founded the Beach Boys in 1961."},
    {"region": "CANADA", "category": "POLITICS", "headline": "Canada ends remote border permits", "caption": "Remote border crossing permits scrapped."},
    {"region": "ECUADOR", "category": "CLIMATE", "headline": "El Nino floods swamp Ecuador and Peru", "caption": "34 dead in Ecuador since August; rivers burst."},
    {"region": "FALKLANDS", "category": "POLITICS", "headline": "Tribunal rejects Argentina bid to halt oil project", "caption": "Sea Lion project off Falklands can proceed."},
    {"region": "PERU", "category": "DISASTER", "headline": "Helicopter crash in Peru", "caption": "Reported Sunday; details emerging."},
    {"region": "VENEZUELA", "category": "POLITICS", "headline": "Venezuela repeals opposition ban", "caption": "Ban on opposition figures lifted."},
    {"region": "DR CONGO", "category": "HEALTH", "headline": "Ebola deaths pass 6,000 in DR Congo outbreak", "caption": "6,025 dead, 12,254 infections confirmed."},
    {"region": "UGANDA", "category": "HEALTH", "headline": "Ebola mRNA vaccine trial in Uganda", "caption": "Trial under way as region battles outbreaks."},
    {"region": "KENYA", "category": "POLITICS", "headline": "Cult leader convicted over 123 deaths in Kenya", "caption": "Conviction over mass deaths in cult case."},
    {"region": "GUINEA-BISSAU", "category": "POLITICS", "headline": "Election delays in Guinea-Bissau", "caption": "Vote pushed back amid political tension."},
    {"region": "SOUTH AFRICA", "category": "POLITICS", "headline": "Johannesburg elects new mayor", "caption": "Mayoral result declared in Joburg."},
    {"region": "PAKISTAN", "category": "SPACE", "headline": "First Pakistan astronaut returns from China station", "caption": "Zeeshan Ali back after stay on Tiangong."},
    {"region": "TAIWAN", "category": "POLITICS", "headline": "Ruling party gains in Taiwan local elections", "caption": "DPP wins 10 of 22 races; Beijing insists on reunification."},
    {"region": "PHILIPPINES", "category": "POLITICS", "headline": "Families seek justice as Duterte ICC trial opens", "caption": "Ex-president faces crimes-against-humanity trial."},
    {"region": "PAKISTAN", "category": "DISASTER", "headline": "Karachi building collapse", "caption": "Building collapse reported in Karachi."},
    {"region": "INDIA", "category": "TECHNOLOGY", "headline": "Police use water cannons at Meta office protest", "caption": "Protesters dispersed outside Meta office."},
    {"region": "AUSTRALIA", "category": "ECONOMY", "headline": "ASX closes higher as miners and tech rally", "caption": "AI optimism lifts Australian shares."},
    {"region": "AUSTRALIA", "category": "POLITICS", "headline": "Victorian Coalition landslide in state vote", "caption": "Coalition sweeps Victorian election."},
    {"region": "NEW ZEALAND", "category": "POLITICS", "headline": "Coalition talks under way in New Zealand", "caption": "Parties negotiate after election result."},
    {"region": "ENERGY", "category": "ECONOMY", "headline": "OPEC+ delays production capacity decision", "caption": "Members put off contentious capacity call."},
    {"region": "ANTARCTICA", "category": "CLIMATE", "headline": "Record low Antarctic sea ice", "caption": "Sea ice at record low, scientists report."},
    {"region": "TECH", "category": "TECHNOLOGY", "headline": "iPod Nano finally runs iOS in unofficial project", "caption": "7th-gen Nano runs iOS and classic apps."},
    {"region": "GAMING", "category": "CULTURE", "headline": "GTA 6 praised for fidelity as game design", "caption": "Eurogamer hails visual beauty and scale."},
    {"region": "ENGLAND", "category": "SPORT", "headline": "Man City denied by VAR in draw at Arsenal", "caption": "Sky: shocking handball call in thriller."},
]

# =====================================================================
# Canvas + palette
# =====================================================================

WIDTH, HEIGHT = 1280, 1600  # 4:5 portrait poster

NAVY_TOP = (10, 18, 38)
NAVY_BOTTOM = (19, 41, 75)
PAPER = (244, 241, 234)
CARD_BG = (255, 255, 255)
INK = (22, 28, 40)
MUTED = (96, 106, 124)
WHITE = (255, 255, 255)
RED = (214, 48, 49)
GOLD = (245, 166, 35)

CATEGORY_COLORS = {
    "ECONOMY": (39, 174, 96),
    "CLIMATE": (0, 151, 167),
    "TECHNOLOGY": (108, 92, 231),
    "HEALTH": (225, 112, 85),
    "SPACE": (52, 84, 209),
    "SPORT": (230, 126, 34),
    "POLITICS": (192, 57, 43),
    "CULTURE": (199, 0, 57),
    "CONFLICT": (150, 30, 30),
    "DISASTER": (217, 95, 14),
}
DEFAULT_ACCENT = (70, 90, 120)

# =====================================================================
# 5x7 bitmap font ('#' = pixel). Text is rendered upper-case.
# =====================================================================

FONT = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "C": [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"],
    "J": ["...##", "....#", "....#", "....#", "....#", "#...#", ".###."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "Q": [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    "X": ["#...#", ".#.#.", "..#..", "..#..", "..#..", ".#.#.", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "Z": ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
    "0": [".###.", "#..##", "#.#.#", "##..#", "#...#", "#...#", ".###."],
    "1": ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", "#####"],
    "2": [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
    "3": ["#####", "...#.", "..#..", "...#.", "....#", "#...#", ".###."],
    "4": ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."],
    "5": ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
    "6": ["..#..", ".#...", "#....", "####.", "#...#", "#...#", ".###."],
    "7": ["#####", "....#", "...#.", "..#..", "..#..", "..#..", "..#.."],
    "8": [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."],
    "9": [".###.", "#...#", "#...#", ".####", "....#", "...#.", "..#.."],
    " ": [".....", ".....", ".....", ".....", ".....", ".....", "....."],
    ".": [".....", ".....", ".....", ".....", ".....", ".....", "..#.."],
    ",": [".....", ".....", ".....", ".....", ".....", "..#..", ".#..."],
    ":": [".....", "..#..", "..#..", ".....", "..#..", "..#..", "....."],
    ";": [".....", "..#..", "..#..", ".....", "..#..", "..#..", ".#..."],
    "!": ["..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."],
    "?": [".###.", "#...#", "....#", "..##.", "..#..", ".....", "..#.."],
    "-": [".....", ".....", ".....", "#####", ".....", ".....", "....."],
    "/": ["....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."],
    "(": ["...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."],
    ")": [".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."],
    "'": ["..#..", "..#..", ".#...", ".....", ".....", ".....", "....."],
    '"': [".#.#.", ".#.#.", ".....", ".....", ".....", ".....", "....."],
    "%": ["##..#", "##.#.", "...#.", "..#..", ".#...", ".#.##", "#..##"],
    "&": [".##..", "#..#.", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"],
    "+": [".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."],
    "=": [".....", ".....", "#####", ".....", "#####", ".....", "....."],
    "<": ["...#.", "..#..", ".#...", "#....", ".#...", "..#..", "...#."],
    ">": [".#...", "..#..", "...#.", "....#", "...#.", "..#..", ".#..."],
    "*": [".....", "#.#.#", ".###.", "#####", ".###.", "#.#.#", "....."],
    "$": ["..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."],
    "#": [".#.#.", ".#.#.", "#####", ".#.#.", "#####", ".#.#.", ".#.#."],
    "_": [".....", ".....", ".....", ".....", ".....", ".....", "#####"],
    "|": ["..#..", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "•": [".....", ".....", ".###.", ".###.", ".###.", ".....", "....."],
}
FONT["—"] = FONT["-"]
FONT["–"] = FONT["-"]
FONT["‘"] = FONT["'"]
FONT["’"] = FONT["'"]
FONT["“"] = FONT['"']
FONT["”"] = FONT['"']

GLYPH_W, GLYPH_H = 5, 7
CHAR_ADVANCE = 6  # glyph width + 1px tracking, in font units


# =====================================================================
# Pixel canvas + drawing primitives
# =====================================================================

class Canvas:
    def __init__(self, width, height, color=(0, 0, 0)):
        self.w, self.h = width, height
        self.px = bytearray(bytes(color) * (width * height))

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(color)

    def get(self, x, y):
        i = (y * self.w + x) * 3
        return tuple(self.px[i:i + 3])

    def fill_rect(self, x, y, w, h, color):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(color) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def v_gradient(self, top, bottom):
        for y in range(self.h):
            t = y / max(1, self.h - 1)
            c = tuple(round(top[k] + (bottom[k] - top[k]) * t) for k in range(3))
            self.fill_rect(0, y, self.w, 1, c)

    def fill_circle(self, cx, cy, r, color):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.set(xx, yy, color)

    def circle_outline(self, cx, cy, r, color, thickness=3):
        for yy in range(cy - r - thickness, cy + r + thickness + 1):
            for xx in range(cx - r - thickness, cx + r + thickness + 1):
                d2 = (xx - cx) ** 2 + (yy - cy) ** 2
                if (r - thickness) ** 2 <= d2 <= (r + thickness) ** 2:
                    self.set(xx, yy, color)

    def line(self, x0, y0, x1, y1, color, thickness=3):
        steps = max(abs(x1 - x0), abs(y1 - y0), 1)
        r = max(1, thickness // 2)
        for s in range(steps + 1):
            x = round(x0 + (x1 - x0) * s / steps)
            y = round(y0 + (y1 - y0) * s / steps)
            self.fill_rect(x - r, y - r, 2 * r + 1, 2 * r + 1, color)

    def rounded_rect(self, x, y, w, h, radius, color):
        self.fill_rect(x + radius, y, w - 2 * radius, h, color)
        self.fill_rect(x, y + radius, w, h - 2 * radius, color)
        for cx, cy in ((x + radius, y + radius), (x + w - radius - 1, y + radius),
                       (x + radius, y + h - radius - 1), (x + w - radius - 1, y + h - radius - 1)):
            self.fill_circle(cx, cy, radius, color)


def text_width(text, scale):
    if not text:
        return 0
    return (len(text) * CHAR_ADVANCE - 1) * scale


def draw_text(cv, x, y, text, scale, color, bold=False):
    """Draw text with top-left at (x, y). Returns width in px."""
    text = text.upper()
    cx = x
    for ch in text:
        glyph = FONT.get(ch, FONT["?"])
        for row_i, row in enumerate(glyph):
            for col_i, cell in enumerate(row):
                if cell == "#":
                    cv.fill_rect(cx + col_i * scale, y + row_i * scale, scale, scale, color)
                    if bold:
                        cv.fill_rect(cx + col_i * scale + max(1, scale // 2),
                                     y + row_i * scale, scale, scale, color)
        cx += CHAR_ADVANCE * scale
    return text_width(text, scale)


def draw_text_centered(cv, center_x, y, text, scale, color, bold=False):
    w = text_width(text.upper(), scale)
    return draw_text(cv, center_x - w // 2, y, text, scale, color, bold)


def wrap_text(text, scale, max_width):
    """Greedy word wrap using the bitmap font metrics."""
    words = text.upper().split()
    lines, current = [], ""
    for word in words:
        trial = word if not current else current + " " + word
        if text_width(trial, scale) <= max_width:
            current = trial
        else:
            if current:
                lines.append(current)
            # hard-split over-long single words
            while text_width(word, scale) > max_width and len(word) > 1:
                cut = max(1, max_width // (CHAR_ADVANCE * scale))
                lines.append(word[:cut])
                word = word[cut:]
            current = word
    if current:
        lines.append(current)
    return lines


def draw_wrapped(cv, x, y, text, scale, color, max_width, line_gap=6, bold=False, max_lines=None):
    lines = wrap_text(text, scale, max_width)
    if max_lines is not None:
        lines = lines[:max_lines]
    line_h = GLYPH_H * scale + line_gap
    for i, line in enumerate(lines):
        draw_text(cv, x, y + i * line_h, line, scale, color, bold)
    return y + len(lines) * line_h


# =====================================================================
# Primitive icons (drawn inside a square box at x, y with side `s`)
# =====================================================================

def icon_globe(cv, x, y, s, color):
    cx, cy, r = x + s // 2, y + s // 2, s // 2 - 4
    cv.circle_outline(cx, cy, r, color, 4)
    cv.line(cx - r, cy, cx + r, cy, color, 3)
    for frac in (0.45, 0.8):
        dy = int(r * frac)
        half = int((r * r - dy * dy) ** 0.5)
        cv.line(cx - half, cy - dy, cx + half, cy - dy, color, 3)
        cv.line(cx - half, cy + dy, cx + half, cy + dy, color, 3)
    for frac in (0.4, 0.75):
        dx = int(r * frac)
        half = int((r * r - dx * dx) ** 0.5)
        cv.line(cx - dx, cy - half, cx - dx, cy + half, color, 3)
        cv.line(cx + dx, cy - half, cx + dx, cy + half, color, 3)
    cv.line(cx, cy - r, cx, cy + r, color, 3)


def icon_chart(cv, x, y, s, color):
    base = y + s - 8
    heights = [0.35, 0.55, 0.45, 0.8]
    bw = s // 6
    for i, hf in enumerate(heights):
        bh = int((s - 16) * hf)
        cv.fill_rect(x + 8 + i * (bw + 6), base - bh, bw, bh, color)
    cv.line(x + 4, base, x + s - 4, base, color, 4)
    cv.line(x + 8, y + int(s * 0.45), x + s - 10, y + 8, RED, 4)
    cv.line(x + s - 10, y + 8, x + s - 24, y + 10, RED, 4)
    cv.line(x + s - 10, y + 8, x + s - 12, y + 22, RED, 4)


def icon_sun(cv, x, y, s, color):
    cx, cy = x + s // 2, y + s // 2
    cv.fill_circle(cx, cy, s // 5, color)
    import math
    for k in range(8):
        a = k * math.pi / 4
        x0 = cx + int(math.cos(a) * (s // 5 + 6))
        y0 = cy + int(math.sin(a) * (s // 5 + 6))
        x1 = cx + int(math.cos(a) * (s // 2 - 4))
        y1 = cy + int(math.sin(a) * (s // 2 - 4))
        cv.line(x0, y0, x1, y1, color, 5)


def icon_chip(cv, x, y, s, color):
    m = s // 5
    cv.fill_rect(x + m, y + m, s - 2 * m, s - 2 * m, color)
    cv.fill_rect(x + m + 10, y + m + 10, s - 2 * m - 20, s - 2 * m - 20, WHITE)
    for i in range(4):
        p = x + m + 8 + i * ((s - 2 * m - 16) // 3)
        cv.fill_rect(p, y + 4, 5, m - 4, color)
        cv.fill_rect(p, y + s - m, 5, m - 4, color)
        q = y + m + 8 + i * ((s - 2 * m - 16) // 3)
        cv.fill_rect(x + 4, q, m - 4, 5, color)
        cv.fill_rect(x + s - m, q, m - 4, 5, color)


def icon_cross(cv, x, y, s, color):
    cx, cy = x + s // 2, y + s // 2
    cv.circle_outline(cx, cy, s // 2 - 4, color, 4)
    t = s // 7
    cv.fill_rect(cx - t // 2, cy - s // 4, t, s // 2, color)
    cv.fill_rect(cx - s // 4, cy - t // 2, s // 2, t, color)


def icon_rocket(cv, x, y, s, color):
    cx = x + s // 2
    # body: triangle nose + rectangle
    for i in range(s // 3):
        half = int((i / max(1, s // 3)) * (s // 5))
        cv.fill_rect(cx - half, y + 6 + i, 2 * half + 1, 1, color)
    cv.fill_rect(cx - s // 5, y + 6 + s // 3, 2 * (s // 5), s // 3, color)
    cv.fill_circle(cx, y + s // 3, s // 10, WHITE)
    # fins + flame
    cv.line(cx - s // 5, y + s * 2 // 3, cx - s // 3, y + s - 18, color, 6)
    cv.line(cx + s // 5, y + s * 2 // 3, cx + s // 3, y + s - 18, color, 6)
    cv.fill_circle(cx, y + s - 12, s // 9, GOLD)


def icon_ball(cv, x, y, s, color):
    cx, cy, r = x + s // 2, y + s // 2, s // 2 - 4
    cv.circle_outline(cx, cy, r, color, 4)
    cv.fill_circle(cx, cy, s // 7, color)
    import math
    for k in range(5):
        a = k * 2 * math.pi / 5 - math.pi / 2
        px = cx + int(math.cos(a) * r * 0.62)
        py = cy + int(math.sin(a) * r * 0.62)
        cv.fill_circle(px, py, s // 12, color)
        cv.line(cx, cy, px, py, color, 3)


def icon_building(cv, x, y, s, color):
    # pediment + pillars + base
    for i in range(s // 5):
        half = int((i / max(1, s // 5)) * (s // 2 - 6))
        cv.fill_rect(x + s // 2 - half, y + 4 + i, 2 * half + 1, 1, color)
    top = y + 6 + s // 5
    cv.fill_rect(x + 6, top, s - 12, 6, color)
    for i in range(4):
        px = x + 12 + i * ((s - 24) // 3)
        cv.fill_rect(px, top + 8, 7, s - (top - y) - 24, color)
    cv.fill_rect(x + 6, y + s - 12, s - 12, 7, color)


def icon_star(cv, x, y, s, color):
    import math
    cx, cy = x + s // 2, y + s // 2
    pts = []
    for k in range(10):
        a = k * math.pi / 5 - math.pi / 2
        rr = (s // 2 - 4) if k % 2 == 0 else (s // 5)
        pts.append((cx + int(math.cos(a) * rr), cy + int(math.sin(a) * rr)))
    for i in range(10):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % 10]
        cv.line(x0, y0, x1, y1, color, 5)


def icon_crosshair(cv, x, y, s, color):
    cx, cy = x + s // 2, y + s // 2
    cv.circle_outline(cx, cy, s // 2 - 4, color, 3)
    cv.fill_circle(cx, cy, max(2, s // 12), color)
    cv.line(cx, y + 2, cx, y + s // 4, color, 3)
    cv.line(cx, y + 3 * s // 4, cx, y + s - 2, color, 3)
    cv.line(x + 2, cy, x + s // 4, cy, color, 3)
    cv.line(x + 3 * s // 4, cy, x + s - 2, cy, color, 3)


def icon_alert(cv, x, y, s, color):
    # triangle with exclamation
    cx = x + s // 2
    top = y + 4
    bot = y + s - 6
    half = s // 2 - 4
    cv.line(cx, top, cx - half, bot, color, 4)
    cv.line(cx, top, cx + half, bot, color, 4)
    cv.line(cx - half, bot, cx + half, bot, color, 4)
    cv.fill_rect(cx - 2, top + s // 4, 5, s // 3, color)
    cv.fill_circle(cx, bot - s // 8, 3, color)


ICONS = {
    "ECONOMY": icon_chart,
    "CLIMATE": icon_sun,
    "TECHNOLOGY": icon_chip,
    "HEALTH": icon_cross,
    "SPACE": icon_rocket,
    "SPORT": icon_ball,
    "POLITICS": icon_building,
    "CULTURE": icon_star,
    "CONFLICT": icon_crosshair,
    "DISASTER": icon_alert,
}


# =====================================================================
# Poster layout
# =====================================================================

def render():
    cv = Canvas(WIDTH, HEIGHT)
    cv.v_gradient(NAVY_TOP, NAVY_BOTTOM)

    # subtle dotted texture in the header band (deterministic pattern)
    for yy in range(0, 210, 26):
        for xx in range(13 if (yy // 26) % 2 else 0, WIDTH, 26):
            cv.fill_circle(xx, yy, 2, (30, 52, 92))

    margin = 40

    # --- top rule + date line ---------------------------------------
    cv.fill_rect(0, 0, WIDTH, 12, RED)
    draw_text(cv, margin, 30, "SUNDAY 29 NOVEMBER 2026", 3, GOLD, bold=True)
    edition = "DAILY BRIEFING"
    draw_text(cv, WIDTH - margin - text_width(edition, 3), 30, edition, 3, WHITE)

    # --- masthead ----------------------------------------------------
    y = 66
    draw_text_centered(cv, WIDTH // 2, y, MASTHEAD, 6, WHITE, bold=True)
    y += GLYPH_H * 6 + 12
    subtitle = "46 STORIES - 32 REGIONS - ONE DAY OF WORLD NEWS"
    sub_scale = 3
    sub_w = text_width(subtitle, sub_scale)
    rule_y = y + (GLYPH_H * sub_scale) // 2
    cv.fill_rect(margin, rule_y, (WIDTH - sub_w) // 2 - margin - 20, 3, GOLD)
    cv.fill_rect(WIDTH // 2 + sub_w // 2 + 20, rule_y,
                 (WIDTH - sub_w) // 2 - margin - 20, 3, GOLD)
    draw_text_centered(cv, WIDTH // 2, y, subtitle, sub_scale, GOLD)
    y += GLYPH_H * sub_scale + 18

    # --- hero top story (full width) ---------------------------------
    hero_h = 132
    accent = CATEGORY_COLORS.get(HERO["category"].upper(), DEFAULT_ACCENT)
    cv.rounded_rect(margin + 6, y + 8, WIDTH - 2 * margin, hero_h, 16, (8, 14, 30))
    cv.rounded_rect(margin, y, WIDTH - 2 * margin, hero_h, 16, CARD_BG)
    cv.fill_rect(margin + 16, y, WIDTH - 2 * margin - 32, 9, accent)
    cv.fill_circle(margin + 16, y + 9, 9, accent)
    cv.fill_circle(WIDTH - margin - 16, y + 9, 9, accent)
    hx = margin + 26
    hy = y + 24
    tag = "TOP STORY - " + HERO["region"] + " - 29 NOV"
    pill_w = text_width(tag, 2) + 26
    cv.rounded_rect(hx, hy, pill_w, 30, 15, RED)
    draw_text(cv, hx + 13, hy + (30 - GLYPH_H * 2) // 2, tag, 2, WHITE, bold=True)
    icon_fn = ICONS.get(HERO["category"].upper(), icon_globe)
    icon_fn(cv, WIDTH - margin - 26 - 56, hy - 8, 56, accent)
    hy += 42
    hy = draw_wrapped(cv, hx, hy, HERO["headline"], 3, INK,
                      WIDTH - 2 * margin - 52, line_gap=5, bold=True, max_lines=2)
    hy += 4
    draw_wrapped(cv, hx, hy, HERO["caption"], 2, MUTED,
                 WIDTH - 2 * margin - 52, line_gap=5, max_lines=1)
    y += hero_h + 16

    # --- story grid: 3 columns x 15 rows ------------------------------
    cols, rows = 3, 15
    gap = 12
    grid_top = y
    grid_bottom = HEIGHT - 110
    card_w = (WIDTH - 2 * margin - (cols - 1) * gap) // cols
    card_h = (grid_bottom - grid_top - (rows - 1) * gap) // rows
    items = NEWS_ITEMS[:cols * rows]
    for idx, item in enumerate(items):
        col, row = idx % cols, idx // cols
        cx0 = margin + col * (card_w + gap)
        cy0 = grid_top + row * (card_h + gap)
        cat = item["category"].upper()
        accent = CATEGORY_COLORS.get(cat, DEFAULT_ACCENT)

        cv.rounded_rect(cx0 + 4, cy0 + 5, card_w, card_h, 10, (8, 14, 30))
        cv.rounded_rect(cx0, cy0, card_w, card_h, 10, CARD_BG)
        cv.fill_rect(cx0 + 10, cy0, card_w - 20, 6, accent)
        cv.fill_circle(cx0 + 10, cy0 + 6, 6, accent)
        cv.fill_circle(cx0 + card_w - 10, cy0 + 6, 6, accent)

        pad = 12
        inner_x = cx0 + pad
        inner_w = card_w - 2 * pad
        ty = cy0 + 10

        # region + category tag (scale 1), icon top-right
        tag = item["region"] + " - " + cat
        draw_text(cv, inner_x, ty, tag, 1, accent, bold=True)
        icon_fn = ICONS.get(cat, icon_globe)
        icon_fn(cv, cx0 + card_w - pad - 22, ty - 3, 22, accent)
        ty += GLYPH_H + 4

        # headline (bold scale 2, up to 2 lines)
        ty = draw_wrapped(cv, inner_x, ty, item["headline"], 2, INK,
                          inner_w, line_gap=2, bold=True, max_lines=2)
        ty += 2
        # caption (scale 1, up to 2 lines)
        draw_wrapped(cv, inner_x, ty, item["caption"], 1, MUTED,
                     inner_w, line_gap=2, max_lines=1)

    # --- ticker bar ---------------------------------------------------
    ticker_y = HEIGHT - 96
    cv.fill_rect(0, ticker_y, WIDTH, 46, RED)
    label = "29 NOV 2026"
    cv.fill_rect(margin - 10, ticker_y + 7, text_width(label, 3) + 24, 32, WHITE)
    draw_text(cv, margin + 2, ticker_y + 7 + (32 - GLYPH_H * 3) // 2, label, 3, RED, bold=True)
    tick_x = margin + text_width(label, 3) + 40
    tick_scale = 2
    tick_text = "SPAIN ELECTION - EBOLA IN CONGO - LA QUAKE - BLACK FRIDAY $13.1B - PAKISTAN TROOPS TO SAUDI - NVIDIA HEARINGS"
    while text_width(tick_text, tick_scale) > WIDTH - tick_x - margin and len(tick_text) > 4:
        tick_text = tick_text[:-4]
    draw_text(cv, tick_x, ticker_y + (46 - GLYPH_H * tick_scale) // 2, tick_text, tick_scale, WHITE)

    # --- footer -------------------------------------------------------
    foot_y = ticker_y + 46 + 12
    sources = "SOURCES: BBC - AP - REUTERS - WASHINGTON POST - AL JAZEERA - NBC - SKY - TIMES"
    draw_text_centered(cv, WIDTH // 2, foot_y, sources, 2, (150, 170, 205))

    return cv


# Minimal deterministic PNG encoder (RGB8, filter 0, zlib level 9)
# =====================================================================

def _chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data
            + struct.pack(">I", binascii.crc32(tag + data) & 0xFFFFFFFF))


def encode_png(cv):
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)  # filter: none
        raw += cv.px[y * stride:(y + 1) * stride]
    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    idat = zlib.compress(bytes(raw), 9)
    return (b"\x89PNG\r\n\x1a\n"
            + _chunk(b"IHDR", ihdr)
            + _chunk(b"IDAT", idat)
            + _chunk(b"IEND", b""))


OUT_W, OUT_H = 819, 1024  # within the gate's 1024x1024 limit


def downscale(cv, out_w, out_h):
    """Area-average downscale of the RGB buffer (deterministic)."""
    out = Canvas(out_w, out_h)
    x_ratio = cv.w / out_w
    y_ratio = cv.h / out_h
    for oy in range(out_h):
        y0 = oy * y_ratio
        y1 = y0 + y_ratio
        sy0 = int(y0)
        sy1 = min(cv.h - 1, int(y1))
        for ox in range(out_w):
            x0 = ox * x_ratio
            x1 = x0 + x_ratio
            sx0 = int(x0)
            sx1 = min(cv.w - 1, int(x1))
            r = g = b = 0.0
            wsum = 0.0
            for sy in range(sy0, sy1 + 1):
                wy = min(y1, sy + 1) - max(y0, sy)
                if wy <= 0:
                    continue
                row = sy * cv.w * 3
                for sx in range(sx0, sx1 + 1):
                    wx = min(x1, sx + 1) - max(x0, sx)
                    if wx <= 0:
                        continue
                    w = wx * wy
                    i = row + sx * 3
                    r += cv.px[i] * w
                    g += cv.px[i + 1] * w
                    b += cv.px[i + 2] * w
                    wsum += w
            oi = (oy * out_w + ox) * 3
            out.px[oi] = int(r / wsum + 0.5)
            out.px[oi + 1] = int(g / wsum + 0.5)
            out.px[oi + 2] = int(b / wsum + 0.5)
    return out


def main():
    cv = downscale(render(), OUT_W, OUT_H)
    png = encode_png(cv)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    try:
        os.makedirs(out_dir, exist_ok=True)
        out_path = os.path.join(out_dir, "entry.png")
        with open(out_path, "wb") as fh:
            fh.write(png)
    except OSError:
        out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "news.png")
        with open(out_path, "wb") as fh:
            fh.write(png)
    print(f"wrote {out_path} ({len(png)} bytes, {cv.w}x{cv.h})")


if __name__ == "__main__":
    main()
