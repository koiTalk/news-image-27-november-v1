#!/usr/bin/env python3
"""News image — Friday 27 November 2026. Stdlib only, no network.
Writes one 1024x1024 PNG to /output/entry.png (or MAKEFUN_OUTPUT_DIR).
42 stories: 3 lead + 12 medium + 27 also today. Cutoff 13:15 WIB / 06:15 UTC.
"""
import os, struct, zlib, binascii

W = 1024
H = 1024

# ---- 5x7 bitmap font, uppercase + digits + punctuation ----
F = {}
def _f(ch, rows):
    F[ch] = [int(r, 2) for r in rows]
_f('A', ["01110","10001","10001","11111","10001","10001","10001"])
_f('B', ["11110","10001","10001","11110","10001","10001","11110"])
_f('C', ["01110","10001","10000","10000","10000","10001","01110"])
_f('D', ["11110","10001","10001","10001","10001","10001","11110"])
_f('E', ["11111","10000","10000","11110","10000","10000","11111"])
_f('F', ["11111","10000","10000","11110","10000","10000","10000"])
_f('G', ["01110","10001","10000","10111","10001","10001","01111"])
_f('H', ["10001","10001","10001","11111","10001","10001","10001"])
_f('I', ["01110","00100","00100","00100","00100","00100","01110"])
_f('J', ["00111","00010","00010","00010","00010","10010","01100"])
_f('K', ["10001","10010","10100","11000","10100","10010","10001"])
_f('L', ["10000","10000","10000","10000","10000","10000","11111"])
_f('M', ["10001","11011","10101","10101","10001","10001","10001"])
_f('N', ["10001","11001","10101","10011","10001","10001","10001"])
_f('O', ["01110","10001","10001","10001","10001","10001","01110"])
_f('P', ["11110","10001","10001","11110","10000","10000","10000"])
_f('Q', ["01110","10001","10001","10001","10101","10010","01101"])
_f('R', ["11110","10001","10001","11110","10100","10010","10001"])
_f('S', ["01111","10000","10000","01110","00001","00001","11110"])
_f('T', ["11111","00100","00100","00100","00100","00100","00100"])
_f('U', ["10001","10001","10001","10001","10001","10001","01110"])
_f('V', ["10001","10001","10001","10001","10001","01010","00100"])
_f('W', ["10001","10001","10001","10101","10101","11011","10001"])
_f('X', ["10001","10001","01010","00100","01010","10001","10001"])
_f('Y', ["10001","10001","01010","00100","00100","00100","00100"])
_f('Z', ["11111","00001","00010","00100","01000","10000","11111"])
_f('0', ["01110","10001","10011","10101","11001","10001","01110"])
_f('1', ["00100","01100","00100","00100","00100","00100","01110"])
_f('2', ["01110","10001","00001","00110","01000","10000","11111"])
_f('3', ["11110","00001","00001","01110","00001","00001","11110"])
_f('4', ["00010","00110","01010","10010","11111","00010","00010"])
_f('5', ["11111","10000","11110","00001","00001","10001","01110"])
_f('6', ["01110","10000","10000","11110","10001","10001","01110"])
_f('7', ["11111","00001","00010","00100","01000","01000","01000"])
_f('8', ["01110","10001","10001","01110","10001","10001","01110"])
_f('9', ["01110","10001","10001","01111","00001","00001","01110"])
_f(' ', ["00000","00000","00000","00000","00000","00000","00000"])
_f('.', ["00000","00000","00000","00000","00000","01100","01100"])
_f(',', ["00000","00000","00000","00000","01100","00100","01000"])
_f(':', ["00000","01100","01100","00000","01100","01100","00000"])
_f('-', ["00000","00000","00000","01110","00000","00000","00000"])
_f("'", ["00100","00100","01000","00000","00000","00000","00000"])
_f('/', ["00001","00010","00010","00100","01000","01000","10000"])
_f('(', ["00010","00100","01000","01000","01000","00100","00010"])
_f(')', ["01000","00100","00010","00010","00010","00100","01000"])
_f('%', ["11001","11010","00010","00100","01000","01011","10011"])
_f('&', ["01100","10010","10100","01000","10101","10010","01101"])
_f('+', ["00000","00100","00100","11111","00100","00100","00000"])
_f('=', ["00000","00000","11111","00000","11111","00000","00000"])
_f('?', ["01110","10001","00001","00110","00100","00000","00100"])
_f('!', ["00100","00100","00100","00100","00100","00000","00100"])
_f('$', ["00100","01111","10100","01110","00101","11110","00100"])
_f('*', ["00000","10101","01110","11111","01110","10101","00000"])

