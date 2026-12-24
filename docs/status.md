<!-- SPDX-License-Identifier: MIT -->
# Status

Every check with its command, its count, and the commit and date it was measured. This is the
Python version of the PC Engine / TurboGrafx-16 board, the specification its Rust versions are
transcribed from. Brought up to date on 2026-12-22 at `67d6204`: the rows marked 2026-12-22 were
run that day; every other number is quoted from the record named beside it and was not rerun.

**What the judges are.** Mesen2, Beetle PCE, Mednafen and MAME are other emulators, run as closed
boxes: they can show a disagreement, not which side is right (the family's tag is OBSERVED). The
only check with hardware behind it is Covell's photographed CPU timing test (TEST ROM). Nothing
here ran on a real console.

**The commits.** The history before `b8f9e05` was removed on 2026-11-21 (see restart.md and
provenance.md), so the commits the records name (`5827480`, `03ac699`) are on no branch.
`b8f9e05` committed the tree of the clean rewrite as one commit. Since then `src/` has changed
in three ways, each with its own row below: socket 5's `next_due` (`7b17f76`, an addition that
changes nothing unless a device uses it), the video chip's move to huc6270-python (`2ce9079`) and
the sound generator's move to huc6280-psg-python (`9914ccb`). (Corrected 2026-12-22: this file
said `git diff b8f9e05 HEAD -- src` is empty; that was true until `7b17f76`, and at `67d6204` the
diff is 23 files, nearly all of it the two moves.) The rows from 2026-11-19 therefore describe
the behaviour main has, by way of the two "behaviour unchanged" rows, not by an empty diff.

## Checks

**2026-12-23: the raster compare and the scroll moved within the line** (huc6270-python `ee7c482`,
[raster-line.md](raster-line.md)), **then the vertical blanking flag** (`adadbe0`). They are the first
changes of behaviour since the rewrite of 2026-11-19. **Then the CPU's wait while sprites are fetched**
(`49ea495`, [sprite-fetch.md](sprite-fetch.md)), the first four rows. The ten rows after them are on code
with the first two changes and without the wait; every row below those is from before all three.

