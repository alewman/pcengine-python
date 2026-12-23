#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Place the split of Covell's CPU test on the board's raster and against the hardware photographs.

    python scripts/covell_calibrate.py [--vblank-lead N ...] [--mode ram|rom]   # needs Pillow
    python scripts/covell_calibrate.py --on mesen_sprites beetle [--mode ram|rom]   # and numpy

`--vblank-lead` is the board's: the blanking flag, dots before the display start (default 24; the
card has HDS 0, so 24 is 16 dots before the sync ends). `--on` measures the two detectors, run as
closed boxes, against the same photographs instead.

M2's background layer draws the test's own text, which M1 could not: the heading's left edge and
the HuCard icon's right edge are the same two features in our picture and in each photograph, so
the photograph's columns convert to our dots with a scale (photo px per dot) and an offset taken
from them, no emulator in between. For each group of 2-8 cycle instructions the split's column in
our picture (median over the striped rows) is printed with the photograph's converted column
(8M_<n>.png is a real PC Engine running from RAM, 8MROM_<n>.png from ROM) and their difference.
Photographic precision is about +-1.2 dots. Takes about 40 s a vblank position.
"""

from __future__ import annotations

import argparse
import statistics
import sys
from pathlib import Path

from PIL import Image

from pcengine_python import pads
from pcengine_python.board import Board
from pcengine_python.cards import card_from_path
from pcengine_python.system import build

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "tests/test_roms/CPU_Test/CPU_Test_10.pce"
IMAGES = ROOT / "tests/test_roms/CPU_Test/images"
WHITE = 0x1FF
TEXT_DOTS = 262  # from the heading's left edge to the icon's right edge


def photo_anchor(path: Path) -> tuple[int, int]:
    """Left edge of the heading and right edge of the icon, in photograph columns."""
    image = Image.open(path).convert("RGB")
    px, (w, _) = image.load(), image.size
    k = w / 355  # the 2-cycle RAM photograph is twice the size of the others
    xs = [x for y in range(int(8 * k), int(14 * k)) for x in range(w) if min(px[x, y]) > 190]
    return min(xs) / k, max(xs) / k


def photo_split(path: Path) -> float:
    image = Image.open(path).convert("RGB")
    px, (w, _) = image.load(), image.size
    k = w / 355
    found = []
    for y in range(int(62 * k), int(176 * k)):
        best = (0.0, 0)
        for x in range(int(28 * k), int(62 * k)):
            d = sum(
                abs(
                    sum(px[x - k, y][c] for k in range(1, 4)) / 3
                    - sum(px[x + k, y][c] for k in range(1, 4)) / 3
                )
                for c in range(3)
            )
            best = max(best, (d, x))
        if best[0] > 150:
            found.append(best[1])
    return statistics.median(found) / k


def our_anchor(frame) -> tuple[int, int]:
    xs = [x for y in range(5, 14) for x, v in enumerate(frame.rows[y]) if v == WHITE]
    return min(xs), max(xs)


def our_split(frame) -> float:
    found = []
    for row in frame.rows[60:175]:
        changes = [x for x in range(40, 160) if row[x] != row[x - 1]]
        if changes:
            found.append(changes[0])
    return statistics.median(found)


def photograph(group: int, mode: str) -> Path:
    name = "8M_2L.png" if (group == 2 and mode == "ram") else f"_{group}.png"
    return IMAGES / (name if name[0] == "8" else ("8MROM" if mode == "rom" else "8M") + name)


def run_detector(which: str, mode: str) -> None:
    """A detector's splits less the photographs'. Its picture can be cut at the right (Beetle PCE's
    is 256 dots of the card's 288), so only the text's left edge is read from it: the text is
    TEXT_DOTS wide on every machine."""
    import tempfile

    import m2_compare
    import m2_refs
    import numpy as np

    presses = ("select@60+3",) if mode == "rom" else ()
    presses += tuple(f"right@{100 + 20 * i}+3" for i in range(6))
    print(f"{which}, {mode.upper()} mode: {which}, photograph (in its dots), difference")
    with tempfile.TemporaryDirectory() as folder:
        for group in range(2, 9):
            frame = 95 + 20 * (group - 2)
            m2_refs.run_one(ROM, Path(folder), frame, which, presses)
            window = "beetle" if which == "beetle" else "mesen"
            picture = m2_compare.load_window(Path(folder), window)[frame]
            text = int(np.nonzero(picture[3:16] == WHITE)[1].min())
            found = []
            for row in picture[60:172]:
                changes = [x for x in range(text + 8, text + 128) if row[x] != row[x - 1]]
                found += changes[:1]
            path = photograph(group, mode)
            left, right = photo_anchor(path)
            hw = text + (photo_split(path) - left) * TEXT_DOTS / (right - left)
            ours = statistics.median(found)
            print(f"  {group}-cycle: {ours:6.1f} {hw:6.1f} {ours - hw:+6.1f}")


def run(vblank_lead: int, mode: str) -> None:
    pad = pads.Pad2()
    system = build(Board(card=card_from_path(ROM), pad=pad, vblank_lead=vblank_lead))
    frames = lambda n: [system.run_frame() for _ in range(n)]  # noqa: E731

    def tap(mask: int) -> None:
        pad.pressed = mask
        frames(3)
        pad.pressed = 0
        frames(10)

    frames(30)
    if mode == "rom":
        tap(pads.SELECT)
    print(
        f"vblank {vblank_lead} dots before the display start, {mode.upper()} mode: ours, "
        "photograph (in our dots), ours - hw"
    )
    for group in range(2, 9):
        if group > 2:
            tap(pads.RIGHT)
        path = photograph(group, mode)
        if not path.exists():
            continue
        left, right = photo_anchor(path)
        ours_left, ours_right = our_anchor(system.board.capture.last_frame)
        scale = (right - left) / (ours_right - ours_left)  # photograph px per dot
        hw = ours_left + (photo_split(path) - left) / scale
        ours = our_split(system.board.capture.last_frame)
        print(f"  {group}-cycle: {ours:6.1f} {hw:6.1f} {ours - hw:+6.1f}   (scale {scale:.3f})")


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--vblank-lead", type=int, nargs="+", default=[24])
    p.add_argument("--mode", choices=("ram", "rom"), default="ram")
    p.add_argument("--on", nargs="+", choices=("mesen_sprites", "beetle"))
    a = p.parse_args()
    for which in a.on or ():
        run_detector(which, a.mode)
    for lead in () if a.on else a.vblank_lead:
        run(lead, a.mode)
    return 0


if __name__ == "__main__":
    sys.exit(main())
