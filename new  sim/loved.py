import math
import random
import tkinter.font as tkfont
import turtle

PHRASES = [
    "I love you",
    "Seni seviyorum",
    "Te amo",
    "Je t'aime",
    "Ich liebe dich",
    "Ti amo",
    "Eu te amo",
    "Я тебя люблю",
    "Σ'αγαπώ",
    "사랑해",
    "愛してる",
    "मैं तुमसे प्यार करता हूँ",
    "Ik hou van jou",
    "Jag älskar dig",
    "Kocham cię",
    "Anh yêu em",
    "Aku cinta kamu",
    "Я тебе кохаю",
    "我爱你",
    "Te iubesc",
]

SHORT_PHRASES = [
    "Te amo",
    "Ti amo",
    "사랑해",
    "愛してる",
    "我爱你",
    "Σ'αγαπώ",
    "Je t'aime",
    "I love you",
    "Te iubesc",
    "Eu te amo",
    "Anh yêu em",
]

BRIGHT_REDS = ["#ff2929", "#ff4242", "#ff5757", "#ff6b6b", "#ff304f"]
MID_REDS = ["#e62222", "#ff1e38", "#e83232", "#f24444", "#d92335"]
DEEP_REDS = ["#b51919", "#c91e28", "#a81820", "#cf2929", "#bf1f32"]

SC = 19.6
OY = 32.0


def heart_xy(a: float, scale: float = SC, oy: float = OY) -> tuple[float, float]:
    """Parametric heart curve returning (x, y) in turtle coordinates."""
    x = 16.0 * (math.sin(a) ** 3)
    y = (
        13.0 * math.cos(a)
        - 5.0 * math.cos(2.0 * a)
        - 2.0 * math.cos(3.0 * a)
        - math.cos(4.0 * a)
    )
    return x * scale, y * scale + oy


def build_scanlines(
    n_verts: int = 600, scale: float = SC, oy: float = OY
) -> dict[int, list[tuple[float, float]]]:
    """Precompute exact [x_left, x_right] heart intervals for each integer y."""
    poly = [heart_xy((2.0 * math.pi * i) / n_verts, scale=scale, oy=oy) for i in range(n_verts)]
    min_y = int(math.floor(min(p[1] for p in poly)))
    max_y = int(math.ceil(max(p[1] for p in poly)))

    scans: dict[int, list[tuple[float, float]]] = {}
    n = len(poly)
    for py in range(min_y, max_y + 1):
        y_test = py + 0.13
        xs: list[float] = []
        j = n - 1
        for i in range(n):
            xi, yi = poly[i]
            xj, yj = poly[j]
            if (yi > y_test) != (yj > y_test):
                xs.append(xi + (y_test - yi) * (xj - xi) / (yj - yi))
            j = i
        xs.sort()
        spans = [(xs[k], xs[k + 1]) for k in range(0, len(xs) - 1, 2)]
        if spans:
            scans[py] = spans
    return scans


def box_inside_scans(
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    scans: dict[int, list[tuple[float, float]]],
) -> bool:
    """Return True if the rectangle [x1, x2] x [y1, y2] lies inside the heart."""
    iy1 = int(math.floor(y1))
    iy2 = int(math.ceil(y2))
    mid = (iy1 + iy2) >> 1
    for cy in (iy1, mid, iy2):
        spans = scans.get(cy)
        if not spans:
            return False
        if not any(sx1 <= x1 and x2 <= sx2 for sx1, sx2 in spans):
            return False
    return True


def effective_span(
    y1: float, y2: float, scans: dict[int, list[tuple[float, float]]]
) -> list[tuple[float, float]]:
    """Return x-intervals valid across the full vertical band [y1, y2]."""
    iy1 = int(math.floor(y1))
    iy2 = int(math.ceil(y2))
    mid = (iy1 + iy2) >> 1
    s_bot = scans.get(iy1, [])
    s_mid = scans.get(mid, [])
    s_top = scans.get(iy2, [])
    if not (s_bot and s_mid and s_top):
        return []

    # Intersect intervals across bottom, middle, and top of the band
    result: list[tuple[float, float]] = []
    for a1, a2 in s_bot:
        for b1, b2 in s_mid:
            l1, r1 = max(a1, b1), min(a2, b2)
            if l1 >= r1:
                continue
            for c1, c2 in s_top:
                l2, r2 = max(l1, c1), min(r1, c2)
                if l2 < r2:
                    result.append((l2, r2))
    return result


def boxes_overlap(
    b1: tuple[float, float, float, float], b2: tuple[float, float, float, float]
) -> bool:
    """Return True if two (x1, y1, x2, y2) bounding boxes overlap."""
    return not (b1[2] <= b2[0] or b1[0] >= b2[2] or b1[3] <= b2[1] or b1[1] >= b2[3])


