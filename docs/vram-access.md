<!-- SPDX-License-Identifier: MIT -->
# How long a CPU access to VRAM takes (2026-12-27)

**UNDER TRIAL**, on branch `farther-2026-12-27` of huc6270-python only. The rule rests on photographs of
a console; the pictures of the library neither confirm nor refute it, and two of the five control
cards each lose one frame (below).

## The evidence (TEST ROM)

The last screen of Chris Covell's CPU test, "X-cycle", times block transfers from and to VRAM. Each
ends with a colour change, so the photographs of a PC Engine show where it ended. They had never been
measured here (m1-record.md said so). The method, the columns and their precision, about 0.8 dot, are in
`tests/covell_hardware_splits.json`; the ROM and the RAM photograph agree. Dot clock 5 MHz, no sprites,
MWR `$10`.

Length of a transfer in master clocks, first loop:

| Transfer | Photograph | Mesen2 | This board before |
| --- | --- | --- | --- |
| V1a, read | 1,349 | 1,350 | 1,203 |
| V1b, write | 1,384 | 1,341 | 1,224 |
| V2a | 2,711 | 2,706 | 2,379 |
| V2b | 2,724 | 2,643 | 2,379 |
| V4a | 5,457 | 5,454 | 4,731 |
| V4b | 5,479 | 5,304 | 4,746 |

The photographs give a column, so a length modulo the line; the whole lines are taken from the
emulators.

## The rule

1. An access is done 6 dots after it is made, then at the next dot, then at the CPU's next slot.
   FITTED to the photographs. With point 2, every column is within 2.0 dots of the ROM photograph and
   4.2 of the RAM one; with 5 or 7 dots instead of 6 the worst is off by more than 100. (5 dots and a
   wait to every second dot fit as well: the two cannot be told apart.)
2. Once a line nothing is done for 8 dots. That there is such a stop: TEST ROM, no latency fits without
   one (88 dots off at best). Its length: 6 to 10 dots fit, 4 and 12 do not. **Its place is not
   settled by the photographs**: 0, 100, 141, 149 and 192 clocks after the sync falls all fit the ROM one.
   The place taken, the beginning of the VDC's horizontal sync, is Mesen2's (OBSERVED, eight line
   geometries). Beetle PCE's place and length (U33: 16 dots, 48 after the sync begins) do not fit.
3. Dots as the unit at 7 and 10 MHz: OBSERVED on Mesen2, whose own latency at 5 MHz is nearer 5 dots.

The third photograph (SSDS3) shows the same reads and faster writes: another power-up state of the chip
(U1). Not modelled.

The test's other screens agree better too, though the rule was not fitted to them: against the
photographs the seven instruction groups were 3.6 to 8.8 dots off, a spread of 5.2; now 5.6 to 8.4, a
spread of 2.8. The common offset is the raster's place and is open as before (restart.md).

## What was tried and left out

**Whole CPU cycles for a hold.** Mesen2's CPU stays on a grid of 3 clocks through every wait (OBSERVED:
17.5 million accesses of 28 cards). Rounding our holds up the same way spreads the seven groups to 5.6
dots and one of them fails the test's limit for a vertical split. The only hardware evidence speaks
against it, as built. HYPOTHESIS: right in itself, and hiding another error.

## What it did to the pictures

Against Mesen2, from the first to the last frame that the sprite-fetch wait had changed, up to 40
frames a card, each build at its own best constant distance of up to 4 frames. "Equal" is
every pixel.

| Cards | Frames | Equal before the sprite wait | Equal with it | Equal with this rule too |
| --- | --- | --- | --- | --- |
| the 28 that went farther with the sprite wait | 576 | 324 | 276 | 318 |
| the 89 others that it changed | 1,949 | 1,410 | 1,477 | 1,475 |

Of those 117 cards, 55 are nearer than with the sprite wait alone and 40 farther. That is near what
chance would give, and it is why the pictures are no judge here: a frame differs when an interrupt or a
write falls on the other side of a line or a tile, and changes of a dot move that for many cards at once.
Of the five control cards, After Burner II goes from 8 equal frames of 30 to 29, Barbarian (Commodore 64)
and Air Zonk stay, and Barbarian (Atari ST) and Barbarian (Amiga 500) lose one frame each.
