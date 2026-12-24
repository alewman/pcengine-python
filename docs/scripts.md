<!-- SPDX-License-Identifier: MIT -->
# Scripts, and what is fetched

> Moved whole from the README on 2026-12-22, when the README was shortened (its text of
> 2026-12-08), and corrected where marked "(corrected 2026-12-22)".

## What is fetched

Nothing third-party is committed; ROMs, CD images and the System Card are bring-your-own.
`scripts/fetch_references.py` rebuilds `reference/` and `tests/test_roms/` from
`scripts/pinned_files.json` (12 files by SHA-256: MacDonald's `pcetech.txt` and `sgxtech.txt`,
Covell's CPU test and its page, eight PCEdev wiki pages) and `scripts/pinned_repos.json` (14
entries at full commit SHAs, 13 of them fetched, sparse where large: MAME 0.285's PC Engine sources,
Mednafen via pce-devel, ares, the `docs/` of the TurboGrafx16 MiSTer repository (Hudson's manuals),
pce-devel's research repos, HuC, ...; the 240p Test Suite pin is withdrawn since 2026-12-03, GPL
source). (Corrected 2026-12-22: the README said 17 repositories and listed Beetle PCE, Geargrafx,
Mesen2 and the MiSTer core; those four closed-box sources left the list on 2026-11-24, commit
`3b6462e`, see [provenance.md](provenance.md). The Mednafen tree is still fetched, unopened,
because the sound referee is compiled from it: provenance.md, "Closed-box sources removed".)

```sh
python -I scripts/fetch_references.py            # everything missing (~100 MB before building the cores)
python -I scripts/fetch_references.py --no-repos # the 12 files only: the documents and Covell's test
python -I scripts/fetch_references.py --verify   # check what is present
```

It needs `git` and `curl`. The wiki pages are live: a changed page is reported and kept.

## Scripts

| Script | What |
| --- | --- |
| `scripts/fetch_references.py` | the pinned references |
| `scripts/count_carts.py` | the census: HuCards by MAME software list (CRC), CDs by hash then title |
| `scripts/mame_trace.py` | MAME 0.285 per-instruction HuC6280 trace for `pce`, `tg16`, `sgx` ([mame-oracle.md](mame-oracle.md)) |
| Mesen2 (a GPL tool outside the repository since 2026-11-21: mesen2-runner 0.2.0 at `$EMU_TOOLS_GPL/tools/mesen2/run.py`, machine `pce`) | a card on Mesen2's `MesenCore.so` headless, frame to PNG, run as a separate program (`scripts/emu_tools.py` finds it; `MESEN_CORE` may name the library); its pictures are OBSERVED (Mesen2 b9fa69d via mesen2-runner 0.2.0) |
| `scripts/libretro_run.py` | a card or CD on a libretro core (Beetle PCE, Geargrafx) through a ctypes host |
| `scripts/detectors_compare.py` | MAME, Mesen2 and Beetle PCE against each other on a card list |
| `scripts/m2_ours.py`, `m2_refs.py`, `m2_compare.py` | a card's frame on this board, on Mesen2 and Beetle PCE, and their comparison at the 9-bit palette value (the picture gate) |
| `scripts/raster_probe.py` | a probe card of our own that times the raster flag, the blanking flag and the scroll's taking within the line, on this board, Mesen2 and Beetle PCE ([raster-line.md](raster-line.md)) |
| `scripts/vram_dma_probe.py` | a probe card of our own that starts a VRAM-to-VRAM transfer at places spread over five lines and times its end flag or the CPU held behind it, on this board, Mesen2 and Beetle PCE ([vram-dma.md](vram-dma.md)) |
| `scripts/m5_sweep.py`, `m5_summary.py` | the library sweep against Mesen2 and Beetle PCE, and its counts |
| `scripts/lockstep.py`, `mame_lockstep.py`, `mednafen_record.py` | instruction-by-instruction lockstep against Mednafen and MAME |
| `scripts/covell_calibrate.py`, `covell_photo_splits.py` | Covell's CPU timing test against his photographs |
| `scripts/psg_record.py`, `psg_compare.py`, `psg_referees/` | PSG register streams against MAME's and Mednafen's chips |
| `scripts/frame_png.py`, `pixelpath_bench.py` | a saved frame as a PNG; the cost of the pixel socket |
| `scripts/provenance_check.py` | looks for code copied or transcribed from the reference trees (GPL and LGPL emulators): [provenance.md](provenance.md) |
| `scripts/presses.py` | scripted pad input (`run@400+10`) in one spelling for the board, Mesen2 and Beetle PCE: `--press` on the picture scripts |
| `scripts/state_roundtrip.py` | save states proven complete: a saved and loaded run against the run that was not interrupted, bus cycle for bus cycle ([start-here.md](start-here.md) "Save states") |

Scripts need Python >= 3.11, Pillow for pictures, and the system's `mame`, `7z` and (for CDs) `chdman`.
Run any Python that reads `reference/` with `python -I`.

## Floors and rules

Python **>= 3.11** (the newest PyPy supports); ruff `py311`. Modern over compatibility. Reference boards
are correct, not fast. Never copy a chip file between repositories. ROMs, CHDs, BIOS: never committed.
Machine paths in the dated records are the author's machine: read
them as "your checkout" and "your ROM directory".
