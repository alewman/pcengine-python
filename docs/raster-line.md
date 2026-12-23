<!-- SPDX-License-Identifier: MIT -->
# Where in the line the HuC6270 does things: the compare, the scroll, the blanking flag

Measured on 2026-12-23. **Nothing here was measured on a console.** The numbers are Mesen2's and
Beetle PCE's, run as closed boxes with a probe card of our own (OBSERVED), so they say what two
emulators do. The rule was written down, and committed, before any game was run with it; what games
then did with it is at the end.

## What documents say

| Question | Source | What it says |
| --- | --- | --- |
| Which line RCR interrupts on | Hudson's manual, RCR; pcetech 5.1 | the counter is 64 on the line before the display period and counts "for each scan"; `$40` is the first display line |
| Where in that line | none found | the manual, pcetech, vdcdox and the PCEdev wiki's Timing page say nothing |
| When a BYR write shows | manual, BYR | "valid with the next scanning line (BYR+1)" |
| When a BXR write shows | manual, BXR | "valid with the next scanning line" |
| When vertical blanking is flagged | manual, status; pcetech 5 | the first line after the display; no place in the line |
| A status read as a flag rises | none found | |

One fact has hardware behind it: Covell's photographs put the blanking flag **24 to 26 dots** before
the display start, as the picture shows it (`vblank_dots` -16 to -18, [restart.md](restart.md)).
(Corrected the same day: this said 40 to 42, taking the test's HDS for 2. It is 0: below.)
No test program with captured results covers the compare or the scroll. The `LATCHING_TEST` card of
`rgalland/PCEngine_TestRoms` has no licence and no published result, so it was not used.

## The probe

`scripts/raster_probe.py` builds a card that runs a loop one CPU cycle longer than a 263-line frame.
Its status read, or its scroll write, therefore moves three master clocks later in the line each
frame. The same loop writes a palette entry at a fixed distance from that access, and the picture
shows where the beam was. Times are master clocks from the display start, good to about one dot.
The method was checked on this board, whose events are known: it reads them back exactly.

## What the two detectors do

In dots, before the event named. The 5 MHz rows cover HDS `$02` to `$0A`, HSW 0 to 6, HDE 2 to
`$14` and widths of 128 to 320; 7 MHz covers 256 to 352 and 10 MHz 256 to 512.

| Event | Beetle PCE | Mesen2 | Moves with |
| --- | --- | --- | --- |
| raster flag, before the **end** of the previous line's display width | 4 | 15 | HDS + HDW only: not HSW, HDE or the sync |
| BYR, BXR and CR's layer bits taken, before the display start | 21 to 24 | 34 | HDS |
| vertical blanking flag, before the display start | 1 | 26 | HDS |

- The unit is the **dot**: the numbers hold at 5, 7 and 10 MHz.
- **The two agree on the structure.** The scroll is taken 17 to 20 dots nearer the display start
  than the flag is to the display end, in both. What differs is a constant of about 11 dots between
  a VDC event and a palette write as each one draws it.
- The flag has the same place on a display line, in blanking and in burst mode.
- **A single BYR write always shows as BYR + 1**, on the first line whose taking point follows it.
  No write time shows BYR itself, except on the display's first line.
- An RCR write is compared if it lands before the flag's place, and waits a frame if it does not.
- The interrupt handler runs the same time after the flag on both detectors and this board.
- **No flag is lost to a read.** At every CPU phase a read either returns the flag and clears it,
  or returns 0 and leaves it for the next read.
- Lines whose programmed total (HSW + HDS + HDW + HDE) is far shorter than the VCE's line behave
  differently on both (a 5 MHz line of 35 characters, not 43). Not studied: this board restarts
  every line at the sync.

## Which writes decide the three cards

Clocks after the raster flag. The detectors take the scroll about 265 clocks after it at this
geometry (299 in After Burner II); the board before this change took it 269 after (301).

| Card | Writes | What must happen |
| --- | --- | --- |
| After Burner II, line 229 | BYR at +218 and +233 | both before the scroll is taken |
| Bomberman '94, line 65 | BYR at +315 and +348 | both after it |
| Gradius (PC Engine Mini), line 257 | the status read at +176, the blanking flag at +173 | the read must come before the blanking flag |
| Pac-Land, line 45 | BYR at +230 and +254 | both before it. The board counted its line at +237, **between the two bytes**, so the high byte reloaded the counter after it had counted |
| Power League II, line 252 | BYR at +209 and +239 | as Pac-Land |

So the compare's place was one fault of two. The other is that the board counted the line and took
the scroll at two different times, 32 clocks apart, and a BYR byte between them lost its "+1".

## The rule

1. **The raster counter is compared as the display width ends**: 15 dots before the end of the
   width that the line's own HDS and HDW give. A width that runs past the next line step is
   compared at that step. (OBSERVED: both detectors tie it to the display's end. 15: FITTED, below.)
2. **The scroll is taken once a line, 34 dots before the display start.** There, in one step, the
   vertical counter takes BYR on the display's first line; BYR + 1 if either byte was written since
   the last time; and otherwise counts one. BXR and CR's layer bits are taken at the same moment.
   (DOC for "BYR + 1"; OBSERVED for the single moment. 34: FITTED.)
3. The vertical blanking flag stays where the photographs put it. (Changed the same day: it hangs
   from the display start. Its own section is below.)

**Why 15 and 34 and not Beetle's 4 and 24.** They differ by the picture delay above, and only the
photographs say anything about that delay: they put the blanking flag 24 to 26 dots before the
display start, where Mesen2 has 26 and Beetle 1. Mesen2 is the nearer, so its pair is used. That is
a HYPOTHESIS about the console, chosen without running a game. (Corrected: this said 40 dots. The
choice stands, on better evidence than it was made on.)

**What it predicts.** After Burner II and Bomberman '94 stay right, with 64 and 50 clocks to spare.
Pac-Land and both Power Leagues gain their "+1". In Gradius the raster flag comes about 240 clocks
before the blanking flag, so the first read finds it alone.

*(Everything above was committed as `5977dae` before a game was run. What follows came after.)*

## What games do with it

This board with huc6270-python `ee7c482`, no input, frames 300 and 600, against Mesen2 and Beetle
PCE as [compatibility.md](compatibility.md) does it, and against this family's pictures of the
2026-12-22 sweep, pixel for pixel. 161 of the library's 479 images, two pictures each:

| Cards | Images | Pictures that changed | Against the detectors now |
| --- | ---: | ---: | --- |
| the list `tests/detectors/smoke-raster-2026-12-23.txt` | 10 | 9 of 20 | all nine became the same as both |
| every other image that differed from a detector in the sweep | 25 | 0 of 50 | as in the sweep |
| control: images the same as both, a random 110 (seed 20261223) | 110 | 0 of 220 | all the same as both |
| the rest of the 30-title smoke list and four SuperGrafx cards | 16 | 0 of 32 | all the same as both |

The nine are Pac-Land (both images, both frames), Power League II (both frames), Power League III
(600) and Soldier Blade - Special Version (both frames). No picture got worse. The five SuperGrafx
cards (one is in the second row) ran on supergrafx-python with this board and core under it.

- **Every prediction held.** After Burner II and Bomberman '94 are unchanged; Pac-Land (both) and
  Power League II and III are now the same as both detectors. Gradius starts and plays: seen to
  frame 900 with RUN pressed twice.
- Soldier Blade - Special Version was not predicted. It is now the same as both too. What changes is
  the colour of the first one to three dots of its split rows (3, 170, 222). Its handler writes no
  scroll, only the next RCR, so a palette write is the likely cause (inferred, the writes to the
  colour chip were not logged): the handler runs 66 to 72 clocks sooner, before the row starts.
- **Coryoon and Barbarian (Atari ST) did not move**, so they have other causes. Coryoon's is backup
  memory, which the detectors have and a bare console has not ([compatibility.md](compatibility.md));
  Barbarian's is a VRAM write that should wait for the sprite fetch (the same page).
- **Covell's photographs fit exactly as before**: the seven residuals in RAM mode at `vblank_dots` -8
  and the seven at -16 are the ones [restart.md](restart.md) has. That test uses the blanking flag
  only, so it says nothing for or against the new rule.
- A state saved before the change loaded, and the five frames after it equalled an uninterrupted run
  of the new code (Pac-Land, saved at frame 300). That was one lucky moment: the saved fields had
  changed, and a save in the middle of a line could draw that line wrong (found by review the same
  day, by reading). Such states are refused now (`state.VERSION` 2).

**The games do not decide between the two pairs.** As an experiment, not kept, this board ran with
Beetle PCE's places instead (4 dots for the compare, 24 for the scroll), the blanking flag where it
was: the ten cards of the list, with the three deciders among them, and 30 of the control, 80
pictures. With 21 for the scroll, the ten cards again, 20 pictures. **Every picture is the same, pixel
for pixel, as with 15 and 34.** So are Gradius' at frames 260, 600, 700, 800 and 900 with RUN pressed,
with both of Beetle's values and the new blanking flag (below). So the agreement of these games with
the detectors supports what the places hang from and the distance between the two events, and says
nothing for 15 and 34 against 4 and 24.

**What this does not show.** The rule makes this board agree with two emulators on more games. No
console was asked.

## What the Rust versions must carry

*(State on 2026-12-23: 1 to 8 are written and gated in the four repositories, on their branches named
`carry-pce-raster`, not merged. 9 to 12 are in none of them.)*

From huc6270-python `a7170c4` to `ee7c482` (`sequencer.py`, `chip.py`), for huc6270-rust,
pcengine-rust and their fast versions. Every item changes the per-cycle trace.

1. **The compare event.** `RASTER_COMPARE_CLOCKS` is gone and `hsync` no longer compares. At the
   display start, on every line (blanking and burst mode too), "raster" is scheduled at
   `max(now, now + width - 15 * divider)`, with `width` = (HDW + 1) x 8 x divider, not cut at the
   line's end. The event compares the counter as this line's step left it.
2. **The owed compare.** `_compare_owed` is set by the line step and cleared by the compare. The next
   step, before it counts, makes a compare still owed and drops the pending "raster".
3. **The scroll event.** "latch" is scheduled in `hsync`, with the HDS of that moment, at
   `max(sync fall, display start - 34 * divider)`; at the step itself if the display would start at
   or past the next step. The step no longer drops it. It can come before the step (HDS below 4).
4. **What it does**, in one event: CR's SB/BB into the line's copy (`cr_cache`, no longer taken at the
   display start); BXR's 10 bits; and the vertical offset: BYR on the first display line, BYR + 1 if
   either byte was written since the last taking (`_byr_written`), else the last offset + 1, 9 bits.
5. **The first display line** is known on both sides of the step: before it, VDS with no lines left;
   after it (`_stepped`), VDW with `display_count` 0.
6. `line_begins` and `display_period_starts` no longer touch the scroll; `_bg_y_counter` is gone;
   `latch_scroll` takes `first_line`.
7. The saved state: `_bg_y_counter` out; `_byr_written`, `_compare_owed` and `_stepped` in.
8. A fast version that predicts the next raster interrupt or parks the CPU until one must use the
   new place, which moves with HDS, HDW and the dot clock and can be changed by a write mid-line.

Then from `ee7c482` to `adadbe0`, which goes with the next section and is best carried in one step
with the list above. The per-cycle trace changes again wherever HDS is not 0:

9. **The blanking flag.** `vblank_dots` (clocks from the line step, or none) becomes `vblank_lead`,
   dots back from the display start, 24 by default. `hsync` schedules it at
   `max(sync fall, display start - vblank_lead * divider)`, with the HDS of that moment; at the step
   if the display would start at or past the next step. An option that meant -16 is 24 at HDS 0, and
   "none" (the display start) is 0.
10. **The scroll event has two names**, chosen when it is scheduled: "early latch" before the step
    asks "VDS with no lines left"; "latch", at the step or after it, asks "VDW with `display_count` 0",
    also when it lands past the next line's sync (HDS 39 or more at 5 MHz). `_stepped` is gone (3
    and 5 above).
11. **The saved state.** Of the fields under 7, `_stepped` is out again; `vblank_dots` is out and
    `vblank_lead` in. This board's `state.VERSION` is 2 and refuses other numbers. Each Rust board
    raises its own number, once, for 7 and 11 together, and refuses older states with a message.
12. huc6280-python `1fcc0ed`: `CPUState.opcode` (default 0) and the refusal of `halted`: the traces
    and state cases gain a key. No cycle changes.

supergrafx-python, pcenginecd-python and pcfx-python use the same core and need their own gates
with it before they move their pins. (2026-12-23: the first two pass theirs with no change to their
code; what ran is in [status.md](status.md).) The first two save through this board's `state.py`,
so they get its number with the pin; pcfx-python has no save state of the whole machine.

## The vertical blanking flag: what it hangs from

Before this section the board raised it 16 dots before the line step (the end of the sync), whatever
HDS held.

**The detectors** (`scripts/raster_probe.py flags`, OBSERVED). The flag's place in dots before the
display start, with the line's total kept at the VCE's length:

| Dot clock | HDS | Mesen2 | Beetle PCE |
| --- | --- | --- | --- |
| 5 MHz | 0, 1, 2, 3, 4, 5, 6 | 26 to 27 at every one | 0 to 1 at 2 and more |
| 7 MHz | 0, 1, 2, 4, 5, 8, 11 | 26 to 27 at 1 and more | 0 at 4 and more |
| 10 MHz | 0, 2, 5, 8, 11, 15 | 26 to 28 at 8 and more | 0 to 1 after it at 11 and 15 |

The probe reads a place within the line and does not say which line. (Its log had Beetle PCE's
0 at 7 and 10 MHz as a whole line, -455 and -682 dots: the script wrote the display start itself, and
the clock or two after it, as a place a line before. Found by review, corrected.) That it is the same
line on both was checked by the time from the raster flag to the blanking flag, which the script now
prints. In clocks, Mesen2 and Beetle PCE: 297 and 360 at 5 MHz (HDS 2), 372 and 417 at 7 MHz (HDS 2,
4, 5, 8), 321 and 348 to 351 at 10 MHz (HDS 11, 15). All are inside one blanking.

HSW 0 and 5 change nothing. At the smaller HDS values the display starts left of the picture the
emulator returns, so the probe measures from the picture's edge, a fixed place in the line. There
the flag moves 8 dots later for each step of HDS, on both. So by either measure **the flag hangs
from the display start, in dots, and not from the sync**.

**Covell's photographs** (TEST ROM) settle its place, for one geometry. His card runs with HDS 0,
HDW `$23` (288 dots) at 5 MHz in all seven groups, read from the card as it runs. Its splits on each
machine, less the photograph's, in dots (groups 2 to 8; the photographs carry about 1.2 dots of
error):

