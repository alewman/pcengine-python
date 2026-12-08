<!-- SPDX-License-Identifier: MIT -->
# Status

Every rung, its command, its count, and the commit and date it was measured (charter
methodology, "Documents"). Tier: `x-python`, the reference PC Engine / TurboGrafx-16 board,
on huc6280-python. The numbers are taken from the records as they stand
([restart.md](restart.md) for everything run after the clean rewrite of 2026-11-19, the
milestone records for the rest); this file re-measures nothing except the quick suite (the
"today" row).

**The commits.** The history before `b8f9e05` was removed on 2026-11-21 (see restart.md and
provenance.md), so the commits the records name (`5827480`, `03ac699`) are on no branch now.
`b8f9e05` committed the tree of the clean rewrite as one commit, and `git diff b8f9e05 HEAD -- src`
is empty: every row below "the clean rewrite" describes the code main has today. The referees
(Mesen2, Beetle PCE, Mednafen, MAME) are emulators run as closed boxes, tier 5 detectors; the only
hardware judge is Covell's photographed CPU timing test. Nothing here ran on a real console.

## Rungs

| Rung | Command | Count | Commit, date |
| --- | --- | --- | --- |
| Quick suite, today | `pytest -q` (no `EMU_TOOLS_GPL` needed since `1703b95`) | 258 passed, 2 deselected with Covell's test fetched (257 passed, 1 skipped without it); CPython 3.14.4, the repository's `.venv` (core installed at `6ce348e`, the tree main pins as `03d1247`); PyPy 7.3 (3.11): 257 passed, 2 skipped (numpy absent, Covell absent) | `7b17f76` (socket 5's `next_due`), 2026-12-04 |
| M1. Covell's CPU timing test against its photographs (TEST ROM, the only hardware judge) | `python -I scripts/covell_calibrate.py`; `pytest tests/test_covell.py` | a documented provisional: splits vertical in every group; residuals within 0.2 to 5.8 dots at the default `vblank_dots=-16` (best fit -18: worst 3.0 RAM, 2.6 ROM), not within the one cycle the exit asked for | the clean rewrite (`5827480`), 2026-11-19 |
| M2/M3. Picture gate, 18 titles at frames 300 and 600 against Mesen2 and Beetle PCE (OBSERVED, emulator tier) | `scripts/m5_sweep.py --names` | 18 of 18 identical to both referees at both frames (After Burner II's known Mesen2-only difference at 600 unchanged) | the clean rewrite, 2026-11-19 (`tests/detectors/m5-sweep-smoke-clean-2026-11-19.txt`) |
| M4. PSG against MAME's and Mednafen's chips, five games (emulator tier) | `pytest tests/test_psg_referees.py` (referees from `$EMU_TOOLS_GPL`) | step for step with each referee's own switches | not re-measured since 2026-11-12 (m4-record.md) |
| M5. Library sweep, 179 HuCards at frames 300 and 600 against Mesen2 | `scripts/m5_sweep.py LIB SCRATCH OUT.jsonl --cards 6 --jobs 1 --refs-cache DIR` | 168 identical, 11 different (169 identical to Beetle at both frames); two regressions against the withdrawn code's 170, open: Barbarian (Atari ST) at 600, Pac-Land (USA) | the clean rewrite (`5827480`), 2026-11-19 (`tests/detectors/m5-sweep-full-clean-2026-11-19.txt`); `03ac699`'s crop changes no line on any of the 179 cards (checked, sweep not rerun) |
| M5. Lockstep with Mednafen 1.32.1, 2,000,000 instructions per game, `--check-reads` | `scripts/lockstep.py` | first difference after 187 (After Burner II, the SAT hold) to 144,983 (R-Type I) instructions; six games, each stop named in restart.md | the clean rewrite, 2026-11-19 |
| Timer window C25, Battle Royale against Mesen2 and Beetle | restart.md, "The timer window" | every window from 1 to 60 master clocks gives the same picture; 0 gives the stuck poll; 3 kept (HYPOTHESIS from the manual) | the clean rewrite, 2026-11-19 |
| Save states, the 18 gate titles, 60 frames after a save at frame 300 (PyPy) | start-here.md, "Save states" | 18 of 18 equal | not re-measured since 2026-11-12 (before the clean rewrite) |
| Socket 5, `PortDevice.next_due` (2026-12-04): a device honoured or caught up every cycle, the same lines, reads and accesses | `pytest tests/test_sockets.py -k next_due` | 3 passed (the fakes' runs equal; a one-cycle-late board fails the first) | `7b17f76`, 2026-12-04 |
| The HuC6270 moved to its own core (huc6270-python `bd8ac38`, 2026-12-07): behaviour unchanged | `pytest -q` before (`96f132e`) and after; the reference traces of pcengine-rust's lockstep regenerated from this commit and compared byte for byte with `4fd534c`'s | quick suite 258 passed before, 241 + 18 moved to the core (its `tests/test_port.py`) + 1 new (an old state still loads) after, CPython 3.14.4; PyPy 7.3.23: 257 before, 240 + 18 + 1 after; supergrafx-python 44 and pcenginecd-python 106 (+1 chd-python not installed) / PyPy 107, the same on both bases; pcengine-rust's lockstep traces of all 277 cases made again from `2ce9079`: byte-identical to `4fd534c`'s (pcengine-rust docs/status.md, 2026-12-07) | `2ce9079`, 2026-12-07 |
| The PSG moved to its own core (huc6280-psg-python `9e75523`, 2026-12-08): behaviour unchanged | `pytest -q` before (`b1e02a0`) and after; `EMU_TOOLS_GPL=... pytest -q -m slow tests/test_psg_referees.py` before and after; the moved `chip.py` compared with the old one as Python syntax trees, docstrings aside | quick suite 241 passed before, 221 after (21 moved to the core's `tests/test_psg.py`, the boundary case for `psg/` gone, a boundary test for the core and an old-state test new), CPython 3.14; PyPy: 240 before, 220 after (2 skipped, numpy and Covell, as before); **the referee comparison against MAME's and Mednafen's chips: passed before and after**; the syntax trees identical; supergrafx-python 44 and pcenginecd-python 106 (+1 chd-python not installed) / PyPy 107, the same on this tree and on `b1e02a0`'s | the PSG-move commit, 2026-12-08 |
| Downstream: supergrafx-python, pcenginecd-python, pcengine-rust | their own docs/status.md | | |