# ---- pixel buffer ----
buf = bytearray([247, 243, 234] * W * H)  # paper #f7f3ea

def px(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i:i+3] = bytes(c)

def rect(x, y, w, h, c):
    for yy in range(y, y + h):
        for xx in range(x, x + w):
            px(xx, yy, c)

def hline(x, y, w, c):
    for xx in range(x, x + w):
        px(xx, y, c)

def circle(cx, cy, r, c):
    for yy in range(cy - r, cy + r + 1):
        for xx in range(cx - r, cx + r + 1):
            if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                px(xx, yy, c)

def disc_outline(cx, cy, r, c):
    for a in range(360):
        import math
        px(cx + int(r * math.cos(a * 3.14159 / 180)), cy + int(r * math.sin(a * 3.14159 / 180)), c)

def poly_fill(pts, c):
    # scanline fill, pts = list of (x,y)
    if not pts:
        return
    ys = [p[1] for p in pts]
    for y in range(max(0, min(ys)), min(H, max(ys) + 1)):
        xs = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            for x in range(int(xs[i]), int(xs[i+1]) + 1):
                px(x, y, c)

def text(s, x, y, c, sc=1):
    s = s.upper()
    cx = x
    for ch in s:
        rows = F.get(ch, F[' '])
        for r in range(7):
            bits = rows[r]
            for col in range(5):
                if bits >> (4 - col) & 1:
                    for dy in range(sc):
                        for dx in range(sc):
                            px(cx + col * sc + dx, y + r * sc + dy, c)
        cx += 6 * sc
    return cx

def text_w(s, sc=1):
    return len(s) * 6 * sc

