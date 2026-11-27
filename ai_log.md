# AI Development Log

## Stage 0 — Research and Project Setup

- **Assistant used** — OpenAI Codex.
- **Major prompt** — Build a Python CHIP-8 emulator in stages, explain the design and implementation, test each stage, and wait for approval before proceeding.
- **Workspace** — The existing repository contained a one-line README. The local branch is `main` and tracks `origin/main`.
- **Assignment document** — The first attachment, `ML_Assignment2.pdf`, covers reinforcement learning. The user then supplied the intended `Assignment_2_ProgrammingForAI_1.pdf`. Question 3 and the submission instructions on pages 4–8 confirm the project scope. The README now records the archive layout, tested ROM requirement, launch comment, and walkthrough criteria. The handout permits Tk or Pygame, and the user's roadmap selects Tkinter.
- **Design** — Separate the CPU and machine state from Tkinter. Use `0x200` for the default program start and reserve `0x050` through `0x09F` for the font. Keep the ROM directories local during development.
- **Environment check** — The default Python 3.15.2 raised an ABI mismatch while importing `_tkinter`. The installed Python 3.13 interpreter imported Tkinter 8.6 successfully. The README uses the explicit Windows launcher command `py -3.13`.
- **Discussion points** — The PC points to an instruction, while `I` generally points to data. XOR flips only the pixels marked by set sprite bits. Timers measure elapsed time independently of CPU instruction count.

## Stage 1 — Memory and Registers

- **Major prompt** — Review Stage 0, implement and test only the next stage, document the changes, and stop for approval.
- **Starting point** — Stage 0 documentation was committed and the working tree was clean. Python 3.13 still imported Tkinter 8.6.
- **Implementation** — Added 4,096 writable bytes of RAM, the built-in font at `0x050` through `0x09F`, sixteen byte registers, the index register, and the program counter starting at `0x200`. CPU reset clears RAM and restores the font and initial CPU state.
- **Design decision** — The stack holds up to sixteen return addresses. Its pointer is computed from the number of saved addresses so it stays in sync after pushes and pops.
- **Verification** — `py -3.13 -m unittest discover -s tests -v` passed all five tests. The tests cover the initial memory image, byte access boundaries, initial CPU state, reset, and stack order and limits. The initial run exposed no implementation errors.
- **Discussion points** — The font is a set of sprite rows stored as bytes. The program counter starts where a ROM will later be loaded. When subroutines are implemented, the stack will save where execution should resume after each call.

## Stage 2 — ROM Loading

- **Major prompt** — Review Stage 1 and its results, implement only the next stage, test it, and stop for approval.
- **Starting point** — The working tree was clean and all five Stage 1 tests passed again.
- **Implementation** — Added `Memory.load_rom(path)`. It reads up to one byte beyond the 3,584-byte capacity to detect oversized files. Valid loads replace program RAM starting at `0x200`, zero the unused tail, and preserve lower memory. Failed loads leave RAM intact. Binary files can include data bytes, so the loader accepts odd lengths.
- **AI-generated test issue** — The initial tests used `TemporaryDirectory`. In this Windows sandbox, file creation inside those directories and directory cleanup raised `PermissionError`. Moving the directories into the workspace produced the same error. Switching to individual named temporary files in the test directory, closed before reopening and removed after each test, fixed the fixtures. The leftover directories from both failed runs were removed.
- **Verification** — `py -3.13 -m unittest discover -s tests -v` passed all nine tests. The four new tests cover placement, preservation of lower RAM, exact capacity, shorter reloads, and invalid paths and sizes.

## Stage 3 — Fetch, Decode, and Execute

- **Major prompt** — Review Stage 2 and its results, implement and test the next stage, and stop for approval.
- **Starting point** — The working tree was clean and all nine Stage 2 tests passed again.
- **Implementation** — Added a headless `CPU.step()` that reads two bytes, combines them high byte first, extracts the opcode family and operand fields, and dispatches the decoded instruction. The execution hook reports an unsupported opcode until instruction handlers are added in Stage 4.
- **Design decision** — Advance the PC by two before dispatch so a handler can use that value as a return address or replace it with a jump target. An incomplete fetch or an unsupported opcode leaves the PC at the faulting instruction for debugging.
- **Verification** — `py -3.13 -m unittest discover -s tests -v` passed all 13 tests. Four new tests check sequential fetches and decoded fields, a simulated handler that changes the PC, unsupported opcodes, and a fetch beyond RAM. The Stage 3 tests exposed no AI implementation errors.

## Stage 4 — Basic CHIP-8 Instructions

