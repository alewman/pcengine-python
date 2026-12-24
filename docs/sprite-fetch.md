<!-- SPDX-License-Identifier: MIT -->
# The CPU's wait while sprites are fetched (2026-12-23)

**In the pinned core** (huc6270-python `49ea495`) on branch `pce-joined-2026-12-23`, not yet run over the
whole library. The rule and what it should do were written down before any game had run with it. (Two
earlier trials on one game used other numbers and held other accesses:
[compatibility.md](compatibility.md), Barbarian. What they were taken to show is corrected under "What
it should do".) It gives the core a wait it lacked: between two display lines the video chip reads the
sprite patterns of the next line, and the CPU gets no VRAM access until it has done so. Before, this
board let the CPU in at once (the same card, 16 sprites on the line: no access held in 260).

Evidence tags as everywhere here: DOC is Hudson's HuC6270 manual, OBSERVED an emulator run as a closed
box. Nothing on this page was measured on a console.

## What the manual says (DOC)

- MWR, table (b) "Sprite Access Width Mode", assigns the eight dots of a character cycle in the
  horizontal blanking. SM 0: SP0 SP1 SP2 SP3, twice. **Every dot belongs to a sprite word and none to
  the CPU**, where table (a), for the display, gives the CPU four dots of the eight (VM 0). So a
  pattern costs 4 dots at SM 0 and SM 1, 8 at SM 2, 16 at SM 3.
- 2.4.1 (6): at most 2(e - 2) patterns are fetched at SM 0 and 1, e - 2 at SM 2, (e - 2) / 2 at SM 3, 16
  at most, with e = HDE + HSW + HDS + 3 the blanking in characters. At those costs each is the
  blanking less two characters.
- It does not say that a CPU access waits for the fetch, or where in the blanking the fetch begins.
  The wait is an inference from the table.

## What the probe saw

`scripts/sprite_fetch_probe.py` (its docstring has the method). 520 or 820 samples a run. "Let go" is
the end of the wait, in dots after the display's end; it is good to a dot or two at 5 and 7 MHz and
read up to 5 dots (10 master clocks) late at 10 MHz. From what the script prints: "let go", less the
least wait, plus 15 clocks (the held access comes 5 CPU cycles after the word that is timed), less the
display's end. The rule column is the proposal below.

Mesen2 (OBSERVED):

| Clock | HSR, HDR | SM | Patterns on the line | Let go | Rule |
| --- | --- | --- | --- | --- | --- |
| 5 | `$0202` `$041F` | 0 | 8 | 31.0 | 32 |
| 5 | the same | 0 | 12 | 48.0 | 48 |
| 5 | the same | 0 | 15 | 60.0 | 60 |
| 5 | the same | 0 | 16; 20; 8, 12, 16 or 32 sprites 32 dots wide | 64.5 | 64 |
| 5 | the same | 1 | 16 | 64.5 | 64 |
| 5 | the same | 2 | 8 | 64.5 | 64 |
| 5 | the same | 2 | 16 | 69.0 | 69.2 (cut) |
| 5 | the same | 3 | 8; 16 | 69.0 | 69.2 (cut) |
| 5 | `$0002` `$061F`; `$0502` `$011F`; `$0206` `$001F` | 0 | 16 | 64 to 64.5 | 64 |
| 5 | `$0202` `$0221` | 0 | 16 | 53.0 | 53.2 (cut) |
| 5 | `$0102` `$0123` | 0 | 16 | 37.5 | 37.2 (cut) |
| 5 | `$0002` `$0124` | 0 | 16 | 29.5 | 29.2 (cut) |
| 7 | `$0503` `$0627` | 0 | 12; 6 sprites 32 wide | 48 | 48 |
| 7 | `$0503` `$0627`; `$0203` `$0927`; `$0302` `$052B` | 0 | 16 | 64 to 65 | 64 |
| 7 | `$0202` `$022F` | 0 | 16 | 56 | 55 (cut) |
| 10 | `$0B02` `$043F` | 0 | 8 | 34 | 32 |
| 10 | the same | 0 | 16 | 69 | 64 |
| 10 | the same | 2 | 16 | 129.5 | 128 |

- The wait begins at the display's end, whatever HDE, HSW and HDS are: the first access held is 0 to 5
  dots before it. The wait falls clock for clock as the access comes later.
- One sprite, 4 dots, is less than the probe can tell from an ordinary access.
- Sprites off the screen count (X beyond the display). With the sprite layer off there is no wait; with
  the background off and sprites on it is the same.
- The blanking before display line 0 has the wait. The one after the last display line has none: 12
  accesses in the 278 clocks after it, 16 sprites on that line, waited 32 clocks at most.
- **Held** while a word is pending: either byte of VWR, of MAWR and of MARR; and the data read after a
  new MARR. Not held: a status read, the chip's address register, another register (LENR's low byte),
  the low byte of a data read when only a write is pending. The first word written in the wait is
  taken at once.