def generate_layout(
    font_for,
) -> tuple[list[tuple[float, float, str, int, str]], float, int]:
    """Pack varied-size phrases tightly inside the heart around big central SIMRAN."""
    rng = random.Random(11)
    scans = build_scanlines()

    measure_cache: dict[tuple[str, int], tuple[float, float]] = {}

    def measure(phrase: str, size: int) -> tuple[float, float]:
        key = (phrase, size)
        if key not in measure_cache:
            f = font_for(size)
            measure_cache[key] = (float(f.measure(phrase)), float(f.metrics("linespace")))
        return measure_cache[key]

    simran_size = 58
    simran_y = 14.0
    sw, sh = measure("SIMRAN", simran_size)
    simran_box = (
        -sw * 0.5 - 8.0,
        simran_y - sh * 0.29,
        sw * 0.5 + 8.0,
        simran_y + sh * 0.29,
    )

    placed: list[tuple[float, float, float, float]] = [simran_box]
    items: list[tuple[float, float, str, int, str, int]] = []

    def try_place(
        x: float,
        y: float,
        phrase: str,
        size: int,
        color: str,
        stage: int,
        pad_x: float = 1.8,
        pad_y: float = 1.0,
    ) -> bool:
        w, h = measure(phrase, size)
        x1 = x - w * 0.5
        x2 = x + w * 0.5
        y1 = y - h * 0.35
        y2 = y + h * 0.35

        if not box_inside_scans(x1, y1, x2, y2, scans):
            return False

        padded = (x1 - pad_x, y1 - pad_y, x2 + pad_x, y2 + pad_y)
        if any(boxes_overlap(padded, b) for b in placed):
            return False

        placed.append(padded)
        items.append((x, y, phrase, size, color, stage))
        return True

    min_y = min(scans)
    max_y = max(scans)

    # Pass 1: Edge-hugging phrases along every row's left & right edges + bottom tip
    # This makes the heart boundary (lobes, cleft, sides, tip) razor-sharp!
    for py in range(max_y - 3, min_y + 2, -8):
        spans = effective_span(py - 3.5, py + 3.5, scans)
        for sx1, sx2 in spans:
            span_w = sx2 - sx1
            if span_w < 12:
                continue
            if span_w < 75:
                # Narrow tip or lobe peak: place a centered short phrase
                cx = (sx1 + sx2) * 0.5
                for size in (8, 7, 6, 5):
                    phrase = rng.choice(SHORT_PHRASES)
                    w, _ = measure(phrase, size)
                    if w <= span_w - 2:
                        color = rng.choice(BRIGHT_REDS if size >= 7 else MID_REDS)
                        if try_place(cx, py, phrase, size, color, stage=2, pad_x=1.5, pad_y=0.7):
                            break
            else:
                # Place left-edge and right-edge anchors flush inside the heart border
                for is_left in (True, False):
                    for size in (8, 7, 6):
                        phrase = rng.choice(SHORT_PHRASES)
                        w, _ = measure(phrase, size)
                        cx = (sx1 + w * 0.5 + 1.5) if is_left else (sx2 - w * 0.5 - 1.5)
                        color = rng.choice(MID_REDS if size >= 7 else DEEP_REDS)
                        if try_place(cx, py, phrase, size, color, stage=2, pad_x=1.6, pad_y=0.8):
                            break

    # Pass 2: Main multi-scale row fill (big, medium, and small phrases mixed cleanly)
    row_y = float(max_y - 12)
    while row_y > min_y + 8:
        row_h = rng.choice((11.5, 13.0, 14.5))
        spans = effective_span(row_y - 5.5, row_y + 5.5, scans)
        for sx1, sx2 in spans:
            cursor_x = sx1 + rng.uniform(4.0, 10.0)
            while cursor_x < sx2 - 14.0:
                # Choose varied size: larger in wide middle areas, smaller near edges
                dist_edge = min(cursor_x - sx1, sx2 - cursor_x)
                if dist_edge > 65 and rng.random() < 0.38:
                    size = rng.randint(11, 13)
                    palette = BRIGHT_REDS
                    pool = PHRASES
                elif dist_edge > 30 and rng.random() < 0.72:
                    size = rng.randint(9, 10)
                    palette = BRIGHT_REDS + MID_REDS
                    pool = PHRASES
                else:
                    size = rng.randint(7, 8)
                    palette = MID_REDS + DEEP_REDS
                    pool = SHORT_PHRASES

                placed_here = False
                for attempt in range(4):
                    phrase = rng.choice(pool if attempt < 2 else SHORT_PHRASES)
                    try_sz = size if attempt < 2 else max(6, size - 2)
                    w, _ = measure(phrase, try_sz)
                    cx = cursor_x + w * 0.5
                    jy = row_y + rng.uniform(-1.5, 1.5)
                    if try_place(
                        cx,
                        jy,
                        phrase,
                        try_sz,
                        rng.choice(palette),
                        stage=1,
                        pad_x=2.8,
                        pad_y=1.3,
                    ):
                        cursor_x += w + rng.uniform(4.0, 7.0)
                        placed_here = True
                        break
                if not placed_here:
                    cursor_x += 10.0
        row_y -= row_h

    # Pass 3: Fine dense gap-fillers (6-8pt) so no awkward empty holes remain
    for py in range(max_y - 4, min_y + 3, -6):
        spans = scans.get(py, ())
        for sx1, sx2 in spans:
            gx = sx1 + 5.0
            while gx < sx2 - 5.0:
                phrase = rng.choice(SHORT_PHRASES)
                for size in (8, 7, 6):
                    color = rng.choice(BRIGHT_REDS + MID_REDS + DEEP_REDS)
                    if try_place(
                        gx,
                        py + rng.uniform(-1.0, 1.0),
                        phrase,
                        size,
                        color,
                        stage=2,
                        pad_x=1.2,
                        pad_y=0.7,
                    ):
                        w, _ = measure(phrase, size)
                        gx += w * 0.65
                        break
                gx += 8.0

    # Order animation in a smooth clockwise circular sweep (outer -> middle -> inner)
    # starting from top-center (12 o'clock) going right -> bottom -> left -> top.
    boundary_r: list[float] = [1.0] * 360
    for i in range(720):
        a = (2.0 * math.pi * i) / 720.0
        hx, hy = heart_xy(a, scale=SC, oy=OY)
        ang_deg = int(math.degrees(math.atan2(hx, hy - simran_y)) % 360)
        boundary_r[ang_deg] = max(boundary_r[ang_deg], math.hypot(hx, hy - simran_y))

    def circular_key(it: tuple[float, float, str, int, str, int]) -> tuple[int, float]:
        x, y = it[0], it[1]
        ang = math.atan2(x, y - simran_y) % (2.0 * math.pi)
        ang_deg = int(math.degrees(ang)) % 360
        r_ratio = math.hypot(x, y - simran_y) / boundary_r[ang_deg]
        if r_ratio >= 0.72:
            band = 0
        elif r_ratio >= 0.46:
            band = 1
        else:
            band = 2
        return (band, ang)

    ordered = sorted(items, key=circular_key)
    draw_queue = [(x, y, phrase, size, color) for (x, y, phrase, size, color, _) in ordered]
    return draw_queue, simran_y, simran_size


