# Presto Sliding Puzzle

![Presto Sliding Puzzle](screenshot.png)

A 15-tile sliding puzzle for the [Pimoroni Presto](https://shop.pimoroni.com/products/presto) (RP2350, 480×480 touchscreen), written in MicroPython. A matching browser-playable web version is included.

![Themes](https://img.shields.io/badge/themes-9-blue) ![MicroPython](https://img.shields.io/badge/MicroPython-RP2350-orange) ![License](https://img.shields.io/badge/license-MIT-green)

---

## Features

- 4×4 sliding puzzle with touch controls
- **9 colour themes** — Ocean, Ember, Forest, Candy, Slate, Sunset, Arctic, Gold, Midnight
- Theme picker accessed by tapping the coloured **● THEME** button in the HUD
- On-screen keyboard for name entry after solving
- Persistent **high scores** saved to flash (`scores.json`)
- Persistent **theme preference** saved to flash (`settings.json`)
- Move counter and best-score display in the HUD
- 🏅 Gold / silver / bronze medals on the leaderboard
- **Hidden autosolve** — long-press the MOVES label for ~1.5 seconds to watch the puzzle solve itself

---

## Files

| File | Description |
|------|-------------|
| `main.py` | MicroPython game — copy to the root of your Presto |
| `sliding_puzzle_demo.html` | Standalone browser version, no server needed |
| `diag.py` | Diagnostic tool — shows display size and live touch coordinates |

---

## Setup (Presto)

1. Install [Thonny](https://thonny.org/) and connect your Presto via USB
2. Copy `main.py` to the root of the device (`/`)
3. Reset or power-cycle the Presto — the game starts automatically

**Requirements:**
- Pimoroni Presto firmware with `full_res=True` support
- The game initialises with `Presto(full_res=True, ambient_light=True)` — required for the full 480×480 resolution

---

## Playing

- **Tap** a tile adjacent to the empty space to slide it
- **HUD bar** (bottom strip):
  - Left — move counter. Long-press ~1.5 s to trigger autosolve
  - Centre — **● THEME** button, opens the 3×3 theme picker
  - Right — your best score in gold
- After solving, enter your name on the on-screen keyboard and tap **DONE**
- View the leaderboard, then tap **PLAY AGAIN** for a new game

---

## Web Version

Open `sliding_puzzle_demo.html` directly in any modern browser — no server or build step required. Scores and theme preference are saved to `localStorage`.

The web version mirrors all features of the MicroPython version:
- Same 9 themes
- Same 3×3 theme picker
- Same autosolve (hold the MOVES label)
- Same high score board

---

## How Autosolve Works

When a new game is generated, the scramble is recorded as a sequence of board states. The solution is simply those states played back in reverse — found instantly with no search algorithm. The puzzle replays at 200 ms per move, with the move counter incrementing live, and flows straight into the normal win / name-entry screen.

---

## Themes

| # | Name | Colour |
|---|------|--------|
| 1 | Ocean | Deep blue |
| 2 | Ember | Orange / amber |
| 3 | Forest | Green |
| 4 | Candy | Magenta / purple |
| 5 | Slate | Cool grey |
| 6 | Sunset | Red |
| 7 | Arctic | Cyan / ice |
| 8 | Gold | Rich amber / yellow |
| 9 | Midnight | Indigo / violet |

---

## License

MIT
