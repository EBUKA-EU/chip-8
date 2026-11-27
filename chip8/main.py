# Run from the repository root: py -3.13 -m chip8.main roms/2-ibm-logo.ch8
"""Load a CHIP-8 ROM and display it in a Tkinter window."""

import argparse
import sys
import tkinter as tk

from .cpu import CPU
from .display import DISPLAY_HEIGHT, DISPLAY_WIDTH

PIXEL_SCALE = 10
UPDATE_INTERVAL_MS = 16
INSTRUCTIONS_PER_UPDATE = 8


class EmulatorWindow:
    """Run short CPU batches and display their output in Tkinter."""

    def __init__(self, root: tk.Tk, cpu: CPU) -> None:
        """Set up the display on root and schedule the first CPU batch."""
        self._root = root
        self._cpu = cpu
        self._exit_code = 0
        self._last_pixels: bytes | None = None
        self._source_image = tk.PhotoImage(
            master=root, width=DISPLAY_WIDTH, height=DISPLAY_HEIGHT
        )
        self._image = tk.PhotoImage(
            master=root,
            width=DISPLAY_WIDTH * PIXEL_SCALE,
            height=DISPLAY_HEIGHT * PIXEL_SCALE,
        )
        root.title("CHIP-8 Emulator")
        root.resizable(False, False)
        tk.Label(root, image=self._image, borderwidth=0).pack()
        self._render()
        root.after(0, self._update)

    def run(self) -> int:
        """Run the Tk event loop and return the emulator exit status."""
        self._root.mainloop()
        return self._exit_code

    def _update(self) -> None:
        try:
            for _ in range(INSTRUCTIONS_PER_UPDATE):
                self._cpu.step()
        except (IndexError, NotImplementedError, OverflowError) as error:
            self._exit_code = 1
            address = self._cpu.program_counter
            print(f"Emulation stopped at {address:#05x}: {error}", file=sys.stderr)
            self._root.title("CHIP-8 Emulator (stopped)")
            self._render()
            return

        self._render()
        # Yield to Tk between batches so window events can be processed.
        self._root.after(UPDATE_INTERVAL_MS, self._update)

    def _render(self) -> None:
        pixels = self._cpu.display.pixels
        if pixels == self._last_pixels:
            return

        colors = ("#000000", "#ffffff")
        rows = []
        for start in range(0, len(pixels), DISPLAY_WIDTH):
            row = pixels[start:start + DISPLAY_WIDTH]
            rows.append("{" + " ".join(colors[pixel] for pixel in row) + "}")
        self._source_image.put(" ".join(rows))
        # Integer zoom makes each CHIP-8 pixel a sharp square.
        self._image.tk.call(
            str(self._image), "copy", str(self._source_image),
            "-zoom", PIXEL_SCALE, PIXEL_SCALE,
        )
        self._last_pixels = pixels


def main() -> int:
    """Load the requested ROM and return a process exit status."""
    parser = argparse.ArgumentParser(description="Run a CHIP-8 ROM in Tkinter.")
    parser.add_argument("rom", help="Path to the binary CHIP-8 ROM")
    args = parser.parse_args()

    cpu = CPU()
    try:
        cpu.memory.load_rom(args.rom)
        root = tk.Tk()
    except (OSError, ValueError, tk.TclError) as error:
        parser.exit(1, f"{parser.prog}: {error}\n")

    return EmulatorWindow(root, cpu).run()


if __name__ == "__main__":
    raise SystemExit(main())