def main() -> None:
    screen = turtle.Screen()
    screen.setup(840, 820)
    screen.bgcolor("black")
    screen.title("For SIMRAN ♥")
    screen.tracer(0)

    cv = screen.getcanvas()
    fonts: dict[int, tkfont.Font] = {}

    def font_for(size: int) -> tkfont.Font:
        if size not in fonts:
            fonts[size] = tkfont.Font(family="Segoe UI", size=size, weight="bold")
        return fonts[size]

    draw_queue, simran_y, simran_size = generate_layout(font_for)

    # Big SIMRAN in the center with layered red glow
    simran_font = font_for(simran_size)
    for dx, dy, col in (
        (-3, -3, "#4d000f"),
        (3, -3, "#4d000f"),
        (-3, 3, "#4d000f"),
        (3, 3, "#4d000f"),
        (-1, -1, "#a60021"),
        (1, 1, "#a60021"),
    ):
        cv.create_text(dx, -simran_y + dy, text="SIMRAN", fill=col, font=simran_font)

    simran_id = cv.create_text(
        0,
        -simran_y,
        text="SIMRAN",
        fill="#ffffff",
        font=simran_font,
    )
    screen.update()

    state = {"idx": 0, "tick": 0}

    def step() -> None:
        if state["idx"] < len(draw_queue):
            x, y, phrase, size, color = draw_queue[state["idx"]]
            cv.create_text(
                x,
                -y,
                text=phrase,
                fill=color,
                font=font_for(size),
            )
            state["idx"] += 1
            screen.update()
            screen.ontimer(step, 20)
        else:
            state["tick"] += 1
            pulse = math.sin(state["tick"] * 0.16)
            simran_font.configure(size=simran_size + int(round(pulse * 2)))
            cv.itemconfigure(
                simran_id,
                fill="#ffe6ec" if pulse > 0.45 else "#ffffff",
            )
            screen.update()
            screen.ontimer(step, 45)

    screen.ontimer(step, 100)
    turtle.done()


if __name__ == "__main__":
    main()
