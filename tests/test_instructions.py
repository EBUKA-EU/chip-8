"""Exercise the six IBM logo instructions through the CPU entry point."""

import unittest

from chip8.cpu import CPU


class BasicInstructionTests(unittest.TestCase):
    """Check register updates, jumps, sprite drawing, and screen clearing."""

    def test_register_operations_and_jump(self) -> None:
        """Apply 6XNN, 7XNN, ANNN, and 1NNN in program order."""
        cpu = CPU()
        cpu.registers[0xF] = 1
        program = bytes.fromhex("63 FE 73 05 A3 AB 12 00")
        for address, value in enumerate(program, 0x200):
            cpu.memory.write_byte(address, value)

        cpu.step()
        self.assertEqual(cpu.registers[3], 0xFE)
        cpu.step()
        self.assertEqual(cpu.registers[3], 3)
        self.assertEqual(cpu.registers[0xF], 1)
        cpu.step()
        self.assertEqual(cpu.index, 0x3AB)
        cpu.step()
        self.assertEqual(cpu.program_counter, 0x200)

    def test_draw_collision_and_clear(self) -> None:
        """Draw from I, erase via XOR, and clear with 00E0."""
        cpu = CPU()
        cpu.index = 0x300
        cpu.registers[0xF] = 3
        cpu.registers[1] = 2
        cpu.memory.write_byte(0x300, 0xA0)
        program = bytes.fromhex("DF 11 DF 11 00 E0")
        for address, value in enumerate(program, 0x200):
            cpu.memory.write_byte(address, value)

        cpu.step()
        self.assertEqual(cpu.registers[0xF], 0)
        self.assertEqual(cpu.index, 0x300)
        self.assertEqual(
            [i for i, pixel in enumerate(cpu.display.pixels) if pixel],
            [2 * 64 + 3, 2 * 64 + 5],
        )
        # VF was overwritten by the first draw. Restore it as X to overlap.
        cpu.registers[0xF] = 3
        cpu.step()
        self.assertEqual(cpu.registers[0xF], 1)
        self.assertFalse(any(cpu.display.pixels))

        cpu.display.draw_sprite(0, 0, b"\x80")
        cpu.step()
        self.assertFalse(any(cpu.display.pixels))

    def test_draw_outside_ram_leaves_state_unchanged(self) -> None:
        """Report an invalid sprite read before drawing or changing VF."""
        cpu = CPU()
        cpu.index = 0xFFF
        cpu.registers[0xF] = 1
        cpu.memory.write_byte(0xFFF, 0xFF)
        cpu.memory.write_byte(0x200, 0xD0)
        cpu.memory.write_byte(0x201, 0x12)
        with self.assertRaises(IndexError):
            cpu.step()
        self.assertEqual(cpu.program_counter, 0x200)
        self.assertEqual(cpu.registers[0xF], 1)
        self.assertFalse(any(cpu.display.pixels))
