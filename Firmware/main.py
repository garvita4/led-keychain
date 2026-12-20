# 10x10 LED matrix keychain: MicroPython for ESP32-WROOM-32E
#
# Copy this file to the board as main.py, it runs on boot.
#
# Buttons (to GND, internal pull-ups):
#   NEXT   next pattern
#   DEF    back to the default pattern (heart), glitch off, default brightness
#   GLITCH toggle glitch effect
#   UP/DN  brightness (hold to repeat)
#
# Pins come straight from the schematic nets:
#   SR_DATA=23  SR_CLK=18  SR_LATCH=5  SR_OE=19 (active low, PWM = brightness)
#   BTN_DEF=25  BTN_NEXT=26  BTN_GLITCH=27  BTN_UP=32  BTN_DN=33

import math
import random
import time
from machine import Pin, PWM, SPI, Timer

ROWS = 10
COLS = 10
ALL = 0x3FF  # 10 column bits

# ---- Hardware ---------------------------------------------------------------

LATCH = Pin(5, Pin.OUT, value=0)
OE = Pin(19, Pin.OUT, value=1)  # high = outputs off

# SPI(2) is VSPI. SCK=18 and MOSI=23 are its default pins, MISO is parked on
# the unused IO21 so it doesn't grab IO19 (the OE pin).
spi = SPI(2, baudrate=10_000_000, polarity=0, phase=0,
          sck=Pin(18), mosi=Pin(23), miso=Pin(21))

# Brightness = how long OE stays low in each PWM period.
LEVELS = (0.02, 0.05, 0.10, 0.18, 0.30, 0.45, 0.65, 0.85)
DEFAULT_LEVEL = 4
level = DEFAULT_LEVEL
oe_pwm = PWM(OE, freq=2000, duty_u16=65535)


def set_brightness(lv):
    global level
    level = max(0, min(len(LEVELS) - 1, lv))
    oe_pwm.duty_u16(65535 - int(LEVELS[level] * 65535))


set_brightness(level)

# ---- Matrix scanning --------------------------------------------------------
# 24 bits shifted into U2 -> U3 -> U4. Bit k of the word:
#   0..9   rows 0..9  (high = row on)   U2 QA-QH, U3 QA-QB
#   10..19 cols 0..9  (low  = LED on)   U3 QC-QH, U4 QA-QD
# The first bit shifted ends up in U4 QH, so the word goes out MSB first.

fb = [0] * ROWS          # what the scanner shows, bit c of fb[r] = LED (r, c) on
_buf = bytearray(3)
_row = 0


def _scan(_t):
    global _row
    r = _row
    word = (1 << r) | (((~fb[r]) & ALL) << 10)
    _buf[0] = (word >> 16) & 0xFF
    _buf[1] = (word >> 8) & 0xFF
    _buf[2] = word & 0xFF
    spi.write(_buf)
    LATCH.value(1)
    LATCH.value(0)
    _row = r + 1 if r < ROWS - 1 else 0


scan_timer = Timer(0)
scan_timer.init(freq=1000, mode=Timer.PERIODIC, callback=_scan)  # 100 Hz refresh

# ---- Buttons ----------------------------------------------------------------

BTN_PINS = {"DEF": 25, "NEXT": 26, "GLITCH": 27, "UP": 32, "DN": 33}
buttons = {n: Pin(p, Pin.IN, Pin.PULL_UP) for n, p in BTN_PINS.items()}
_state = {n: 1 for n in buttons}
_changed = {n: 0 for n in buttons}
_next_rep = {n: 0 for n in buttons}


def poll_buttons(now):
    """Return the names of buttons pressed since the last call."""
    events = []
    for name, pin in buttons.items():
        v = pin.value()
        if v != _state[name] and time.ticks_diff(now, _changed[name]) > 30:
            _state[name] = v
            _changed[name] = now
            if v == 0:
                events.append(name)
                _next_rep[name] = time.ticks_add(now, 400)
        elif v == 0 and name in ("UP", "DN") and time.ticks_diff(now, _next_rep[name]) >= 0:
            events.append(name)
            _next_rep[name] = time.ticks_add(now, 150)
    return events


# ---- Helpers ----------------------------------------------------------------

def bitmap(rows):
    """'0110...' strings (leftmost char = col 0) -> list of column bitmasks."""
    return [sum(1 << c for c, ch in enumerate(s) if ch == "1") for s in rows]


def rotl(v, k):
    k %= COLS
    return ((v << k) | (v >> (COLS - k))) & ALL


# ---- Patterns ---------------------------------------------------------------
# Every pattern is pattern(now_ms) -> list of 10 row bitmasks.

HEART_BIG = bitmap((
    "0000000000",
    "0110000110",
    "1111001111",
    "1111111111",
    "1111111111",
    "0111111110",
    "0011111100",
    "0001111000",
    "0000110000",
    "0000000000",
))
HEART_SMALL = bitmap((
    "0000000000",
    "0000000000",
    "0011001100",
    "0111111110",
    "0111111110",
    "0011111100",
    "0001111000",
    "0000110000",
    "0000000000",
    "0000000000",
))


def heart(now):
    p = now % 1100  # lub-dub
    return HEART_BIG if (p < 160 or 260 < p < 420) else HEART_SMALL


_drops = [random.randrange(-10, 10) for _ in range(COLS)]
_drop_speed = [random.randrange(1, 4) for _ in range(COLS)]
_rain_t = 0


