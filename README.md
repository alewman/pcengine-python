<!-- SPDX-License-Identifier: MIT -->
# pcengine-python

> **Lineage:** huc6280-python (the CPU) → **pcengine-python** → pcengine-rust → pcengine-rust-fast →
> play-pce · supergrafx-python and pcenginecd-python build on it · fixes start in
> pcengine-python and flow down by merges ·
> [family charter](https://github.com/alewman/emulator-lineage/blob/main/docs/charter.md)

[![CI](https://github.com/alewman/pcengine-python/actions/workflows/ci.yml/badge.svg)](https://github.com/alewman/pcengine-python/actions/workflows/ci.yml)

The PC Engine is the 8-bit home console NEC and Hudson Soft released in Japan in 1987, sold in
North America from 1989 as the TurboGrafx-16; its games came on thin cards called HuCards. This
repository is that console written in plain Python as a reference: the memory map, the clocks,
the timer, the interrupts, the colour chip, the card slot and the pads, around three separate
chip cores (CPU, video, sound). Behaviour is defined here: each rule names the document, test
or observation it came from, and the code is written to be read, not to be fast.

**You supply the games.** No game is included or fetched. The console has no built-in firmware,
so one HuCard image is all it needs: a plain, unpacked `.pce` file that you own, given by path.
The collection scripts read a directory you name (an argument, or `NO_INTRO_DIR`).

**Choose this repository** to study the machine, to step a game one bus cycle at a time, or to
check a claim about the hardware against its source. It runs at about a thirtieth of real
speed: to play, or to embed, use [pcengine-rust](https://github.com/alewman/pcengine-rust) or
[pcengine-rust-fast](https://github.com/alewman/pcengine-rust-fast). The SuperGrafx is
[supergrafx-python](https://github.com/alewman/supergrafx-python) and the CD-ROM unit is
[pcenginecd-python](https://github.com/alewman/pcenginecd-python); both plug into this board.

## What works, and what does not

**Works.** The PC Engine and the TurboGrafx-16 (a switch: US cards check a region bit). Plain
HuCards of every size and the three special ones: Street Fighter II' (bank switching), Populous
(battery RAM) and Tennokoe Bank (backup RAM). The 2-button and 6-button pads and the multitap.
Picture, sound and save states. In the last run of a whole collection (2026-11-19), 168 of 179
HuCards drew the same two frames as another emulator, Mesen2; docs/restart.md names the rest.

**Not here.** A window or sound output: this is a library that returns frames and samples.
Real-time speed (measured: 0.03 to 0.04 of it). The SuperGrafx and the CD-ROM unit (above).
The mouse and other rare peripherals. A PAL machine: none was made.

**Not known.** Nothing here was run on, or measured from, a real console. The one check with
hardware behind it is Chris Covell's CPU timing test, which comes with photographs of a real
PC Engine; this board draws its marks 0.2 to 5.8 dots from the photographed ones, not within
the one CPU cycle (0.75 dot) the goal asked for. Everything else is judged against manuals and
other emulators, which can show a disagreement but not which side is right: where in a line
the raster interrupt fires, when a mid-frame scroll write takes effect, every sound level
([docs/restart.md](docs/restart.md) lists each open question and what would settle it).

## A short example

```console
git clone https://github.com/alewman/pcengine-python && cd pcengine-python
python -m pip install -e '.[dev]'
```

```python
import sys
from PIL import Image
from pcengine_python.board import Board
from pcengine_python.cards import card_from_path
from pcengine_python.machine import PC_ENGINE  # TURBOGRAFX_16 for a US card
from pcengine_python.system import build

board = Board(PC_ENGINE, card=card_from_path(sys.argv[1]))  # your .pce file
system = build(board)  # puts the HuC6280 CPU core on the board
for _ in range(60):  # one second of the console's time
    system.run_frame()

frame = board.capture.last_frame  # 242 rows of 9-bit colour values
assert len(frame.rows) == 242
width = max(len(row) for row in frame.rows)  # 341, 455 or 682 dots, set by the game
rgb = board.vce.rgb_table
image = Image.new("RGB", (width, 242))
image.putdata([rgb[v] for row in frame.rows for v in row + row[-1:] * (width - len(row))])
image.save("frame.png")
```

Python 3.11 or newer; the chip cores install with it from GitHub (version 0.2.0, not on PyPI).
Run it as `python example.py your-card.pce`: about half a minute, and it writes `frame.png`.
With no card of your own, `python -I scripts/fetch_references.py --no-repos` fetches Chris
Covell's freely downloadable timing test to `tests/test_roms/CPU_Test/CPU_Test_10.pce`. Pads,
sound and save states are shown in [docs/start-here.md](docs/start-here.md).

## How it is tested, and what each test proves

Each test is named with where its expected answers came from. Mesen2, Beetle PCE, Mednafen and
MAME are other emulators, run as programs without reading their source (tagged OBSERVED).

| Test | Its answers came from | Passing shows | It cannot show |
| --- | --- | --- | --- |
| Covell's CPU timing test (TEST ROM) | photographs of a real PC Engine running it | instruction timing draws the marks vertical, 0.2 to 5.8 dots from the photographs | agreement within a cycle; anything about sprites or sound |
| Picture check, 18 games at frames 300 and 600 | Mesen2 and Beetle PCE | 18 of 18 identical to both at the 9-bit colour value (one differs from Mesen2 alone at 600) | that either emulator matches the console; anything after frame 600 |
| Collection run, 179 HuCards, same two frames | Mesen2 | 168 identical, 11 different, 2 of them (Pac-Land, Barbarian) identical before the rewrite | the same; cards outside that collection |
| Instruction by instruction beside Mednafen, six games | Mednafen 1.32.1 | agreement for 187 to 144,983 instructions; each stop is an interrupt a few clocks apart | which side is right; this check does not pass |
| Sound generator beside two emulators' chips, five games | MAME and Mednafen | the same output step for step, with switches set to each one's rules | the real chip's levels: no recording exists |
| Save states, 18 games | this board, uninterrupted | a saved and loaded run continues identically on every bus cycle | anything about the hardware |
| 221 unit tests | the documents cited in the code | the code does what the documents say | that the documents were read correctly |

The first four rows were last run on 2026-11-19, when the video timing was rewritten; behaviour
has not changed since (two chips moved out into their own cores, each move shown to change no
output). The sound row is from 2026-12-08, the save-state row from 2026-11-12 (before the
rewrite), the unit tests from `67d6204` (2026-12-22, CPython 3.14). No faults were put into
this code on purpose, so these checks have not been shown able to fail. CI runs the unit
tests. [docs/status.md](docs/status.md) has every command, count, commit and date.

```console
python -m pytest -q                                 # the unit tests: 15 to 30 s
python -I scripts/fetch_references.py --no-repos    # the documents and Covell's test card
python -m pytest -q -m slow tests/test_covell.py    # the timing test's marks: about 50 s
python -I scripts/m5_sweep.py LIB SCRATCH OUT.jsonl # the collection: hours; docs/scripts.md
```

## Where it sits in the family

This is one of a family of emulators that keeps three versions of each part. The Python one
(this) is the specification, where hardware behaviour is defined and corrected; the Rust one,
pcengine-rust, transcribes it line by line and must match it on every bus cycle; the fast one,
pcengine-rust-fast, makes that faster without changing a cycle. A bug found in a Rust version
is reported here, fixed here, and carried down by merges. It is built on separate cores, each
with its own versions, each depended on at a fixed commit (a pin):
[huc6280-python](https://github.com/alewman/huc6280-python) (the CPU, `03d1247`),
[huc6270-python](https://github.com/alewman/huc6270-python) (the video chip, `a7170c4`) and
[huc6280-psg-python](https://github.com/alewman/huc6280-psg-python) (sound, `9e75523`).
supergrafx-python and pcenginecd-python depend on this board at `b1e02a0`; pcengine-rust
follows it at `4fd534c`. A browser player, play-pce, runs the fast version.

## More to read

- [docs/start-here.md](docs/start-here.md): the machines as a table, the clocks, the modules;
  [memory-map.md](docs/memory-map.md), [vce.md](docs/vce.md), [cartridge.md](docs/cartridge.md)
  and [sockets.md](docs/sockets.md): the hardware, part by part.
- [docs/status.md](docs/status.md), [validation.md](docs/validation.md),
  [restart.md](docs/restart.md): the counts, the sources by trust, what stays open.
- [docs/scripts.md](docs/scripts.md) (each script, what is fetched) and
  [docs/README.md](docs/README.md) (the index of everything else, the build records included).

## Licence and credits

MIT; see [LICENSE](LICENSE). No game, System Card or other firmware is committed or fetched,
and no third-party file is committed: documents and Covell's test are fetched by script.

The behaviour comes from Hudson's HuC6270, HuC6260 and HuC6280 manuals, Charles MacDonald's
`pcetech.txt` and `sgxtech.txt` (his tests on a TurboGrafx-16 and a SuperGrafx), the PCEdev
wiki, and MAME's BSD-3-Clause PC Engine device files (copyright Wilbert Pol, Bryan McPhail,
Fabio Priuli and Charles MacDonald), read as descriptions with nothing transcribed; their
notice is in [NOTICE.md](NOTICE.md). The checks are Chris Covell's PC-Engine CPU Timing Test
and its photographs, and Mesen2, Beetle PCE, Mednafen, Geargrafx and MAME run as closed boxes.
Nothing is copied or transcribed from GPL or LGPL code: the parts that once followed such code
were withdrawn unread and rewritten on 2026-11-19. One remark that rested on furrtek's work was
set aside out of respect for that author's wishes about AI use: [provenance](docs/provenance.md).