| Check | Command | Count | Commit, date |
| --- | --- | --- | --- |
| Unit tests, with the CPU's wait while sprites are fetched (huc6270-python `49ea495`) | `pytest -q`, Covell's test present | 225 passed, 2 deselected (CPython 3.14.4); 224 passed, 2 skipped, 1 deselected (PyPy 7.3.20). Worktrees side by side, not GitHub pins | `a7d14f9`, 2026-12-23 |
| Covell's CPU timing test (TEST ROM), the same | `pytest -q -m slow tests/test_covell.py`; `scripts/covell_calibrate.py`, both modes, with the rule and without | 1 passed; all 14 residuals the same with and without the rule | the same |
| Pictures of 24 cards, frames 1 to 600, no input, the same | a scratch script: every frame, the clock of its end and the count of waits, against the run that [sprite-fetch.md](sprite-fetch.md) describes (the rule at huc6270-python `1d10266`, this board before the join) | 24 of 24 the same: neither the join nor the review's change to the rule moves any of them | the same |
| Save states of the 18 titles, the same (PyPy) | `scripts/state_roundtrip.py`, as in the row further down | 18 of 18 equal, on a fresh system and on one that had run | `a7d14f9`, 2026-12-23 |
| Unit tests, with the blanking flag's new place and save states version 2 (huc6270-python `adadbe0`, huc6280-python `1fcc0ed`) | `pytest -q`, Covell's test present | 224 passed, 2 deselected (CPython 3.14.4); 223 passed, 2 skipped, 1 deselected (PyPy 7.3.20: numpy absent). Worktrees side by side, not GitHub pins: the pins are not pushed | `ee88b40`, 2026-12-23 |
| supergrafx-python (`745c968`, unchanged) on this board and the two new cores | its `pytest -q`; its five library cards, no input, frames 300 and 600, by the judge of `scripts/m5_sweep.py`; its `scripts/sgx_state.py` on the same five | 44 passed on CPython and PyPy; 10 of 10 pictures as in the sweep of 2026-12-22 (Granzort's row 0 differs from Mesen2 only, as before); 5 of 5 save states equal | `f01fd95`, 2026-12-23 (the PyPy suite again on `ee88b40`) |
| pcenginecd-python (`19a604e`, unchanged) on the same | its `pytest -q`, `pytest -q -m slow`, and `scripts/cd_boot.py`, 1,000 frames with RUN at 450, against its present pins: Insanity, and Ryuuko no Ken with the Arcade Card | PyPy 107 passed; CPython 106 and one failure, chd-python not installed there, as before; slow 3 passed; 12 of 12 pictures the same, the same drive commands 54 to 81 clocks later | `f01fd95`, 2026-12-23 (the PyPy suite again on `ee88b40`) |
| Covell's CPU timing test (TEST ROM) | `pytest -q -m slow tests/test_covell.py`; `scripts/covell_calibrate.py`, both modes | 1 passed; all 14 residuals as in restart.md | `834e46b`, 2026-12-23 |
| Pictures at frames 300 and 600 with the blanking flag's new place, 83 images | the judge of `scripts/m5_sweep.py` | no image that agreed with the detectors moved (49, and the raster list's 10); 8 of the 24 others did, one of them nearer to both: raster-line.md | `834e46b`, 2026-12-23 |
| Looking for copied code | `scripts/provenance_check.py` on this repository, huc6270-python and huc6280-python, against `reference/src` | 97 pairs of files with a hit, before this day's work and after it, the same counts in each pair: nothing new. The 97 were not read again | `834e46b`, 2026-12-23 |
| Unit tests, `ee7c482` (the four rows from here are the raster rule alone) | `pytest -q`, Covell's test present | 221 passed, 2 deselected (CPython 3.14.4); 220 passed, 2 skipped, 1 deselected (PyPy 7.3.20: numpy absent). Run in a worktree beside huc6270-python's, not from GitHub pins: the new pin is not pushed | the raster-line commit, 2026-12-23 |
| Covell's CPU timing test (TEST ROM) | `pytest -q -m slow tests/test_covell.py`; `scripts/covell_calibrate.py`, RAM mode, `--vblank-dots` -8 and -16 | 1 passed; all 14 residuals as in restart.md | the same |
| Pictures at frames 300 and 600 against Mesen2 and Beetle PCE (OBSERVED), 161 images | the judge of `scripts/m5_sweep.py` | every image that differed in the sweep, 110 random ones that did not, the 30-title smoke list, five SuperGrafx cards: 9 pictures changed, all from different to the same as both; 313 unchanged pixel for pixel | the same |
| Where the VDC does things in the line (OBSERVED) | `scripts/raster_probe.py flags OUTDIR --on board mesen beetle`, and `byr`, `bxr`, `layers` | the table in raster-line.md | the same |
| Save states across a raster split | `scripts/state_roundtrip.py --at 290 --to 330` on Power League II (PyPy) | equal (a state from before the change loaded too, Pac-Land; it is refused since version 2) | the same |
| Unit tests | `python -m pytest -q` in a clean virtual environment made from this commit (cores from their GitHub pins) | 220 passed, 1 skipped, 2 deselected before the fetch; 221 passed, 2 deselected with Covell's test fetched (`fetch_references.py --no-repos`); CPython 3.14.4. PyPy not rerun: 220 passed, 2 skipped at the PSG-move commit, 2026-12-08 (row below) | `67d6204`, 2026-12-22 |
| Covell's CPU timing test, the slow test | `python -m pytest -q -m slow tests/test_covell.py` | 1 passed in 47 s, CPython 3.14.4 (the marks are vertical in every group) | `67d6204`, 2026-12-22 |
| The README's example | extracted from the README and run on Covell's test card | runs, asserts hold, writes a 341 x 242 picture; 60 frames in 22 s of CPU time, 26 s elapsed (0.04 of real time, CPython 3.14.4, a shared Linux machine) | `67d6204`, 2026-12-22 |
| Unit tests as they stood on 2026-12-04, before the two chips moved out (the counts fell as their tests moved with them: rows below) | `pytest -q` (no `EMU_TOOLS_GPL` needed since `1703b95`) | 258 passed, 2 deselected with Covell's test fetched (257 passed, 1 skipped without it); CPython 3.14.4, the repository's `.venv` (core installed at `6ce348e`, the tree main pins as `03d1247`); PyPy 7.3 (3.11): 257 passed, 2 skipped (numpy absent, Covell absent) | `7b17f76` (socket 5's `next_due`), 2026-12-04 |
| M1. Covell's CPU timing test against its photographs (TEST ROM, the only hardware judge) | `python -I scripts/covell_calibrate.py`; `pytest tests/test_covell.py` | a documented provisional: splits vertical in every group; residuals within 0.2 to 5.8 dots at the default `vblank_dots=-16` (best fit -18: worst 3.0 RAM, 2.6 ROM), not within the one cycle the exit asked for | the clean rewrite (`5827480`), 2026-11-19 |
| M2/M3. Picture gate, 18 titles at frames 300 and 600 against Mesen2 and Beetle PCE (OBSERVED, emulator tier) | `scripts/m5_sweep.py --names` | 18 of 18 identical to both referees at both frames (After Burner II's known Mesen2-only difference at 600 unchanged) | the clean rewrite, 2026-11-19 (`tests/detectors/m5-sweep-smoke-clean-2026-11-19.txt`) |
| M4. PSG against MAME's and Mednafen's chips, five games (emulator tier) | `pytest tests/test_psg_referees.py` (referees from `$EMU_TOOLS_GPL`) | step for step with each referee's own switches | 2026-11-12 (m4-record.md); run again before and after the PSG's move on 2026-12-08 and passed both times (the PSG row below; corrected 2026-12-22, this cell said "not re-measured since 2026-11-12") |
| M5. Library sweep, 179 HuCards at frames 300 and 600 against Mesen2 | `scripts/m5_sweep.py LIB SCRATCH OUT.jsonl --cards 6 --jobs 1 --refs-cache DIR` | 168 identical, 11 different (169 identical to Beetle at both frames); two regressions against the withdrawn code's 170, open: Barbarian (Atari ST) at 600, Pac-Land (USA) | the clean rewrite (`5827480`), 2026-11-19 (`tests/detectors/m5-sweep-full-clean-2026-11-19.txt`); `03ac699`'s crop changes no line on any of the 179 cards (checked, sweep not rerun) |
| M5. Lockstep with Mednafen 1.32.1, 2,000,000 instructions per game, `--check-reads` | `scripts/lockstep.py` with the flags its help names under "Mednafen's places" | R-Type I the same for all 2,000,000 (raster shift -23); the others differ first after 187 (After Burner II, the SAT hold), 107,737 (Gradius), 142,068 (Bonk's Adventure), 343,164 (Bomberman '94) and 830,985 (Final Soldier) instructions, each stop named in restart.md. Without the new flags the stops are those of 2026-11-19 | `f01fd95`'s board, 2026-12-23 |
| Timer window C25, Battle Royale against Mesen2 and Beetle | restart.md, "The timer window" | every window from 1 to 60 master clocks gives the same picture; 0 gives the stuck poll; 3 kept (HYPOTHESIS from the manual) | the clean rewrite, 2026-11-19 |
| Save states, the 18 gate titles, 60 frames after a save at frame 300 (PyPy) | start-here.md, "Save states" | 18 of 18 equal, on a fresh system and on one that had run, RUN pressed before and after the save (`scripts/state_roundtrip.py --at 300 --to 360 --press run@290+20 --press run@330+10`) | `834e46b`, 2026-12-23 (and 2026-11-12, before the clean rewrite) |
| Socket 5, `PortDevice.next_due` (2026-12-04): a device honoured or caught up every cycle, the same lines, reads and accesses | `pytest tests/test_sockets.py -k next_due` | 3 passed (the fakes' runs equal; a one-cycle-late board fails the first) | `7b17f76`, 2026-12-04 |
| The HuC6270 moved to its own core (huc6270-python `bd8ac38`, 2026-12-07): behaviour unchanged | `pytest -q` before (`96f132e`) and after; the reference traces of pcengine-rust's lockstep regenerated from this commit and compared byte for byte with `4fd534c`'s | quick suite 258 passed before, 241 + 18 moved to the core (its `tests/test_port.py`) + 1 new (an old state still loads) after, CPython 3.14.4; PyPy 7.3.23: 257 before, 240 + 18 + 1 after; supergrafx-python 44 and pcenginecd-python 106 (+1 chd-python not installed) / PyPy 107, the same on both bases; pcengine-rust's lockstep traces of all 277 cases made again from `2ce9079`: byte-identical to `4fd534c`'s (pcengine-rust docs/status.md, 2026-12-07) | `2ce9079`, 2026-12-07 |
| The PSG moved to its own core (huc6280-psg-python `9e75523`, 2026-12-08): behaviour unchanged | `pytest -q` before (`b1e02a0`) and after; `EMU_TOOLS_GPL=... pytest -q -m slow tests/test_psg_referees.py` before and after; the moved `chip.py` compared with the old one as Python syntax trees, docstrings aside | quick suite 241 passed before, 221 after (21 moved to the core's `tests/test_psg.py`, the boundary case for `psg/` gone, a boundary test for the core and an old-state test new), CPython 3.14; PyPy: 240 before, 220 after (2 skipped, numpy and Covell, as before); **the referee comparison against MAME's and Mednafen's chips: passed before and after**; the syntax trees identical; supergrafx-python 44 and pcenginecd-python 106 (+1 chd-python not installed) / PyPy 107, the same on this tree and on `b1e02a0`'s | the PSG-move commit, 2026-12-08 |
| Downstream: supergrafx-python, pcenginecd-python, pcengine-rust | their own docs/status.md | | |

(The paragraphs below and "Not rerun" speak of the code before the raster rule of 2026-12-23. With
it, the collection was rerun in part, 161 images, and the save states of the 18 titles whole; the
Mednafen comparison and the timer window were not.)

The last run of the whole HuCard collection is the "M5. Library sweep" row: 168 of 179 identical
to Mesen2 at frames 300 and 600, 2026-11-19. On 2026-12-23 a wider run took 479 images to 18,000
frames on the Rust versions, and compared the 300 new ones with both detectors at 300 and 600:
[compatibility.md](compatibility.md).

## Not rerun, and why that is safe (or not)

- **The picture check, the collection run, the Mednafen comparison, Covell's fit and the timer
  window** are from 2026-11-19. The code they ran differs from main only by the three changes
  named under "The commits"; the two moves were each checked for unchanged behaviour (their rows:
  unit tests before and after, the sound comparison before and after, and for the video chip all
  277 of pcengine-rust's reference traces byte-identical). That is evidence of no change, not a
  rerun.
- **Save states on the 18 titles** were rerun on 2026-12-23, on `834e46b`: 18 of 18 equal.
- **No faults have been put into this repository on purpose** to show its checks can fail. Its
  Rust transcription does that for the transcription (pcengine-rust, docs/seeded-faults.md); that
  says nothing about these checks.

## Upstream and downstream

| What | Commit | Read from |
| --- | --- | --- |
| huc6280-python, the CPU | `1fcc0ed` (2026-12-23; `03d1247` before) | `pyproject.toml` |
| huc6270-python, the video chip (HuC6270) | `49ea495` (2026-12-23, its branch `sprite-fetch-2026-12-23`; `ee7c482`, then `adadbe0`, earlier that day; `a7170c4` before) | `pyproject.toml` |
| huc6280-psg-python, the sound generator | `9e75523` | `pyproject.toml` |
| supergrafx-python depends on this board at | `b1e02a0` | its `pyproject.toml` |
| pcenginecd-python depends on this board at | `b1e02a0` | its `pyproject.toml` |
| pcengine-rust follows this board at | `4fd534c` | its `scripts/fetch_pcenginepython.sh` |

**Waiting to travel.** pcengine-rust follows `4fd534c`. Since then: `2ce9079` (the video chip's
move; pcengine-rust made the same move at its `2dc5e94` and checked this commit's traces, but has
not repinned), `b1e02a0` (huc6270-python `a7170c4`, the `vram_words` option, default unchanged)
and `9914ccb` (the sound generator's move, not yet made in the Rust versions). The add-ons pin
`b1e02a0`, one behaviour-neutral step behind `9914ccb`. (That is main's state. On unmerged branches,
2026-12-23: pcengine-rust and -fast follow `9556c49`, branch `carry-pce-line`; the wait of `49ea495` is in
no Rust version yet.)

**Not pushed** (2026-12-23). GitHub's main is `9914ccb`. Nothing after it is there: local main, the
branches below, and the two pins this commit names, huc6270-python `49ea495` and huc6280-python
`1fcc0ed`. Until those two are pushed, an install by the pins fails, and the cores come from sibling
clones.

## Branches

`main`; `raster-2026-12-23`, `line-2026-12-23` and `sprite-fetch-2026-12-23`, all three contained in
`pce-joined-2026-12-23`, which is the one to merge; `vram-dma-2026-12-23` (a study, not in it as a whole).
`docs-2026-12-22`, `author-respect` and `next-due` are local branches whose work is on main.

## Owed

- The rewrite's remaining regression, Barbarian (Atari ST) at frame 600, is gone on branch
  `pce-joined-2026-12-23`: the CPU now waits while the video chip fetches sprites
  ([sprite-fetch.md](sprite-fetch.md)). Owed for it: a run of the whole library, which waits for the
  Rust versions, and those.
- A CPU that waits for a VRAM-to-VRAM transfer is held through a whole display here, and on neither
  emulator ([vram-dma.md](vram-dma.md)). No code yet.
- The raster rule, the blanking rule and the CPU's saved opcode are in pcengine-rust and -fast on
  unmerged branches only (`carry-pce-line`; [raster-line.md](raster-line.md), "What the Rust versions must
  carry").
- **supergrafx-python's and pcenginecd-python's pins** of this board and its cores: to be moved
  after Aubrey has pushed huc6270-python, huc6280-python and this repository, not before (a pin
  names a commit on GitHub). Both add-ons pass on the new code, run side by side (table above).
- No release tag exists: the `v0.2.0` tag went with the history reset of 2026-11-21, and
  CHANGELOG.md and `pyproject.toml` still say 0.2.0. A tag is the owner's call.
- Tests for faults put in on purpose: of 54 tried on 2026-12-23, 17 passed all the tests (a scratch
  trial; two or three of them may be ones that nothing can see).

## Milestones as closed

> Moved whole from the README on 2026-12-22 (its text of 2026-12-08). It is history: where a
> number differs from the table above, the table is right. Two differ: M1's "0.6 to 6.6 dots" is
> the fit before the rewrite (0.2 to 5.8 at the default since, restart.md), and "250 tests" is
> 221 since two chips took their tests with them.

Public at https://github.com/alewman/pcengine-python since 2026-11-05 (published by Claude Sonnet 5.5
for alewman; no ROMs, System Card or other BIOS are included, bring your own).

A readable, pure-Python emulator of the **PC Engine / TurboGrafx-16**, built as a board on the
family's CPU core, [huc6280-python](https://github.com/alewman/huc6280-python) (pinned by commit,
nothing copied). The core owns the CPU; this repository owns everything around it: the 21-bit
physical decode and the hardware page, the master clock and the VDC/VCE wait states, the timer,
interrupt controller and I/O port, the **HuC6270 VDC**, the **HuC6260 VCE**, the six-channel
wavetable **PSG**, the HuCard slot and its mappers, the pads, save states, and **documented
sockets** for add-on boards.

**Status (2026-11-12, release 0.2.0): built; milestones M1 to M5 are closed.** It is a reference
board: correct first, slower than real time (see [docs/start-here.md](start-here.md)
"Performance"). Every rung with its command, count, commit and date is in
[docs/status.md](status.md). Every fact in [`docs/`](README.md) has its source and tier; nothing here was
run on a real console.

| Milestone | Result | Record |
| --- | --- | --- |
| M1 clocks, timer, interrupts, raster | closed as a **documented provisional**: Covell's CPU timing test (the only hardware-photographed judge) is drawn with its splits within 0.6 to 6.6 dots of the photographs, not within the one cycle the exit asked for | [m1-record](m1-record.md) |
| M2 background, M3 sprites | 18 titles (27 pictures) pixel-identical to Mesen2 and Beetle PCE at the 9-bit palette value | [m2](m2-record.md), [m3](m3-record.md) |
| M4 PSG | reproduces MAME's and Mednafen's chips step for step, each with its own switches, on five games (emulator tier only) | [m4-record](m4-record.md) |
| M5 mappers, library sweep, lockstep | all 179 library HuCards at frames 300 and 600, after the clean rewrite of 2026-11-19: **168 identical** to Mesen2, 11 different (before the rewrite 170 and 9; the two regressions, Barbarian (Atari ST) and Pac-Land, are open); lockstep with Mednafen, 2 million instructions a game, stops between 187 and 144,983 instructions, for named reasons (before the rewrite R-Type held for 20 million) | [restart](restart.md), [m5-record](m5-record.md), [m5-lockstep-record](m5-lockstep-record.md) |
| Save states | a saved and loaded run continues bus cycle for bus cycle on 18 of 18 titles | [start-here](start-here.md) "Save states" |

250 tests on CPython and PyPy; CI runs them on PyPy 3.11.

Downstream: supergrafx-python, pcenginecd-python and pcengine-rust keep their own docs/status.md.
