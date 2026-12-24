<!-- SPDX-License-Identifier: MIT -->
# Compatibility: the HuCard library, boot to 18,000 frames

**Boards:** pcengine-rust-fast and, for the SuperGrafx runs, supergrafx-rust, both of which carry
this board's rules; built with the sweep's runner at `b783cf2` and `a5e3dce` (local branches
`sweep-tool-2026-12-22` of those repositories). **Date:** 2026-12-22, run on 2026-12-23.
**Images:** 479 of the 519 in the No-Intro PC Engine and SuperGrafx sets. Left out: 7 system cards (a
CD unit's BIOS), 6 betas, prototypes and samples, and 27 aftermarket or private images, most of them
prototypes, demos and programs but also finished games (Strife Sisters, Atlantean). No CD-ROM titles.

Each image ran twice for 18,000 frames (five minutes) from power-on: once with **no input**, and
once with a **blind script** of RUN, I, II and directions, the same for every card. US cards ran as
a TurboGrafx-16, because they check the country bit. The three Darius cards that use a SuperGrafx
when they find one ran on both machines, so there are 482 rows and 964 runs.

**Since the sweep (2026-12-23):** this board now has a new rule for where in the line the raster
compare comes and the scroll is taken ([raster-line.md](raster-line.md)). It fixes all six cards of
the `raster-compare` group. The blanking flag moved after it, the same day: on 83 images no card's place
in the tables below changed. The Rust versions have neither yet, and the library was not run again
to 18,000 frames. The runs below are the sweep's; "Against Mesen2 and Beetle PCE" and the
causes are brought up to date.

## What this shows, and what it does not

- The run without input shows what a card **boots to**. The scripted run shows how far blind button
  presses get. Nobody played a game: one that "came up" may still fail later, or draw or sound wrong.
- The pictures were judged by one viewer (Claude) as "a game's picture" or not. Sound was only
  checked for being there, never listened to.
- Mesen2 and Beetle PCE are detectors, not judges (OBSERVED). They can agree with each other and
  both be wrong, and both always supply backup memory, which a bare console does not have.
- Nothing here was compared with a console.

## Summary

| With no input, frames 600 to 18,000 | Official | Re-release | Unlicensed | Aftermarket | All |
| --- | ---: | ---: | ---: | ---: | ---: |
| moving (attract mode, intro, live title) | 362 | 47 | 13 | 21 | 443 |
| still title, menu or notice (all 35 move once buttons are pressed) | 29 | 0 | 2 | 4 | 35 |
| **came up** | **391** | **47** | **15** | **25** | **478** |
| freezes on its own menu | 0 | 1 | 0 | 0 | 1 |
| **images** | **391** | **48** | **15** | **25** | **479** |

"Re-release" is Virtual Console, PC Engine Mini and collection images; kinds come from the No-Intro
name. No run stopped, stayed black, ran an undefined opcode or BRK, or fetched code from the
hardware page or from an empty address.

The one that freezes is Gradius (Japan) (En) (PC Engine Mini), below under "Fixed since the sweep":
on this board it now starts and plays.

Two cards come up, then say in words that hardware is missing once RUN is pressed. Bomberman - Users
Battle asks for a multitap, and goes on to its match menu when given one. Ten no Koe Bank asks for a
CD unit's backup memory. Two aftermarket cards, Crash and Humpball, made no sound in either run; that
was not looked into.

## Against Mesen2 and Beetle PCE at frames 300 and 600

`scripts/m5_sweep.py`'s judge, no input: a card is "same" if every row of both pictures equals one of
the detector's frames within 8 either side. 179 cards were compared on 2026-11-19 and 300 on
2026-12-23.

| | In the sweep | With the new rule |
| --- | ---: | ---: |
| same as both | 446 | 451 |
| differs from one, same as the other | 9 | 9 |
| differs from both | 24 | 19 |
| **images** | **479** | **479** |

The second column is the sweep's count with the five cards that changed moved. The new rule was run
on 161 of the 479, not on all of them: every image that differed, and 126 that did not
([raster-line.md](raster-line.md)). 110 of the 126 were drawn at random and none changed, which puts
the rate of a change among the 318 images not run below about 2.7 % (95 %): at most about 9.

## Better or worse since the sweep of 2026-11-19

179 images are in both. **None is better and none is worse.** At frames 300 and 600 the new pictures
equal, pixel for pixel, those of the board as it was then, in its Rust transcription (pcengine-rust
`c7b9175`): 179 of 179. The Python board of that sweep (`5827480`) was rerun on 24 of them, among
them all 12 that differed from a detector then: 24 of 24 equal.

Of the two regressions that sweep left open, Pac-Land (USA) was still open in this one and is fixed
since; so is Barbarian (Atari ST), later the same day (below). The old sweep did not go past frame 600,
so nothing later can be compared.

## Causes, by number of images

Signatures and trial results are MEASURED on the emulators. Explanations are HYPOTHESIS until there
is hardware evidence. A "trial" is a scratch change to this board, not kept.

### Fixed since the sweep (6): `raster-compare`

| Image | In the sweep | With the new rule, at 300 and 600 |
| --- | --- | --- |
| Pac-Land (USA), Pac-Land (Japan) | the picture one line off below row 40 | same as both |
| Power League II | row 239 at 300, rows 185 to 226 at 600 | same as both |
| Power League III | rows 223 to 241 at 600 | same as both |
| Soldier Blade - Special Version | a few pixels at the left edge of rows 3 to 222 | same as both |
| Gradius (PC Engine Mini) | froze when started | starts and plays (seen at frame 900, in the first stage, with the presses below; the same as both detectors there since the blanking flag moved too, 99.7 % of the pixels before that) |

**Why Gradius froze.** After its 240-line display the card sets the raster compare to `$130`, the
line on which vertical blanking also begins. The board raised the raster flag at clock 0 of that line
and the blanking flag at clock 173. The interrupt handler's one status read landed just after, at
clock 176, so it returned both flags (`$24`) and cleared both. The handler serves the raster branch
first and never did its blanking work, so the main loop waited for ever. Now the raster flag comes
about 240 clocks before the blanking flag, and the read finds it alone.

**Two faults, not one.** The compare's place was wrong, and the line was counted and its scroll taken
at two different times, so a scroll byte written between them showed one line off. An earlier trial
that only moved the compare 100 clocks improved all six and spoiled Bomberman '94; with both rules
Bomberman '94 and After Burner II stay as they were. The cards are listed in
`tests/detectors/smoke-raster-2026-12-23.txt`.

### The board's own: both detectors agree against it (1)

| Group | Images | Signature | Next step |
| --- | ---: | --- | --- |
| ten-pixels | 1 | Barbarian (Atari ST): ten pixels from row 152 at 600. Cause found 2026-12-23: a VRAM write did not wait here while the video chip fetches sprites (below). Mended by huc6270-python `49ea495` | the library again, on the Rust versions |

**Barbarian (Atari ST).** While the picture of frame 600 is drawn, the game rewrites the patterns
of the sprites on the screen, 1,024 words from VRAM `$7000`, from line 152 to the end of the frame.
Each line shows a word as new or old by whether the write came before that line's sprite fetch. The
same loop has just filled `$6000` on lines 29 to 132, which have no sprites, and there Mesen2's
writes keep exactly the place in the line that ours have, all 1,024. On lines 145 to 208, which have
12 sprite patterns each, 38 of Mesen2's writes come 15 to 60 master clocks late, and every one of
those lands at the same place, 171 clocks after the sync falls. By line 208 its CPU is 1.7 lines
behind ours. A first word in the blanking is taken at once and stays pending, because the VRAM is
busy; the next word's **low** byte, written at 66 to 111, is held until about clock 126, and its high
byte follows 45 clocks later, at 171. This board lets a low byte pass (only the high byte waits,
`Vdc._data_access`), and takes the VRAM to be free in the whole blanking (`Vdc.slot_time`, U1).

Two trials, neither kept: (1) our board, with its sprite fetch shown each word at the time Mesen2
wrote it, draws Mesen2's frame 600, every pixel. (2) With the VRAM busy up to clock 171 on lines that
fetch sprites, it needs no such help: busy for the 60 or 64 dots before, it draws Mesen2's frame, every
pixel, and its waits are the same few lengths, about as often; busy for 48 dots, it draws Beetle
PCE's, every pixel. (The two detectors differ from each other by one pixel here.) OBSERVED, two
emulators.

**The lengths in trial 2 are not the chip's** (corrected 2026-12-23, after a probe card measured the
wait: [sprite-fetch.md](sprite-fetch.md)). Clock 171 is where the high byte
lands, not where the VRAM is let go. On Mesen2 the wait is 4 dots a pattern from the display's end, so
48 dots here, to clock 120, and the low byte waits too; that agrees with the manual's table for the
sprite access width. Beetle PCE has no wait that goes with the sprites, so its agreement with "48
dots" up to clock 171 was chance. The rule is in the pinned video chip since huc6270-python `49ea495`,
and with it frame 600 is Mesen2's, every pixel. Every card that writes VRAM in the blanking beside
sprites runs a little later with it, so the whole comparison is owed again; 24 cards are done.

