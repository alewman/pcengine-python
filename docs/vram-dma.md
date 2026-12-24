<!-- SPDX-License-Identifier: MIT -->
# The VRAM-to-VRAM transfer: when it runs and who waits for it (2026-12-23)

A study; **nothing in the core or the board is changed by it**. The question: what does a transfer do
when the display, the sprite fetch or the CPU wants the VRAM? DOC is Hudson's HuC6270 manual, OBSERVED an
emulator run as a closed box. No console was measured, and where the two emulators differ nothing here
says which is right.

## What the documents say

- **Hudson's manual (DOC)**: a transfer runs in the vertical blanking or in burst mode. What is left at
  the blanking's end is not transferred in the next one; the start of the vertical display cancels the
  transfer and no end flag comes (status, DV; note (a) under DVSSR). MWR's VM field, the clocks of a
  VRAM access, is also for block transfers. It says nothing of the horizontal blanking, of a CPU that
  waits, or of the words a line.
- **MacDonald's notes** (as cited in [vdc.md](vdc.md)): only outside the active display; halted at its
  start, not aborted, and resumed after it. One word a cycle.
- So the documents contradict each other on the rest of a transfer (C7) and leave the CPU's wait open
  (U30, C26). Neither lets a transfer run in the horizontal blankings between display lines.

## What the probe saw

`scripts/vram_dma_probe.py` (its docstring has the method): 20 to 105 starts a run. The controls: with no
transfer, or with one that nothing waits for, the CPU came through on its counted cycles to 1.0 dot on
both emulators. On our own board, whose rate is known to be 2 dots a word, the probe reads 2. DV is
polled, so its time is read up to some 13 dots late; a held write is good to about 10 dots. One start of the 94
of the longest run (1,536 words, Mesen2) read as a negative time, twice alike: a misreading of the
probe's that is not explained; it is left out.

| | Mesen2 (OBSERVED) | Beetle PCE (OBSERVED) | This board |
| --- | --- | --- | --- |
| Dots a word | **4**, and some 24 to 30 master clocks more a line | **4** | **2** |
| MWR VM 1 and 3 (5 MHz) | no change | no change | 4 and 8 dots |
| Started while the display runs | waits for the vertical blanking | the same | the same |
| With the sprite table's transfer | after it: about 1,048 dots later | after it: 1,024 dots later | after it |
| Horizontal blankings of the display | no word moves | no word moves | no word moves |
| Display starts before the end | halted; the rest in the next vertical blanking, after the sprite table's; DV then | DV did not come in the next four frames | halted, as Mesen2 |
| CPU waiting when it is halted | **let go at the display's start** | let go within about two lines of it | **held to the transfer's end, a whole display later: 77,450 dots** |
| CPU access on a display line while a transfer waits for the blanking | held from the display width's end to 16 dots before the next display start; served as ever in the display | not held | **held until the transfer ends** |

Details:

- **The rate.** Mesen2, 5 MHz, two words written behind transfers of 32, 256, 512 and 1,024 words: held for
  115, 1,033, 2,079 and 4,172 dots, 15 dots after the start: 4.0 to 4.1 a word. At 7 and 10 MHz the same 4
  dots. Beetle PCE's end flag at 5 MHz: 1,020, 2,040 and 3,075 dots for 256, 512 and 768 words.
- **One word written** behind a transfer does not stop the CPU, on either emulator: the chip takes it. The
  next access waits. On Beetle PCE the wait ends at uneven places up to about 1.5 lines after the
  transfer does ([vdc.md](vdc.md) A1 has the same from a trace).
- **The place of the halt on Mesen2.** With 16 sprites on display line 0 a waiting CPU is let go at clock
  1,302 of the line before it, some 55 clocks before the place where the display width would end. With
  none, at clock 274 of display line 0, 15 dots before its display.
- **The sprite fetch and a halted transfer (Mesen2).** On display lines the CPU is let go at clock 274 with
  no sprites and 256 with 16. The first is the transfer's hold, to the 16 dots before the display; the
  second is about where the sprite fetch alone ends ([sprite-fetch.md](sprite-fetch.md): 64.5 dots). A
  halted transfer moves no word there: started on lines -43 to -40 (the display's last four) they all
  end at the same clock. So on Mesen2 the hold is a wait for nothing: it may be a side effect of how it
  is written, not a finding about the chip (HYPOTHESIS).

## What follows

1. **The CPU's wait behind a halted transfer is the board's clearest difference.** Both emulators let the
   CPU in at the display's start; the board stops it for 227 lines. No document speaks for the board:
   its reading of "/BUSY until served" was a choice (vdc.md A2). It does not depend on C7.
   **A correction:** [sprite-fetch.md](sprite-fetch.md) said that this board held no access behind a
   halted transfer. Its probe leaves out a sample whose wait ends out of sight, and in the frames in
   question it had none at all ("no samples"): the CPU was stopped. The silence was read as "not held".
2. **2 dots a word is doubtful.** Our records say that Mednafen and Mesen2 agree on it (U25 in
   [m2-record.md](m2-record.md), the DV row of vdc.md); measured, both take 4. The manual gives the clocks
   of an access, not the accesses of a word, and VM changed nothing on either. MacDonald's "one word per
   cycle" fits neither 2 nor 4 unless his cycle is another one.
3. **C7 stays as it is**: Mesen2 resumes, Beetle PCE seems to cancel, the documents differ in the same
   way. That is no evidence for either.
4. The hold in the display's horizontal blankings (Mesen2 only) should not be copied without a second
   witness.

Not studied: burst mode (the probe's colours need a display edge), how many words Beetle PCE had copied
when the display began, where the CPU's waiting word lands among the transfer's words, and which games
start a transfer that crosses the display's start.
