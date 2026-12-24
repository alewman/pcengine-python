#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""How long the CPU waits for the VRAM while the video chip fetches sprites: a probe card.

    python3 scripts/sprite_fetch_probe.py OUTDIR [--sprites 16 --wide --clock 7 --hsr --hdr ...]

Builds a HuCard of our own, runs it on Mesen2 and Beetle PCE as closed boxes (or on this board) and
prints where in the line a VRAM access finds the chip busy, and when it is let go. Places are master
clocks after the horizontal sync falls. docs/sprite-fetch.md has the results.

**How it measures.** Some twenty times a frame, on lines that hold the sprites, the card changes
palette entry 0 four times a quarter of a line apart, does the access under test, and changes the
colour four times more. The picture shows each change that falls in the display, to a dot. The first
group gives the access's place, by counting cycles, and the second how much later than its cycles the
CPU came through: the wait. A delay of varying length between samples spreads them over the line.

The access is two VRAM words written back to back (`--access write`: the chip takes the first at once
and the CPU waits with the second until the first is stored) or a read address set and its word read
(`read`). One word written, then only the next one's low byte (`low`), a new write address
(`address`) or a status read (`status`) tells which accesses are held; so do `mawr-low`,
`mawr-high`, `marr-low`, `marr-high`, `other` (a register that has no part in it) and `read-byte`,
one byte each. `select` is the control: five writes of the chip's address register, no VRAM. The
sprites' patterns are all zero, so nothing of them is seen.

`--dma`: a VRAM-to-VRAM transfer longer than the vertical blanking is started every third frame, so
the samples meet it halted (frames are told apart by their number, modulo three).
`--vblank LINE`: one sample a frame, LINE lines from the display's last line, with the sprite table's
transfer repeated each frame unless `--no-sat`.

A place is good to one dot and the spacing of the samples. Needs numpy and Pillow.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import raster_probe as rp  # noqa: E402

LINE = rp.LINE
MARK_STEP = 114  # CPU cycles between colour changes: a quarter of a line
SAMPLES = 20
TOP = 64  # the display line of the first sprite row; the second is 64 lines on
STA = (
    4  # cycle of `STA $0404` and of ST1/ST2 that touches the port, from 0: their difference counts
)
ST = 3
STEP_VARY = 6  # cycles a step of the varying delay, 64 steps
SAT = 0x7F00
# `--access NAME`: one byte of one register, right after a word written: (register, ST1 or ST2).
# LENR's low byte stands for the registers that do not touch the VRAM port.
BYTES = {
    "mawr-low": (0, 1),
    "mawr-high": (0, 2),
    "marr-low": (1, 1),
    "marr-high": (1, 2),
    "other": (0x12, 1),
}


