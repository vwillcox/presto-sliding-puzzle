# Sliding Puzzle for Pimoroni Presto (RP2350, 480x480 touchscreen)
# Features: 9 colour themes, theme picker, name entry, persistent high scores

import sys, random, time, json, gc
import machine
machine.freq(270000000)   # overclock RP2350 from 150MHz to 270MHz for faster rendering
from presto import Presto

# ── Hardware init ─────────────────────────────────────────────────────────────
presto  = Presto(full_res=True, ambient_light=True)
display = presto.display
touch   = presto.touch
display.set_font("bitmap8")   # fallback for error screen and non-vector text
try:
    from picovector import PicoVector, ANTIALIAS_FAST
    vector = PicoVector(display)
    vector.set_antialiasing(ANTIALIAS_FAST)
    vector.set_font("Roboto-Medium.af", 54)
    _USE_VECTOR = True
except Exception as _ve:
    print("Vector init failed:", _ve)
    _USE_VECTOR = False
    vector = None

# ── Crash-to-screen helper (call before any other drawing) ───────────────────
def show_error(err):
    msg = str(err)
    print("CRASH:", msg)
    try:
        ep = display.create_pen(180, 0, 0)
        wp = display.create_pen(255, 255, 255)
        display.set_pen(ep); display.clear()
        display.set_pen(wp)
        display.set_font("bitmap8")
        display.text("ERROR:", 10, 10, 480, 3)
        y = 50
        for line in msg.split("\n")[:14]:
            display.text(line[:52], 10, y, 480, 2)
            y += 20
        presto.update()
    except:
        pass

