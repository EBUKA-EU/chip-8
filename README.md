# CHIP-8 Emulator

A Python project for Programming for AI Assignment 2, Question 3. It runs ROMs in a scaled Tkinter window with keyboard controls and 60 Hz timers.

## Project structure

| Path | Responsibility |
| --- | --- |
| `chip8/memory.py` | Own the 4,096-byte address space, install the font, and load ROM bytes. |
| `chip8/cpu.py` | Own registers, the program counter and the stack. Fetch, decode, and execute one instruction per step. |
| `chip8/display.py` | Own the 64 × 32 pixel buffer and implement sprite drawing and collision detection. |
| `chip8/keypad.py` | Track the pressed and released state of the sixteen CHIP-8 keys. |
| `chip8/timers.py` | Count down the delay and sound timers at 60 Hz using elapsed time. |
| `chip8/main.py` | Accept a ROM path, map keyboard events, schedule CPU and timer updates, and render pixels and sound status in Tkinter. |
| `tests/` | Use standard-library `unittest` to exercise the core without opening a window. |

The CPU reads two instruction bytes from memory, decodes them, and updates the relevant machine state. Tkinter displays the pixel buffer at a larger scale and translates host keyboard events into hexadecimal key values. The tests can step the CPU and inspect the result without opening a window.

## Local setup

Use Python 3.13 with Tkinter. The emulator uses the Python standard library. Run the following in PowerShell to check Tkinter. The default Python 3.15 installation in this workspace has a Tkinter ABI mismatch, so use the explicit launcher below.

```powershell
py -3.13 -c "import tkinter; print(tkinter.TkVersion)"
```

