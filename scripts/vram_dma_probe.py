#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""When a VRAM-to-VRAM transfer runs, and what the CPU waits for meanwhile: a probe card.

    python3 scripts/vram_dma_probe.py OUTDIR --line 10 --length 0x100 [--then poll|write|read ...]

Builds a HuCard of our own, runs it on Mesen2 and Beetle PCE as closed boxes (or on this board) and
prints, for transfers started at places spread over some five lines, how long after its start the CPU
came through. docs/vram-dma.md has the results.

**How it measures.** Every second frame or so the card changes palette entry 0 four times in the
display (colours 1 to 4), waits by counted cycles until LINE lines after the display's last line and a
varying delay, starts the transfer (LENR's high byte), and then does one of:

- `poll`: reads the status until the end flag (DV) comes: when the transfer ends (its interrupt is
  enabled at the chip, without which the flag never comes, and masked at the CPU);
- `write`: two VRAM words back to back: when the CPU is let go;
- `write-one`: one word only, which the chip takes and the CPU does not wait for;
- `read`: a read address set and its word read;
- `none`: nothing: the control.

Then, a counted time later, it changes the colour four times more (5 to 8). The two groups are seen in
the picture to a dot, so what the CPU took beyond its counted cycles is known. `poll` gives up after
some four frames: a flag that never comes shows as a group that comes that late.

Times are master clocks. Needs numpy and Pillow.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import raster_probe as rp  # noqa: E402
import sprite_fetch_probe as sp  # noqa: E402

LINE = rp.LINE  # CPU cycles a line
CLOCKS = 1365
AFTER = 45  # lines from the CPU's release to the second group of colours
TURN = 36  # cycles a step of the varying delay, 64 steps


def build(a: argparse.Namespace) -> tuple[bytes, dict]:
    """The card, and the cycle of each event from the first colour change."""
    c = rp.Asm()
    c.label("reset")
    c.op(0, 0x78, 0xD4, 0xD8)
    c.op(0, 0xA9, 0xFF, 0x53, 1, 0xA9, 0xF8, 0x53, 2, 0xA2, 0xFF, 0x9A)
    c.lda(7)
    c.store(0x1402)
    c.zero(0x0C01)
    for register, value in (
        (0x05, 0), (0x06, 0), (0x07, 0), (0x08, 0), (0x09, a.mwr), (0x0A, a.hsr), (0x0B, a.hdr),
        (0x0C, 0x1702), (0x0D, 0x00DF), (0x0E, 0x000C), (0x0F, 0x12 if a.sat else 2),
    ):  # fmt: skip
        c.vdc(register, value)
    c.lda(4 | {5: 0, 7: 1, 10: 2}[a.clock])
    c.store(0x0400)
    c.vdc(0, 0)
    c.st(0, 2)
    c.repeat(0x8000, lambda: (c.st(1, 0), c.st(2, 0)))
    c.vdc(0, sp.SAT)
    c.st(0, 2)
    for row in (0, 160):
        for n in range(a.sprites):
            for value in (64 + row, 32 + n, 0x0200, 0x3080):  # 64 lines tall, 16 wide
                c.st(1, value & 0xFF)
                c.st(2, value >> 8)
    c.vdc(0x13, sp.SAT)
    c.zero(0x0402)
    c.zero(0x0403)
    c.repeat(512, lambda: (c.zero(0x0404), c.zero(0x0405)))
    c.zero(0x0402)
    c.lda(1)
    c.store(0x0403)
    c.lda(rp.OVERSCAN & 0xFF)
    c.store(0x0404)
    c.lda(rp.OVERSCAN >> 8)
    c.store(0x0405)
    c.zero(0x0402)
    c.zero(0x0403)
    c.vdc(5, 0x0008 | {"both": 0xC0, "background": 0x80}[a.layers])
    c.zero(0x2020)
    c.label("frame")
    wait = 0xE000 + len(c.code)
    c.op(0, 0xAD, 0, 0, 0x29, 0x20, 0xF0, (wait - (0xE000 + len(c.code) + 7)) & 0xFF)
    for register, value in ((0x10, 0x1000), (0x11, 0x3000)):
        c.vdc(register, value)
    c.vdc(0, 0x6000)

    def mark(colour: int) -> None:
        c.lda(colour)
        c.store(0x0404)

    where: dict = {}
    c.delay((263 - 7) * LINE)
    c.load(0x2020)  # the picture says which delay: colour $40 + k
    c.op(0, 0x09, 0x40)
    c.store(0x0404)
    c.delay(2 * LINE)
    start = c.cycles

    def group(first: int, begin: int) -> None:
        for n in range(4):
            c.delay(begin + n * sp.MARK_STEP + 2 - c.cycles) if n else None
            where[first + n] = c.cycles + 2 + sp.STA - start
            mark(first + n)

    group(1, start)
    c.delay(int((a.line + 5 - 2) * LINE))
    c.st(0, 0x12)
    c.st(1, (a.length - 1) & 0xFF)
    before = c.cycles
    c.op(5, 0xAE, 0x20, 0x20)
    c.op(2, 0xE8)
    top = 0xE000 + len(c.code)
    c.op(TURN - 6, *b"\xea" * ((TURN - 6) // 2))
    c.op(0, 0xCA, 0xD0, (top - (0xE000 + len(c.code) + 3)) & 0xFF)
    c.cycles = before + 7 + TURN - 2  # one turn; the rest is k times TURN
    where["dma"] = c.cycles + sp.ST - start
    if a.length:
        c.st(2, (a.length - 1) >> 8)
    c.delay(a.gap)
    held = c.cycles
    if a.then in ("write", "write-one"):
        c.st(0, 2)
        c.st(1, 0)
        c.st(2, 0)
        if a.then == "write":
            held = c.cycles + sp.ST
            c.st(1, 0)
            c.st(2, 0)
    elif a.then == "read":
        c.st(0, 1)
        c.st(1, 0)
        c.st(2, 0x60)
        c.st(0, 2)
        held = c.cycles + sp.STA
        c.load(2)
        c.load(3)
    elif a.then == "poll":
        # LDX #0; LDY #0; loop: LDA $0000; AND #$10; BNE out; DEX; BNE loop; DEY; BNE loop
        c.op(4, 0xA2, 0, 0xA0, 0x80)
        loop = 0xE000 + len(c.code)
        held = c.cycles + sp.STA
        c.op(6 + 2 + 4, 0xAD, 0, 0, 0x29, 0x10, 0xD0, 6)
        c.op(0, 0xCA, 0xD0, (loop - (0xE000 + len(c.code) + 3)) & 0xFF)
        c.op(0, 0x88, 0xD0, (loop - (0xE000 + len(c.code) + 3)) & 0xFF)
    where["held"] = held - start  # the access that waits, or the read that sees the flag
    c.delay(AFTER * LINE)
    group(5, c.cycles)
    c.delay(LINE)
    c.zero(0x0404)
    c.load(0x2020)
    c.op(0, 0x18, 0x69, 37, 0x29, 63)
    c.store(0x2020)
    c.load(0)
    frame = c.labels["frame"]
    c.op(0, 0x4C, frame & 0xFF, frame >> 8)
    return c.card(), where


def samples(seen: list, where: dict) -> list:
    """[(start of the transfer after the picture's first display line, clocks to the CPU's
    release beyond its counted cycles)], from the colour changes."""
    out = []
    k = None
    first: list = []
    second: list = []
    for t, colour, _ in seen:
        if 0x40 <= colour < 0x80:
            k, first, second = colour & 0x3F, [], []
        elif k is not None and t is not None and 1 <= colour <= 4:
            first.append(t - 3 * where[colour])
        elif k is not None and first and t is not None and 5 <= colour <= 8:
            second.append(t - 3 * where[colour])
        elif colour == 0 and k is not None and first and second:
            extra = 3 * TURN * k
            start = min(first)
            out.append((start + 3 * where["dma"] + extra, min(second) - start - extra))
            k = None
    return out


def main() -> int:
    number = lambda s: int(s, 0)  # noqa: E731
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("out", type=Path)
    p.add_argument("--line", type=float, default=10, help="lines after the display's last line")
    p.add_argument("--length", type=number, default=0x100, help="words; 0: no transfer")
    p.add_argument("--gap", type=int, default=0, help="cycles from the start to what follows")
    kinds = ("poll", "write", "write-one", "read", "none")
    p.add_argument("--then", choices=kinds, default="poll")
    p.add_argument("--hsr", type=number, default=0x0202)
    p.add_argument("--hdr", type=number, default=0x041F)
    p.add_argument("--clock", type=int, choices=(5, 7, 10), default=5)
    p.add_argument("--mwr", type=number, default=0)
    p.add_argument("--sprites", type=int, default=0, help="on display line 0 and the 63 after it")
    p.add_argument("--sat", action="store_true", help="the sprite table's transfer every frame")
    p.add_argument("--layers", choices=("both", "background"), default="both")
    p.add_argument("--frames", type=int, default=200)
    p.add_argument("--on", nargs="+", choices=("board", "mesen", "beetle"), default=["mesen"])
    p.add_argument("--python", default=os.environ.get("PROBE_PYTHON", sys.executable))
    p.add_argument("--list", action="store_true", help="print every sample")
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    code, where = build(a)
    card = a.out.resolve() / "vram-dma.pce"
    card.write_bytes(code)
    divider = rp.DIVIDER[a.clock]
    left = 237 + ((a.hsr >> 8 & 0x7F) + 1) * 8 * divider  # the display's, after the sync falls
    last = 20 + a.frames
    for machine in a.on:
        if machine == "board":
            frames = rp.run_board(card, 20, last, a.python)
        else:
            frames = (rp.run_mesen if machine == "mesen" else rp.run_beetle)(card, 20, last)
        got = samples(sp.changes(frames, divider)[0], where)
        report(machine, got, left, divider, a, 3 * (where["held"] - where["dma"]))
    return 0


def report(machine: str, got: list, left: int, divider: int, a, held: int) -> None:
    """Places are (line, clocks after its sync falls), line 0 the first of the display. For each
    start: the CPU's wait, and the place where it was let go (or saw the flag)."""
    rows = sorted({((clock + left) % (263 * CLOCKS), through) for clock, through in got})
    if not rows:
        print(f"{machine}: no samples")
        return
    begin = 200 * CLOCKS  # so that the blanking and the display after it are in order
    rows = sorted(((at - begin) % (263 * CLOCKS) + begin, through) for at, through in rows)
    dots = [t / divider for _, t in rows]
    print(
        f"{machine}: {len(rows)} starts, line {rows[0][0] // CLOCKS} to {rows[-1][0] // CLOCKS}; "
        f"through after {min(dots):.1f} to {max(dots):.1f} dots"
    )
    if a.list:
        for at, through in rows:
            end = at + through + held
            print(
                f"    start {at // CLOCKS - 263:4d}:{at % CLOCKS:4d}  after {through:7d} clocks "
                f"{through / divider:8.1f} dots, let go at {end // CLOCKS - 263:4d}:{end % CLOCKS:4d}"
            )


if __name__ == "__main__":
    sys.exit(main())