def rain(now):
    global _rain_t
    if time.ticks_diff(now, _rain_t) >= 70:
        _rain_t = now
        for c in range(COLS):
            if random.randrange(3) < _drop_speed[c]:
                _drops[c] += 1
            if _drops[c] - 4 > ROWS:
                _drops[c] = random.randrange(-6, 0)
                _drop_speed[c] = random.randrange(1, 4)
    out = [0] * ROWS
    for c in range(COLS):
        for tail in range(4):
            r = _drops[c] - tail
            if 0 <= r < ROWS:
                out[r] |= 1 << c
    return out


_DIST = [[math.sqrt((r - 4.5) ** 2 + (c - 4.5) ** 2) for c in range(COLS)] for r in range(ROWS)]


def ripple(now):
    radius = (now / 130) % 8
    out = [0] * ROWS
    for r in range(ROWS):
        for c in range(COLS):
            if abs(_DIST[r][c] - radius) < 0.8:
                out[r] |= 1 << c
    return out


_life = [0] * ROWS
_life_t = 0
_life_gen = 0


def _life_seed():
    global _life_gen
    for r in range(ROWS):
        _life[r] = random.getrandbits(COLS)
    _life_gen = 0


def life(now):
    global _life_t, _life_gen, _life
    if _life_gen == 0 and not any(_life):
        _life_seed()
    if time.ticks_diff(now, _life_t) >= 220:
        _life_t = now
        nxt = [0] * ROWS
        for r in range(ROWS):
            for c in range(COLS):
                n = 0
                for dr in (-1, 0, 1):
                    row = _life[(r + dr) % ROWS]
                    for dc in (-1, 0, 1):
                        if (dr or dc) and (row >> ((c + dc) % COLS)) & 1:
                            n += 1
                alive = (_life[r] >> c) & 1
                if n == 3 or (alive and n == 2):
                    nxt[r] |= 1 << c
        stale = nxt == _life
        _life = nxt
        _life_gen += 1
        if stale or _life_gen > 80 or not any(_life):
            _life_seed()
    return _life


_ball = [3, 5, 1, 1]  # x, y, dx, dy
_ball_t = 0


def bounce(now):
    global _ball_t
    if time.ticks_diff(now, _ball_t) >= 90:
        _ball_t = now
        _ball[0] += _ball[2]
        _ball[1] += _ball[3]
        if _ball[0] <= 0 or _ball[0] >= COLS - 2:
            _ball[2] = -_ball[2]
            _ball[0] = max(0, min(COLS - 2, _ball[0]))
        if _ball[1] <= 0 or _ball[1] >= ROWS - 2:
            _ball[3] = -_ball[3]
            _ball[1] = max(0, min(ROWS - 2, _ball[1]))
    out = [0] * ROWS
    x, y = _ball[0], _ball[1]
    out[y] |= 3 << x
    out[y + 1] |= 3 << x
    return out


def wave(now):
    out = [0] * ROWS
    for c in range(COLS):
        y = int(4.5 + 3.8 * math.sin(c * 0.75 + now / 220))
        out[y] |= 1 << c
        out[min(ROWS - 1, y + 1)] |= 1 << c
    return out


PATTERNS = (heart, rain, ripple, life, bounce, wave)

# ---- Glitch overlay ---------------------------------------------------------


def glitch(frame):
    out = list(frame)
    for _ in range(random.randrange(1, 4)):
        r = random.randrange(ROWS)
        kind = random.randrange(4)
        if kind == 0:
            out[r] = rotl(out[r], random.randrange(1, COLS))   # slide the row sideways
        elif kind == 1:
            out[r] = (~out[r]) & ALL                            # invert it
        elif kind == 2:
            out[r] = 0                                          # drop it
        else:
            out[r] = random.getrandbits(COLS)                   # noise
    if random.randrange(12) == 0:                               # whole frame tears
        out = [0] * ROWS
    return out


# ---- Brightness bar ---------------------------------------------------------

def with_level_bar(frame):
    out = list(frame)
    n = ((level + 1) * COLS + len(LEVELS) - 1) // len(LEVELS)
    out[ROWS - 1] = (1 << n) - 1
    return out


# ---- Main loop --------------------------------------------------------------

pattern_idx = 0
glitch_on = False
bar_until = 0
FRAME_MS = 33

next_frame = time.ticks_ms()
while True:
    now = time.ticks_ms()

    for ev in poll_buttons(now):
        if ev == "NEXT":
            pattern_idx = (pattern_idx + 1) % len(PATTERNS)
        elif ev == "DEF":
            pattern_idx = 0
            glitch_on = False
            set_brightness(DEFAULT_LEVEL)
            bar_until = time.ticks_add(now, 700)
        elif ev == "GLITCH":
            glitch_on = not glitch_on
        elif ev == "UP":
            set_brightness(level + 1)
            bar_until = time.ticks_add(now, 700)
        elif ev == "DN":
            set_brightness(level - 1)
            bar_until = time.ticks_add(now, 700)

    if time.ticks_diff(now, next_frame) >= 0:
        next_frame = time.ticks_add(now, FRAME_MS)
        frame = PATTERNS[pattern_idx](now)
        if glitch_on:
            frame = glitch(frame)
        if time.ticks_diff(bar_until, now) > 0:
            frame = with_level_bar(frame)
        for r in range(ROWS):
            fb[r] = frame[r] & ALL

    time.sleep_ms(5)