try:
    gc.collect()

    # ── Layout ────────────────────────────────────────────────────────────────
    GRID = 4; W = H = 480
    HUD_H  = 32
    GAME_H = H - HUD_H      # 448 px available for the grid
    TILE_W = W     // GRID   # 120 px — fills full screen width
    TILE_H = GAME_H // GRID  # 112 px — fits exactly in game area
    PAD    = 6

    MAX_SCORES    = 8
    MAX_NAME      = 8
    SCORES_FILE   = "scores.json"
    SETTINGS_FILE = "settings.json"

    S_PLAYING    = 0
    S_ENTER_NAME = 1
    S_HIGHSCORES = 2
    S_THEME_PICK = 3
    S_AUTOSOLVE  = 4
    S_CONFIRM_RESET = 5   # confirmation dialog before wiping scores

    # ── Pens ──────────────────────────────────────────────────────────────────
    def p(r, g, b): return display.create_pen(r, g, b)

    WHITE     = p(255, 255, 255)
    BLACK     = p(  0,   0,   0)
    DARK      = p( 20,  20,  30)
    KEY_C     = p( 30,  41,  59)
    KEY_HI    = p( 51,  65,  85)
    KEY_SH    = p( 15,  23,  42)
    WIN_C     = p( 34, 197,  94)
    WIN_HI    = p( 74, 222, 128)
    WIN_SH    = p( 21, 128,  61)
    GOLD      = p(234, 179,   8)
    SILVER    = p(200, 210, 220)
    BRONZE    = p(180, 120,  60)
    NEW_ROW_C = p( 12,  36,  18)

    # ── Themes ────────────────────────────────────────────────────────────────
    # (name, bg, grid_bg, tile, tile_hi, tile_sh, hud, dim)
    THEME_DEFS = [
        ("OCEAN",  ( 13,13,20),( 10,10,18),( 37,99,235),( 96,165,250),( 29,78,216),( 15,15,25),(100,130,200)),
        ("EMBER",  ( 20,10, 6),( 15, 8, 4),(234,88, 12),(251,146, 60),(180,55,  8),( 22,12, 6),(200,130, 90)),
        ("FOREST", (  6,16, 8),(  4,13, 6),( 22,163,74),( 74,222,128),( 15,100,45),(  7,18, 9),( 80,180,110)),
        ("CANDY",  ( 22, 8,28),( 18, 6,22),(217,70,239),(232,121,249),(150,20,168),( 24,10,30),(190,100,210)),
        ("SLATE",  ( 15,20,28),( 11,16,22),( 71,85,105),(148,163,184),( 51,65, 85),( 18,24,34),(120,140,165)),
        ("SUNSET", ( 22,10,14),( 18, 8,11),(239,68, 68),(252,165,165),(180,20, 20),( 24,12,16),(210,120,120)),
        ("ARCTIC", (  6,18,24),(  4,14,20),(  6,182,212),(103,232,249),(  8,116,155),(  7,20,28),( 80,190,220)),
        ("GOLD",   ( 20,14, 4),( 16,11, 3),(202,138,  4),(250,204, 21),(154,96,  2),( 22,16, 5),(210,165, 60)),
        ("MIDNGT", (  8, 6,22),(  6, 4,18),( 99,60,246),(167,139,250),( 67,30,200),( 10, 8,26),(140,110,230)),
    ]

    THEMES = []
    for _td in THEME_DEFS:
        THEMES.append({
            "name":    _td[0],
            "bg":      p(*_td[1]),
            "grid_bg": p(*_td[2]),
            "tile":    p(*_td[3]),
            "tile_hi": p(*_td[4]),
            "tile_sh": p(*_td[5]),
            "hud":     p(*_td[6]),
            "dim":     p(*_td[7]),
        })

    gc.collect()
    T = None

    # ── Persistence ───────────────────────────────────────────────────────────
    def load_settings():
        try:
            with open(SETTINGS_FILE) as f: return json.load(f)
        except: return {"theme": 0}

    def save_settings(s):
        try:
            with open(SETTINGS_FILE, "w") as f: json.dump(s, f)
        except: pass

    def load_scores():
        try:
            with open(SCORES_FILE) as f: return json.load(f)
        except: return []

    def save_scores(s):
        try:
            with open(SCORES_FILE, "w") as f: json.dump(s, f)
        except: pass

    def insert_score(scores, name, m):
        scores.append({"n": name[:MAX_NAME], "m": m})
        scores.sort(key=lambda s: s["m"])
        return scores[:MAX_SCORES]

    # ── Board ─────────────────────────────────────────────────────────────────
    def solved():      return list(range(1, GRID * GRID)) + [0]
    def is_solved(b):  return b == solved()
    def empty_idx(b):  return b.index(0)

    def neighbors(pos):
        r, c = divmod(pos, GRID)
        n = []
        if c:          n.append(pos - 1)
        if c < GRID-1: n.append(pos + 1)
        if r:          n.append(pos - GRID)
        if r < GRID-1: n.append(pos + GRID)
        return n

    def shuffle(b, n=300):
        for _ in range(n):
            e  = empty_idx(b)
            nb = neighbors(e)
            s  = nb[random.randint(0, len(nb) - 1)]
            b[e], b[s] = b[s], b[e]

    # shuffle_recorded makes N random moves and returns the move sequence
    # reversed — so autosolve just plays it back instantly, no search needed.
    # SHUFFLE_MOVES controls puzzle difficulty (more = harder).
    SHUFFLE_MOVES = 80

    def shuffle_recorded(b):
        """Shuffle b in-place and return the list of board states that
        unscramble it (i.e. the solution path, ready to play back)."""
        forward = []           # states visited during scramble
        for _ in range(SHUFFLE_MOVES):
            e  = empty_idx(b)
            nb = neighbors(e)
            # Avoid immediately undoing the last move
            if len(forward) >= 1:
                last = forward[-1]
                nb = [x for x in nb if not (b[:] == last and True)] or nb
                # simpler: exclude the position we just came from
                prev_e = last.index(0)
                nb2 = [x for x in nb if x != prev_e]
                if nb2: nb = nb2
            s = nb[random.randint(0, len(nb) - 1)]
            forward.append(b[:])
            b[e], b[s] = b[s], b[e]
        # Solution = forward states in reverse order, ending at solved state
        solution = list(reversed(forward))
        return solution

    # ── Text helpers ─────────────────────────────────────────────────────────
    # Uses PicoVector/Roboto-Medium when available, bitmap8 as fallback.
    # sc values map to font sizes in points (vector) or bitmap scale (fallback):
    #   sc=1->14pt  sc=2->20pt  sc=3->28pt  sc=4->38pt  sc=5->48pt  sc=6->60pt
    SC_TO_PT = {1: 14, 2: 20, 3: 28, 4: 38, 5: 48, 6: 60}

    def _set_size(sc):
        if _USE_VECTOR:
            vector.set_font("Roboto-Medium.af", SC_TO_PT.get(sc, sc * 10))

    def tw(t, sc):
        if _USE_VECTOR:
            _set_size(sc)
            x, y, w, h = vector.measure_text(t, SC_TO_PT.get(sc, sc * 10))
            return int(w)
        return display.measure_text(t, sc)

    def th(sc):
        if _USE_VECTOR:
            _set_size(sc)
            x, y, w, h = vector.measure_text("A", SC_TO_PT.get(sc, sc * 10))
            return int(h)
        return 8 * sc

    def cx(t, sc): return (W - tw(t, sc)) // 2

    def txt(t, x, y, sc, col):
        """Vector text — used only for tile numbers where Roboto looks best."""
        display.set_pen(col)
        if _USE_VECTOR:
            _set_size(sc)
            _, _, _, h = vector.measure_text(t, SC_TO_PT.get(sc, sc * 10))
            vector.text(t, x, y + int(h))
        else:
            display.text(t, x, y, W, sc)

    def btxt(t, x, y, sc, col):
        """Fast bitmap8 text — used for all UI screens (keyboard, scores, HUD)."""
        display.set_pen(col)
        display.text(t, x, y, W, sc)

    def btxt_c(t, y, sc, col):
        """Centred bitmap8 text."""
        w = display.measure_text(t, sc)
        btxt(t, (W - w) // 2, y, sc, col)

    def txt_c(t, y, sc, col):
        txt(t, cx(t, sc), y, sc, col)

    # ── Tile text position cache ──────────────────────────────────────────────
    # Pre-compute label x/y for every possible tile value (1-15) at boot.
    # This avoids calling measure_text on every draw, which is the main
    # source of per-move latency with the vector renderer.
    _tile_txt_cache = {}   # val -> (lbl, tx, ty, sc)

    def build_tile_cache():
        _tile_txt_cache.clear()
        for val in range(1, GRID * GRID):
            sc  = 5 if val < 10 else 4
            lbl = str(val)
            lx  = TILE_W // 2 - tw(lbl, sc) // 2
            ly  = TILE_H // 2 - th(sc) // 2
            _tile_txt_cache[val] = (lbl, lx, ly, sc)

    # ── Drawing ───────────────────────────────────────────────────────────────
    def draw_tile(pos, val, won=False):
        r, c = divmod(pos, GRID)
        x, y = c * TILE_W, r * TILE_H
        display.set_pen(T["grid_bg"])
        display.rectangle(x, y, TILE_W, TILE_H)
        if val == 0: return
        bd = WIN_C  if won else T["tile"]
        hi = WIN_HI if won else T["tile_hi"]
        sh = WIN_SH if won else T["tile_sh"]
        display.set_pen(bd)
        display.rectangle(x+PAD, y+PAD, TILE_W-PAD*2, TILE_H-PAD*2)
        display.set_pen(hi)
        display.rectangle(x+PAD,          y+PAD,          TILE_W-PAD*2, 5)
        display.rectangle(x+PAD,          y+PAD,          5,            TILE_H-PAD*2)
        display.set_pen(sh)
        display.rectangle(x+PAD,          y+TILE_H-PAD-5, TILE_W-PAD*2, 5)
        display.rectangle(x+TILE_W-PAD-5, y+PAD,          5,            TILE_H-PAD*2)
        if val in _tile_txt_cache:
            lbl, lx, ly, sc = _tile_txt_cache[val]
        else:
            sc  = 5 if val < 10 else 4
            lbl = str(val)
            lx  = TILE_W // 2 - tw(lbl, sc) // 2
            ly  = TILE_H // 2 - th(sc) // 2
        txt(lbl, x + lx, y + ly, sc, WHITE)

    def draw_board(board, won=False):
        display.set_pen(T["bg"])
        display.clear()
        for i, v in enumerate(board):
            draw_tile(i, v, won)
        display.set_pen(T["hud"])
        display.rectangle(0, GAME_H, W, HUD_H)
        presto.update()

    def draw_two_tiles(board, pos_a, pos_b):
        """Redraw only two tile positions and update — used after each move."""
        draw_tile(pos_a, board[pos_a])
        draw_tile(pos_b, board[pos_b])
        presto.update()

    def draw_hud(moves, scores):
        display.set_pen(T["hud"])
        display.rectangle(0, GAME_H, W, HUD_H)
        btxt("MOVES: {}".format(moves), 10, GAME_H + 8, 2, T["dim"])
        sw = 20; sx = (W - sw) // 2; sy = GAME_H + (HUD_H - sw) // 2
        display.set_pen(T["tile"])
        display.rectangle(sx, sy, sw, sw)
        display.set_pen(T["tile_hi"])
        display.rectangle(sx,      sy,      sw, 2)
        display.rectangle(sx,      sy,      2,  sw)
        display.set_pen(T["tile_sh"])
        display.rectangle(sx,      sy+sw-2, sw, 2)
        display.rectangle(sx+sw-2, sy,      2,  sw)
        if scores:
            lbl = "BEST: {}".format(scores[0]["m"])
            btxt(lbl, W - display.measure_text(lbl, 2) - 10, GAME_H + 8, 2, GOLD)
        else:
            btxt("BEST: --", W - display.measure_text("BEST: --", 2) - 10, GAME_H + 8, 2, T["dim"])
        presto.update()

    def hud_swatch_hit(tx, ty):
        sw = 20; sx = (W - sw) // 2; sy = GAME_H + (HUD_H - sw) // 2
        return sx - 14 <= tx <= sx + sw + 14 and GAME_H <= ty <= H

    def hud_best_hit(tx, ty):
        return tx >= 280 and GAME_H <= ty <= H

    # ── Theme picker (3x3 grid) ───────────────────────────────────────────────
    TC = 3; TR = 3
    SW_W = W // TC     # 160
    SW_H = H // TR     # 160

    def draw_theme_picker(cur_idx):
        for i, th_ in enumerate(THEMES):
            r, c = divmod(i, TC)
            x, y = c * SW_W, r * SW_H
            display.set_pen(th_["bg"])
            display.rectangle(x, y, SW_W, SW_H)
            bw = int(SW_W * 0.54); bh = int(SW_H * 0.42)
            bx = x + (SW_W - bw) // 2
            by = y + (SW_H - bh) // 2 - 10
            display.set_pen(th_["tile"])
            display.rectangle(bx, by, bw, bh)
            display.set_pen(th_["tile_hi"])
            display.rectangle(bx, by, bw, 4)
            display.rectangle(bx, by, 4, bh)
            display.set_pen(th_["tile_sh"])
            display.rectangle(bx, by+bh-4, bw, 4)
            display.rectangle(bx+bw-4, by, 4, bh)
            lbl = th_["name"]; sc = 2
            btxt(lbl, x + SW_W//2 - display.measure_text(lbl, sc)//2, by + bh + 8, sc, WHITE)
            if i == cur_idx:
                display.set_pen(WHITE)
                display.rectangle(x,        y,        SW_W, 4)
                display.rectangle(x,        y,        4,    SW_H)
                display.rectangle(x,        y+SW_H-4, SW_W, 4)
                display.rectangle(x+SW_W-4, y,        4,    SW_H)
            display.set_pen(BLACK)
            display.rectangle(x+SW_W-1, y,       1, SW_H)
            display.rectangle(x,        y+SW_H-1, SW_W, 1)
        presto.update()

    def theme_picker_hit(tx, ty):
        c = min(tx // SW_W, TC - 1)
        r = min(ty // SW_H, TR - 1)
        return r * TC + c

    # ── Keyboard ──────────────────────────────────────────────────────────────
    KB_ROWS    = [list("QWERTYUIOP"), list("ASDFGHJKL"), list("ZXCVBNM")]
    KW, KH, KG = 44, 58, 4
    KB_TOP     = 194

    def key_rect(row, col):
        n     = len(KB_ROWS[row])
        total = n * KW + (n - 1) * KG
        sx    = (W - total) // 2
        return sx + col * (KW + KG), KB_TOP + row * (KH + KG), KW, KH

    def action_rects():
        y = KB_TOP + 3 * (KH + KG)
        w = (W - KG * 3) // 2
        return (KG, y, w, KH), (KG * 2 + w, y, w, KH)

    def draw_key_box(x, y, w, h, label, body=None, hi=None, sh=None):
        display.set_pen(body or KEY_C); display.rectangle(x, y, w, h)
        display.set_pen(hi   or KEY_HI)
        display.rectangle(x, y, w, 3);     display.rectangle(x, y, 3, h)
        display.set_pen(sh   or KEY_SH)
        display.rectangle(x, y+h-3, w, 3); display.rectangle(x+w-3, y, 3, h)
        sc = 2
        lw = display.measure_text(label, sc)
        lh = 8 * sc
        btxt(label, x + w//2 - lw//2, y + h//2 - lh//2, sc, WHITE)

    def draw_name_entry(name):
        display.set_pen(T["bg"]); display.clear()
        btxt_c("YOU WON!", 12, 4, WIN_C)
        btxt_c("ENTER YOUR NAME", 60, 2, T["dim"])
        display.set_pen(DARK); display.rectangle(40, 92, 400, 62)
        display.set_pen(KEY_HI)
        display.rectangle(40, 92, 400, 3);  display.rectangle(40, 92, 3, 62)
        display.rectangle(40, 151, 400, 3); display.rectangle(437, 92, 3, 62)
        cursor = "_" if len(name) < MAX_NAME else ""
        sc = 4; lbl = name + cursor
        if lbl:
            lw = display.measure_text(lbl, sc)
            lh = 8 * sc
            btxt(lbl, (W - lw) // 2, 92 + (62 - lh) // 2, sc, WHITE)
        for ri, row in enumerate(KB_ROWS):
            for ci, ch in enumerate(row):
                draw_key_box(*key_rect(ri, ci), ch)
        dr, or_ = action_rects()
        draw_key_box(*dr, "<- DEL")
        draw_key_box(*or_, "DONE", body=T["tile"], hi=T["tile_hi"], sh=T["tile_sh"])
        btxt_c("MAX 8 CHARS", 464, 1, KEY_SH)
        presto.update()

    def hit_key(tx, ty):
        for ri, row in enumerate(KB_ROWS):
            for ci, ch in enumerate(row):
                x, y, w, h = key_rect(ri, ci)
                if x <= tx < x+w and y <= ty < y+h:
                    return "letter", ch
        dr, or_ = action_rects()
        dx, dy, dw, dh = dr
        ox, oy, ow, oh = or_
        if dx <= tx < dx+dw and dy <= ty < dy+dh: return "action", "DEL"
        if ox <= tx < ox+ow and oy <= ty < oy+oh: return "action", "DONE"
        return None, None

    # ── High scores ───────────────────────────────────────────────────────────
    MEDALS = [GOLD, SILVER, BRONZE]

    def draw_highscores(scores, new_moves=None):
        display.set_pen(T["bg"]); display.clear()
        btxt_c("HIGH SCORES", 14, 4, WIN_C)
        # Small RESET button top-right
        display.set_pen(KEY_C); display.rectangle(360, 16, 108, 30)
        display.set_pen(KEY_HI)
        display.rectangle(360, 16, 108, 2); display.rectangle(360, 16, 2, 30)
        display.set_pen(KEY_SH)
        display.rectangle(360, 44, 108, 2); display.rectangle(466, 16, 2, 30)
        btxt("RESET", 376, 23, 2, T["dim"])
        display.set_pen(KEY_C); display.rectangle(0, 62, W, 2)
        btxt("RK",    14,  70, 2, T["dim"])
        btxt("NAME",  70,  70, 2, T["dim"])
        btxt("MOVES", 340, 70, 2, T["dim"])
        display.set_pen(KEY_C); display.rectangle(0, 92, W, 2)
        if scores:
            RH = 36
            for i, s in enumerate(scores[:MAX_SCORES]):
                y = 98 + i * RH
                if new_moves is not None and s["m"] == new_moves:
                    display.set_pen(NEW_ROW_C)
                    display.rectangle(0, y-1, W, RH-2)
                mc = MEDALS[i] if i < 3 else T["dim"]
                btxt(str(i+1),    14,  y+8, 2, mc)
                btxt(s["n"],      70,  y+8, 2, WHITE)
                btxt(str(s["m"]), 340, y+8, 2, mc if i < 3 else WHITE)
                if i < len(scores) - 1:
                    display.set_pen(KEY_C); display.rectangle(0, y+RH-3, W, 1)
        else:
            btxt_c("NO SCORES YET", 200, 3, T["dim"])
        draw_key_box(80, 428, 320, 46, "PLAY AGAIN",
                     body=T["tile"], hi=T["tile_hi"], sh=T["tile_sh"])
        presto.update()

    def in_play_again(tx, ty):
        return 80 <= tx < 400 and 428 <= ty < 474

    def in_reset_btn(tx, ty):
        return 360 <= tx < 468 and 16 <= ty < 46

    def draw_confirm_reset():
        display.set_pen(T["bg"]); display.clear()
        btxt_c("RESET SCORES?", 140, 3, WHITE)
        btxt_c("THIS CANNOT BE UNDONE", 186, 2, T["dim"])
        # YES button — red
        RST_C  = p(180, 20, 20)
        RST_HI = p(220, 60, 60)
        RST_SH = p(120, 10, 10)
        draw_key_box( 40, 260, 160, 60, "YES", body=RST_C, hi=RST_HI, sh=RST_SH)
        draw_key_box(280, 260, 160, 60, "NO",  body=KEY_C, hi=KEY_HI,  sh=KEY_SH)
        presto.update()

    def in_confirm_yes(tx, ty): return  40 <= tx < 200 and 260 <= ty < 320
    def in_confirm_no(tx, ty):  return 280 <= tx < 440 and 260 <= ty < 320

    # ── Solver ────────────────────────────────────────────────────────────────
    # Hidden feature: long-press the MOVES label in the HUD (hold ~1.5 s)
    # to auto-complete the current puzzle with animated moves.
    #
    # Strategy: we record the scramble moves at puzzle-start, so the solution
    # is just that list played back in reverse — found in microseconds with no
    # search required.  `recorded_solution` is set each time a new game starts.

    def draw_solving(label):
        """Banner overlay shown while replaying the solution."""
        display.set_pen(T["bg"]); display.clear()
        for i, v in enumerate(board):
            draw_tile(i, v)
        display.set_pen(T["hud"])
        display.rectangle(0, GAME_H, W, HUD_H)
        display.set_pen(KEY_C)
        display.rectangle(0, GAME_H // 2 - 28, W, 56)
        display.set_pen(KEY_HI)
        display.rectangle(0, GAME_H // 2 - 28, W, 2)
        display.rectangle(0, GAME_H // 2 + 26, W, 2)
        btxt_c(label, GAME_H // 2 - 12, 3, WHITE)
        presto.update()

    def hud_moves_hit(tx, ty):
        """True if touch is over the MOVES label in the HUD."""
        return 0 <= tx <= 160 and GAME_H <= ty <= H

    # ── Boot ──────────────────────────────────────────────────────────────────
    settings  = load_settings()
    theme_idx = settings.get("theme", 0)
    if theme_idx >= len(THEMES): theme_idx = 0
    T = THEMES[theme_idx]

    scores          = load_scores()
    board           = solved()
    recorded_solution = shuffle_recorded(board)
    moves           = 0
    state           = S_PLAYING
    name            = ""
    last_moves      = 0
    prev_down       = False
    press_start     = 0
    LONG_PRESS_MS   = 1500

    gc.collect()
    build_tile_cache()
    draw_board(board)
    draw_hud(moves, scores)

    # ── Main loop ─────────────────────────────────────────────────────────────
    while True:
        touch.poll()
        down = touch.state
        now  = time.ticks_ms()

        # ── Long-press detection (moves label in HUD while playing) ───────────
        if down:
            if not prev_down:
                press_start = now
            elif (state == S_PLAYING
                  and time.ticks_diff(now, press_start) >= LONG_PRESS_MS
                  and hud_moves_hit(touch.x, touch.y)):
                # Trigger autosolve using the recorded scramble path
                state = S_AUTOSOLVE
                press_start = 0
                print("[autosolve] replaying {} recorded moves".format(len(recorded_solution)))
                draw_solving("SOLVING...")
                time.sleep_ms(400)
                gc.collect()
                solution = recorded_solution
                if not solution:
                    print("[autosolve] no solution recorded — already solved?")
                    state = S_PLAYING
                    draw_board(board)
                    draw_hud(moves, scores)
                else:
                    # Play back each move — only redraw the two changed tiles
                    prev_board = board[:]
                    for step in solution:
                        # Find which two positions changed between steps
                        emp = step.index(0)
                        moved = prev_board.index(0)
                        board = step
                        moves += 1
                        draw_two_tiles(board, emp, moved)
                        display.set_pen(T["hud"])
                        display.rectangle(0, GAME_H, W, HUD_H)
                        btxt("MOVES: {}".format(moves), 10, GAME_H + 8, 2, T["dim"])
                        lbl = "BEST: {}".format(scores[0]["m"]) if scores else "BEST: --"
                        btxt(lbl, W - display.measure_text(lbl, 2) - 10, GAME_H + 8, 2,
                            GOLD if scores else T["dim"])
                        presto.update()
                        prev_board = step
                        time.sleep_ms(120)
                    # Finished — treat as a win
                    last_moves = moves
                    draw_board(board, won=True)
                    time.sleep_ms(600)
                    name  = ""
                    state = S_ENTER_NAME
                    draw_name_entry(name)
                prev_down = down
                time.sleep_ms(20)
                continue

        if down and not prev_down:
            tx, ty = touch.x, touch.y

            if state == S_PLAYING:
                if ty >= GAME_H:
                    if hud_best_hit(tx, ty):
                        state = S_HIGHSCORES
                        draw_highscores(scores)
                    elif hud_swatch_hit(tx, ty):
                        state = S_THEME_PICK
                        draw_theme_picker(theme_idx)
                else:
                    col = min(tx // TILE_W, GRID - 1)
                    row = min(ty // TILE_H, GRID - 1)
                    tap = row * GRID + col
                    emp = empty_idx(board)
                    if tap in neighbors(emp):
                        board[emp], board[tap] = board[tap], board[emp]
                        moves += 1
                        if is_solved(board):
                            last_moves = moves
                            draw_board(board, won=True)
                            time.sleep_ms(500)
                            name  = ""
                            state = S_ENTER_NAME
                            draw_name_entry(name)
                        else:
                            draw_two_tiles(board, emp, tap)
                            draw_hud(moves, scores)

            elif state == S_THEME_PICK:
                theme_idx = theme_picker_hit(tx, ty)
                T = THEMES[theme_idx]
                settings["theme"] = theme_idx
                save_settings(settings)
                build_tile_cache()
                state = S_PLAYING
                draw_board(board)
                draw_hud(moves, scores)

            elif state == S_ENTER_NAME:
                kind, val = hit_key(tx, ty)
                if kind == "letter" and len(name) < MAX_NAME:
                    name += val; draw_name_entry(name)
                elif kind == "action" and val == "DEL":
                    name = name[:-1]; draw_name_entry(name)
                elif kind == "action" and val == "DONE":
                    final  = name.strip() or "ANON"
                    scores = insert_score(scores, final, last_moves)
                    save_scores(scores)
                    state  = S_HIGHSCORES
                    draw_highscores(scores, new_moves=last_moves)

            elif state == S_HIGHSCORES:
                if in_play_again(tx, ty):
                    board  = solved()
                    recorded_solution = shuffle_recorded(board)
                    moves  = 0; state = S_PLAYING
                    draw_board(board)
                    draw_hud(moves, scores)
                elif in_reset_btn(tx, ty):
                    state = S_CONFIRM_RESET
                    draw_confirm_reset()

            elif state == S_CONFIRM_RESET:
                if in_confirm_yes(tx, ty):
                    scores = []
                    save_scores(scores)
                    state = S_HIGHSCORES
                    draw_highscores(scores)
                elif in_confirm_no(tx, ty):
                    state = S_HIGHSCORES
                    draw_highscores(scores)

        prev_down = down
        time.sleep_ms(20)

except Exception as e:
    print("EXCEPTION:", e)
    show_error(e)
