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

The one that freezes is Gradius (Japan) (En) (PC Engine Mini), below under `raster-compare`.

Two cards come up, then say in words that hardware is missing once RUN is pressed. Bomberman - Users
Battle asks for a multitap, and goes on to its match menu when given one. Ten no Koe Bank asks for a
CD unit's backup memory. Two aftermarket cards, Crash and Humpball, made no sound in either run; that
was not looked into.

## Against Mesen2 and Beetle PCE at frames 300 and 600

`scripts/m5_sweep.py`'s judge, no input: a card is "same" if every row of both pictures equals one of
the detector's frames within 8 either side. 179 cards were compared on 2026-11-19 and 300 on
2026-12-23.

| | Images |
| --- | ---: |
| same as both | 446 |
| differs from one, same as the other | 9 |
| differs from both | 24 |
| **images** | **479** |

## Better or worse since the sweep of 2026-11-19

179 images are in both. **None is better and none is worse.** At frames 300 and 600 the new pictures
equal, pixel for pixel, those of the board as it was then, in its Rust transcription (pcengine-rust
`c7b9175`): 179 of 179. The Python board of that sweep (`5827480`) was rerun on 24 of them, among
them all 12 that differed from a detector then: 24 of 24 equal.

So the two regressions that sweep left open, Pac-Land (USA) and Barbarian (Atari ST), are still open.
The old sweep did not go past frame 600, so nothing later can be compared.

## Causes, by number of images

Signatures and trial results are MEASURED on the emulators. Explanations are HYPOTHESIS until there
is hardware evidence. A "trial" is a scratch change to this board, not kept.

### The board's own: both detectors agree against it (8)

| Group | Images | Signature | Trial | Next step |
| --- | ---: | --- | --- | --- |
| raster-compare | 6 | a raster split one line off (Pac-Land in both regions, Power League II, Power League III), a few pixels at the left edge of rows 3 to 222 (Soldier Blade - Special Version), or a freeze (Gradius, PC Engine Mini) | **6 of 6 improve** when the compare comes 100 master clocks before the sync falls, not at it: five become the same as both detectors, and Gradius goes on. After Burner II stays the same at 300. **Bomberman '94 gets worse**: from same to 0.99 of its rows at 300 and 0.76 at 600, from row 51 | an accuracy sitting; see below |
| scroll-1-pixel | 1 | Coryoon: rows 4 to 58, the top scroll band, are one pixel to the side | not moved by the trial above | find when the game writes the band's scroll |
| ten-pixels | 1 | Barbarian (Atari ST): ten pixels from row 152 at 600 | not moved by the trial above | as in [restart.md](restart.md) |

**Why Gradius freezes.** After its 240-line display the card sets the raster compare to `$130`, the
line on which vertical blanking also begins. The board raises the raster flag at clock 0 of that line
and the blanking flag at clock 173. The interrupt handler's one status read also lands at clock 173,
so it returns both flags (`$24`) and clears both. The handler serves the raster branch first and never
does its blanking work, so the main loop waits for ever. Both detectors start the game with the same
presses. The Python board freezes the same way, so this is not a Rust fault.

**Why this group is the one to sit with.** [restart.md](restart.md) already lists the compare's
place in the line as open and fitted to emulators. These six cards say "earlier" and Bomberman '94
says "not simply earlier", so they bound the answer from both sides. A single constant does not fit.
The cards are listed in `tests/detectors/smoke-raster-2026-12-23.txt`.

### By design: a bare console has no such hardware (10)

| Group | Images | What they are | Trial |
| --- | ---: | --- | --- |
| no-backup-memory | 9 | Bomberman (Japan, USA, Bomberman Collection), Tiger Road (USA), Santatlantean, Lady Sword, NHK Taiheiki, Maniac Pro Wres, Ten no Koe Bank: a missing menu line, a notice, or an intro that comes sooner (U36) | with a CD unit's 2 KiB: Bomberman (Japan), Lady Sword and NHK Taiheiki become the same as both detectors, and Maniac Pro Wres the same as Mesen2 (Beetle shows a white screen); in Tiger Road the rows that differ change. The other four were not tried |
| asks-multitap | 1 | Bomberman - Users Battle | goes on to its match menu with a multitap (pcengine-rust-fast's `multitap` device) |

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
| raster-compare | Pac-Land (USA) |
| scroll-1-pixel | Coryoon (Japan) |
| no-backup-memory | Lady Sword |
| random-start | Galaga '88 (Japan) |
| other-moment | Makai Hakkenden |

Barbarian (Atari ST) is in the set's "(Aftermarket)" folder.

The Gradius freeze, with no detector: the two pictures it writes are the same.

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
above, `by` (`rule` or `eye`), `play` (whether the picture still moved after frame 1,800 under the
script), `mesen2` and `beetle` (`same`; `near`, at least 0.99 of the rows; `differs`; the worse of
frames 300 and 600), and `compared` (the date of that comparison). The three Darius rows on the
SuperGrafx were not compared.
