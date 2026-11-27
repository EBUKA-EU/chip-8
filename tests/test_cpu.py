"""Verify CHIP-8 state, stack operations, and instruction stepping."""

import unittest
from unittest.mock import patch

from chip8.cpu import CPU, DecodedOpcode
from chip8.memory import Memory


class MemoryTests(unittest.TestCase):
    """Check the memory map and byte access."""

    def test_initial_memory_and_font(self) -> None:
        """Check zeroed RAM and the full 80-byte hexadecimal font region."""
        memory = Memory()
        expected_font = bytes.fromhex(
            "F0909090F0 2060202070 F010F080F0 F010F010F0 "
            "9090F01010 F080F010F0 F080F090F0 F010204040 "
            "F090F090F0 F090F010F0 F090F09090 E090E090E0 "
            "F0808080F0 E0909090E0 F080F080F0 F080F08080"
        )
        actual = bytes(memory.read_byte(address) for address in range(4096))
        self.assertEqual(actual, bytes(0x50) + expected_font + bytes(0xF60))

    def test_byte_access_checks_bounds(self) -> None:
        """Accept both RAM endpoints and reject invalid addresses and values."""
        memory = Memory()
        for address, value in ((0, 1), (0xFFF, 255)):
            memory.write_byte(address, value)
            self.assertEqual(memory.read_byte(address), value)
        for address in (-1, 0x1000):
            with self.subTest(address=address):
                with self.assertRaises(IndexError):
                    memory.read_byte(address)
                with self.assertRaises(IndexError):
                    memory.write_byte(address, 0)
        for value in (-1, 256):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    memory.write_byte(0, value)
        self.assertEqual(memory.read_byte(0), 1)


class CPUTests(unittest.TestCase):
    """Check processor state and return-address operations."""

    def test_initial_state(self) -> None:
        """Check that registers and stack start empty and PC starts at 0x200."""
        cpu = CPU()
        self.assertEqual(cpu.registers, bytes(16))
        self.assertEqual(cpu.index, 0)
        self.assertEqual(cpu.program_counter, 0x200)
        self.assertEqual(cpu.stack_pointer, 0)

    def test_reset_restores_cpu_and_memory(self) -> None:
        """Change processor state and RAM, then verify reset restores both."""
        cpu = CPU()
        cpu.registers[0] = 17
        cpu.registers[15] = 1
        cpu.index = 0x330
        cpu.program_counter = 0x250
        cpu.push_return_address(0x202)
        cpu.memory.write_byte(0x050, 0)
        cpu.memory.write_byte(0x200, 0x61)
        cpu.display.draw_sprite(0, 0, b"\x80")

        cpu.reset()

        self.assertEqual(cpu.registers, bytes(16))
        self.assertEqual(cpu.index, 0)
        self.assertEqual(cpu.program_counter, 0x200)
        self.assertEqual(cpu.stack_pointer, 0)
        self.assertEqual(cpu.memory.read_byte(0x050), 0xF0)
        self.assertEqual(cpu.memory.read_byte(0x200), 0)
        self.assertFalse(any(cpu.display.pixels))

    def test_stack_order_and_capacity(self) -> None:
        """Pop in reverse order and detect overflow and underflow."""
        cpu = CPU()
        addresses = list(range(0x202, 0x222, 2))
        for address in addresses:
            cpu.push_return_address(address)
        self.assertEqual(cpu.stack_pointer, 16)
        with self.assertRaises(OverflowError):
            cpu.push_return_address(0x222)
        self.assertEqual(cpu.stack_pointer, 16)

        popped = [cpu.pop_return_address() for _ in addresses]
        self.assertEqual(popped, addresses[::-1])
        self.assertEqual(cpu.stack_pointer, 0)
        with self.assertRaises(IndexError):
            cpu.pop_return_address()

    def test_step_fetches_and_decodes_consecutive_opcodes(self) -> None:
        """Send each big-endian opcode and its fields to the execution hook."""
        cpu = CPU()
        for address, value in enumerate(bytes.fromhex("DA B5 6C 2F"), 0x200):
            cpu.memory.write_byte(address, value)

        with patch.object(cpu, "_execute") as execute:
            cpu.step()
            execute.assert_called_once_with(
                DecodedOpcode(0xDAB5, 0xD, 0xA, 0xB, 5, 0xB5, 0xAB5)
            )
            self.assertEqual(cpu.program_counter, 0x202)
            execute.reset_mock()

            cpu.step()
            execute.assert_called_once_with(
                DecodedOpcode(0x6C2F, 6, 0xC, 2, 0xF, 0x2F, 0xC2F)
            )
            self.assertEqual(cpu.program_counter, 0x204)

    def test_step_allows_handler_to_change_program_counter(self) -> None:
        """Expose the next sequential address and retain a handler's jump."""
        cpu = CPU()

        def execute_jump(instruction: DecodedOpcode) -> None:
            self.assertEqual(instruction.opcode, 0x1234)
            self.assertEqual(cpu.program_counter, 0x202)
            cpu.program_counter = instruction.nnn

        cpu.memory.write_byte(0x200, 0x12)
        cpu.memory.write_byte(0x201, 0x34)
        with patch.object(cpu, "_execute", side_effect=execute_jump):
            cpu.step()
        self.assertEqual(cpu.program_counter, 0x234)

    def test_step_preserves_pc_on_unsupported_opcode(self) -> None:
        """Report the unsupported opcode and preserve the faulting address."""
        cpu = CPU()
        cpu.memory.write_byte(0x200, 0xFF)
        cpu.memory.write_byte(0x201, 0xFF)

        with self.assertRaisesRegex(NotImplementedError, "0xffff"):
            cpu.step()
        self.assertEqual(cpu.program_counter, 0x200)

    def test_step_rejects_fetch_past_end_of_ram(self) -> None:
        """An incomplete two-byte fetch leaves the PC at the first byte."""
        cpu = CPU()
        cpu.program_counter = 0xFFF
        with self.assertRaisesRegex(IndexError, "0x1000"):
            cpu.step()
        self.assertEqual(cpu.program_counter, 0xFFF)
