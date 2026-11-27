# CHIP-8 Technical Notes

## Memory and CPU state

The emulator models 4,096 bytes of RAM at addresses `0x000` through `0xFFF`. A standard program starts at `0x200`, immediately above the first 512 bytes that the original COSMAC VIP used for its interpreter. Some historical variants, such as the ETI-660, used a different program start (`0x600`). This project uses `0x200` for standard ROMs. The emulator will put its built-in hexadecimal font at `0x050`. Each digit from 0 through F uses five bytes, one per sprite row, so the 80-byte table ends at `0x09F`. With that layout, the address of glyph A is `0x050 + 5 * 0xA = 0x082`. [1] [2] [3]

The sixteen 8-bit registers `V0` through `VF` each hold values from 0 to 255. Programs use them for values like coordinates, key numbers, and counters. Some instructions also write a flag into `VF`. For example, `8XY4` stores the low eight bits of the sum in `VX` and sets `VF` to 1 if the sum exceeded 255. Adding 250 and 10 leaves 4 in the result register and sets the carry flag. A sprite draw uses `VF` to report a collision. [1] [2]

The index register `I` holds an address. For example, it points to the first byte of a sprite when a draw instruction runs. The program counter (PC) holds the address of the next instruction to fetch. It starts at `0x200`. A subroutine call saves the address where execution should resume and jumps to the subroutine. The stack holds these saved return addresses in last-in, first-out order, so a return can resume the most recent unfinished call. [1] [2]

## Timers, display, and keypad

The delay and sound timers each hold an 8-bit value. Each timer decrements by one at 60 Hz while it is positive and stops at zero. Programs can use the delay timer to measure time and the sound timer to request a tone. The emulator will show a sound indicator while the sound timer is positive. A value of 60 lasts about one second, regardless of how many instructions the CPU executes in that time. [1] [2]

The display is a 64 × 32 grid of monochrome pixels. `DXYN` reads `N` sprite rows from memory starting at `I` and draws them at coordinates stored in `VX` and `VY`. Each byte encodes eight horizontal pixels, with the most significant bit on the left. XOR leaves a screen pixel alone when the sprite bit is 0 and flips it when the sprite bit is 1. If any lit pixel is flipped off, the instruction sets `VF` to 1. Otherwise it sets `VF` to 0. Drawing the same sprite twice at the same position restores the affected pixels to their earlier values. [1] [2]

The keypad represents hexadecimal values 0 through F. An instruction can check whether a given key is down or wait for input and save a key value in a register. The planned keyboard mapping preserves the four-by-four layout.

```text
CHIP-8 keypad    Computer keyboard
1 2 3 C          1 2 3 4
4 5 6 D          Q W E R
7 8 9 E          A S D F
A 0 B F          Z X C V
```

## Fetch, decode, and execute

1. **Fetch.** Read the byte at PC and the byte at PC + 1. CHIP-8 defines instructions as 16-bit values, so two 8-bit bytes form one opcode. Shift the first byte left by eight bits and combine it with the second using bitwise OR. Bytes `0x6A` and `0x2F` become `0x6A2F`.
2. **Decode.** Interpret the opcode as four hexadecimal digits, each representing four bits. In `6XNN`, the leading `6` selects a register assignment, `X` selects the register, and `NN` supplies the value.
3. **Execute.** `0x6A2F` stores `0x2F` in `VA`. The normal next instruction is two addresses later. Jumps, calls, returns, and conditional skips change where execution goes next. [1] [2]

| Field | Bits selected | Typical use |
| --- | --- | --- |
| `NNN` | Low 12 bits, `opcode & 0x0FFF` | Address |
| `NN` | Low 8 bits, `opcode & 0x00FF` | Immediate value |
| `N` | Low 4 bits, `opcode & 0x000F` | Sprite height or instruction selector |
| `X` | Second digit, `(opcode & 0x0F00) >> 8` | Register number |
| `Y` | Third digit, `(opcode & 0x00F0) >> 4` | Register number |

The IBM logo test exercises basic instruction execution and drawing. Corax+ checks a broader set of instructions, and the Flags test checks arithmetic flags and register interactions. Their documented outputs will be used to verify the emulator as it develops. [4]

## References

1. [RCA COSMAC VIP Instruction Manual (1978), section III and appendices](https://bitsavers.computerhistory.org/components/rca/cosmac/COSMAC_VIP_Instruction_Manual_1978.pdf)
2. [Tobias V. I. Langhoff, Guide to making a CHIP-8 emulator](https://tobiasvl.github.io/blog/write-a-chip-8-emulator/)
3. [CHIP-8 extensions and compatibility, including ETI-660 CHIP-8](https://chip-8.github.io/extensions/)
4. [Timendus, CHIP-8 test suite](https://github.com/Timendus/chip8-test-suite)
