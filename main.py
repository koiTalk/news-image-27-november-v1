#!/usr/bin/env python3
"""news-image-20261127 v2 — "Full Day Prism".

One 1024x1024 PNG, max 1 MiB, written to /output/entry.png.
Stdlib only, no network, fully deterministic (two runs -> identical bytes).

Content: 45 stories from Friday 27 November 2026, cutoff 21:00 WIB
(3 lead + 14 medium + 28 Also Today). 42 stories carried over from v1,
3 new (Hormuz, Karachi, Cairo), 6 updated in place (Trump, Gaza,
nor'easter, 155 drones, Brent, Jazan). Map pins are COMPUTED from the
real lat/lon in the curation file via an equirectangular projection —
never placed by hand.

Output path is resolved from this file's location, never from the
working directory: /output/entry.png when /output exists (grader),
otherwise <repo-parent>/output/entry.png.
"""

import math
import struct
import unicodedata
import zlib
from pathlib import Path

W = H = 1024

# ---------------------------------------------------------------- colours
PAPER = (246, 241, 231)
INK = (26, 26, 26)
MUTED = (96, 90, 80)
RED = (179, 39, 30)
NAVY = (20, 50, 79)
GOLD = (212, 175, 105)
OCEAN = (213, 229, 241)
LAND = (228, 214, 177)
LAND_EDGE = (178, 158, 118)
GRID = (192, 207, 222)
CARD = (255, 255, 255)
CARD_EDGE = (205, 196, 175)
ROW_ALT = (238, 231, 216)
SLATE = (64, 64, 60)

