<!-- SPDX-License-Identifier: MIT -->
# Where in the line the HuC6270 does things: the compare, the scroll, the blanking flag

Measured on 2026-12-23. **Nothing here was measured on a console.** The numbers are Mesen2's and
Beetle PCE's, run as closed boxes with a probe card of our own (OBSERVED), so they say what two
emulators do. The rule at the end was written down, and committed, before any game was run with it.

## What documents say

| Question | Source | What it says |
| --- | --- | --- |
| Which line RCR interrupts on | Hudson's manual, RCR; pcetech 5.1 | the counter is 64 on the line before the display period and counts "for each scan"; `$40` is the first display line |
| Where in that line | none found | the manual, pcetech, vdcdox and the PCEdev wiki's Timing page say nothing |
| When a BYR write shows | manual, BYR | "valid with the next scanning line (BYR+1)" |
| When a BXR write shows | manual, BXR | "valid with the next scanning line" |
| When vertical blanking is flagged | manual, status; pcetech 5 | the first line after the display; no place in the line |
| A status read as a flag rises | none found | |

One fact has hardware behind it: Covell's photographs put the blanking flag 40 to 42 dots before
the display start, as the picture shows it (`vblank_dots` -16 to -18, [restart.md](restart.md)).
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
3. The vertical blanking flag stays where the photographs put it.

**Why 15 and 34 and not Beetle's 4 and 24.** They differ by the picture delay above, and only the
photographs say anything about that delay: they put the blanking flag 40 dots before the display
start, where Mesen2 has 26 and Beetle 1. Mesen2 is the nearer, so its pair is used. That is a
HYPOTHESIS about the console, chosen without running a game.

**What it predicts.** After Burner II and Bomberman '94 stay right, with 64 and 50 clocks to spare.
Pac-Land and both Power Leagues gain their "+1". In Gradius the raster flag comes about 240 clocks
before the blanking flag, so the first read finds it alone.