- **The sprite table's transfer** at the vertical blanking never meets the fetch. It holds the CPU for
  about 1,024 dots, let go at the same clock with no sprites and with 16.
- The probe leaves out a sample whose wait ends out of sight, so the runs behind the last two points
  were counted again: one sample every two frames, 75 of 76 kept (the last is cut by the run's end),
  all 64 delays seen. No sample was lost there.
- **A VRAM-to-VRAM transfer still running at the display's start**: with no sprites the CPU is held from
  the display's end to 69.0 dots, 16 dots before the next display; with 16 sprites it is let go at 64.5
  as without a transfer. No word of the transfer moves there, and this board, which was said here to
  hold no access, in fact stops the CPU until the transfer ends: [vram-dma.md](vram-dma.md), a
  separate study, not part of the rule.
- With or without sprites there is a second, short wait of up to 8 dots that ends some 4 dots after
  (HDE + 1) characters. No document we have explains it; not proposed.

Beetle PCE (OBSERVED): **no wait that goes with the sprites**, in any of these runs. An access in a few
dots around the horizontal sync waits a long time (some 30 to 180 clocks), with no sprites as with 16:
the "short window of each line" of U33. So the two detectors disagree, and only one speaks for the rule.

## The proposed rule

In the blanking before a display line, with the sprite layer on and no burst, the VRAM is not the
CPU's from the end of the display width for `n * c` dots:

- `n`: the patterns the line asks for among the entries searched (32 wide is two; 16 at most);
- `c`: 4 dots at SM 0 and 1, 8 at SM 2, 16 at SM 3;
- never past 16 dots before the display width starts.

An access that finds the VRAM taken is left pending, as in the display today (`Vdc.slot_time`). While
one is pending the CPU is held at **either byte of VWR, MAWR and MARR**. The core before this rule let
the low bytes and MAWR pass; this second half matters as much as the first (Barbarian, below).

Two corrections were made while the rule was written into the core, both before any game but
Barbarian had run with it. (1) `n` was first "as `fetch_sprites` counts them, cut by the manual's
table". At SM 3 that gives 4 patterns, 64 dots, and the table above had 69.0 from Mesen2 with 69.2
wrongly entered as the rule's: only the time cuts the wait, not the count. At SM 0 to 2 nothing
changes. (2) MARR and the low byte of MAWR were measured byte by byte and added.

| Part | Rests on |
| --- | --- |
| 4, 8, 16 dots a pattern, no CPU slot in them | DOC, and OBSERVED on Mesen2 |
| the cut at two characters | DOC (e - 2), and OBSERVED on Mesen2 |
| it begins at the display's end | OBSERVED on Mesen2 only |
| the CPU is held, and at which accesses | OBSERVED on Mesen2; an inference from the DOC tables |
| Beetle PCE | against: it has no such wait |

**Not known.** Whether a word that lands after the fetch and before our line step (where
`fetch_sprites` runs now) still shows in that line: the fetch would have to move to the window for the
rule to be whole. HYPOTHESIS until a card tests it. Fewer than 32 characters of display (the search
limit) and VM other than 0 were not separated from other effects.

## What it should do, said beforehand

1. **Barbarian (Atari ST), frame 600.** Its lines have 12 patterns (six sprites, 32 wide) at 7 MHz: 48
   dots, from clock 1341 to clock 120 of the next line. Mesen2's log agrees: the *low* byte is written
   at 66 to 111 and let go at about 126, and the high byte follows 45 clocks later, at 171. The rule
   should draw Mesen2's frame, every pixel, with no number fitted to it.
   The earlier trial took 171 for the end of the fetch, which made it 60 to 64 dots long: wrong.
2. It should not explain Beetle PCE's picture of that frame. The trial that drew it (48 dots up to
   clock 171) agreed by chance.