def wrap(s, width, sc=1):
    words = s.upper().split()
    lines, cur = [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if text_w(t, sc) <= width:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines

# ---- colours ----
NAVY = (20, 33, 61)
GOLD = (201, 162, 39)
RED = (178, 34, 34)
TEAL = (0, 110, 110)
DARK = (30, 30, 30)
GREY = (90, 90, 90)
WHITE = (255, 255, 255)
CARD = (255, 255, 255)
MAPSEA = (168, 205, 225)
MAPLAND = (120, 160, 110)
MAPLINE = (255, 255, 255)

# ---- data ----
LEADS = [
    ("1  TRUMP TO PUTIN: END WAR",
     "Trump urges Putin to end all military aggression in Europe. He also says the US gives Iran 'an ample opportunity' for a deal, and warns Pickaxe Mountain would be a target if the US strikes Iran again.",
     "REUTERS / AP"),
    ("2  STORM LEAVES 1M IN DARK",
     "The Thanksgiving nor'easter leaves nearly 1,000,000 homes without power on the US East Coast. The 100th Macy's parade is postponed to Saturday, a first. US markets reopen for a short Black Friday session.",
     "FOX WEATHER / AP"),
    ("3  KUWAIT DRONE FALLOUT",
     "A day after drones killed two Italian technicians in Kuwait, Kuwait and Italy blame Iran; Iran denies it. Israeli strikes kill 10 in Gaza, incl. senior Hamas official Khaled Abu Nada. Hamas consults factions on a response.",
     "REUTERS / AL JAZEERA"),
]
MEDIUM = [
    ("4 EU BUDGET: MERZ SEEKS DEAL BY YEAR-END",
     "After no deal on the 1.58tn euro budget or 45bn euro Ukraine loan, Merz aims for a deal by year-end. Sweden walks out of budget talks, demanding cuts."),
    ("5 NZ COALITION ONE SEAT SHORT",
     "Final count: ruling coalition 65 seats, one short of a majority in the 130-seat parliament. PM Luxon needs the Opportunity Party, which won 7 seats. Labour 36."),
    ("6 SEOUL RETURNS SIX NORTH KOREANS",
     "South Korea repatriates six North Koreans by sea after their boat drifted off the east coast. A seventh chose to remain in the South."),
    ("7 CHINA TESTS TAIWAN LANDING TACTICS",
     "China stages a weeks-long amphibious drill in Dacheng Bay, Fujian, linking civilian vessels into a floating bridge, satellite images show."),
    ("8 ERDOGAN RATIFIES MECCA DEFENCE PACT",
     "Erdogan formally approves the Mecca Joint Defence Agreement with Pakistan and Saudi Arabia, completing Turkey's ratification."),
    ("9 JAPAN EYES $350BN DEFENCE PLAN",
     "Tokyo considers 56.3tn yen ($353bn) defence spending over five years from fiscal 2027, below what defence officials sought, Asahi reports."),
    ("10 BRENT NEAR MONTH HIGH ON WAR FEARS",
     "Brent crude $96.19 a barrel as tanker attacks in the Strait of Hormuz and strikes on Saudi energy sites heighten supply fears. WTI $85.41."),
    ("11 INDIA RUPEE RALLY FACES OIL TEST",
     "The rupee, up 2.6% this month, faces rising oil, but $16bn of foreign inflows into Indian shares in November cushion it."),
    ("12 AUSTRALIA SANCTIONS IRAN AGENTS",
     "Australia sanctions two people it says carried out antisemitic attacks in Australia on behalf of Iran's Revolutionary Guard."),
    ("13 INDONESIA DAYCARE HEAD JAILED 9 YEARS",
     "A Yogyakarta court jails daycare head Diyah Kusumastuti for nine years for running the centre without a licence and negligence leading to child abuse."),
    ("14 ZELENSKY WARNS OF NEW MASSIVE STRIKE",
     "Russia launched 113 drones and missiles overnight; Ukraine says it downed 87. Zelensky warns Moscow is readying another massive strike on energy grids."),
    ("15 NFL: THREE LAST-SECOND FINISHES",
     "Bears beat Lions 39-35, Eagles beat Cowboys 39-38 on a 59-yard field goal, Bills beat Chiefs 13-10 — all decided in the final seconds."),
]
ALSO = [
    "16 ARGENTINA BANS CENTRAL-BANK FUNDING OF GOVT",
    "17 AFP HIT BY CYBERATTACK, SHUTS PLATFORM",
    "18 COSTA RICA BARS UN RAPPORTEUR",
    "19 DUTERTE ICC TRIAL: FAMILIES SEEK JUSTICE",
    "20 EU PICKS HERNANDEZ DE COS AS NEXT ECB CHIEF",
    "21 KENYA COURT HALTS US-FUNDED EBOLA CENTRE",
    "22 KENYAN CULT LEADER CONVICTED OF TERRORISM",
    "23 GUINEA-BISSAU DELAYS ELECTIONS TO 2028",
    "24 NIGERIA COMMUNAL VIOLENCE TOLL REACHES 74",
    "25 MEXICO PRESIDENT BLASTS DEA, CHALLENGES SPACEX",
    "26 UK TRAIN STABBER GUILTY OF 14 ATTEMPTED MURDERS",
    "27 LONDON TUBE 24-HOUR STRIKE STARTS",
    "28 IMPERIAL BRANDS TAKEOVER TALK LIFTS JT SHARES",
    "29 ASIAN SHARES STEADY, DOLLAR SET FOR 3RD MONTHLY GAIN",
    "30 HONG KONG FIRE ANNIVERSARY: NO OFFICIAL CEREMONY",
    "31 EBOLA IN DR CONGO PASSES 12,000 CASES",
    "32 BOGOR MINE: 13 DEAD, 13 STILL TRAPPED",
    "33 HOUTHIS CLAIM STRIKES ON SAUDI JEDDAH PORT",
    "34 AIRLINES STRAINED BY IRAN-WAR FUEL SHOCK",
    "35 NORTH KOREA TO SHUT SWISS DIPLOMATIC OFFICE",
    "36 SERBIA CALLS PRESIDENTIAL ELECTION FOR 27 DEC",
    "37 GEORGIA ACCUSES RUSSIA OVER OCCUPIED LAND",
    "38 IRAQ JAILS EIGHT FRENCH IS MEMBERS FOR LIFE",
    "39 YEMEN ARMY CLASHES 80KM FROM SANAA",
    "40 SPACEX APPROVED FOR 1 MILLION SATELLITES",
    "41 NHS WARNS OF 'HORRIBLE SPIKE' IN FLU",
    "42 BLACK FRIDAY: EARLY DEALS, AI NUDGING CLICKS",
]
# (number, lat, lon) — pins computed from real coordinates
PINS = [
    (1, 38.90, -77.04), (2, 40.71, -74.01), (3, 29.38, 47.98),
    (4, 50.85, 4.35), (5, -41.29, 174.78), (6, 37.57, 126.98),
    (7, 26.08, 119.30), (8, 39.93, 32.86), (9, 35.68, 139.69),
    (10, 26.57, 56.25), (11, 19.08, 72.88), (12, -35.28, 149.13),
    (13, -7.80, 110.37), (14, 50.45, 30.52), (15, 42.33, -83.05),
    (16, -34.60, -58.38), (19, 52.07, 4.30), (21, -1.29, 36.82),
    (30, 22.32, 114.17), (32, -6.68, 106.75), (35, 39.03, 125.75),
    (37, 41.72, 44.79), (38, 33.31, 44.36),
]
CONTINENTS = [
    [(-168,66),(-140,70),(-125,72),(-110,73),(-95,80),(-85,70),(-75,72),(-65,60),(-55,47),(-60,45),(-70,42),(-75,35),(-80,32),(-85,30),(-90,21),(-95,19),(-105,20),(-115,28),(-125,40),(-125,48),(-140,60),(-155,58),(-165,60)],
    [(-80,10),(-75,5),(-60,0),(-50,-5),(-40,-10),(-35,-20),(-40,-30),(-50,-35),(-60,-40),(-70,-35),(-75,-20),(-80,-5)],
    [(-17,15),(-10,30),(0,35),(10,37),(20,32),(30,31),(35,28),(40,15),(43,11),(48,10),(51,12),(45,0),(40,-10),(35,-20),(30,-30),(20,-35),(15,-30),(12,-18),(13,-5),(10,5),(0,5),(-8,5)],
    [(-10,36),(-9,43),(0,48),(5,55),(10,57),(18,56),(20,60),(25,65),(30,70),(35,68),(40,60),(35,50),(30,45),(25,40),(20,40),(15,44),(10,44),(5,43),(0,40),(-5,36)],
    [(30,70),(40,68),(50,70),(60,70),(70,72),(80,73),(90,75),(100,77),(110,76),(120,73),(130,72),(140,72),(150,70),(160,65),(162,60),(158,52),(150,45),(142,45),(140,40),(135,35),(130,33),(127,35),(122,38),(120,30),(115,22),(110,20),(105,10),(100,8),(95,15),(90,22),(85,20),(80,15),(75,8),(70,25),(65,25),(60,25),(55,25),(50,30),(45,30),(40,35),(35,36)],
    [(113,-22),(114,-30),(115,-35),(120,-34),(130,-32),(135,-35),(140,-38),(145,-38),(150,-37),(153,-27),(150,-22),(146,-19),(142,-11),(136,-12),(132,-12),(126,-14),(122,-17),(114,-21)],
]

# ---- draw ----
# header
rect(0, 0, W, 106, NAVY)
rect(0, 106, W, 6, GOLD)
text("WORLD NEWS", 24, 16, GOLD, 3)
text("FRIDAY 27 NOVEMBER 2026", 24, 52, WHITE, 2)
text("42 STORIES TODAY", 700, 22, WHITE, 2)
text("15 IN DETAIL + 27 MORE", 700, 52, GOLD, 1)
text("MORNING EDITION  -  CUTOFF 13:15 WIB", 700, 70, WHITE, 1)

# lead cards
for i, (title, body, src) in enumerate(LEADS):
    x = 16 + i * 336
    y = 122
    rect(x, y, 320, 168, CARD)
    rect(x, y, 320, 6, RED if i == 0 else (TEAL if i == 1 else GOLD))
    circle(x + 24, y + 30, 15, RED if i == 0 else (TEAL if i == 1 else NAVY))
    text(str(i + 1), x + 19, y + 23, WHITE, 2)
    yy = y + 12
    for ln in wrap(title[3:], 300, 2):
        text(ln, x + 48, yy, NAVY, 2)
        yy += 16
    yy = y + 62
    for ln in wrap(body, 296, 1):
        text(ln, x + 12, yy, DARK, 1)
        yy += 10
    text("SOURCE: " + src, x + 12, y + 150, GREY, 1)

# map
text("WORLD MAP  -  PINS ARE NUMBERED STORIES, PLACED FROM REAL COORDINATES", 16, 300, NAVY, 1)
mx, my, mw, mh = 16, 318, 992, 168
rect(mx, my, mw, mh, MAPSEA)
for poly in CONTINENTS:
    pts = [(mx + int((lon + 180) / 360 * mw), my + int((85 - lat) / 145 * mh)) for lon, lat in poly]
    poly_fill(pts, MAPLAND)
# pin offsets to separate near-duplicates
for (n, lat, lon) in PINS:
    px0 = mx + int((lon + 180) / 360 * mw)
    py0 = my + int((85 - lat) / 145 * mh)
    dx = ((n * 7) % 5 - 2) * 3
    dy = ((n * 11) % 5 - 2) * 3
    cx, cy = px0 + dx, py0 + dy
    circle(cx, cy, 10, RED)
    circle(cx, cy, 10, WHITE) if False else None
    disc_outline(cx, cy, 10, WHITE)
    lab = str(n)
    text(lab, cx - (3 if len(lab) == 1 else 6), cy - 4, WHITE, 1)

# medium grid: 3 cols x 4 rows
text("THE DAY IN DETAIL", 16, 496, NAVY, 2)
for i, (title, body) in enumerate(MEDIUM):
    col, row = i % 3, i // 3
    x = 16 + col * 336
    y = 522 + row * 72
    rect(x, y, 320, 66, CARD)
    rect(x, y, 4, 66, TEAL)
    yy = y + 6
    for ln in wrap(title, 300, 1):
        text(ln, x + 12, yy, NAVY, 1)
        yy += 10
    for ln in wrap(body, 300, 1)[:3]:
        text(ln, x + 12, yy, DARK, 1)
        yy += 10

# also today: 3 cols x 9 rows
text("ALSO TODAY  -  27 MORE STORIES", 16, 822, NAVY, 2)
for i, s in enumerate(ALSO):
    col, row = i % 3, i // 3
    x = 16 + col * 336
    y = 848 + row * 16
    num, rest = s.split(" ", 1)
    text(num, x, y, RED, 1)
    # rest in scale 1, trimmed to fit 300px
    r = rest
    while text_w(r, 1) > 292 and len(r) > 10:
        r = r[:-1]
    text(r, x + 28, y, DARK, 1)

# footer
rect(0, 1000, W, 24, NAVY)
text("SOURCES: REUTERS - AP - AFP - BBC - ASAHI - AL JAZEERA", 16, 1007, WHITE, 1)
text("27 NOV 2026", 880, 1007, GOLD, 1)

# ---- PNG encode (stdlib) ----
def chunk(typ, data):
    c = struct.pack(">I", len(data)) + typ + data
    return c + struct.pack(">I", binascii.crc32(typ + data) & 0xFFFFFFFF)

raw = b"".join(b"\x00" + bytes(buf[y * W * 3:(y + 1) * W * 3]) for y in range(H))
png = b"\x89PNG\r\n\x1a\n"
png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
png += chunk(b"IDAT", zlib.compress(raw, 9))
png += chunk(b"IEND", b"")

out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
if not os.path.isdir(out_dir):
    out_dir = "out"
os.makedirs(out_dir, exist_ok=True)
path = os.path.join(out_dir, "entry.png")
with open(path, "wb") as f:
    f.write(png)
print(f"wrote {path} {len(png)} bytes")
