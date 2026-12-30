# Run from the repository root: py -3.13 -m chip8.main roms/2-ibm-logo.ch8
# Run from the extracted ZIP root: py -3.13 -m chip8.main chip8/roms/2-ibm-logo.ch8
"""Load a CHIP-8 ROM and display it in a Tkinter window."""

import argparse
import sys
import tkinter as tk
from time import monotonic_ns

from .cpu import CPU
from .display import DISPLAY_HEIGHT, DISPLAY_WIDTH
from .timers import TimerClock

PIXEL_SCALE = 10
UPDATE_INTERVAL_MS = 16
INSTRUCTIONS_PER_UPDATE = 8
TIMER_POLL_MS = 8

KEY_MAP = {
    "1": 0x1, "2": 0x2, "3": 0x3, "4": 0xC,
    "q": 0x4, "w": 0x5, "e": 0x6, "r": 0xD,
    "a": 0x7, "s": 0x8, "d": 0x9, "f": 0xE,
    "z": 0xA, "x": 0x0, "c": 0xB, "v": 0xF,
}


class EmulatorWindow:
    """Run short CPU batches and display their output in Tkinter."""

    def __init__(self, root: tk.Tk, cpu: CPU) -> None:
        """Set up the display, keyboard bindings, and update callbacks."""
        self._root = root
        self._cpu = cpu
        self._exit_code = 0
        self._last_pixels: bytes | None = None
        self._timer_clock = TimerClock(monotonic_ns())
        self._sound_active = False
        # Map each held host keycode to the CHIP-8 key it pressed.
        self._held_keys: dict[int, int] = {}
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
        self._sound_label = tk.Label(root, text="Sound: off")
        self._sound_label.pack()
        root.bind("<KeyPress>", self._on_key_press)
        root.bind("<KeyRelease>", self._on_key_release)
        root.bind("<FocusOut>", self._on_focus_out)
        root.bind("<Destroy>", self._on_destroy)
        self._render()
        self._timer_callback: str | None = root.after(0, self._update_timers)
        self._cpu_callback: str | None = root.after(0, self._update)

    def run(self) -> int:
        """Run the Tk event loop and return the emulator exit status."""
        self._root.mainloop()
        return self._exit_code

    def _update(self) -> None:
        self._cpu_callback = None
        # Settle overdue ticks before the ROM reads or writes a timer.
        self._advance_timers()
        try:
            for _ in range(INSTRUCTIONS_PER_UPDATE):
                self._cpu.step()
        except (IndexError, NotImplementedError, OverflowError) as error:
            self._exit_code = 1
            address = self._cpu.program_counter
            print(f"Emulation stopped at {address:#05x}: {error}", file=sys.stderr)
            self._root.title("CHIP-8 Emulator (stopped)")
            self._show_sound(False)
            self._render()
            return

        self._render()
        self._show_sound(self._cpu.sound_timer > 0)
        # Yield to Tk between batches so window events can be processed.
        self._cpu_callback = self._root.after(UPDATE_INTERVAL_MS, self._update)

    def _update_timers(self) -> None:
        self._timer_callback = None
        if self._exit_code:
            return
        self._advance_timers()
        self._show_sound(self._cpu.sound_timer > 0)
        self._timer_callback = self._root.after(
            TIMER_POLL_MS, self._update_timers
        )

    def _advance_timers(self) -> None:
        ticks = self._timer_clock.ticks_due(monotonic_ns())
        if ticks:
            self._cpu.tick_timers(ticks)

    def _on_destroy(self, event: tk.Event) -> None:
        if event.widget is self._root:
            # Tk removes Python callbacks on destruction. Cancel their queued
            # Tcl jobs too so they cannot fire in a later event loop.
            for callback in (self._cpu_callback, self._timer_callback):
                if callback is not None:
                    self._root.after_cancel(callback)

    def _show_sound(self, active: bool) -> None:
        if active != self._sound_active:
            self._sound_active = active
            self._sound_label.configure(
                text="Sound: on" if active else "Sound: off"
            )

    def _on_key_press(self, event: tk.Event) -> None:
        key = KEY_MAP.get(event.keysym.lower())
        if key is not None:
            self._held_keys[event.keycode] = key
            self._cpu.keypad.set_key(key, True)

    def _on_key_release(self, event: tk.Event) -> None:
        # Shift can change the keysym before release ("1" becomes "exclam"),
        # but the keycode still identifies the same physical key.
        key = self._held_keys.pop(event.keycode, None)
        if key is not None:
            self._cpu.keypad.set_key(key, False)

    def _on_focus_out(self, _event: tk.Event) -> None:
        # A release can occur while another window receives keyboard events.
        self._held_keys.clear()
        self._cpu.keypad.reset()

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
