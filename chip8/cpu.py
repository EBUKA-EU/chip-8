"""Manage processor state and step through CHIP-8 instructions."""

from dataclasses import dataclass

from .display import Display
from .memory import PROGRAM_START, Memory

STACK_CAPACITY = 16


@dataclass(frozen=True)
class DecodedOpcode:
    """Hold an opcode and its overlapping CHIP-8 instruction fields."""

    opcode: int
    family: int
    x: int
    y: int
    n: int
    nn: int
    nnn: int


class CPU:
    """Own the registers, program counter, and subroutine stack."""

    def __init__(self) -> None:
        """Create memory and a display, then initialize processor state."""
        self.memory = Memory()
        self.display = Display()
        self._reset_state()

    def reset(self) -> None:
        """Restore processor state, RAM with its font, and a blank display."""
        self.memory.reset()
        self.display.clear()
        self._reset_state()

    def _reset_state(self) -> None:
        # A bytearray keeps each of the sixteen V registers in the byte range.
        self.registers = bytearray(16)
        self.index = 0
        self.program_counter = PROGRAM_START
        self._stack: list[int] = []

    def step(self) -> None:
        """Fetch, decode, and dispatch one instruction at the current PC.

        Advance the PC by two before dispatch so control-flow instructions
        can replace it. An out-of-bounds RAM access raises IndexError.
        An unsupported instruction raises NotImplementedError. Both
        errors leave the PC at the failed instruction.
        """
        address = self.program_counter
        high_byte = self.memory.read_byte(address)
        low_byte = self.memory.read_byte(address + 1)
        # Make room for the low byte, then combine the two bytes with OR.
        opcode = (high_byte << 8) | low_byte

        # Each mask keeps only the bits for one field. Shifting the masked
        # register fields right makes them usable as indices from 0 to 15.
        instruction = DecodedOpcode(
            opcode=opcode,
            family=opcode >> 12,
            x=(opcode & 0x0F00) >> 8,
            y=(opcode & 0x00F0) >> 4,
            n=opcode & 0x000F,
            nn=opcode & 0x00FF,
            nnn=opcode & 0x0FFF,
        )

        self.program_counter = address + 2
        try:
            self._execute(instruction)
        except (IndexError, NotImplementedError):
            self.program_counter = address
            raise

    def _execute(self, instruction: DecodedOpcode) -> None:
        x, y = instruction.x, instruction.y
        if instruction.opcode == 0x00E0:
            self.display.clear()
        elif instruction.family == 0x1:
            self.program_counter = instruction.nnn
        elif instruction.family == 0x6:
            self.registers[x] = instruction.nn
        elif instruction.family == 0x7:
            # Keep only the low eight bits of the sum.
            self.registers[x] = (self.registers[x] + instruction.nn) & 0xFF
        elif instruction.family == 0xA:
            self.index = instruction.nnn
        elif instruction.family == 0xD:
            rows = bytes(
                self.memory.read_byte(self.index + offset)
                for offset in range(instruction.n)
            )
            collision = self.display.draw_sprite(
                self.registers[x], self.registers[y], rows
            )
            # Read both coordinates before writing VF, since X or Y can be F.
            self.registers[0xF] = int(collision)
        else:
            raise NotImplementedError(
                f"Unsupported opcode {instruction.opcode:#06x}"
            )

    @property
    def stack_pointer(self) -> int:
        """Return the number of saved return addresses on the stack."""
        return len(self._stack)

    def push_return_address(self, address: int) -> None:
        """Save the address to resume at after returning from a subroutine.

        Raise OverflowError if the stack already holds sixteen addresses.
        """
        if self.stack_pointer == STACK_CAPACITY:
            raise OverflowError("CHIP-8 return stack is full")
        self._stack.append(address)

    def pop_return_address(self) -> int:
        """Return the most recent saved address, or raise IndexError if empty."""
        if not self._stack:
            raise IndexError("CHIP-8 return stack is empty")
        return self._stack.pop()