### By design: a bare console has no such hardware (11)

| Group | Images | What they are | Trial |
| --- | ---: | --- | --- |
| no-backup-memory | 10 | Bomberman (Japan, USA, Bomberman Collection), Tiger Road (USA), Santatlantean, Lady Sword, NHK Taiheiki, Maniac Pro Wres, Ten no Koe Bank, Coryoon (below): a missing menu line, a notice, or an intro that comes sooner (U36) | with a CD unit's 2 KiB: Bomberman (Japan), Lady Sword, NHK Taiheiki and Coryoon become the same as both detectors, and Maniac Pro Wres the same as Mesen2 (Beetle shows a white screen); in Tiger Road the rows that differ change. The other four were not tried |
| asks-multitap | 1 | Bomberman - Users Battle | goes on to its match menu with a multitap (pcengine-rust-fast's `multitap` device) |

**Coryoon** was listed until 2026-12-23 as the board's own fault, `scroll-1-pixel`: rows 4 to 58, its
top scroll band, are the band of the detectors' next frame. No side has its timing a frame off. In
frame 13 the game tests bank `$F7` for backup memory. Here it finds none and goes on after about two
lines; Mesen2 has one, and the game reads its header and writes to it, which takes about 40 lines
more. In the next frame the game clears the seven counters behind its bands: here on line 5, before
the top band's raster interrupt on line 17 adds one; there on line 55, after it. The top band's
counter stays one apart for good. With
a formatted 2 KiB at bank `$F7`, as a trial, both pictures equal both detectors' in every row.
Barbarian (Atari ST) never touches bank `$F7` in its first 600 frames; its cause is another (above).

### Differs from both detectors, not run down (9)

| Group | Images | What they are | Likely cause (HYPOTHESIS) |
| --- | ---: | --- | --- |
| random-start | 5 | the star fields of Galaga '88 and '90 (USA, Hong Kong); which kangaroos run in Wallaby!! (two images) | a random seed from power-up state (U2); at 600 the two detectors also differ from each other in Wallaby!! |
| other-moment | 4 | Battle Royale, Night Creatures, Super Metal Crusher, Makai Hakkenden: the same scene at another moment of its animation | small timing differences; Makai Hakkenden is not moved by backup memory |

### Differs from one detector only (9)

Mesen2 only: After Burner II, Davis Cup Tennis, Genpei Toumaden - Kan no Ni, Madou King Granzort,
Wonder Momo. Beetle PCE only: Binary Star (C31), Ganbare! Golf Boys, Shougi Shodan Icchokusen, Youkai
Douchuuki. The other detector agrees with this board, so these come last.

## To repeat one

The comparison (needs `EMU_TOOLS_GPL`; it unpacks each card into `SCRATCH` and deletes it after):

```
python3 -I scripts/m5_sweep.py "$NO_INTRO_DIR/NEC - PC Engine - TurboGrafx-16" SCRATCH OUT.jsonl \
    --only "NAME"
```

| Group | NAME |
| --- | --- |
| raster-compare-fixed | Pac-Land (USA) |
| no-backup-memory | Lady Sword |
| random-start | Galaga '88 (Japan) |
| other-moment | Makai Hakkenden |

Barbarian (Atari ST) is in the set's "(Aftermarket)" folder.

The Gradius freeze, with no detector: before the fix the two pictures it writes are the same; now
the second is the game's black screen before its first stage.

```
unzip -p "$NO_INTRO_DIR/NEC - PC Engine - TurboGrafx-16/Gradius (Japan) (En) (PC Engine Mini).zip" |
    python scripts/m2_ours.py /dev/stdin out.pkl --frames 260 --then 400 \
    --press run@200+10 --press run@300+10
```

## How the images were sorted, and how well

The rule: "moving" if any picture changed after frame 600 with no input, else "still". A run was
flagged if it stayed black, went silent, or stood still under the script. The eye's answer replaced
the rule's where they differed (`by` in the table).

| The rule said | Checked | The eye agreed | Otherwise |
| --- | ---: | ---: | --- |
| still | 35 of 35 | 35 | |
| moving, random sample (seed 20261223, two pictures each) | 240 of 447 rows | 240 | |
| moving, flagged as still under the script | 3 of 3 | 2 | 1 freezes (Gradius, PC Engine Mini) |

- 0 failures in 240 random moving rows puts the unseen rate below about 1.25 % (95 %): at most about
  5 of the 447.
- All 482 rows were also looked over at thumbnail size, ten pictures each. That found no other
  failure, but thumbnails hide small faults.
- Puzzle Boy's scripted run is black in eight pictures in a row. The script had fallen into step with
  a menu's fade: between those frames the game is there.
- The bound is about "a game's picture came up". It says nothing of faults deep in a game.

## The full table

[compatibility.tsv](compatibility.tsv) has one row for each image and machine: `class` and `cause` as
above (`raster-compare-fixed`: `class` and `play` are the sweep's, the comparison is the new
rule's), `by` (`rule` or `eye`), `play` (whether the picture still moved after frame 1,800 under the
script), `mesen2` and `beetle` (`same`; `near`, at least 0.99 of the rows; `differs`; the worse of
frames 300 and 600), and `compared` (the date of that comparison). The three Darius rows on the
SuperGrafx were not compared.
