#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Where in the line the raster flag, the blanking flag and the scroll's taking come: a probe card.

    python3 scripts/raster_probe.py flags OUTDIR [--hsr 0x0202 --hdr 0x041F --clock 5] [--on ...]
    python3 scripts/raster_probe.py byr   OUTDIR ...     (also bxr, layers)

Builds a HuCard of our own (OUTDIR/probe-*.pce), runs it on this board, Mesen2 and Beetle PCE
(`--on board mesen beetle`; the last two as closed boxes, docs/validation.md) and prints the place
of each event in master clocks from the display start. docs/raster-line.md has the results.

**How it measures.** The card's loop is exactly one CPU cycle longer than a 263-line frame, so the
access under test, a status read or a scroll write, comes three master clocks later in the line each
frame. The loop also writes palette entry 0 at a fixed distance from that access, inside the
display, and the picture shows at which dot the colour changed: that is the beam's place, so the
access's place follows by counting cycles. `flags`: the colour written is the status value the read
before it returned. `byr`, `bxr`, `layers`: the background's left 32 dots name their own line, so
each frame's picture tells which line first shows the write.

An event's place is good to about one dot (the colour change is read off a picture). The places are
against each machine's own picture, so a delay between its colour chip and its video chip is in them.

`--hsr`, `--hdr`: the horizontal registers (a total of HSW + HDS + HDW + HDE + 4 characters much
shorter than the line makes both detectors run lines of their own length: not measured here).
Needs numpy and Pillow. A detector takes some 10 s, the board (PyPy) minutes: `--python` names the
interpreter that runs it.
"""

from __future__ import annotations

import argparse
import ctypes
import itertools
import os
import pickle
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

LINE = 455  # CPU cycles (high speed) in a line: 1365 / 3
FRAME = 263 * LINE
OVERSCAN = 0x1FF
MARK_AT = (39 + 60) * LINE  # after the blanking flag: display line 60 or so
# The status read of `flags` starts two lines before the blanking flag; the scroll write of the
# others lands near display line 100.
READ_AT = FRAME - 700
WRITE_AT = (39 + 100) * LINE
DIVIDER = {5: 4, 7: 3, 10: 2}


class Asm:
    """Just enough of an assembler, counting cycles at the high speed (HuC6280 software manual;
    one wait cycle on an access to the VDC or VCE)."""

    def __init__(self) -> None:
        self.code = bytearray()
        self.cycles = 0
        self.labels: dict[str, int] = {}

    def op(self, cycles: int, *code: int) -> None:
        self.code += bytes(code)
        self.cycles += cycles

    def label(self, name: str) -> None:
        self.labels[name] = 0xE000 + len(self.code)

    def lda(self, value: int) -> None:
        self.op(2, 0xA9, value)

    def absolute(self, opcode: int, address: int) -> None:
        self.op(6 if address < 0x800 else 5, opcode, address & 0xFF, address >> 8)

    def load(self, address: int) -> None:
        self.absolute(0xAD, address)

    def store(self, address: int) -> None:
        self.absolute(0x8D, address)

    def zero(self, address: int) -> None:
        self.absolute(0x9C, address)

    def st(self, n: int, value: int) -> None:
        """ST0, ST1, ST2: the VDC's select, low and high byte."""
        self.op(5, (0x03, 0x13, 0x23)[n], value)

    def vdc(self, register: int, value: int) -> None:
        self.st(0, register)
        self.st(1, value & 0xFF)
        self.st(2, value >> 8)

    def delay(self, cycles: int) -> None:
        """Exactly `cycles` (0 or 2 and more). X and Y are lost."""
        if cycles < 0 or cycles == 1:
            raise ValueError(f"cannot wait {cycles} cycles")
        self.cycles += cycles
        whole = 6 * 256 + 6
        while cycles > 1600:
            turns = min(cycles // whole, 255)  # LDY; LDX #0; DEX; BNE; DEY; BNE
            self.code += bytes((0xA0, turns, 0xA2, 0, 0xCA, 0xD0, 0xFD, 0x88, 0xD0, 0xF8))
            cycles -= turns * whole
        if cycles >= 12:
            turns = (cycles - 4) // 6  # LDX; DEX; BNE
            self.code += bytes((0xA2, turns & 0xFF, 0xCA, 0xD0, 0xFD))
            cycles -= 6 * turns
        if cycles % 2:
            self.code.append(0x02)  # SXY, three cycles
            cycles -= 3
        self.code += b"\xea" * (cycles // 2)  # NOP

    def repeat(self, count: int, body) -> None:
        """`body` `count` times (setting up only: not counted)."""
        self.lda(count & 0xFF)
        self.store(0x2010)
        self.lda(count >> 8)
        self.store(0x2011)
        top = 0xE000 + len(self.code)
        body()
        # LDA lo; BNE +3; DEC hi; DEC lo; LDA lo; ORA hi; BEQ +3; JMP top
        self.op(0, 0xAD, 0x10, 0x20, 0xD0, 3, 0xCE, 0x11, 0x20, 0xCE, 0x10, 0x20)
        self.op(0, 0xAD, 0x10, 0x20, 0x0D, 0x11, 0x20, 0xF0, 3, 0x4C, top & 0xFF, top >> 8)

    def card(self) -> bytes:
        if len(self.code) > 0x1F00:
            raise ValueError("the program does not fit its bank")
        bank = bytearray(b"\xea" * 0x2000)
        bank[: len(self.code)] = self.code
        for vector in range(0x1FF6, 0x2000, 2):
            bank[vector : vector + 2] = self.labels["reset"].to_bytes(2, "little")
        return bytes(bank) * 4


#: kind -> (register, CR's low byte, the write, what puts it back each frame)
WRITES = {
    "byr": (8, 0x8C, (1, 0x40), ((1, 0x00), (2, 0x00))),
    "bxr": (7, 0x8C, (1, 0x0C), ((1, 0x00), (2, 0x00))),
    "layers": (5, 0x8C, (1, 0x0C), ((1, 0x8C),)),  # CR: the background off
}


def build(kind: str, hsr: int = 0x0202, hdr: int = 0x041F, clock: int = 5) -> bytes:
    a = Asm()
    a.label("reset")
    a.op(0, 0x78, 0xD4, 0xD8)  # SEI, CSH, CLD
    a.op(0, 0xA9, 0xFF, 0x53, 1, 0xA9, 0xF8, 0x53, 2, 0xA2, 0xFF, 0x9A)  # page 0 I/O, page 1 RAM
    a.lda(7)
    a.store(0x1402)  # no interrupt reaches the CPU
    a.zero(0x0C01)
    for register, value in (
        (0x05, 0), (0x06, 0x40 + 0xE0), (0x07, 0), (0x08, 0), (0x09, 0), (0x0A, hsr), (0x0B, hdr),
        (0x0C, 0x1702), (0x0D, 0x00DF), (0x0E, 0x000C), (0x0F, 0),
    ):  # fmt: skip
        a.vdc(register, value)
    a.lda(4 | {5: 0, 7: 1, 10: 2}[clock])  # bit 2: 263 lines
    a.store(0x0400)
    a.vdc(0, 0)
    a.st(0, 2)
    a.repeat(0x7F00, lambda: (a.st(1, 0), a.st(2, 0)))
    if kind != "flags":  # tile $400: line n in colour n + 1; the first four columns of the map
        a.vdc(0, 0x4000)
        a.st(0, 2)
        for plane in (0, 2):
            for colour in range(1, 9):
                a.st(1, 0xFF * (colour >> plane & 1))
                a.st(2, 0xFF * (colour >> plane + 1 & 1))
        for row in range(32):
            a.vdc(0, row * 32)
            a.st(0, 2)
            for _ in range(4):
                a.st(1, 0x00)
                a.st(2, (row & 15) << 4 | 4)
    a.zero(0x0402)
    a.zero(0x0403)
    a.repeat(512, lambda: (a.zero(0x0404), a.zero(0x0405)))
    for palette in range(16):  # background line n (mod 128) is colour $080 + n
        a.lda(palette * 16 + 1)
        a.store(0x0402)
        a.zero(0x0403)
        for line in range(8):
            a.lda(0x80 + palette * 8 + line)
            a.store(0x0404)
            a.zero(0x0405)
    a.zero(0x0402)
    a.lda(1)
    a.store(0x0403)
    a.lda(OVERSCAN & 0xFF)
    a.store(0x0404)
    a.lda(OVERSCAN >> 8)
    a.store(0x0405)
    a.zero(0x0402)
    a.zero(0x0403)
    a.vdc(5, 0x008C)
    a.zero(0x2000)
    register, _, write, undo = WRITES.get(kind, (5, 0, None, ()))
    a.st(0, register)
    for _ in range(3):  # wait for the blanking flag: LDA $0000; AND #$20; BEQ
        a.load(0)
        a.op(0, 0xAD, 0x00, 0x00, 0x29, 0x20, 0xF0, 0xF9)
    a.label("loop")
    start = a.cycles

    def until(cycle: int) -> None:
        a.delay(start + cycle - a.cycles)

    for port, value in undo:
        a.st(port, value)
    until(3 * LINE)
    a.load(0)  # clear the flags
    until(MARK_AT)
    a.load(0x2000)
    a.op(2, 0x09, 0x01)  # ORA #1: a mark even when the status was 0
    a.store(0x0404)
    until(MARK_AT + 2 * LINE)
    a.zero(0x0404)
    if write is None:
        until(READ_AT)
        a.load(0)
        a.store(0x2000)
    else:
        until(WRITE_AT)
        a.st(*write)
    until(FRAME + 1 - 4)
    loop = a.labels["loop"]
    a.op(4, 0x4C, loop & 0xFF, loop >> 8)
    return a.card()


def access_after_mark(kind: str) -> int:
    """Master clocks from the mark's palette write to the access under test, one iteration."""
    if kind == "flags":  # both are the fifth cycle of their instruction, the mark's 7 cycles in
        return 3 * (READ_AT - (MARK_AT + 7))
    return 3 * (WRITE_AT - 1 - (MARK_AT + 7))  # ST1 reaches the port a cycle earlier


# -- the machines ---------------------------------------------------------------------------------


def nine_bit(rgb):
    import numpy as np

    q = np.rint(np.asarray(rgb, dtype=np.float64) * 7 / 255).astype(np.uint16)
    return (q[..., 1] << 6) | (q[..., 0] << 3) | q[..., 2]


def run_board(card: Path, first: int, last: int, python: str) -> dict:
    """In an interpreter of its own (PyPy, which has no numpy)."""
    out = card.with_suffix(".board.pkl")
    subprocess.run(
        [
            python,
            str(Path(__file__).resolve()),
            "--board",
            str(card),
            str(out),
            str(first),
            str(last),
        ],
        check=True,
    )
    import numpy as np

    return {n: np.array(rows) for n, rows in pickle.loads(out.read_bytes()).items()}


def board_child(card: str, out: str, first: str, last: str) -> None:
    from pcengine_python.board import Board
    from pcengine_python.cards import card_from_path
    from pcengine_python.machine import PC_ENGINE
    from pcengine_python.system import build as build_system

    board = Board(PC_ENGINE, card=card_from_path(Path(card)))
    system = build_system(board)
    frames = {}
    for n in range(1, int(last) + 1):
        system.run_frame()
        if n >= int(first):
            frames[n] = [list(row) for row in board.capture.last_frame.rows]
    Path(out).write_bytes(pickle.dumps(frames))


def run_mesen(card: Path, first: int, last: int) -> dict:
    """mesen2-runner with a Lua script of ours (Mesen2's documented API) that saves pictures."""
    import emu_tools
    from PIL import Image

    runner = emu_tools.require(emu_tools.MESEN2_RUN)
    out = card.with_suffix(".mesen")
    out.mkdir(exist_ok=True)
    lua = out / "shots.lua"
    lua.write_text(
        "local n = 0\n"
        "emu.addEventCallback(function()\n"
        "  n = n + 1\n"
        f"  if n >= {first} and n <= {last} then\n"
        f"    local f = io.open('{out}/s' .. n .. '.png', 'wb')\n"
        "    f:write(emu.takeScreenshot()); f:close()\n"
        "  end\n"
        "end, emu.eventType.endFrame)\n"
    )
    subprocess.run(
        [sys.executable, "-I", str(runner), "--machine", "pce", "--rom", str(card),
         "--out", str(out), "--frames", str(last), "--lua", str(lua)],
        check=True, capture_output=True,
    )  # fmt: skip
    return {
        n: nine_bit(Image.open(out / f"s{n}.png").convert("RGB")) for n in range(first, last + 1)
    }


def run_beetle(card: Path, first: int, last: int) -> dict:
    """Beetle PCE through the libretro interface, as libretro_run.py does, every frame kept."""
    import libretro_run
    import numpy as np
    from m2_refs import BEETLE

    frames = {}
    ran = [0]
    where = str(card.parent).encode()

    @ctypes.CFUNCTYPE(ctypes.c_bool, ctypes.c_uint, ctypes.c_void_p)
    def environment(command, data):
        if command & 0xFFFF in (
            libretro_run.ENV_GET_SYSTEM_DIRECTORY,
            libretro_run.ENV_GET_SAVE_DIRECTORY,
        ):
            ctypes.cast(data, ctypes.POINTER(ctypes.c_char_p))[0] = where
            return True
        if command & 0xFFFF == libretro_run.ENV_SET_PIXEL_FORMAT:
            wanted = ctypes.cast(data, ctypes.POINTER(ctypes.c_int)).contents.value
            return wanted == libretro_run.PF_RGB565
        return False

    @ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_uint, ctypes.c_uint, ctypes.c_size_t)
    def video(data, width, height, pitch):
        ran[0] += 1
        if data and first <= ran[0] <= last:
            raw = np.frombuffer(ctypes.string_at(data, pitch * height), dtype="<u2")
            v = raw.reshape(height, -1)[:, :width].astype(np.float64)
            red, green, blue = v // 2048 * 255 / 31, v // 32 % 64 * 255 / 63, v % 32 * 255 / 31
            frames[ran[0]] = nine_bit(np.stack([red, green, blue], -1))

    size = ctypes.c_size_t
    sample = ctypes.CFUNCTYPE(None, ctypes.c_int16, ctypes.c_int16)(lambda left, right: None)
    batch = ctypes.CFUNCTYPE(size, ctypes.c_void_p, size)(lambda data, count: count)
    poll = ctypes.CFUNCTYPE(None)(lambda: None)
    state = ctypes.CFUNCTYPE(ctypes.c_int16, *[ctypes.c_uint] * 4)(lambda *which: 0)
    core = ctypes.CDLL(str(BEETLE))
    core.retro_set_environment(environment)
    core.retro_set_video_refresh(video)
    core.retro_set_audio_sample(sample)
    core.retro_set_audio_sample_batch(batch)
    core.retro_set_input_poll(poll)
    core.retro_set_input_state(state)
    core.retro_init()
    info = libretro_run.GameInfo(str(card).encode(), None, 0, None)
    if not core.retro_load_game(ctypes.byref(info)):
        raise RuntimeError("Beetle PCE did not load the probe card")
    for _ in range(last):
        core.retro_run()
    return frames


# -- reading the pictures -------------------------------------------------------------------------


def display(picture):
    """(first row, first column) of the display: everything that is not overscan."""
    import numpy as np

    rows, columns = np.nonzero(picture != OVERSCAN)
    return int(rows.min()), int(columns.min())


def mark(picture, left: int):
    """(dots from the display start, value) of the first change of entry 0, right of `left`."""
    import numpy as np

    top, x0 = display(picture)
    for y in range(top + 40, top + 80):
        row = picture[y][x0 + left :]
        changed = np.nonzero((row != 0) & (row < 0x80))[0]
        if len(changed):
            return int(changed[0]) + left, int(row[changed[0]])
    return None


def first_lines(picture, kind: str) -> tuple:
    """What display lines 96 to 105 show in the background's own columns."""
    top, x0 = display(picture)
    out = []
    for line in range(96, 106):
        cells = [int(v) for v in picture[top + line][x0 : x0 + 32]]
        shown = [v & 0x7F for v in cells if 0x80 <= v < 0x100]
        if kind == "byr":
            out.append(shown[0] - line if shown else None)  # 0 = unscrolled
        else:
            out.append(len(shown))  # BXR 12 leaves 20 dots of 32; no background leaves 0
    return tuple(out)


def events(kind: str, frames: dict, divider: int):
    """[(place, frame, before, after)] for each change of the result. The place is in clocks from the
    display start, within a line (-1300 to 64): it does not say which line. The access moves three
    clocks a frame, so the frames between two changes do: they give the clocks between them."""
    seen = []
    places = []
    for n, picture in sorted(frames.items()):
        found = mark(picture, 0 if kind == "flags" else 33)
        if found is None:
            continue
        dots, value = found
        if dots > (0 if kind == "flags" else 33):  # else the change fell in the blanking
            places.append((dots * divider - 3 * n) % 1365)
        # `flags`: the mark shows the read of the iteration before
        seen.append((n - 1, value - 1) if kind == "flags" else (n, first_lines(picture, kind)))
    # The beam's place is 3n + c; a picture rounds it up to a dot, so the least c is the best. The
    # places go round the line: start after the widest gap.
    places.sort()
    gaps = [((places[i] - places[i - 1]) % 1365, places[i]) for i in range(len(places))]
    c = max(gaps)[1] if max(gaps)[0] else places[0]
    out = []
    for (_, before), (n, after) in itertools.pairwise(seen):
        if before != after:
            place = (3 * n + c + access_after_mark(kind) + 1300) % 1365 - 1300
            out.append((place, n, before, after))
    return out


def main() -> int:
    if sys.argv[1:2] == ["--board"]:
        board_child(*sys.argv[2:])
        return 0
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("kind", choices=("flags", *WRITES))
    p.add_argument("out", type=Path)
    p.add_argument("--hsr", type=lambda s: int(s, 0), default=0x0202)
    p.add_argument("--hdr", type=lambda s: int(s, 0), default=0x041F)
    p.add_argument("--clock", type=int, choices=(5, 7, 10), default=5, help="dot clock, MHz")
    p.add_argument("--on", nargs="+", choices=("board", "mesen", "beetle"), default=["board"])
    p.add_argument("--python", default=os.environ.get("PROBE_PYTHON", sys.executable))
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    card = a.out.resolve() / f"probe-{a.kind}-{a.hsr:04x}-{a.hdr:04x}-{a.clock}.pce"
    card.write_bytes(build(a.kind, a.hsr, a.hdr, a.clock))
    last = 960 if a.kind == "flags" else 500  # two lines of phases, or one
    divider = DIVIDER[a.clock]
    end = ((a.hdr & 0x7F) + 1) * 8 * divider - 1365
    print(f"{card.name}: the display before ends at {end} clocks from the display start")
    for machine in a.on:
        if machine == "board":
            frames = run_board(card, 30, last, a.python)
        else:
            frames = (run_mesen if machine == "mesen" else run_beetle)(card, 30, last)
        last_n = None
        for place, n, before, after in events(a.kind, frames, divider):
            gap = "" if last_n is None else f", {3 * (n - last_n)} clocks after the one above"
            last_n = n
            print(
                f"  {machine:6s} {place:6d} clocks = {place / divider:7.1f} dots: "
                f"{before} -> {after}{gap}"
            )
    return 0


if __name__ == "__main__":
    sys.exit(main())
