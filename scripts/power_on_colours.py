# SPDX-License-Identifier: MIT


def power_on_colours() -> list[int]:
    """Return the 512 colour table entries as they stand before any program writes them.

    The values are OBSERVED (2026-12-23, Beetle PCE run as a closed box, a card of ours that reads
    the table before writing it).
    """
    return [0x000 if (i ^ (i >> 3)) & 1 else 0x1FF for i in range(512)]