3. Every card that writes VRAM in the blanking beside sprites runs a little later. Pictures that match
   Mesen2 today should still match; one that stops matching counts against the rule.

## What it did

1. **Met** (2026-12-23). Barbarian (Atari ST), frame 600, no input: every pixel of Mesen2's, from a
   save state at 596 and from power-on; without the rule 10 pixels differ.
2. **Met.** One pixel still differs from Beetle PCE's picture, on row 179.
3. **Not met to the letter: one frame of After Burner II stopped matching, and two began to.** The
   comparison (24 cards fixed beforehand, frames 1 to 600, no input, with the rule and without) was
   stopped there, after 12 cards, as had been agreed, and finished once that frame was explained.

| Card | Frames changed | Judged against Mesen2 (OBSERVED) |
| --- | --- | --- |
| Barbarian, ZX Spectrum; Blazing Lazers; Super Star Soldier; Aero Blasters; Soldier Blade Special; Final Soldier Special; R-Type; Parodius Da!; Space Harrier; Parasol Stars; Bonk's Revenge; Splatterhouse; Order of the Griffon; Night Creatures; Pac-Land | 0 | the same picture in all 600 |
| Ninja Spirit; Bonk's Adventure; Bomberman '94; Gradius (PC Engine Mini) | 0 | not one wait with the rule, so the same run (the run without it was not made) |
| Air Zonk | 103 (108 to 590) | the program runs one frame later. Frames 100 to 600 all equal Mesen2's: its two later without the rule, its one later with it |
| Barbarian, Atari ST | 6 (392 to 600) | with the rule 392, 468, 470, 502 and 600 are equal, and were 2 to 10 pixels off; 486 was equal and is **2 pixels off** |
| Barbarian, Amiga 500 | 11 (215 to 587) | with the rule 7 are equal and were not; 255, 327 and 587 are nearer (7, 4 and 6 pixels off, now 3, 2 and 2); 215 is farther (3, now **14**) |
| Barbarian, Commodore 64 | 4 (260 to 512) | with the rule 260, 468 and 512 are equal, and were 4, 14 and 10 pixels off; 449 has 16 off, and had 18 |
| After Burner II | 3 (103, 119, 295) | pixels off without and with: 103, 42 and **442**; 119, 442 and 42; 295, 677 and 29 |