- **Major prompt** — Review Stage 3, implement only Stage 4, test it, and stop for approval.
- **Starting point** — All 13 Stage 3 tests passed again.
- **Implementation** — Added `00E0` (clear), `1NNN` (jump), `6XNN` (set register), `7XNN` (add immediate), `ANNN` (set I), and `DXYN` (draw). The CPU reads both coordinates before updating `VF`, so either coordinate can come from `VF`. CPU reset also clears the display.
- **Design decision** — The 64 × 32 buffer uses one byte per pixel. Sprite origins wrap into the display and sprite rows clip at the right and bottom edges. XOR flips pixels selected by the sprite and a lit pixel flipped off sets the collision flag. [CHIP-8 draw behavior](https://tobiasvl.github.io/blog/write-a-chip-8-emulator/#dxyn-display)
- **Verification** — All 17 unit tests passed. The official IBM logo ROM matched all 2,048 pixels in the upstream screenshot after 20 CPU steps, with 230 lit pixels. Ten additional steps each kept the PC at `0x228` and the image unchanged. The screenshot was downsampled with the installed Pillow package for the one-off comparison. The emulator uses the standard library. [Timendus IBM logo test](https://github.com/Timendus/chip8-test-suite#ibm-logo)

## Stage 5 — Complete Instruction Set

- **Major prompt** — Review Stage 4, implement and test the remaining original instructions, and stop for approval.
- **Starting point** — The working tree was clean and all 17 Stage 4 tests passed.
- **Implementation** — Added calls and returns, conditional skips, offset jumps, register copies, logic, arithmetic and shifts, masked random bytes, keypad and timer instructions, and index, font, BCD, and register transfers. Timer values are available to the CPU now. The 60 Hz countdown is planned for Stage 7.
- **Compatibility decisions** — Use VIP defaults for shifts, logic flags, offset jumps, and register transfers. Draws are immediate and retain Stage 4 clipping. `FX0A` waits for a fresh press and release. Native `0NNN` is reported as unsupported because it calls RCA CDP1802 code. [CHIP-8 compatibility reference](https://chip-8.github.io/extensions/#chip-8)
- **AI-generated implementation issue** — The first implementation of `EX9E` and `EXA1` looked up the entire register byte. In the original VIP the latch reads only the low nibble. A regression test set `V1 = 0xBA` and pressed key A. Both pressed-key cases failed with the wrong PC. Masking the register with `0xF` before the lookup corrected both cases. [COSMAC VIP keyboard disassembly](https://laurencescotford.net/2020/07/19/chip-8-on-the-cosmac-vip-keyboard-input/)
- **Verification** — All 29 unit tests passed. Headless IBM logo, Corax+, and Flags runs reached their final self-jumps at steps 21, 461, and 961 respectively. Each matched all 2,048 pixels in its upstream screenshot after downsampling. The ROMs and screenshots are local in the Git-ignored `roms/` directory. [Timendus test suite](https://github.com/Timendus/chip8-test-suite)

## Stage 6 — Tkinter Display

- **Major prompt** — Review Stage 5, implement and verify the next stage only, and stop for approval.
- **Starting point** — Reviewed the CPU and display interfaces, confirmed the Stage 5 ROMs were available locally, and reran all 29 tests successfully.
- **Implementation** — Added a command-line ROM argument and a Tkinter window that renders the 64 × 32 pixel buffer at 10× scale. The window retains both Tk images, compares snapshots before rendering, and schedules batches of eight CPU instructions through `after()` with a 16 ms delay between batches. Tk can process window events between callbacks.
- **Verification** — All 29 unit tests passed. The command-line help displayed the ROM argument and a missing file returned exit code 1 with its path. A live GUI smoke test confirmed the 640 × 320 window, checked the corners of all 2,048 rendered pixel blocks against the upstream IBM logo screenshot, and observed three independently scheduled callbacks while the CPU loop ran. [Timendus IBM logo test](https://github.com/Timendus/chip8-test-suite#ibm-logo)

## Stage 7 — Keyboard and Timers

- **Major prompt** — Review Stage 6, implement the next stage only, verify it, and stop for approval.
- **Starting point** — Reviewed the Tkinter event loop and key handling in the CPU core. All 29 Stage 6 tests passed again.
- **Implementation** — Bound Tk key presses and releases to the 16-key layout. Losing focus clears the keypad state so a key released in another window cannot remain stuck. The on-screen label follows the sound timer.
- **Design decision** — A separate Tk callback polls a monotonic clock. The clock computes whole 60 Hz ticks from elapsed nanoseconds and returns the ticks that have not yet been applied. Delayed callbacks can apply several ticks together, and both counters stop at zero.
- **Verification** — All 31 unit tests passed. A live Tk smoke test ran a short instruction sequence that initialized both timers and waited in `FX0A`. Synthetic key events confirmed that pressing X held key 0, releasing it resumed execution, and focus loss cleared a held key. Both timers counted down during the key wait and the sound label switched from on to off at expiry.

## Stage 8 — Full Verification

- **Major prompt** — Review Stage 7 and its results, verify the required ROMs and a public-domain game, document the results, and stop for approval.
- **Starting point** — All 31 unit tests passed again.
- **AI-generated shutdown issue** — The first GUI run opened successive windows in one Python process and exposed Tk errors for CPU and timer callbacks queued by windows that had already closed. The window now tracks both callback IDs and cancels them when the root is destroyed. The four-window retest completed without those errors.
- **Test ROM results** — IBM logo, Corax+, and Flags all reached their final self-jumps at `0x228`, `0x584`, and `0x550`. A live GUI check compared all 2,048 display pixels and their corresponding Tk image samples with each upstream screenshot and confirmed stable output. [Timendus CHIP-8 test suite](https://github.com/Timendus/chip8-test-suite)
- **Game result** — Downloaded tinaun's CC0 game *down8*. The first test sampled the title during its draw sequence, so the retest waited for the title and help screens before sending input. Synthetic Tk key events advanced from title to help to gameplay with W. A and D moved the player left and right, with X changing from 19 to 17 to 20 in the successful run. The ROM remains under the Git-ignored `roms/` directory. [CHIP-8 Community Archive](https://github.com/JohnEarnest/chip8Archive)

## Stage 9 — Code Review and Cleanup

- **Major prompt** — Review the previous verification results, audit the implementation, fix issues found, rerun tests, and stop for approval.
- **Review** — Checked component boundaries, opcode and memory error handling, callback lifecycle, test coverage, and Git ignore rules. The working tree started clean and all 31 existing tests passed.
- **AI-generated timer issue** — When the CPU callback ran before an overdue timer callback, `FX07` could read a stale value and overdue ticks could be applied to counters written later in that same CPU batch. A test with a simulated one-second delay observed `(V1, delay, sound) = (60, 0, 0)` where `(0, 60, 60)` was expected. The CPU and timer callbacks now settle elapsed ticks through the same clock before CPU timer access. The clock records emitted ticks, so the second callback cannot apply them twice.
- **Verification** — All 32 unit tests passed, including the timer regression. CLI help worked and a missing ROM returned exit code 1. In live Tkinter windows, IBM logo, Corax+, and Flags again matched all 2,048 rendered pixels and stabilized at the expected final addresses. Synthetic W, A, and D input navigated *down8* into gameplay and moved the player left and right. Git confirmed downloaded ROMs and Python caches are ignored.

## Stage 10 — Final Documentation and Submission

- **Major prompt** — Review Stage 9, finish the documentation, verify the launch command and submission layout, and stop for approval.
- **Deliverables** — Finalized the technical notes, launch and ROM instructions, verification results, Question 3 archive layout, and rubric-based walkthrough outline. Added a reflection draft for the student to revise in their own words.
- **Verification** — All 32 unit tests passed. The command-line module was exercised with the documented ROM path from the repository and from a temporary copy of the Question 3 layout containing seven Python files, four ROMs, and both notes files. Both Tkinter runs rendered the IBM logo with 230 lit pixels.

## Reflection draft

Working in stages made the emulator easier to understand and test. Codex was useful for turning a broad goal into individual changes that I could trace, such as loading ROM bytes, moving the program counter, and drawing a sprite. Keeping the CPU separate from Tkinter let the tests step through one instruction and inspect the resulting registers, memory, or pixels. Matching the three test ROM screens to their reference images then checked how those pieces behaved together.

The AI struggled with details that are easy to miss when a simple case works. The first keypad skip implementation treated all eight bits of a register as the key number. Testing with `V1 = 0xBA` and key A pressed showed that the original VIP used only the low four bits. The timer bug was a different kind of mistake. If a timer callback was late, the CPU could read an old delay and then write new values that were immediately drained by ticks from the past. Reproducing the problem with a simulated clock made it possible to check the fix without relying on how quickly a window responded.

The project helped me connect the CHIP-8 architecture to specific operations. The PC tells the CPU where to fetch its next two bytes, while `I` can point to sprite data. Drawing the same sprite twice shows what XOR does and why `VF` is useful as a collision flag. My main takeaway about working with AI is to ask for an explanation I can test. A small counterexample can show exactly where an implementation differs from the reference, and a repeatable regression test can keep the fix in place.