# ---------------------------------------------------------------- 5x7 font
# Each glyph: 7 rows, 5 bits each (bit 4 = leftmost pixel).
FONT = {
    "A": (0x0E, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11),
    "B": (0x1E, 0x11, 0x11, 0x1E, 0x11, 0x11, 0x1E),
    "C": (0x0E, 0x11, 0x10, 0x10, 0x10, 0x11, 0x0E),
    "D": (0x1E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x1E),
    "E": (0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x1F),
    "F": (0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x10),
    "G": (0x0E, 0x11, 0x10, 0x17, 0x11, 0x11, 0x0F),
    "H": (0x11, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11),
    "I": (0x0E, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0E),
    "J": (0x07, 0x02, 0x02, 0x02, 0x02, 0x12, 0x0C),
    "K": (0x11, 0x12, 0x14, 0x18, 0x14, 0x12, 0x11),
    "L": (0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x1F),
    "M": (0x11, 0x1B, 0x15, 0x15, 0x11, 0x11, 0x11),
    "N": (0x11, 0x19, 0x15, 0x13, 0x11, 0x11, 0x11),
    "O": (0x0E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E),
    "P": (0x1E, 0x11, 0x11, 0x1E, 0x10, 0x10, 0x10),
    "Q": (0x0E, 0x11, 0x11, 0x11, 0x15, 0x12, 0x0D),
    "R": (0x1E, 0x11, 0x11, 0x1E, 0x14, 0x12, 0x11),
    "S": (0x0F, 0x10, 0x10, 0x0E, 0x01, 0x01, 0x1E),
    "T": (0x1F, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04),
    "U": (0x11, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E),
    "V": (0x11, 0x11, 0x11, 0x11, 0x11, 0x0A, 0x04),
    "W": (0x11, 0x11, 0x11, 0x15, 0x15, 0x1B, 0x11),
    "X": (0x11, 0x11, 0x0A, 0x04, 0x0A, 0x11, 0x11),
    "Y": (0x11, 0x11, 0x0A, 0x04, 0x04, 0x04, 0x04),
    "Z": (0x1F, 0x01, 0x02, 0x04, 0x08, 0x10, 0x1F),
    "0": (0x0E, 0x11, 0x13, 0x15, 0x19, 0x11, 0x0E),
    "1": (0x04, 0x0C, 0x04, 0x04, 0x04, 0x04, 0x0E),
    "2": (0x0E, 0x11, 0x01, 0x06, 0x08, 0x10, 0x1F),
    "3": (0x1F, 0x02, 0x04, 0x02, 0x01, 0x11, 0x0E),
    "4": (0x02, 0x06, 0x0A, 0x12, 0x1F, 0x02, 0x02),
    "5": (0x1F, 0x10, 0x1E, 0x01, 0x01, 0x11, 0x0E),
    "6": (0x06, 0x08, 0x10, 0x1E, 0x11, 0x11, 0x0E),
    "7": (0x1F, 0x01, 0x02, 0x04, 0x08, 0x08, 0x08),
    "8": (0x0E, 0x11, 0x11, 0x0E, 0x11, 0x11, 0x0E),
    "9": (0x0E, 0x11, 0x11, 0x0F, 0x01, 0x02, 0x0C),
    " ": (0, 0, 0, 0, 0, 0, 0),
    ".": (0, 0, 0, 0, 0, 0x0C, 0x0C),
    ",": (0, 0, 0, 0, 0x0C, 0x04, 0x08),
    ":": (0, 0x0C, 0x0C, 0, 0x0C, 0x0C, 0),
    ";": (0, 0x0C, 0x0C, 0, 0x0C, 0x04, 0x08),
    "'": (0x04, 0x04, 0x08, 0, 0, 0, 0),
    '"': (0x0A, 0x0A, 0x0A, 0, 0, 0, 0),
    "!": (0x04, 0x04, 0x04, 0x04, 0x04, 0, 0x04),
    "?": (0x0E, 0x11, 0x01, 0x02, 0x04, 0, 0x04),
    "-": (0, 0, 0, 0x1F, 0, 0, 0),
    "(": (0x02, 0x04, 0x08, 0x08, 0x08, 0x04, 0x02),
    ")": (0x08, 0x04, 0x02, 0x02, 0x02, 0x04, 0x08),
    "/": (0x01, 0x01, 0x02, 0x04, 0x08, 0x10, 0x10),
    "%": (0x19, 0x19, 0x02, 0x04, 0x08, 0x13, 0x13),
    "$": (0x04, 0x0F, 0x14, 0x0E, 0x05, 0x1E, 0x04),
    "&": (0x0C, 0x12, 0x14, 0x08, 0x15, 0x12, 0x0D),
    "+": (0, 0x04, 0x04, 0x1F, 0x04, 0x04, 0),
    "=": (0, 0, 0x1F, 0, 0x1F, 0, 0),
    "*": (0, 0x04, 0x15, 0x0E, 0x15, 0x04, 0),
    "#": (0x0A, 0x0A, 0x1F, 0x0A, 0x1F, 0x0A, 0x0A),
}


def clean(text):
    """ASCII-uppercase the text; dashes/quotes collapse to font glyphs."""
    text = unicodedata.normalize("NFKD", text)
    text = text.encode("ascii", "ignore").decode("ascii")
    text = text.replace("\u2014", "-").replace("\u2013", "-")
    return text.upper()