**After Burner II is a near miss in time, not a wrong wait.** Its status bar's scroll is written on one
line of each frame, normally at clock 155 to 175 of that line (as the board's clock counts). Rarely the
write comes later, and from 239 on it is too late for that line, which is then drawn with the old
scroll. In 594 frames it was that late in 119 and 295 without the rule and in 103 with it: exactly the
three frames that changed (MEASURED on our board). The rule moves the whole program by a few hundred
clocks, and so moves which frames are unlucky. So this card neither supports the rule nor speaks
against it.

**Why the write is late, and that Mesen2 is late too** (studied the same day; no change was made).
The game also runs a timer interrupt, about every 6,144 clocks (four and a half lines), and the CPU
otherwise waits in a two-instruction loop. The timer's place moves by about 2,640 clocks a frame
against the picture. When the timer interrupt is taken just before the raster interrupt rises, the
raster handler has to wait for the timer handler's first eight instructions, up to the one after it
allows interrupts again. Clocks on line 228, on our board without the rule (MEASURED):

| Frame | Timer rises | Raster rises | First scroll byte, clocks after the raster rise |
| --- | --- | --- | --- |
| 118 (good) | long before, already served | 1298 | 219 |
| 119 (late) | 1265 | 1298 | 294 |
| 295 (late) | 1289 | 1298 | 312 |

- No block transfer, VDC wait or other interrupt is in it; the I flag is set by the two entries only.
- **Mesen2 has the same race (OBSERVED).** In 592 of 596 frames its scroll write came within 15 clocks
  of the earliest. In the other four it came 24 to 90 clocks after all of those, and in just those
  four the timer interrupt had been entered 108 clocks before the raster's. In the two latest its own
  picture breaks: 170 has, on rows 223 to 231, the same number of pixels wrong row by row as our
  frame 119; 282 has row 215 alone, which our 295 has too. Its frames 169 and 171 equal ours on all
  those rows.
- The two run the timer at the same rate: the distance between timer and raster differs by 1,881 to
  1,923 clocks in all six frames compared, 117 to 119 and 293 to 295 (ours; Mesen2's three later). So it
  is the start of the timer against the picture that differs, and which frames are unlucky with it.
- Not looked into: where that constant comes from. Any small difference in the time from power-on to
  the game's starting its timer would make one.

**Barbarian (Atari ST), frame 486: a late write again, by its timer.** The game rewrites a sprite's
patterns while the beam draws it, one word every 120 clocks. The two pixels are one word, `$7099`,
which must land before our line step (clock 237 of line 170). Mesen2's write clocks, turned into ours
with the 143 clocks between the two scales that After Burner II's scroll write gives (good to some
6 clocks), beside ours (MEASURED; OBSERVED for Mesen2's):

| Word | Mesen2 | With the rule | Without |
| --- | --- | --- | --- |
| `$7078` | line 167, 14 | 167, 9 | 166, 1095 |
| `$7079`, after the wait | 167, 170 | 167, 165 | 166, 1215 (no wait) |
| `$707F` | 167, 890 | 167, 1059: our timer interrupt, 174 clocks | 167, 570 |
| `$7086` | 168, 584: its timer interrupt, 174 clocks | 168, 546 | 168, 231 |
| `$7099` | 170, 170 (in time) | 170, 294 (**late by 57**) | 169, 1146 (in time) |

From `$7070` to `$707E` the rule keeps every word 5 clocks from Mesen2's, the wait at `$7079`
included; without it the same words come 284 clocks and more too early. Then the timer interrupt, which
comes every 3,072 clocks here, falls some 900 clocks earlier than Mesen2's, and which side of a line a
word lands on is chance. Without the rule this frame was right by such a chance: its words were 389
clocks off.

**Barbarian (Amiga 500), frame 215: an early change, not a late one.** Something the game changes in the
middle of row 33 shows 3 pixels off without the rule and 14 with it. In that frame our writes come 11
clocks before Mesen2's without the rule and 44 before with it: 3.7 and 14.7 dots at 7 MHz. The 33 clocks
between the two were there before the frame's first write in the log, and no wait of the rule is among
the writes compared. That it is the same sort of chance as above is an inference; where the 33 clocks
come from was not found. What was measured instead is the whole run:

**The better judge: how far our writes are from Mesen2's, over 600 frames.** Every write of one word the
game keeps rewriting (`$7F00`), the n-th here with the n-th there, clocks modulo a frame, the scales
143 apart as above:

| Card | Writes | Mean distance, without and with the rule | More than 1,000 clocks off |
| --- | --- | --- | --- |
| Barbarian, Amiga 500 | 2,475 | 217 and **76** | 186 and **2** |
| Barbarian, Atari ST | 2,213 | 299 and **66** | 352 and **1** |

Single writes go both ways: with the rule 1,344 are nearer and 749 farther (Amiga 500), 1,124 and 650
(Atari ST), the rest within 6 clocks of each other. `$7F10` gives the same picture.

**All in all** (OBSERVED against Mesen2; Beetle PCE has no such wait, and no console has judged it): of the
21 changed frames of the three Barbarian cards 19 are nearer to Mesen2, 15 of them now equal, and 2 are
farther; After Burner II has 2 nearer and 1 farther; Air Zonk is one frame nearer throughout; 19 cards
do not change. It shows that the rule does what Mesen2 does, not that the console does it.
