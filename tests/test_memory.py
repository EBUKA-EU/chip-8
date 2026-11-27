"""Verify binary ROM loading and validation against temporary files."""

import tempfile
import unittest
from pathlib import Path

from chip8.cpu import CPU
from chip8.memory import Memory


class RomLoadingTests(unittest.TestCase):
    """Check successful ROM placement and failed loads."""

    def setUp(self) -> None:
        """Create a temporary ROM file that can be reopened on Windows."""
        with tempfile.NamedTemporaryFile(
            dir=Path(__file__).resolve().parent, suffix=".ch8", delete=False
        ) as rom_file:
            self.rom_path = Path(rom_file.name)
        self.addCleanup(self.rom_path.unlink, missing_ok=True)

    def test_load_at_program_counter(self) -> None:
        """Load raw bytes at the initial PC and preserve RAM below 0x200."""
        cpu = CPU()
        cpu.memory.write_byte(0x1FF, 0xAA)
        rom = bytes.fromhex("60 FF 12 00 AB")
        self.rom_path.write_bytes(rom)

        cpu.memory.load_rom(str(self.rom_path))

        actual = bytes(
            cpu.memory.read_byte(cpu.program_counter + offset)
            for offset in range(len(rom))
        )
        self.assertEqual(cpu.program_counter, 0x200)
        self.assertEqual(actual, rom)
        self.assertEqual(cpu.memory.read_byte(0x1FF), 0xAA)
        self.assertEqual(cpu.memory.read_byte(0x050), 0xF0)

    def test_load_maximum_size_then_replace(self) -> None:
        """Accept an exact fit and clear leftover bytes on reload."""
        memory = Memory()
        self.rom_path.write_bytes(bytes([0xFF]) * 3584)
        memory.load_rom(self.rom_path)
        self.assertEqual(memory.read_byte(0xFFF), 0xFF)

        self.rom_path.write_bytes(b"\x12\x00")
        memory.load_rom(self.rom_path)
        self.assertEqual(memory.read_byte(0x200), 0x12)
        self.assertEqual(memory.read_byte(0x202), 0)
        self.assertEqual(memory.read_byte(0xFFF), 0)
        with self.assertRaises(IndexError):
            memory.read_byte(0x1000)

    def test_reject_invalid_sizes_without_modifying_ram(self) -> None:
        """Preserve loaded program data after empty or oversized ROMs."""
        memory = Memory()
        memory.write_byte(0x200, 0xAA)
        memory.write_byte(0xFFF, 0xBB)
        for rom, message in ((b"", "empty"), (bytes(3585), "3584 bytes")):
            with self.subTest(size=len(rom)):
                self.rom_path.write_bytes(rom)
                with self.assertRaisesRegex(ValueError, message):
                    memory.load_rom(self.rom_path)
                self.assertEqual(memory.read_byte(0x200), 0xAA)
                self.assertEqual(memory.read_byte(0xFFF), 0xBB)

    def test_reject_missing_file_and_directory(self) -> None:
        """Report invalid paths without replacing the existing program."""
        memory = Memory()
        memory.write_byte(0x200, 0xAA)
        self.rom_path.unlink()
        with self.assertRaises(FileNotFoundError):
            memory.load_rom(self.rom_path)
        with self.assertRaises(OSError):
            memory.load_rom(self.rom_path.parent)
        self.assertEqual(memory.read_byte(0x200), 0xAA)
