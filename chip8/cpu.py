"""Manage processor state and step through CHIP-8 instructions."""

from dataclasses import dataclass
from random import getrandbits

from .display import Display
from .keypad import Keypad
from .memory import FONT_GLYPH_HEIGHT, FONT_START, PROGRAM_START, Memory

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
        """Create machine components and initialize processor state."""
        self.memory = Memory()
        self.display = Display()
        self.keypad = Keypad()
        self._reset_state()

    def reset(self) -> None:
        """Restore power-on state, including peripherals and timer values."""
        self.memory.reset()
        self.display.clear()
        self.keypad.reset()
        self._reset_state()

    def _reset_state(self) -> None:
        # A bytearray keeps each of the sixteen V registers in the byte range.
        self.registers = bytearray(16)
        self.index = 0
        self.program_counter = PROGRAM_START
        self.delay_timer = 0
        self.sound_timer = 0
        self._stack: list[int] = []

    def tick_timers(self, ticks: int) -> None:
        """Subtract elapsed 60 Hz ticks from both timers, stopping at zero."""
        if ticks < 0:
            raise ValueError("Elapsed timer ticks cannot be negative")
        self.delay_timer = max(0, self.delay_timer - ticks)
        self.sound_timer = max(0, self.sound_timer - ticks)

    def step(self) -> None:
        """Fetch, decode, and dispatch one instruction at the current PC.

        Advance the PC by two before dispatch so control-flow instructions
        can replace it. An out-of-bounds RAM access raises IndexError.
        An unsupported instruction raises NotImplementedError. Stack
        underflow or overflow raises IndexError or OverflowError.
        These errors leave the PC at the failed instruction.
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
        except (IndexError, NotImplementedError, OverflowError):
            self.program_counter = address
            raise

    def _execute(self, instruction: DecodedOpcode) -> None:
        x, y = instruction.x, instruction.y
        if instruction.opcode == 0x00E0:
            self.display.clear()
        elif instruction.opcode == 0x00EE:
            self.program_counter = self.pop_return_address()
        elif instruction.family == 0x1:
            self.program_counter = instruction.nnn
        elif instruction.family == 0x2:
            self.push_return_address(self.program_counter)
            self.program_counter = instruction.nnn
        elif instruction.family == 0x3:
            self._skip_if(self.registers[x] == instruction.nn)
        elif instruction.family == 0x4:
            self._skip_if(self.registers[x] != instruction.nn)
        elif instruction.family == 0x5 and instruction.n == 0:
            self._skip_if(self.registers[x] == self.registers[y])
        elif instruction.family == 0x6:
            self.registers[x] = instruction.nn
        elif instruction.family == 0x7:
            # Keep only the low eight bits of the sum.
            self.registers[x] = (self.registers[x] + instruction.nn) & 0xFF
        elif instruction.family == 0x8:
            self._execute_register_operation(instruction)
        elif instruction.family == 0x9 and instruction.n == 0:
            self._skip_if(self.registers[x] != self.registers[y])
        elif instruction.family == 0xA:
            self.index = instruction.nnn
        elif instruction.family == 0xB:
            self.program_counter = instruction.nnn + self.registers[0]
        elif instruction.family == 0xC:
            self.registers[x] = getrandbits(8) & instruction.nn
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
        elif instruction.family == 0xE and instruction.nn in (0x9E, 0xA1):
            # The VIP keyboard latch uses the low four bits of the register.
            key = self.registers[x] & 0xF
            skip_if_pressed = instruction.nn == 0x9E
            self._skip_if(self.keypad.is_pressed(key) == skip_if_pressed)
        elif instruction.family == 0xF:
            self._execute_miscellaneous(instruction)
        else:
            self._unsupported(instruction)

    def _skip_if(self, condition: bool) -> None:
        if condition:
            self.program_counter += 2

    def _execute_register_operation(self, instruction: DecodedOpcode) -> None:
        x, y = instruction.x, instruction.y
        # Read both operands first because either register can be VF.
        vx, vy = self.registers[x], self.registers[y]
        match instruction.n:
            case 0x0:
                self.registers[x] = vy
            case 0x1:
                self._write_result(x, vx | vy, 0)
            case 0x2:
                self._write_result(x, vx & vy, 0)
            case 0x3:
                self._write_result(x, vx ^ vy, 0)
            case 0x4:
                total = vx + vy
                self._write_result(x, total, int(total > 0xFF))
            case 0x5:
                self._write_result(x, vx - vy, int(vx >= vy))
            case 0x6:
                self._write_result(x, vy >> 1, vy & 1)
            case 0x7:
                self._write_result(x, vy - vx, int(vy >= vx))
            case 0xE:
                self._write_result(x, vy << 1, vy >> 7)
            case _:
                self._unsupported(instruction)

    def _write_result(self, x: int, value: int, flag: int) -> None:
        # Mask to one byte and write VF last, including when X is F.
        self.registers[x] = value & 0xFF
        self.registers[0xF] = flag

    def _execute_miscellaneous(self, instruction: DecodedOpcode) -> None:
        x = instruction.x
        value = self.registers[x]
        match instruction.nn:
            case 0x07:
                self.registers[x] = self.delay_timer
            case 0x0A:
                key = self.keypad.poll_key_wait()
                if key is None:
                    self.program_counter -= 2
                else:
                    self.registers[x] = key
            case 0x15:
                self.delay_timer = value
            case 0x18:
                self.sound_timer = value
            case 0x1E:
                # I is a 16-bit register, even though RAM occupies 4 KiB.
                self.index = (self.index + value) & 0xFFFF
            case 0x29:
                self.index = FONT_START + (value & 0xF) * FONT_GLYPH_HEIGHT
            case 0x33:
                hundreds, remainder = divmod(value, 100)
                tens, ones = divmod(remainder, 10)
                self.memory.write_bytes(self.index, bytes((hundreds, tens, ones)))
            case 0x55:
                count = x + 1
                values = bytes(self.registers[:count])
                self.memory.write_bytes(self.index, values)
                self.index = (self.index + count) & 0xFFFF
            case 0x65:
                count = x + 1
                values = bytes(
                    self.memory.read_byte(self.index + offset)
                    for offset in range(count)
                )
                self.registers[:count] = values
                self.index = (self.index + count) & 0xFFFF
            case _:
                self._unsupported(instruction)

    def _unsupported(self, instruction: DecodedOpcode) -> None:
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
