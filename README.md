# CHIP-8 Emulator

A Python project for Programming for AI Assignment 2, Question 3. Stage 3 adds headless instruction fetching, decoding, and dispatch. The first instruction handlers arrive in Stage 4.

## Planned project structure

| Path | Responsibility |
| --- | --- |
| `chip8/memory.py` | Own the 4,096-byte address space, install the font, and load ROM bytes. |
| `chip8/cpu.py` | Own registers, the program counter and the stack. Fetch, decode, and execute one instruction per step. |
| `chip8/display.py` | Own the 64 × 32 pixel buffer and implement sprite drawing and collision detection. |
| `chip8/keypad.py` | Track the pressed and released state of the sixteen CHIP-8 keys. |
| `chip8/timers.py` | Count down the delay and sound timers at 60 Hz using elapsed time. |
| `chip8/main.py` | Accept a ROM path, map keyboard events, schedule CPU and timer updates, and render pixels and sound status in Tkinter. |
| `tests/` | Use standard-library `unittest` to exercise the core without opening a window. |

The CPU will read instruction bytes through the memory component and update the relevant machine state. Tkinter will draw that state at a larger scale and translate host keyboard events into hexadecimal key values. Keeping one CPU step independent of Tkinter lets tests inspect the result of each instruction directly.

## Local setup

Use Python 3.13 in this Windows workspace. Run the following from the terminal to check that its Tkinter module imports.

```powershell
py -3.13 -c "import tkinter; print(tkinter.TkVersion)"
```

The planned launch command is `py -3.13 -m chip8.main path\to\program.ch8`. It becomes available once the entry point is implemented.

Run the automated tests from the repository root.

```powershell
py -3.13 -m unittest discover -s tests -v
```

## Question 3 submission

The Programming for AI Assignment 2 handout (pp. 4–8) requires the following for Question 3.

- Put the emulator source and the ROMs used for testing inside `chip8/` in the assignment ZIP. Keep downloaded ROMs out of Git during development and check redistribution terms before packaging. Use a public-domain game ROM.
- Include `chip8_notes.md` and `ai_log.md` alongside `chip8/`. The handout asks for a 1–2 page technical summary in your own words with at least three reliable sources and a development log with key prompts, at least two genuine AI coding issues and fixes, and a half-page reflection.
- Create the assignment ZIP using standard Windows compression. Put the exact, verified single-command launch example in a comment at the top of the emulator's main file.
- In the narrated walkthrough, summarize the architecture and step through fetch, decode, and execute. Explain at least three instructions, including `DXYN` and an instruction that sets `VF`. Show the IBM logo, Corax+, flags tests, and a game running, then discuss the AI workflow and the issues you fixed. Submit the recording as an MP4 or a viewable link.

## Project notes

- [CHIP-8 technical research](chip8_notes.md)
- [AI development log](ai_log.md)
