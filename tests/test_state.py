# SPDX-License-Identifier: MIT
"""Save states (state.py): a saved and loaded run continues as the run that was not interrupted."""

from __future__ import annotations

import hashlib
import json
import sys
import zlib
from pathlib import Path

import pytest

from pcengine_python import pads
from pcengine_python.board import Board
from pcengine_python.cards import PopulousCard, RomCard, Sf2Card, TennokoeCard
from pcengine_python.machine import PC_ENGINE, TURBOGRAFX_16
from pcengine_python.state import FORMAT, VERSION, StateError, load_state, save_state
from pcengine_python.system import build

pytestmark = pytest.mark.needs_cpu

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from state_roundtrip import roundtrip  # noqa: E402

COVELL = ROOT / "tests/test_roms/CPU_Test/CPU_Test_10.pce"


def system_with(card, machine=PC_ENGINE):
    return build(Board(machine, card=card, pad=pads.Pad2()))


def image(size=0x2000, fill=0xEA):
    """A card image that is only its reset vector (to $E000) and a fill."""
    data = bytearray([fill]) * size
    data[-2:] = b"\x00\xe0"
    return bytes(data)


def program() -> bytes:
    """A card that does something: counts in work RAM and writes the count to the VCE's colour
    table and a PSG register, for ever (so a state has RAM, a palette and sound to carry)."""
    code = bytes.fromhex(
        "78"  # SEI
        "a9ff5302"  # LDA #$FF; TAM #$02: the hardware page at $2000
        "a9f85304"  # LDA #$F8; TAM #$04: work RAM at $4000
        "ee0040"  # loop ($E009): INC $4000
        "ad0040"  # LDA $4000
        "8d0224"  # STA $2402 (VCE colour address, low)
        "8d0424"  # STA $2404 (VCE colour data, low)
        "8d0628"  # STA $2806 (PSG channel data)
        "4c09e0"  # JMP loop
    )
    data = bytearray([0xEA]) * 0x2000
    data[: len(code)] = code
    data[-2:] = b"\x00\xe0"
    return bytes(data)


def test_a_loaded_run_continues_bus_cycle_for_bus_cycle():
    def make():
        pad = pads.Pad2()
        board = Board(card=RomCard(program()), pad=pad)
        return board, lambda: build(board), pad

    passed, what = roundtrip(make, at=2, to=4, extra=777)
    assert passed, what


@pytest.mark.skipif(not COVELL.exists(), reason="Covell's CPU test is fetched, not tracked")
def test_a_loaded_run_of_covells_cpu_test_continues_the_same():
    def make():
        pad = pads.Pad2()
        board = Board(card=RomCard(COVELL.read_bytes()), pad=pad)
        return board, lambda: build(board), pad

    passed, what = roundtrip(make, at=2, to=4, extra=777)
    assert passed, what


def test_a_state_holds_no_rom_bytes_and_names_only_this_package_and_its_chip_cores():
    system = system_with(RomCard(program()))
    system.run_frame()
    body = json.loads(zlib.decompress(save_state(system)))
    assert body["format"] == FORMAT and body["packages"] == [
        "huc6270_python",
        "huc6280_psg_python",
        "pcengine_python",
    ]
    card = body["board"]["fields"]["slot"]["fields"]["card"]["fields"]["data"]
    assert set(card) == {"rom", "length"} and card["length"] == len(program())


def test_a_state_of_the_older_format_is_refused_and_the_system_left_as_it_was():
    """Version 1 kept other fields of the video chip: it would load without a word and draw the
    line in progress by flags of another moment."""
    system = system_with(RomCard(program()))
    system.run_frame()
    body = json.loads(zlib.decompress(save_state(system)))
    assert body["version"] == VERSION == 2
    body["version"] = 1
    old = zlib.compress(json.dumps(body).encode())
    other = system_with(RomCard(program()))
    before = save_state(other)
    with pytest.raises(StateError, match=r"version 1, and this is version 2: .*an older"):
        load_state(other, old)
    assert save_state(other) == before