| Machine | RAM mode | ROM mode |
| --- | --- | --- |
| Mesen2 | -1.6 -2.0 +2.0 -3.1 +2.7 +3.0 +3.8 | +3.6 +0.0 +1.4 -0.3 -1.8 -1.4 -0.2 |
| Beetle PCE | +26.4 +25.0 +23.0 +24.9 +23.2 +30.0 +25.8 | +26.6 +28.0 +23.4 +25.7 +27.7 +22.6 +23.8 |
| this board, 24 dots before the display start | +3.4 +3.0 +1.0 +1.4 +0.2 +4.0 +5.8 | +2.6 +1.0 +4.4 +2.2 +1.2 +1.6 +4.8 |

So on this event a real PC Engine agrees with Mesen2 and not with Beetle PCE, by some 25 dots. What
the photographs **cannot** say is what the flag hangs from: with one HDS, "16 dots before the sync's
end" and "24 dots before the display start" are the same place.

**The rule.** The vertical blanking flag rises **24 dots before the display start** that the HDS of
its own line gives, at every dot clock.

- What it hangs from: OBSERVED, on two detectors that agree.
- The 24: FITTED to the photographs at HDS 0, and **PROVISIONAL: 26 fits the same photographs better**
  (it was -18 in [restart.md](restart.md)'s fit, against -16). 24 is the place the board had there
  before, kept by the owner's ruling of 2026-11-20 and left so on 2026-12-23.
- That the unit is the dot at 7 and 10 MHz: OBSERVED; the photographs are all at 5 MHz.
- With HDS 38 and more at 5 MHz the rule puts the flag past the next line's sync, and with a display
  that never starts it is put at the line step: two choices. The probe went to HDS 15; none of the
  156 cards scanned sets more than 11.

**What it predicts.** Covell's test does not move by a dot. At HDS 2, the common setting, the flag
comes 64 clocks later than before (237 after the sync falls, not 173); at HDS 5 and 7 MHz, 120 later.
So a card whose blanking handler races the display by less than that can change. In Gradius the gap
between the two flags grows from about 240 clocks to 304.

*(Everything above in this section was committed as `882d13d` before a game was run with it. What
follows came after.)*

**What games do with it.** The board with huc6270-python `adadbe0`, no input, frames 300 and 600,
against its own pictures at `ee7c482` and against both detectors. 83 images, 166 pictures (the first
twelve ran before the last part of `adadbe0`, which acts only at HDS 39 and more; no image here sets
more than 11, so none of the twelve can reach it and they were not run again):

| Cards | Images | Pictures that changed |
| --- | ---: | ---: |
| the list `tests/detectors/smoke-raster-2026-12-23.txt` | 10 | 0 of 20 |
| the other images that differed from a detector | 24 | 15 of 48, in 8 images |
| images the same as both: 12 of the smoke list, 18 with an HDS other than 2, 30 of the control (they overlap) | 49 | 0 of 98 |

- **No image that agreed with the detectors moved**, among them 18 whose HDS is 3 to 6, where the
  flag moved most.
- **Battle Royale is nearer to both at both frames.** At 300 it differed from both on line 35 and is
  now the same as Beetle PCE, with one row of 242 left against Mesen2; at 600 the rows that agree go
  from 0.607 to 0.640 (Mesen2) and 0.620 (Beetle PCE).
- **Gradius (PC Engine Mini) with RUN pressed twice is now the same as both detectors at frame 900**,
  every pixel of the overlap, in its first stage. With the flag at its old place 99.7 % were equal and
  the star field differed. (No press falls in the runs of the table, where it is unchanged.)
- **The other seven decide nothing**: the three Galaga images (their random star fields), both
  Wallaby!! (which kangaroos run), Super Metal Crusher and Makai Hakkenden (the same scene at another
  moment). All were in the groups `random-start` and `other-moment` of
  [compatibility.md](compatibility.md) before, for the same reason: a later flag shifts when the
  program looks. Row counts there went up for some and down for others.

So the games allow the rule and two of them support it. They do not prove it: what the flag hangs
from still rests on two emulators.

**What would settle it on a console:** Covell's test, or `raster_probe.py flags`, photographed at two
HDS values with the same width. If the flag hangs from the display start the mark stays where it is
in the picture; if from the sync, it moves by 8 dots for each step of HDS.

## Not studied

- Which line's HDS counts, when a card changes it on the last display line. Here the scroll and the
  blanking flag are placed when the sync falls and the display start at the line step, each with HDS
  as it stands then, so a write between the two moves one and not the other.
- When the sprite patterns are fetched in the blanking, and the CPU's wait for it: seen at one setting
  ([compatibility.md](compatibility.md), Barbarian). This board has neither.
- Lines whose programmed characters fall far short of the VCE's line (above).
- What would settle 15 and 34: this probe, or any timed palette write after a raster interrupt,
  photographed on a console.
