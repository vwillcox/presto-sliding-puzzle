# Presto Sliding Puzzle

A 15-tile sliding puzzle for the [Pimoroni Presto](https://shop.pimoroni.com/products/presto) (RP2350, 480×480 touchscreen), written in MicroPython.

## Features
- 4×4 sliding puzzle with touch controls
- 9 colour themes (tap the coloured square in the HUD to switch)
- On-screen keyboard for name entry
- Persistent high scores saved to flash (`scores.json`)
- Theme preference saved to flash (`settings.json`)
- Hidden autosolve: long-press the MOVES label for ~1.5 seconds

## Files
- `main.py` — copy to the root of your Presto; runs on boot
- `diag.py` — diagnostic tool to check display size and touch coordinates

## Setup
Copy `main.py` to your Presto using Thonny or drag-and-drop.  
Requires firmware with `full_res=True` support.