def test_the_saved_field_names_are_the_ones_this_version_was_given_for():
    """If this fails, a saved attribute was added, removed or renamed, here or in a core: raise
    `state.VERSION`, then put the new digest here."""
    system = system_with(RomCard(program()))
    system.run_frame()
    body = json.loads(zlib.decompress(save_state(system)))
    names = {f"cpu.{name}" for name in body["cpu"]}

    def walk(value):
        if isinstance(value, dict):
            if isinstance(value.get("fields"), dict):
                kind = value.get("object") or value.get("value")
                names.update(f"{kind}.{name}" for name in value["fields"])
            for item in value.values():
                walk(item)
        elif isinstance(value, list):
            for item in value:
                walk(item)

    walk(body["board"])
    digest = hashlib.sha1("\n".join(sorted(names)).encode()).hexdigest()[:12]
    assert (VERSION, len(names), digest) == (2, 192, "2b9834372bbd")


def test_the_mappers_registers_and_ram_come_back():
    sf2 = system_with(Sf2Card(image(0x280000)))
    sf2.board.slot.card.page = 2
    other = system_with(Sf2Card(image(0x280000)))
    load_state(other, save_state(sf2))
    assert other.board.slot.card.page == 2

    populous = system_with(PopulousCard(image(0x80000)))
    populous.board.slot.card.ram[0x1234] = 0x5A
    other = system_with(PopulousCard(image(0x80000)))
    load_state(other, save_state(populous))
    assert other.board.slot.card.ram[0x1234] == 0x5A

    tennokoe = system_with(TennokoeCard(image()))
    tennokoe.board.slot.card.locked = False
    tennokoe.board.slot.card.ram[7] = 0x33
    other = system_with(TennokoeCard(image()))
    load_state(other, save_state(tennokoe))
    assert other.board.slot.card.locked is False and other.board.slot.card.ram[7] == 0x33


def test_loading_keeps_the_wiring_and_the_shared_objects():
    system = system_with(RomCard(program()))
    system.run_frame()
    other = system_with(RomCard(program()))
    board = other.board
    before = (board.vdc, board.vce, board.psg, board.cpu, board.machine, board.slot.card.data)
    load_state(other, save_state(system))
    after = (board.vdc, board.vce, board.psg, board.cpu, board.machine, board.slot.card.data)
    assert all(a is b for a, b in zip(before, after, strict=True))
    assert board.vdcs[0] is board.vdc and board.mixer.sources is board.audio_sources
    assert board.mclk == system.board.mclk and other.frame == system.frame


def test_a_state_of_something_else_is_refused():
    system = system_with(RomCard(program()))
    state = save_state(system)
    with pytest.raises(StateError, match="not a save state"):
        load_state(system, b"not zlib")
    with pytest.raises(StateError, match="not a pcengine-python state"):
        load_state(system, zlib.compress(b'{"format": "another"}'))
    body = json.loads(zlib.decompress(state))
    body["version"] = 0
    with pytest.raises(StateError, match="version 0"):
        load_state(system, zlib.compress(json.dumps(body).encode()))
    with pytest.raises(StateError, match="of the PC Engine, not the TurboGrafx-16"):
        load_state(system_with(RomCard(program()), TURBOGRAFX_16), state)
    with pytest.raises(StateError, match="another ROM image"):
        load_state(system_with(RomCard(image(len(program())))), state)
    body = json.loads(zlib.decompress(state))
    body["packages"].append("an_addon_python")
    with pytest.raises(StateError, match="needs an_addon_python"):
        load_state(system, zlib.compress(json.dumps(body).encode()))


@pytest.mark.parametrize("field, value", [("halted", True), ("opcode", 300), ("unknown", 0)])
def test_a_cpu_part_the_cpu_refuses_is_a_state_error_and_nothing_is_loaded(field, value):
    system = system_with(RomCard(program()))
    system.run_frame()
    body = json.loads(zlib.decompress(save_state(system)))
    body["cpu"][field] = value
    other = system_with(RomCard(program()))
    before = save_state(other)
    with pytest.raises(StateError, match=f"CPU part is refused: .*{field}"):
        load_state(other, zlib.compress(json.dumps(body).encode()))
    assert save_state(other) == before


def test_a_state_names_no_class_outside_the_registered_packages():
    system = system_with(RomCard(program()))
    body = json.loads(zlib.decompress(save_state(system)))
    body["board"]["fields"]["ram"] = {"object": "subprocess.Popen", "fields": {}}
    with pytest.raises(StateError, match="not a class a state may hold"):
        load_state(system, zlib.compress(json.dumps(body).encode()))
