# AI Development Log

## Stage 0 — Research and Project Setup

- **Assistant used** — OpenAI Codex.
- **Major prompt** — Build a Python CHIP-8 emulator in stages, explain the design and implementation, test each stage, and wait for approval before proceeding.
- **Workspace** — The existing repository contained a one-line README. The local branch is `main` and tracks `origin/main`.
- **Assignment document** — The first attachment, `ML_Assignment2.pdf`, covers reinforcement learning. The user then supplied the intended `Assignment_2_ProgrammingForAI_1.pdf`. Question 3 and the submission instructions on pages 4–8 confirm the project scope. The README now records the archive layout, tested ROM requirement, launch comment, and walkthrough criteria. The handout permits Tk or Pygame, and the user's roadmap selects Tkinter.
- **Design** — Separate the CPU and machine state from Tkinter. Use `0x200` for the default program start and reserve `0x050` through `0x09F` for the font. Keep the ROM directories local during development.
- **Environment check** — The default Python 3.15.2 raised an ABI mismatch while importing `_tkinter`. The installed Python 3.13 interpreter imported Tkinter 8.6 successfully. The README uses the explicit Windows launcher command `py -3.13`.
- **Discussion points** — The PC points to an instruction, while `I` generally points to data. XOR flips only the pixels marked by set sprite bits. Timers measure elapsed time independently of CPU instruction count.
