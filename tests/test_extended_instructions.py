"""Exercise the remaining portable CHIP-8 opcodes through CPU.step."""

import unittest
from unittest.mock import patch

from chip8.cpu import CPU


class ExtendedInstructionTests(unittest.TestCase):
    """Verify control flow, register operations, and machine-state opcodes."""

    def setUp(self) -> None:
        """Create a fresh CPU for each test."""
        self.cpu = CPU()

    def _run(self, opcode: int, address: int = 0x200) -> None:
        self.cpu.program_counter = address
        self.cpu.memory.write_byte(address, opcode >> 8)
        self.cpu.memory.write_byte(address + 1, opcode & 0xFF)
        self.cpu.step()

    def test_calls_and_offset_jump(self) -> None:
        """Return to the caller and use V0 for BNNN."""
        self._run(0x2300)
        self.assertEqual(self.cpu.program_counter, 0x300)
        self.assertEqual(self.cpu.stack_pointer, 1)
        self._run(0x00EE, 0x300)
        self.assertEqual(self.cpu.program_counter, 0x202)
        self.assertEqual(self.cpu.stack_pointer, 0)
        self.cpu.registers[0] = 4
        self.cpu.registers[3] = 6
        self._run(0xB300)
        self.assertEqual(self.cpu.program_counter, 0x304)

    def test_conditional_skips(self) -> None:
        """Check both outcomes for each immediate and register comparison."""
        self.cpu.registers[1] = 3
        for opcode, vy, skips in (
            (0x3103, 0, True), (0x3104, 0, False),
            (0x4104, 0, True), (0x4103, 0, False),
            (0x5120, 3, True), (0x5120, 4, False),
            (0x9120, 4, True), (0x9120, 3, False),
        ):
            with self.subTest(opcode=hex(opcode), vy=vy):
                self.cpu.registers[2] = vy
                self._run(opcode)
                self.assertEqual(
                    self.cpu.program_counter, 0x204 if skips else 0x202
                )

    def test_register_operations(self) -> None:
        """Check byte results, carry, no-borrow, and VIP shift flags."""
        for op, vx, vy, result, flag in (
            (0x0, 0x0F, 0x33, 0x33, 1),
            (0x1, 0x0F, 0x33, 0x3F, 0),
            (0x2, 0x0F, 0x33, 0x03, 0),
            (0x3, 0x0F, 0x33, 0x3C, 0),
            (0x4, 250, 10, 4, 1), (0x4, 2, 3, 5, 0),
            (0x5, 4, 4, 0, 1), (0x5, 4, 5, 255, 0),
            (0x6, 0, 5, 2, 1),
            (0x7, 4, 4, 0, 1), (0x7, 5, 4, 255, 0),
            (0xE, 0, 0x81, 2, 1),
        ):
            with self.subTest(op=op, vx=vx, vy=vy):
                self.cpu.registers[1:3] = bytes((vx, vy))
                self.cpu.registers[0xF] = 1
                self._run(0x8120 | op)
                self.assertEqual(self.cpu.registers[1], result)
                self.assertEqual(self.cpu.registers[0xF], flag)

    def test_arithmetic_reads_vf_before_writing_flag(self) -> None:
        """Use VF as an operand and keep the flag when VF is the target."""
        self.cpu.registers[1] = 250
        self.cpu.registers[0xF] = 10
        self._run(0x81F4)
        self.assertEqual(self.cpu.registers[1], 4)
        self.assertEqual(self.cpu.registers[0xF], 1)
        self._run(0x8F14)
        self.assertEqual(self.cpu.registers[0xF], 0)

    def test_random_mask(self) -> None:
        """Mask a deterministic eight-bit draw with NN."""
        with patch("chip8.cpu.getrandbits", return_value=0xCA) as random_byte:
            self._run(0xC23C)
        random_byte.assert_called_once_with(8)
        self.assertEqual(self.cpu.registers[2], 0x08)

    def test_reject_invalid_variants_and_native_call(self) -> None:
        """Reject undefined suffixes and the hardware-specific 0NNN call."""
        for opcode in (0x5121, 0x9121, 0x8128, 0x0123, 0xE1EE, 0xF1FF):
            with self.subTest(opcode=hex(opcode)):
                with self.assertRaises(NotImplementedError):
                    self._run(opcode)
                self.assertEqual(self.cpu.program_counter, 0x200)

    def test_index_font_and_bcd(self) -> None:
        """Address a glyph and write each decimal digit into its own byte."""
        self.cpu.registers[1] = 0xAB
        self._run(0xF129)
        self.assertEqual(self.cpu.index, 0x050 + 0xB * 5)

        self.cpu.registers[1] = 207
        self.cpu.registers[0xF] = 1
        self.cpu.index = 0xFFF
        self._run(0xF11E)
        self.assertEqual(self.cpu.index, 0x10CE)
        self.assertEqual(self.cpu.registers[0xF], 1)

        self.cpu.index = 0x300
        self._run(0xF133)
        self.assertEqual(self.cpu.index, 0x300)
        self.assertEqual(
            [self.cpu.memory.read_byte(i) for i in range(0x300, 0x303)],
            [2, 0, 7],
        )

    def test_bulk_register_transfers_advance_index(self) -> None:
        """Transfer V0 through VX inclusively in both directions."""
        self.cpu.registers[:4] = bytes((0x20, 0xA0, 0xFF, 7))
        self.cpu.index = 0x300
        self._run(0xF255)
        self.assertEqual(self.cpu.index, 0x303)
        self.assertEqual(self.cpu.memory.read_byte(0x303), 0)

        self.cpu.registers[:3] = bytes(3)
        self.cpu.index = 0x300
        self._run(0xF265)
        self.assertEqual(self.cpu.index, 0x303)
        self.assertEqual(self.cpu.registers[:4], bytes((0x20, 0xA0, 0xFF, 7)))

    def test_invalid_transfers_do_not_write_partial_results(self) -> None:
        """Keep registers, RAM, I, and PC intact on a range error."""
        self.cpu.index = 0xFFF
        self.cpu.memory.write_byte(0xFFF, 0xAB)
        self.cpu.registers[:2] = b"\x23\x89"
        for opcode in (0xF133, 0xF155, 0xF165):
            with self.subTest(opcode=hex(opcode)):
                with self.assertRaises(IndexError):
                    self._run(opcode)
                self.assertEqual(self.cpu.memory.read_byte(0xFFF), 0xAB)
                self.assertEqual(self.cpu.registers[:2], b"\x23\x89")
                self.assertEqual(self.cpu.index, 0xFFF)
                self.assertEqual(self.cpu.program_counter, 0x200)

    def test_timer_registers_and_reset(self) -> None:
        """Move values between V registers and timers and clear on reset."""
        self.cpu.registers[1:3] = bytes((120, 60))
        self._run(0xF115)
        self._run(0xF218)
        self._run(0xF307)
        self.assertEqual(self.cpu.delay_timer, 120)
        self.assertEqual(self.cpu.sound_timer, 60)
        self.assertEqual(self.cpu.registers[3], 120)
        self.cpu.keypad.set_key(0xA, True)
        self.cpu.reset()
        self.assertEqual(self.cpu.delay_timer, 0)
        self.assertEqual(self.cpu.sound_timer, 0)
        self.assertFalse(self.cpu.keypad.is_pressed(0xA))

    def test_key_skips_for_pressed_and_released_key(self) -> None:
        """EX9E and EXA1 use the low nibble of the key register."""
        self.cpu.registers[1] = 0xBA
        for pressed in (True, False):
            self.cpu.keypad.set_key(0xA, pressed)
            for opcode, skips in ((0xE19E, pressed), (0xE1A1, not pressed)):
                with self.subTest(opcode=hex(opcode), pressed=pressed):
                    self._run(opcode)
                    self.assertEqual(
                        self.cpu.program_counter, 0x204 if skips else 0x202
                    )

    def test_key_wait_requires_new_press_and_release(self) -> None:
        """FX0A blocks on held keys and captures key zero between steps."""
        keypad = self.cpu.keypad
        self.cpu.registers[1] = 0xFF
        keypad.set_key(0xA, True)
        self._run(0xF10A)
        keypad.set_key(0xA, True)
        keypad.set_key(0xA, False)
        self.cpu.step()
        self.assertEqual(self.cpu.program_counter, 0x200)
        keypad.set_key(0, True)
        self.cpu.step()
        self.assertEqual(self.cpu.program_counter, 0x200)
        self.assertEqual(self.cpu.registers[1], 0xFF)
        keypad.set_key(1, True)
        keypad.set_key(1, False)
        self.cpu.step()
        self.assertEqual(self.cpu.program_counter, 0x200)
        keypad.set_key(0, False)
        self.cpu.step()
        self.assertEqual(self.cpu.program_counter, 0x202)
        self.assertEqual(self.cpu.registers[1], 0)