def build(a: argparse.Namespace) -> tuple[bytes, dict]:
    """The card, and the cycle of each event of a sample from the first colour change."""
    c = rp.Asm()
    c.label("reset")
    c.op(0, 0x78, 0xD4, 0xD8)
    c.op(0, 0xA9, 0xFF, 0x53, 1, 0xA9, 0xF8, 0x53, 2, 0xA2, 0xFF, 0x9A)
    c.lda(7)
    c.store(0x1402)
    c.zero(0x0C01)
    repeat_sat = 0x10 if a.vblank is not None and not a.no_sat else 0
    for register, value in (
        (0x05, 0), (0x06, 0), (0x07, 0), (0x08, 0), (0x09, a.mwr), (0x0A, a.hsr), (0x0B, a.hdr),
        (0x0C, 0x1702), (0x0D, 0x00DF), (0x0E, 0x000C), (0x0F, repeat_sat),
    ):  # fmt: skip
        c.vdc(register, value)
    c.lda(4 | {5: 0, 7: 1, 10: 2}[a.clock])
    c.store(0x0400)
    c.vdc(0, 0)
    c.st(0, 2)
    c.repeat(0x8000, lambda: (c.st(1, 0), c.st(2, 0)))
    rows = (0, 160) if a.vblank is not None else (TOP, TOP + 64)
    c.vdc(0, SAT)
    c.st(0, 2)
    for row in rows:
        for n in range(a.sprites):
            word = 0x0080 | 0x3000 | (0x0100 if a.wide else 0)  # 64 lines tall
            for value in (64 + row, 32 + a.x + n * a.spread, 0x0200, word):
                c.st(1, value & 0xFF)
                c.st(2, value >> 8)
    c.vdc(0x13, SAT)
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
    c.vdc(5, 0x0008 | {"both": 0xC0, "background": 0x80, "sprites": 0x40}[a.layers])
    c.zero(0x2020)
    c.lda(1)
    c.store(0x2022)
    c.label("frame")
    wait = 0xE000 + len(c.code)
    c.op(0, 0xAD, 0, 0, 0x29, 0x20, 0xF0, (wait - (0xE000 + len(c.code) + 7)) & 0xFF)
    if a.dma:  # DEC $2022; BNE over
        c.op(0, 0xCE, 0x22, 0x20, 0xD0, 0)
        hole = len(c.code) - 1
        c.lda(3)
        c.store(0x2022)
        for register, value in ((0x10, 0x1000), (0x11, 0x1000), (0x12, a.dma)):
            c.vdc(register, value)
        c.code[hole] = len(c.code) - hole - 1
    c.vdc(0, 0x6000)

    def mark(colour: int) -> None:
        c.lda(colour)
        c.store(0x0404)

    def vary() -> None:
        """LDX k; DEX; BNE; then k = (k + 37) & 63, its loop count k + 1."""
        c.op(5, 0xAE, 0x20, 0x20)
        c.op(2, 0xE8)
        top = 0xE000 + len(c.code)
        inner = STEP_VARY if a.vblank is None else 36
        c.op(inner - 6, *b"\xea" * ((inner - 6) // 2))
        c.op(0, 0xCA, 0xD0, (top - (0xE000 + len(c.code) + 3)) & 0xFF)

    def next_k() -> None:
        c.load(0x2020)
        c.op(0, 0x18, 0x69, 37, 0x29, 63)
        c.store(0x2020)

    def access() -> int:
        """The access under test; returns the cycle of the word that the chip takes."""
        if a.access == "write":
            c.st(0, 2)
            c.st(1, 0)
            at = c.cycles + ST
            c.st(2, 0)
            c.st(1, 0)
            c.st(2, 0)
        elif a.access in ("low", "address", "status", "read-byte", *BYTES):
            c.st(0, 2)
            c.st(1, 0)
            at = c.cycles + ST
            c.st(2, 0)
            if a.access in BYTES:
                register, port = BYTES[a.access]
                c.st(0, register)
                c.st(port, 0x20 if port == 2 else 0)
                c.st(0, 2)
            elif a.access == "read-byte":
                c.load(2)
            elif a.access == "low":
                c.st(1, 0)
            elif a.access == "address":
                c.st(0, 0)
                c.st(1, 0)
                c.st(2, 0x60)
            else:
                c.load(0)
        elif a.access == "select":
            at = c.cycles + 10 + ST
            for _ in range(5):
                c.st(0, 2)
        else:
            c.st(0, 1)
            c.st(1, 0)
            at = c.cycles + ST
            c.st(2, 0x60)
            c.st(0, 2)
            c.load(2)
            c.load(3)
        return at

    where: dict = {}
    if a.vblank is None:
        c.delay((39 + TOP + 2) * LINE)
        c.lda(SAMPLES)
        c.store(0x2021)
        c.label("sample")
        start = c.cycles
        for n in range(8):
            c.delay(start + n * MARK_STEP + 2 - c.cycles) if n else None
            where[n + 1] = c.cycles + 2 + STA - start
            mark(n + 1)
            if n == 3:
                where["at"] = access() - start
        vary()
        next_k()
        c.op(0, 0xCE, 0x21, 0x20, 0xF0, 3)  # DEC; BEQ out
        sample = c.labels["sample"]
        c.op(0, 0x4C, sample & 0xFF, sample >> 8)
        c.zero(0x0404)
    else:
        # The blanking flag came as display line 224 began, more or less: a frame less 6 lines on.
        c.delay((263 - 7) * LINE)
        c.load(0x2020)  # the picture says which delay: colour $40 + k
        c.op(0, 0x09, 0x40)
        c.store(0x0404)
        c.delay(2 * LINE)
        start = c.cycles
        for n in range(4):
            c.delay(start + n * MARK_STEP + 2 - c.cycles) if n else None
            where[n + 1] = c.cycles + 2 + STA - start
            mark(n + 1)
        c.delay(int((a.vblank + 5 - 2) * LINE))
        before = c.cycles
        vary()  # counted as one turn; the rest is k times 36
        c.cycles = before + 7 + 36 - 2
        where["at"] = access() - start
        c.delay(45 * LINE)
        second = c.cycles
        for n in range(4, 8):
            c.delay(second + (n - 4) * MARK_STEP + 2 - c.cycles) if n > 4 else None
            where[n + 1] = c.cycles + 2 + STA - start
            mark(n + 1)
        c.delay(LINE)
        c.zero(0x0404)
        next_k()
        c.load(0)
    frame = c.labels["frame"]
    c.op(0, 0x4C, frame & 0xFF, frame >> 8)
    return c.card(), where


def changes(frames: dict, divider: int):
    """(clock, colour) of every change of entry 0 seen in the display, clocks from the first
    picture's first line; a change that fell in the blanking is left out."""
    import numpy as np

    out = []
    last = None
    corner = width = None
    for n, picture in sorted(frames.items()):
        top, x0 = rp.display(picture)
        rows = picture[top : top + 224]
        w = int((rows[100] != rp.OVERSCAN).sum())
        if corner is None:
            corner, width = (top, x0), w
        elif (top, x0) != corner or w != width:
            raise RuntimeError(f"frame {n}: the display moved, {corner} {width} to {(top, x0)} {w}")
        for y, row in enumerate(rows):
            line = row[x0 : x0 + width]
            starts = np.nonzero(np.diff(line.astype(np.int32)))[0] + 1
            if int(line[0]) != last:
                out.append((None, int(line[0]), n))
            for x in starts:
                clock = (n * 263 + y) * 1365 + int(x) * divider
                out.append((clock, int(line[x]), n))
            last = int(line[-1])
    return out, width


def samples(seen: list, where: dict, vblank: bool):
    """[(clock of the access, wait in clocks, frame)]."""
    out = []
    group: list = []
    k = None

    def close() -> None:
        first = [t - 3 * where[c] for t, c, _ in group if t is not None and c <= 4]
        second = [t - 3 * where[c] for t, c, _ in group if t is not None and c >= 5]
        if not first or not second or (vblank and k is None):
            return
        # a picture shows a change at the next dot: the least is the nearest
        extra = 3 * 36 * k if vblank else 0
        start = min(first)
        out.append((start + 3 * where["at"] + extra, min(second) - start - extra, group[0][2]))

    pending = None
    for t, colour, n in seen:
        if 1 <= colour <= 8:
            if group and colour <= group[-1][1]:
                close()
                group = []
                k = pending
            if not group:
                k = pending
            group.append((t, colour, n))
        elif 0x40 <= colour < 0x80:
            if group:
                close()
                group = []
            pending = colour & 0x3F
    if group:
        close()
    return out


def main() -> int:
    if sys.argv[1:2] == ["--board"]:
        rp.board_child(*sys.argv[2:])
        return 0
    number = lambda s: int(s, 0)  # noqa: E731
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("out", type=Path)
    p.add_argument("--hsr", type=number, default=0x0202)
    p.add_argument("--hdr", type=number, default=0x041F)
    p.add_argument("--clock", type=int, choices=(5, 7, 10), default=5)
    p.add_argument("--mwr", type=number, default=0)
    p.add_argument("--sprites", type=int, default=16)
    p.add_argument("--wide", action="store_true", help="32 dots wide")
    p.add_argument("--x", type=int, default=0, help="the first sprite's display column")
    p.add_argument("--spread", type=int, default=0, help="dots from one sprite to the next")
    kinds = ("write", "read", "low", "address", "status", "select", "read-byte", *BYTES)
    p.add_argument("--access", choices=kinds, default="write")
    p.add_argument("--dma", type=number, default=0, metavar="LENGTH")
    p.add_argument("--vblank", type=float, default=None, metavar="LINE")
    p.add_argument("--no-sat", action="store_true")
    p.add_argument("--layers", choices=("both", "background", "sprites"), default="both")
    p.add_argument("--frames", type=int, default=0)
    p.add_argument("--on", nargs="+", choices=("board", "mesen", "beetle"), default=["mesen"])
    p.add_argument("--python", default=os.environ.get("PROBE_PYTHON", sys.executable))
    p.add_argument("--list", action="store_true", help="print every sample")
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    code, where = build(a)
    card = a.out.resolve() / "sprite-fetch.pce"
    card.write_bytes(code)
    divider = rp.DIVIDER[a.clock]
    start = 237 + ((a.hsr >> 8 & 0x7F) + 1) * 8 * divider  # the display's, after the sync falls
    end = start + ((a.hdr & 0x7F) + 1) * 8 * divider
    last = 20 + (a.frames or (200 if a.vblank is not None else 40))
    for machine in a.on:
        if machine == "board":
            frames = rp.run_board(card, 20, last, a.python)
        else:
            frames = (rp.run_mesen if machine == "mesen" else rp.run_beetle)(card, 20, last)
        seen, width = changes(frames, divider)
        got = samples(seen, where, a.vblank is not None)
        report(machine, got, start, end, divider, a)
        if width != ((a.hdr & 0x7F) + 1) * 8:
            print(f"    (the picture's display is {width} dots wide: its left edge may be cut)")
    return 0


def report(machine: str, got: list, start: int, end: int, divider: int, a) -> None:
    vertical = a.vblank is not None
    for part in range(3) if a.dma else (None,):
        points = []
        for clock, wait, n in got:
            if part is not None and n % 3 != part:
                continue
            line, place = divmod(clock + start, 1365)
            points.append((place, wait, line % 263))
        if vertical:
            points = [
                (((line - 204) % 263 - 20) * 1365 + place, wait, line)
                for place, wait, line in points
            ]
        points.sort()
        if not points:
            print(f"{machine}: no samples")
            continue
        floor = min(w for _, w, _ in points)
        # Busy: the wait falls clock for clock as the access comes later, to one release place.
        late = [(p, w, p + w) for p, w, _ in points if w > floor + 4 * divider + 6]
        title = f"{machine}" + (f" frames {part} mod 3" if part is not None else "")
        print(
            f"{title}: {len(points)} samples, least wait {floor}, {len(late)} held; "
            f"display {start} to {end % 1365}"
        )
        if a.list:
            print("   ", " ".join(f"{p}:{w}" for p, w, _ in points))
        groups: list = []
        for p, w, release in sorted(late, key=lambda s: s[2] % 1365 if not vertical else s[2]):
            r = release if vertical else release % 1365
            if groups and r - groups[-1][-1][0] <= 3 * divider + 3:
                groups[-1].append((r, p, w))
            else:
                groups.append([(r, p, w)])
        for g in groups:
            first = max(g, key=lambda s: s[2])
            print(
                f"    {len(g):4d} let go at {g[0][0]} to {g[-1][0]}; longest wait {first[2]}, "
                f"for the access at {first[1]}"
            )


if __name__ == "__main__":
    sys.exit(main())
