<!-- SPDX-License-Identifier: MIT -->
# Documents

Public repository: https://github.com/alewman/pcengine-python (since 2026-11-05).

Read in this order. The current counts are in [status.md](status.md); the rewrite of 2026-11-19,
its results and what stays open are in [restart.md](restart.md); the scripts and what is fetched
are in [scripts.md](scripts.md). The milestone records (m1 to m6) and the handoff brief are
history, kept as written: where they differ from status.md and restart.md, those two are right.

| Document | What it holds |
| --- | --- |
| [status.md](status.md) | Every check with its command, count, commit and date; what was not rerun; pins; what is owed |
| [restart.md](restart.md) | The clean rewrite of 2026-11-19: what was replaced and from which sources, every judge before and after, what stays open and what would settle it |
| [scripts.md](scripts.md) | Each script; what `fetch_references.py` fetches |
| [start-here.md](start-here.md) | The machines as data (PC Engine, TG-16, SuperGrafx, CD); the clocks; the module shape; using the board; save states; performance, extrapolated and then measured; floors and rules |
| [memory-map.md](memory-map.md) | The HuC6280's MMU and the 21-bit map, the hardware page, the I/O buffer, the I/O port and pads, interrupts, the timer, clocks; **who owns what** between core and board |
| [sockets.md](sockets.md) | What the Sega socket list teaches; the 12 sockets; CD and SuperGrafx as add-on or mode; what each add-on needs |
| [vdc.md](vdc.md) | The HuC6270: registers, VRAM, BAT, sprites, DMA, burst mode, the display and the memory schedule, what is unknown |
| [sprite-fetch.md](sprite-fetch.md) | How long a CPU access to VRAM waits while the next line's sprites are fetched: the manual, a probe card on two detectors, the rule in the video chip's core, what 24 games do with it |
| [vram-access.md](vram-access.md) | How long a CPU access to VRAM takes: photographs of a console, the rule under trial, what it did to the pictures |
| [vram-dma.md](vram-dma.md) | When a VRAM-to-VRAM transfer runs and how long the CPU waits behind it: the documents, a probe card on two detectors, where this board differs (a study, no code) |
| [raster-line.md](raster-line.md) | Where in the line the raster compare, the scroll and the vertical blanking flag come: measured on two detectors with a probe card, the rule, what games do with it, what the Rust versions must carry |
| [vce.md](vce.md) | The HuC6260: palette, dot clocks, 262/263 lines, palette conflicts, output colours |
| [psg.md](psg.md) | The six-channel PSG: registers, DDA, noise, LFO, mixing; no hardware reference exists |
| [cartridge.md](cartridge.md) | The HuCard connector, mirroring, mappers (SF2, Populous, Tennokoe), the library census |
| [cd.md](cd.md) | CD-ROM², Super CD-ROM², Arcade Card in brief; BIOS handling; what boots here |
| [validation.md](validation.md) | Every oracle by tier with pins and provenance; what ran here; the detector comparison |
| [compatibility.md](compatibility.md) | The library sweep of 2026-12-22: 479 HuCards to 18,000 frames, what came up, what differs from the detectors and why; one row an image in [compatibility.tsv](compatibility.tsv) |
| [mame-oracle.md](mame-oracle.md) | The verified MAME 0.285 recipe, output format, seven traps |
| [handoff-brief.md](handoff-brief.md) | Decisions, the embedding contract for huc6280-python, 8 milestones with judges, U and C lists, the 14 decisions (all taken): the historical plan |
| [provenance.md](provenance.md) | The rule that no GPL or LGPL code is copied or transcribed, the check that looks for it, and the run of 2026-11-12 (one transcription found in the core and removed) |
| [m6-status.md](m6-status.md) | **Milestone 6 status** (the SuperGrafx add-on, `supergrafx-python`): the socket audit result, issue 0001, the five cards, the measured fallback; the record itself is in the add-on repository |
| [m5-record.md](m5-record.md) | **Milestone 5, sweep half**: the 179-card sweep against Mesen2 and Beetle (162 identical, 6 near, 11 different, then two board fixes), causes per card, the 26 unlisted images, the lockstep exit stated honestly, the measured speed (U17), the PyPy gate; U36, C30, C31 |
| [m5-lockstep-record.md](m5-lockstep-record.md) | **Milestone 5, lockstep half**: the board against MAME and Mednafen instruction by instruction; the Covell ROM closes against Mednafen, six games' first differences named |
| [m4-record.md](m4-record.md) | **Milestone 4 as built**: the PSG, the referee comparison (MAME, Mednafen), C13-C24, the timer finished |
| [m3-record.md](m3-record.md) | **Milestone 3 as built**: sprites; 26 titles identical to both detectors with sprites on; the PixelPath cost measured |
| [m2-record.md](m2-record.md) | **Milestone 2 as built**: the background, DMAs and burst mode; the first ten titles against Mesen2 and Beetle PCE; C7 decided |
| [m1-record.md](m1-record.md) | **Milestone 1 as built**: layout, judges and results, provisional items, what the data corrected, new U21-U24 and C9-C10 |

## Findings made while gathering (2026-10-23)

1. **One tier-1 source**: Covell's CPU timing test with photographs of a real PC Engine. Everything
   else for the VDC and PSG is manuals (tier 3), MacDonald's prose (tier 2) or emulators (tier 5).
2. **The VDC's CPU access schedule is not settled by any source here**; Mednafen, the reference,
   approximates it ("assume a 50% hit rate").
3. **The `(USA)` HuCards run only on MAME's `tg16` driver**: US games check the I/O port's country bit.
4. **Mesen2's headless DLL returns black PC Engine frames** until `PcEngineConfig` gets a palette and
   frame skipping is disabled; fixed in the Mesen2 driver (then `scripts/mesen_run.py`; since
   2026-11-24 mesen2-runner, `$EMU_TOOLS_GPL/tools/mesen2/run.py`, machine `pce`).
5. **MAME 0.285 cannot log hardware-page accesses** (`wpset` is logical; Lua taps logged nothing).
6. **The library has no SF2 card, but the source tree does** ([cartridge.md](cartridge.md), read in place); 152 of 179 cards (listed) need only ROM mirroring; 3 of 80 CDs
   need the Arcade Card; 38 need the Super System Card.
7. **Three emulators (MAME, Beetle PCE, Geargrafx) boot the Super System Card screen** from a CHD; MAME's own CD source lists its
   fader as "sketchy and unchecked against real HW".
8. **"CD Unit SCH.pdf" is a 2020 community redraw, not NEC's schematic**; the MiSTer `docs/logs` captures
   are FPGA signal traces, not logic-analyser captures of a console.
9. **Eight source conflicts** (C1-C8), the first being that `pcetech.txt` titles its VDC and VCE
   sections with each other's names.