From the repository root, launch the emulator with a ROM path. For example, save the IBM logo ROM as `roms/2-ibm-logo.ch8` and run the command below. Close the window to exit. [Timendus IBM logo ROM](https://github.com/Timendus/chip8-test-suite#ibm-logo)

```powershell
py -3.13 -m chip8.main roms/2-ibm-logo.ch8
```

The display scales each CHIP-8 pixel to a 10 × 10 square. Tkinter schedules short CPU batches and redraws when the pixel buffer changes.

## Controls and sound

With the emulator window focused, use the computer keys on the left to send the CHIP-8 keys on the right.

```text
Computer keyboard    CHIP-8 keypad
1 2 3 4              1 2 3 C
Q W E R              4 5 6 D
A S D F              7 8 9 E
Z X C V              A 0 B F
```

The status below the display reads `Sound: on` while the sound timer is positive. Both timers count down at 60 Hz independently of CPU batches, including while an instruction waits for a key.

## Automated tests

Run all 32 tests from the repository root. The tests cover RAM, ROM loading, CPU behavior, sprite drawing, keypad state, and timer scheduling.

```powershell
py -3.13 -m unittest discover -s tests -v
```

## ROM verification

Save the linked ROM files under `roms/` and run these commands from the repository root. Close each window before launching the next.

| ROM | Launch command | Verified result |
| --- | --- | --- |
| [IBM logo](https://github.com/Timendus/chip8-test-suite#ibm-logo) | `py -3.13 -m chip8.main roms/2-ibm-logo.ch8` | Logo matched the reference image. |
| [Corax+](https://github.com/Timendus/chip8-test-suite#corax-opcode-test) | `py -3.13 -m chip8.main "roms/3-corax+.ch8"` | Opcode results matched the reference image. |
| [Flags](https://github.com/Timendus/chip8-test-suite#flags-test) | `py -3.13 -m chip8.main roms/4-flags.ch8` | Flag results matched the reference image. |
| [down8 ROM](https://github.com/JohnEarnest/chip8Archive/blob/master/roms/down8.ch8) | `py -3.13 -m chip8.main roms/down8.ch8` | Title, help, falling gameplay, and left/right movement verified. |

To play *down8*, press and release **W** on the title screen, then press and release **W** again on the help screen. Use **A** and **D** to steer. The game is by tinaun and is distributed under CC0 through the archive. [CHIP-8 Community Archive](https://github.com/JohnEarnest/chip8Archive)

## Compatibility and limits

- The VIP-style defaults use `VY` as the shift source, clear `VF` after OR, AND, and XOR, advance `I` after `FX55` and `FX65`, and use `V0` as the offset for `BNNN`. Sprite origins wrap into the display and sprites clip at the right and bottom edges. [CHIP-8 compatibility reference](https://chip-8.github.io/extensions/#chip-8)
- `FX0A` waits for a fresh key press and its release. Draws are immediate.
- The emulator targets standard 64 × 32 CHIP-8 ROMs. SUPER-CHIP and XO-CHIP extensions are outside its scope.
- The historical `0NNN` native routine call requires an RCA CDP1802 CPU. This virtual machine reports it as unsupported, with `00E0` and `00EE` handled directly as clear and return. [COSMAC VIP instruction manual](https://bitsavers.computerhistory.org/components/rca/cosmac/COSMAC_VIP_Instruction_Manual_1978.pdf)

## Question 3 submission

The Programming for AI Assignment 2 handout (pp. 4–8) requires the following for Question 3.

- Put the emulator source and the four tested ROMs inside `chip8/` in the assignment ZIP. Copy the ROM files from local `roms/` to the submission's `chip8/roms/`. Keep the local ROMs out of Git. The Timendus suite is GPLv3 and *down8* is CC0. Retain the applicable upstream license and source information when packaging. [Timendus test suite](https://github.com/Timendus/chip8-test-suite) · [CHIP-8 Community Archive](https://github.com/JohnEarnest/chip8Archive)
- Include `chip8_notes.md` and `ai_log.md` alongside `chip8/`. The handout asks for a 1–2 page technical summary in your own words with at least three reliable sources and a development log with key prompts, at least two genuine AI coding issues and fixes, and a half-page reflection.
- Create the assignment ZIP using standard Windows compression. Put the exact, verified single-command launch example in a comment at the top of the emulator's main file.
- In the narrated walkthrough, summarize the architecture and step through fetch, decode, and execute. Explain at least three instructions, including `DXYN` and an instruction that sets `VF`. Show the IBM logo, Corax+, flags tests, and a game running, then discuss the AI workflow and the issues you fixed. Submit the recording as an MP4 or a viewable link.

The Question 3 portion of the archive should follow this layout. Add the Question 1 and 2 deliverables alongside it as directed by the handout.

```text
chip8/
  __init__.py
  cpu.py
  display.py
  keypad.py
  main.py
  memory.py
  timers.py
  roms/
    2-ibm-logo.ch8
    3-corax+.ch8
    4-flags.ch8
    down8.ch8
chip8_notes.md
ai_log.md
```

From the extracted archive root, run `py -3.13 -m chip8.main chip8/roms/2-ibm-logo.ch8`. Both launch commands are in the opening comments of `chip8/main.py`.

## Question 3 video walkthrough

1. **Research and understanding.** Open `chip8_notes.md` and point out RAM, the ROM start at `0x200`, the font, V registers, `I`, PC, stack, keypad, display, and timers. In `CPU.step()`, show how bytes `6A 2F` form `0x6A2F`, then mask and shift to extract `X` and `NN`.
2. **Instruction examples.** Show `6XNN` writing `0x2F` into `VA`. In `DXYN`, point out how `I` locates the sprite bytes and how XOR can erase a lit pixel and set `VF`. In `8XY4`, show that 250 + 10 stores 4 and sets `VF` to 1 when `VX` is a different register from `VF`.
3. **Implementation and testing.** Run all four ROMs. Show the IBM logo, the Corax+ opcode results and Flags results, then start *down8* and steer left and right. Point to the keyboard bindings, the sound status, and the separate 60 Hz clock in the code. Explain what the reference-image comparisons and targeted unit tests verified.
4. **AI-assisted development process.** Show the staged prompts in `ai_log.md`. Walk through the wrong keypad operand in Stage 5 and the overdue timer bug in Stage 9. For each, show what exposed the problem, the code change, and the passing test.

## Project notes

- [CHIP-8 technical research](chip8_notes.md)
- [AI development log](ai_log.md)
