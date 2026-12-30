# CHIP-8 Emulator

[![Tests](https://github.com/EBUKA-EU/chip-8/actions/workflows/tests.yml/badge.svg)](https://github.com/EBUKA-EU/chip-8/actions/workflows/tests.yml)

A CHIP-8 emulator written in Python using only the standard library. It runs original 64 × 32 CHIP-8 games in a Tkinter window, with keyboard controls and 60 Hz timers. Its output matches the reference screenshots of three public test ROMs pixel for pixel.

| Title screen | Gameplay |
| --- | --- |
| ![Title screen of the game down8](docs/down8-title.png) | ![down8 gameplay with a falling player, platforms, and a score](docs/down8-gameplay.png) |

*The game shown is down8 by tinaun, released under CC0.*

## What is CHIP-8?

CHIP-8 is a small virtual machine from the 1970s, created so that games could be written once and run on different home computers. It has 4 KB of memory, sixteen 8-bit registers, a 16-key keypad, and a monochrome display. An emulator reads each two-byte instruction from a game file (a ROM), decodes it, and carries it out.

## Features

- All standard CHIP-8 instructions, with the behavior of the original COSMAC VIP interpreter
- Sprite drawing with collision detection, scaled 10× to a 640 × 320 display
- Delay and sound timers that keep to 60 Hz regardless of CPU speed
- Clear errors for missing, empty, or oversized ROMs and for unsupported instructions
- A CPU core that runs without a window, so tests can step through one instruction at a time

## Getting started

You need Python 3.12 or later with Tkinter, which the standard Windows installer includes. The emulator is tested on Windows with Python 3.12 and 3.14. There are no packages to install.

```shell
git clone https://github.com/EBUKA-EU/chip-8.git
cd chip-8
```

ROMs are not included. To try the game shown above, download [down8.ch8](https://github.com/JohnEarnest/chip8Archive/blob/master/roms/down8.ch8), save it in a folder named `roms`, and run:

```shell
python -m chip8.main roms/down8.ch8
```

Press **W** on the title screen and again on the help screen, then steer with **A** and **D**. Close the window to exit.

## Controls

The left side of a computer keyboard stands in for the CHIP-8 keypad.

```text
Computer keyboard    CHIP-8 keypad
1 2 3 4              1 2 3 C
Q W E R              4 5 6 D
A S D F              7 8 9 E
Z X C V              A 0 B F
```

The emulator does not play audio. The label below the display reads `Sound: on` while a game is requesting a tone.

## How it works

| File | Responsibility |
| --- | --- |
| [`chip8/cpu.py`](chip8/cpu.py) | Registers, program counter, and stack. Fetches, decodes, and executes instructions. |
| [`chip8/memory.py`](chip8/memory.py) | 4,096 bytes of memory, the built-in font, and ROM loading. |
| [`chip8/display.py`](chip8/display.py) | The pixel buffer, sprite drawing, and collision detection. |
| [`chip8/keypad.py`](chip8/keypad.py) | Which of the sixteen keys are pressed. |
| [`chip8/timers.py`](chip8/timers.py) | Conversion of elapsed time into 60 Hz ticks. |
| [`chip8/main.py`](chip8/main.py) | The command line, Tkinter window, keyboard input, and scheduling. |

Only `main.py` uses Tkinter. It runs the CPU in short batches so the window stays responsive, and redraws only when the pixels change. The [technical notes](chip8_notes.md) explain the CHIP-8 design in more depth.

## Testing

```shell
python -m unittest discover -s tests
```

The tests cover every module and do not open a window. GitHub Actions runs them on Python 3.12 and 3.14 and checks types with `mypy --strict`.

The emulator has also been checked against these public ROMs:

| ROM | Result |
| --- | --- |
| [IBM logo](https://github.com/Timendus/chip8-test-suite#ibm-logo) | All 2,048 pixels match the reference |
| [Corax+ opcode test](https://github.com/Timendus/chip8-test-suite#corax-opcode-test) | All 2,048 pixels match the reference |
| [Flags test](https://github.com/Timendus/chip8-test-suite#flags-test) | All 2,048 pixels match the reference |
| [Quirks test](https://github.com/Timendus/chip8-test-suite#quirks-test) | Passes every CHIP-8 check except display wait |
| [down8](https://github.com/JohnEarnest/chip8Archive/blob/master/roms/down8.ch8) | Playable from the title screen to game over |

## Limitations

- Sprites are drawn immediately. The original hardware waited for the next screen refresh, which is the display wait check above.
- CPU speed is fixed at roughly 450 instructions per second, so some games may feel fast or slow.
- The SUPER-CHIP and XO-CHIP extensions are not supported.
- Calls to native machine code (`0NNN`) are not supported, because they need the original computer's processor.

## Use of AI

This emulator was built with AI assistance. OpenAI Codex wrote the emulator in stages that I directed and approved. Claude Code later helped with a keyboard fix, more tests, the GitHub Actions workflow, and this README.

## Credits

- [Tobias V. I. Langhoff's guide to making a CHIP-8 emulator](https://tobiasvl.github.io/blog/write-a-chip-8-emulator/)
- [CHIP-8 extensions and compatibility reference](https://chip-8.github.io/extensions/)
- [Timendus CHIP-8 test suite](https://github.com/Timendus/chip8-test-suite)
- [CHIP-8 Community Archive](https://github.com/JohnEarnest/chip8Archive)

## License

Released under the [MIT License](LICENSE). ROMs are covered by their own licenses.