def text_w(text, s):
    return len(clean(text)) * 6 * s


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bytes(bg) * (w * h))

    def _off(self, x, y):
        return (y * self.w + x) * 3

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            o = self._off(x, y)
            self.px[o:o + 3] = bytes(c)

    def fill_rect(self, x, y, w, h, c):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(c) * (x1 - x0)
        for yy in range(y0, y1):
            o = self._off(x0, yy)
            self.px[o:o + len(row)] = row

    def hline(self, x0, x1, y, c):
        if x0 > x1:
            x0, x1 = x1, x0
        self.fill_rect(x0, y, x1 - x0 + 1, 1, c)

    def vline(self, x, y0, y1, c):
        if y0 > y1:
            y0, y1 = y1, y0
        self.fill_rect(x, y0, 1, y1 - y0 + 1, c)

    def line(self, x0, y0, x1, y1, c):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        while True:
            self.set(x0, y0, c)
            if x0 == x1 and y0 == y1:
                return
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, c):
        for dy in range(-r, r + 1):
            dx = int(math.sqrt(max(0, r * r - dy * dy)))
            self.hline(cx - dx, cx + dx, cy + dy, c)

    def ring(self, cx, cy, r, c):
        for a in range(360):
            t = math.radians(a)
            self.set(cx + int(r * math.cos(t)), cy + int(r * math.sin(t)), c)

    def polyline(self, pts, c):
        for i in range(len(pts)):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % len(pts)]
            self.line(x0, y0, x1, y1, c)

    def fill_poly(self, pts, c):
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        for y in range(max(0, min(ys)), min(self.h - 1, max(ys)) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.hline(int(math.ceil(xs[i])), int(math.floor(xs[i + 1])), y, c)

    def text(self, x, y, s, c, raw):
        t = clean(raw)
        cx = x
        for ch in t:
            g = FONT.get(ch)
            if g is None:
                cx += 6 * s
                continue
            for ry, bits in enumerate(g):
                for col in range(5):
                    if bits & (1 << (4 - col)):
                        self.fill_rect(cx + col * s, y + ry * s, s, s, c)
            cx += 6 * s
        return cx - x

    def text_center(self, y, s, c, raw, cx=W // 2):
        w = text_w(raw, s)
        self.text(cx - w // 2, y, s, c, raw)


def wrap(text, width_chars):
    words, lines, cur = clean(text).split(), [], ""
    for wd in words:
        nxt = wd if not cur else cur + " " + wd
        if len(nxt) <= width_chars:
            cur = nxt
        else:
            if cur:
                lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------- stories
# (num, title, detail, lat, lon) — lat/lon None = no single location.
LEADS = [
    (1, "HORMUZ: TANKER HITS MINE",
     "IRGC NAVY SAYS A TANKER HIT A SEA MINE NEAR GHAVAM ISLAND IN THE "
     "STRAIT OF HORMUZ AND CAUGHT FIRE; A SECOND TANKER TURNED BACK. NO "
     "SHIP NAME, FLAG OR CASUALTIES GIVEN. NO INDEPENDENT CONFIRMATION YET.",
     26.57, 56.25),
    (2, "TRUMP: 'VICTORY AT HAND'",
     "IN A THANKSGIVING CALL FROM MAR-A-LAGO ON 26 NOV (US), TRUMP SAID "
     "VICTORY OVER IRAN WAS 'AT HAND' AND THE WAR COULD END 'WHENEVER I "
     "WANT', WHILE OFFERING TEHRAN 'EVERY CHANCE' TO MAKE PEACE. NO NEW "
     "DEAL. 26-27 NOV.",
     26.68, -80.04),
    (3, "ISRAEL: MOVE 1M GAZANS?",
     "DEFENCE MINISTER KATZ THREATENED: HAMAS DISARMS VOLUNTARILY OR "
     "ISRAEL WILL DO IT BY FORCE, INCLUDING MOVING 1M GAZANS SOUTH. "
     "OVERNIGHT STRIKES KILLED 8 IN GAZA CITY AND CENTRAL GAZA, HEALTH "
     "OFFICIALS SAID.",
     31.50, 34.47),
]

MEDIUM = [
    (4, "NOR'EASTER: 675K STILL WITHOUT POWER",
     "PA, NJ HARDEST HIT; PEAK NEAR 1M. MARKETS REOPENED FOR A SHORT SESSION.",
     39.95, -75.17),
    (5, "EU BUDGET: MERZ EYES DEAL BY YEAR-END",
     "LEADERS FAILED TO AGREE THE 1.58TN EURO BUDGET; SWEDEN WALKED OUT OF TALKS.",
     50.85, 4.35),
    (6, "NZ COALITION ONE SEAT SHORT",
     "FINAL RESULTS: 65 OF 130 SEATS. LUXON NEEDS THE OPPORTUNITY PARTY (7 SEATS).",
     -41.29, 174.78),
    (7, "SEOUL RETURNS SIX NORTH KOREANS",
     "SIX SENT BACK BY SEA AFTER THEIR BOAT DRIFTED OFF EAST COAST; A SEVENTH STAYED.",
     37.57, 126.98),
    (8, "CHINA TESTS TAIWAN LANDING DRILL",
     "WEEKS-LONG AMPHIBIOUS DRILL IN DACHENG BAY LINKS CIVILIAN SHIPS INTO A BRIDGE.",
     26.08, 119.30),
    (9, "ERDOGAN RATIFIES MECCA DEFENCE PACT",
     "TURKEY COMPLETES RATIFICATION OF THE PACT WITH PAKISTAN AND SAUDI ARABIA.",
     39.93, 32.86),
    (10, "JAPAN EYES $350BN FIVE-YEAR DEFENCE PLAN",
     "TOKYO WEIGHS 56.3TN YEN FROM FY2027, BELOW WHAT DEFENCE OFFICIALS SOUGHT.",
     35.68, 139.69),
    (11, "BRENT $97.71, FIRST WEEKLY GAIN IN FOUR",
     "UP $1.14 TO ITS HIGHEST SINCE 6 NOV AS MIDEAST CONFLICT THREATENS SUPPLY.",
     51.51, -0.13),
    (12, "RUPEE RALLY FACES OIL TEST",
     "UP 2.6% THIS MONTH, ASIA'S TOP PERFORMER; $16BN FOREIGN INFLOWS CUSHION IT.",
     19.08, 72.88),
    (13, "AUSTRALIA SANCTIONS TWO IRAN AGENTS",
     "COUNTERTERRORISM FINANCING SANCTIONS OVER ANTISEMITIC ATTACKS LINKED TO THE IRGC.",
     -35.28, 149.13),
    (14, "DAYCARE HEAD JAILED NINE YEARS",
     "YOGYAKARTA COURT: NINE YEARS FOR UNLICENSED DAYCARE NEGLIGENCE AND CHILD ABUSE.",
     -7.80, 110.37),
    (15, "RUSSIA FIRES 155 DRONES, 83 JET SHAHED",
     "UKRAINE DOWNS 110 OF 155; HITS IN 27 PLACES; ONE MAN KILLED IN ZAPORIZHZHIA.",
     50.45, 30.52),
    (16, "NFL: THREE LAST-SECOND FINISHES",
     "BEARS 39-35 LIONS; EAGLES 39-38 COWBOYS; BILLS 13-10 CHIEFS, ALL IN FINAL SECONDS.",
     42.33, -83.05),
    (17, "KARACHI COLLAPSE TOLL RISES TO EIGHT",
     "SIX-STOREY BUILDING FELL 25 NOV; 8 BODIES OUT, ABOUT 10 STILL MISSING BY FRIDAY.",
     24.86, 67.01),
]

ALSO = [
    (18, "ARGENTINA BANS CENTRAL-BANK FUNDING",
     "BAN ON THE CENTRAL BANK PRINTING MONEY TO FUND THE GOVERNMENT.",
     -34.60, -58.38),
    (19, "AFP HIT BY CYBERATTACK, PLATFORM DOWN",
     "CYBERATTACK SHUTS ITS CONTENT PLATFORM FOR CLIENTS.",
     48.85, 2.35),
    (20, "COSTA RICA BARS UN RAPPORTEUR",
     "BARS ENTRY TO A UN RAPPORTEUR, CITING LINKS TO TERRORIST ACTS.",
     9.93, -84.09),
    (21, "DUTERTE TRIAL: VICTIMS' FAMILIES SPEAK",
     "FAMILIES OF DRUG-WAR VICTIMS SEEK JUSTICE AS ICC TRIAL NEARS.",
     52.07, 4.30),
    (22, "EU PICKS HERNANDEZ DE COS AS ECB CHIEF",
     "SPAIN'S HERNANDEZ DE COS SUCCEEDS LAGARDE AS ECB PRESIDENT.",
     50.11, 8.68),
    (23, "KENYA COURT HALTS EBOLA CENTRE",
     "COURT SUSPENDS US-FUNDED EBOLA QUARANTINE CENTRE BUILD.",
     -1.29, 36.82),
    (24, "KENYAN CULT LEADER GUILTY OF TERROR",
     "CULT LEADER CONVICTED OF TERRORISM; FACES UP TO 200 YEARS.",
     -3.22, 40.12),
    (25, "GUINEA-BISSAU DELAYS VOTE TO 2028",
     "ELECTIONS DELAYED UNTIL 2028.",
     11.86, -15.58),
    (26, "NIGERIA COMMUNAL VIOLENCE TOLL 74",
     "COMMUNAL VIOLENCE LEAVES 74 PEOPLE DEAD.",
     9.06, 7.49),
    (27, "MEXICO BLASTS DEA, CHALLENGES SPACEX",
     "PRESIDENT BLASTS DEA OVER TIP LINES AND CHALLENGES SPACEX.",
     19.43, -99.13),
    (28, "UK TRAIN STABBER GUILTY, 14 COUNTS",
     "ANTHONY WILLIAMS, 33, GUILTY OF 14 ATTEMPTED MURDERS.",
     52.20, 0.12),
    (29, "LONDON TUBE 24-HOUR STRIKE BEGINS",
     "24-HOUR STRIKE BEGINS; LONDON FACES DISRUPTION.",
     51.51, -0.13),
    (30, "IMPERIAL BRANDS TALK LIFTS JT SHARES",
     "JAPAN TOBACCO UP 2% ON TAKEOVER TALK; ALTRIA WEIGHS CASH BID.",
     51.51, -0.13),
    (31, "ASIAN SHARES STEADY, DOLLAR UP",
     "ASIAN SHARES STEADY; DOLLAR SET FOR THIRD MONTHLY GAIN.",
     None, None),
    (32, "HK FIRE ANNIVERSARY, NO CEREMONY",
     "A YEAR AFTER THE WANG FUK FIRE KILLED 168; NO OFFICIAL CEREMONY.",
     22.32, 114.17),
    (33, "DRC EBOLA CASES PASS 12,000",
     "CASES PASS 12,000, WITH 5,904 DEATHS; WHO STAFF EVACUATED.",
     1.57, 30.25),
    (34, "BOGOR MINE: 13 DEAD, 13 TRAPPED",
     "FLOODED GOLD MINE SEARCH GOES ON: 13 DEAD, 13 STILL TRAPPED.",
     -6.68, 106.75),
    (35, "JAZAN REFINERY HIT, 1 NEPALI KILLED",
     "ARAMCO REFINERY HIT 26 NOV, CONFIRMED; 1 NEPALI WORKER KILLED.",
     16.89, 42.55),
    (36, "AIRLINES STRAINED BY FUEL SHOCK",
     "JET-FUEL SURGE STRAINS AIRLINES; SOME ANNOUNCE INSOLVENCIES.",
     None, None),
    (37, "N. KOREA TO SHUT SWISS OFFICE",
     "MOVES TO SHUT ITS SWISS DIPLOMATIC OFFICE.",
     39.03, 125.75),
    (38, "SERBIA CALLS VOTE FOR 27 DECEMBER",
     "PRESIDENTIAL ELECTION CALLED FOR 27 DECEMBER.",
     44.82, 20.45),
    (39, "GEORGIA PROTESTS, RUSSIA ACCUSED",
     "PRO-EU PROTESTS AS RUSSIA IS ACCUSED OVER OCCUPIED LAND.",
     41.72, 44.79),
    (40, "IRAQ JAILS 8 FRENCH IS MEMBERS FOR LIFE",
     "EIGHT FRENCH CITIZENS GET LIFE FOR BELONGING TO ISLAMIC STATE.",
     33.31, 44.36),
    (41, "YEMEN ARMY CLASHES 80KM FROM SANAA",
     "ARMY REPORTS FIGHTING 80KM FROM SANAA; 13,000+ DEAD SINCE AUG.",
     15.35, 44.21),
    (42, "SPACEX CLEARED FOR 1M SATELLITES",
     "APPROVED TO DEPLOY 1M SATELLITES FOR DATA CENTRES IN SPACE.",
     33.92, -118.35),
    (43, "NHS WARNS OF 'HORRIBLE' FLU SPIKE",
     "FLU ADMISSIONS HIGHEST FOR THE TIME OF YEAR SINCE BEFORE COVID.",
     51.51, -0.13),
    (44, "BLACK FRIDAY: EARLY DEALS, AI NUDGES",
     "EARLY DEALS, ESSENTIALS IN CARTS, AND AI NUDGING CLICKS.",
     None, None),
    (45, "CAIRO: DRIVER, 21, HELD OVER FATAL FIRE",
     "TANKER FIRE KILLED 31 ON 25 NOV; DRIVER HELD 26 NOV. 25-26 NOV.",
     30.09, 31.20),
]

# The 9 key locations the brief requires as numbered map pins.
KEY_PINS = {1, 2, 3, 4, 11, 15, 17, 35, 45}
# Badge offsets (label placement only — pin dots stay at computed lat/lon).
BADGE_OFF = {1: (14, -14), 2: (14, -14), 3: (-16, -14), 4: (14, -14),
             11: (16, -12), 15: (14, -14), 17: (14, 12), 35: (14, 12),
             45: (16, 12)}

# Rough continent outlines, (lon, lat). Rendered equirectangular.
CONTINENTS = [
    [(-168, 66), (-140, 70), (-120, 71), (-95, 80), (-85, 76), (-75, 72),
     (-65, 60), (-55, 52), (-60, 46), (-70, 42), (-75, 35), (-80, 26),
     (-84, 30), (-90, 21), (-97, 16), (-105, 20), (-110, 24), (-120, 34),
     (-125, 48), (-135, 58), (-155, 58), (-165, 60)],
    [(-58, 64), (-52, 60), (-43, 60), (-40, 64), (-32, 68), (-22, 70),
     (-25, 74), (-40, 76), (-55, 76), (-68, 74)],
    [(-80, 10), (-75, 5), (-70, 0), (-60, -5), (-50, 0), (-35, -8),
     (-40, -20), (-48, -28), (-58, -38), (-65, -45), (-70, -54),
     (-73, -40), (-72, -20), (-80, -5)],
    [(-17, 15), (-10, 30), (0, 35), (10, 37), (20, 32), (30, 31),
     (35, 28), (43, 12), (51, 10), (48, 0), (40, -10), (35, -20),
     (30, -30), (20, -35), (15, -28), (12, -18), (9, -1), (9, 4), (-8, 5)],
    [(-10, 36), (-9, 43), (-2, 48), (0, 50), (5, 58), (10, 59), (18, 56),
     (21, 55), (24, 58), (28, 60), (30, 70), (40, 68), (55, 69), (70, 72),
     (90, 75), (110, 76), (130, 72), (150, 70), (170, 67), (178, 65),
     (162, 60), (158, 52), (142, 50), (140, 40), (130, 42), (127, 35),
     (122, 30), (120, 22), (110, 20), (105, 10), (100, 8), (98, 15),
     (92, 21), (88, 22), (80, 8), (76, 10), (72, 20), (66, 25), (60, 25),
     (57, 27), (52, 29), (48, 30), (44, 29), (40, 36), (36, 36), (30, 36),
     (26, 40), (22, 38), (18, 40), (12, 44), (8, 44), (3, 43), (-2, 37),
     (-9, 37)],
    [(114, -22), (122, -14), (132, -12), (142, -11), (146, -19), (150, -23),
     (153, -27), (150, -37), (140, -38), (132, -32), (124, -33), (115, -35)],
    [(-5, 50), (-3, 53), (-5, 56), (-2, 58), (0, 53), (1, 51), (-3, 50)],
    [(130, 31), (133, 34), (137, 35), (140, 38), (142, 42), (144, 44),
     (141, 45), (139, 40), (136, 37), (132, 33)],
    [(95, 5), (99, 2), (103, -1), (106, -6), (110, -7), (114, -8),
     (118, -9), (122, -10), (126, -9), (130, -4), (134, -3), (138, -5),
     (141, -8), (136, -8), (131, -7), (126, -9), (121, -10), (116, -9),
     (111, -7), (106, -6), (101, -1), (96, 3)],
    [(167, -45), (170, -42), (174, -38), (177, -38), (174, -41), (169, -46)],
    [(44, -16), (47, -15), (50, -16), (49, -20), (45, -25), (43, -22)],
]

MAP_X, MAP_Y, MAP_W, MAP_H = 16, 78, 992, 190


def project(lat, lon):
    """Equirectangular: lat/lon -> pixel inside the map rect."""
    x = MAP_X + (lon + 180.0) / 360.0 * MAP_W
    y = MAP_Y + (90.0 - lat) / 180.0 * MAP_H
    return int(round(x)), int(round(y))


# ---------------------------------------------------------------- drawing
def draw_map(cv):
    cv.fill_rect(MAP_X, MAP_Y, MAP_W, MAP_H, OCEAN)
    for lon in range(-150, 181, 30):
        x = MAP_X + (lon + 180) / 360 * MAP_W
        cv.vline(int(x), MAP_Y, MAP_Y + MAP_H - 1, GRID)
    for lat in range(-60, 91, 30):
        y = MAP_Y + (90 - lat) / 180 * MAP_H
        cv.hline(MAP_X, MAP_X + MAP_W - 1, int(y), GRID)
    for poly in CONTINENTS:
        pts = [project(lat, lon) for lon, lat in poly]
        cv.fill_poly(pts, LAND)
        cv.polyline(pts, LAND_EDGE)
    cv.fill_rect(MAP_X, MAP_Y, MAP_W, 1, NAVY)
    cv.fill_rect(MAP_X, MAP_Y + MAP_H - 1, MAP_W, 1, NAVY)
    cv.fill_rect(MAP_X, MAP_Y, 1, MAP_H, NAVY)
    cv.fill_rect(MAP_X + MAP_W - 1, MAP_Y, 1, MAP_H, NAVY)

    # Pins: every located story gets a dot at its COMPUTED position.
    # The 9 key locations also get a numbered red badge (leader line).
    seen = {}
    for stories in (LEADS, MEDIUM, ALSO):
        for num, _t, _d, lat, lon in stories:
            if lat is None:
                continue
            key = (round(lat, 2), round(lon, 2))
            if key in seen:
                continue
            seen[key] = num
            px, py = project(lat, lon)
            if num in KEY_PINS:
                cv.circle(px, py, 4, RED)
                cv.ring(px, py, 4, CARD)
                dx, dy = BADGE_OFF[num]
                bx, by = px + dx, py + dy
                cv.line(px, py, bx, by, RED)
                cv.circle(bx, by, 9, RED)
                cv.ring(bx, by, 9, CARD)
                label = str(num)
                lw = len(label) * 6
                cv.text(bx - lw // 2, by - 3, 1, CARD, label)
            else:
                cv.circle(px, py, 3, NAVY)


def section_label(cv, y, text):
    cv.text(16, y, 1, RED, text)
    cv.hline(16 + text_w(text, 1) + 8, 1008, y + 3, RED)


def draw_leads(cv):
    section_label(cv, 274, "TOP STORIES")
    cw, gap = 324, 6
    for i, (num, title, body, _lat, _lon) in enumerate(LEADS):
        x = 16 + i * (cw + gap)
        y, h = 288, 106
        cv.fill_rect(x, y, cw, h, CARD)
        cv.fill_rect(x, y, cw, 3, RED)
        for xx in (x, x + cw - 1):
            cv.vline(xx, y, y + h - 1, CARD_EDGE)
        cv.hline(x, x + cw - 1, y + h - 1, CARD_EDGE)
        cv.circle(x + 16, y + 16, 10, RED)
        label = str(num)
        cv.text(x + 16 - len(label) * 3, y + 13, 1, CARD, label)
        # Title: one line, scale 2 (fits <= 26 chars in the card).
        cv.text(x + 32, y + 9, 2, NAVY, title)
        lines = wrap(body, 50)
        for j, ln in enumerate(lines[:7]):
            cv.text(x + 10, y + 32 + j * 9, 1, INK, ln)


def draw_rows(cv, stories, y0, row_h, badge_color, title_color):
    cols = [16, 516]
    per_col = (len(stories) + 1) // 2
    for idx, (num, title, detail, _lat, _lon) in enumerate(stories):
        col = idx // per_col
        row = idx % per_col
        x = cols[col]
        y = y0 + row * row_h
        if row % 2 == 1:
            cv.fill_rect(x, y, 492, row_h - 2, ROW_ALT)
        cv.fill_rect(x, y + 1, 18, 18, badge_color)
        label = str(num)
        cv.text(x + 9 - len(label) * 3, y + 5, 1, CARD, label)
        cv.text(x + 24, y + 1, 2, title_color, title)
        cv.text(x + 24, y + 16, 1, MUTED, detail)


def build():
    assert len(LEADS) + len(MEDIUM) + len(ALSO) == 45
    cv = Canvas(W, H, PAPER)

    # Header.
    cv.fill_rect(0, 0, W, 60, NAVY)
    cv.fill_rect(0, 60, W, 3, RED)
    cv.text_center(8, 3, CARD, "WORLD NEWS - FRIDAY 27 NOVEMBER 2026")
    cv.text_center(36, 2, GOLD,
                   "FULL DAY, 27 NOVEMBER 2026 - 45 STORIES - CUTOFF 21:00 WIB")

    # Map.
    cv.text(16, 66, 1, MUTED,
            "WORLD MAP - PINS COMPUTED FROM REAL LAT/LON; RED NUMBERS = KEY LOCATIONS")
    draw_map(cv)

    # Leads / medium / also.
    draw_leads(cv)
    section_label(cv, 400, "MORE TOP NEWS - 14 STORIES")
    draw_rows(cv, MEDIUM, 414, 28, NAVY, NAVY)
    section_label(cv, 616, "ALSO TODAY - 28 STORIES")
    draw_rows(cv, ALSO, 630, 26, SLATE, INK)

    # Footer — clear of the last Also Today row (ends y=994).
    cv.hline(16, 1008, 999, RED)
    cv.text(16, 1004, 1, MUTED,
            "SOURCES: REUTERS / AP / AFP / IANS / UKRINFORM / SPA / AL JAZEERA / BBC")
    cv.text(16, 1013, 1, MUTED,
            "HORMUZ: IRGC CLAIM, NOT INDEPENDENTLY CONFIRMED - ALL STORIES 27 NOV 2026 UNLESS DATED")
    return cv


# ---------------------------------------------------------------- PNG out
def png_bytes(cv):
    raw = bytearray()
    for y in range(cv.h):
        raw.append(0)
        o = y * cv.w * 3
        raw += cv.px[o:o + cv.w * 3]

    def chunk(typ, data):
        out = struct.pack(">I", len(data)) + typ + data
        out += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def output_path():
    if Path("/output").is_dir():
        return Path("/output/entry.png")
    root = Path(__file__).resolve().parent.parent
    outdir = root / "output"
    outdir.mkdir(parents=True, exist_ok=True)
    return outdir / "entry.png"


def main():
    data = png_bytes(build())
    out = output_path()
    out.write_bytes(data)
    print(f"wrote {out} ({len(data)} bytes)")


if __name__ == "__main__":
    main()
