"""Manage CHIP-8 RAM, its built-in font, and ROM loading."""

from pathlib import Path

MEMORY_SIZE = 4096
PROGRAM_START = 0x200
MAX_ROM_SIZE = MEMORY_SIZE - PROGRAM_START
FONT_START = 0x050
FONT_GLYPH_HEIGHT = 5

# Each glyph has five rows. The high bits of each byte describe the
# pixels on the left. For example, 0xF0 is 11110000 in binary.
FONT = bytes.fromhex(
    "F0 90 90 90 F0 "  # 0
    "20 60 20 20 70 "  # 1
    "F0 10 F0 80 F0 "  # 2
    "F0 10 F0 10 F0 "  # 3
    "90 90 F0 10 10 "  # 4
    "F0 80 F0 10 F0 "  # 5
    "F0 80 F0 90 F0 "  # 6
    "F0 10 20 40 40 "  # 7
    "F0 90 F0 90 F0 "  # 8
    "F0 90 F0 10 F0 "  # 9
    "F0 90 F0 90 90 "  # A
    "E0 90 E0 90 E0 "  # B
    "F0 80 80 80 F0 "  # C
    "E0 90 90 90 E0 "  # D
    "F0 80 F0 80 F0 "  # E
    "F0 80 F0 80 80"   # F
)


class Memory:
    """Own the 4,096 writable bytes in the CHIP-8 address space."""

    def __init__(self) -> None:
        """Initialize RAM with the built-in font."""
        self.reset()

    def reset(self) -> None:
        """Clear RAM and restore the font at addresses 0x050 through 0x09F."""
        self._data = bytearray(MEMORY_SIZE)
        self._data[FONT_START:FONT_START + len(FONT)] = FONT

    def load_rom(self, path: str | Path) -> None:
        """Load the binary ROM at path into RAM starting at 0x200.

        Clear the rest of program memory after a successful load. Raise
        OSError if the file cannot be opened or read, or ValueError if
        the file is empty or exceeds the available space. Leave RAM
        untouched if opening, reading, or validation fails.
        """
        rom_path = Path(path)
        with rom_path.open("rb") as rom_file:
            # One extra byte is enough to detect a file too large for RAM.
            rom = rom_file.read(MAX_ROM_SIZE + 1)

        if not rom:
            raise ValueError(f"ROM is empty: {rom_path}")
        if len(rom) > MAX_ROM_SIZE:
            raise ValueError(f"ROM exceeds {MAX_ROM_SIZE} bytes: {rom_path}")

        # Replace the whole program region so a shorter ROM leaves no old data.
        self._data[PROGRAM_START:] = rom.ljust(MAX_ROM_SIZE, b"\x00")

    def read_byte(self, address: int) -> int:
        """Return the byte at address, or raise IndexError outside RAM."""
        self._check_address(address)
        return self._data[address]

    def write_byte(self, address: int, value: int) -> None:
        """Store a value from 0 through 255 at address.

        Raise IndexError if the address is outside RAM or ValueError if
        the value is outside the byte range.
        """
        self._check_address(address)
        self._data[address] = value

    def write_bytes(self, address: int, values: bytes) -> None:
        """Write consecutive bytes starting at address.

        Raise IndexError before modifying RAM if the range falls outside it.
        """
        if values:
            self._check_address(address)
            self._check_address(address + len(values) - 1)
            self._data[address:address + len(values)] = values

    def _check_address(self, address: int) -> None:
        # Python accepts negative indices, but CHIP-8 addresses start at zero.
        if not 0 <= address < MEMORY_SIZE:
            raise IndexError(f"CHIP-8 address outside RAM: {address:#x}")
