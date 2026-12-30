"""Verify the emulator window and command line without opening a Tk window."""

import io
import tkinter as tk
import unittest
from contextlib import redirect_stderr
from types import SimpleNamespace
from unittest.mock import Mock, patch

from chip8.cpu import CPU
from chip8.main import KEY_MAP, EmulatorWindow, main


class KeyboardTests(unittest.TestCase):
    """Check that host key events update the CHIP-8 keypad."""

    def setUp(self) -> None:
        """Create only the window state used by the keyboard handlers."""
        self.window = EmulatorWindow.__new__(EmulatorWindow)
        self.window._cpu = CPU()
        self.window._held_keys = {}
        self.keypad = self.window._cpu.keypad

    def test_layout_covers_every_key_and_ignores_others(self) -> None:
        """Press and release all sixteen keys and ignore unmapped ones."""
        self.assertEqual(sorted(KEY_MAP.values()), list(range(16)))
        # Uppercase keysyms arrive when Caps Lock is on.
        for keysym, key in (("4", 0xC), ("Q", 0x4), ("x", 0x0), ("V", 0xF)):
            with self.subTest(keysym=keysym):
                event = SimpleNamespace(keysym=keysym, keycode=ord(keysym))
                self.window._on_key_press(event)
                self.assertTrue(self.keypad.is_pressed(key))
                self.window._on_key_release(event)
                self.assertFalse(self.keypad.is_pressed(key))

        self.window._on_key_press(SimpleNamespace(keysym="p", keycode=80))
        self.assertFalse(any(self.keypad.is_pressed(key) for key in range(16)))

    def test_release_matches_press_when_shift_changes_keysym(self) -> None:
        """Release key 1 even if Shift makes Tk report it as exclam."""
        self.window._on_key_press(SimpleNamespace(keysym="1", keycode=49))
        self.assertTrue(self.keypad.is_pressed(0x1))
        self.window._on_key_release(SimpleNamespace(keysym="exclam", keycode=49))
        self.assertFalse(self.keypad.is_pressed(0x1))

    def test_focus_loss_forgets_held_keys(self) -> None:
        """Clear held keys and ignore a release that arrives afterwards."""
        self.window._on_key_press(SimpleNamespace(keysym="w", keycode=87))
        self.window._on_focus_out(SimpleNamespace())
        self.assertFalse(self.keypad.is_pressed(0x5))
        self.assertEqual(self.window._held_keys, {})
        self.window._on_key_release(SimpleNamespace(keysym="w", keycode=87))
        self.assertFalse(self.keypad.is_pressed(0x5))


class WindowTests(unittest.TestCase):
    """Check rendering, callbacks, and error handling with Tk replaced."""

    def setUp(self) -> None:
        """Build a window around mock Tk objects and a real CPU."""
        self.source_image, self.image = Mock(), Mock()
        for name, replacement in (
            ("PhotoImage", Mock(side_effect=[self.source_image, self.image])),
            ("Label", Mock()),
        ):
            patcher = patch(f"chip8.main.tk.{name}", replacement)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.root = Mock()
        # The constructor schedules the timer callback, then the CPU callback.
        self.root.after.side_effect = ["timer", "cpu"]
        self.cpu = CPU()
        self.window = EmulatorWindow(self.root, self.cpu)

    def test_render_draws_only_when_pixels_change(self) -> None:
        """Send lit pixels as white and skip an unchanged frame."""
        self.source_image.put.reset_mock()
        self.window._render()
        self.source_image.put.assert_not_called()

        self.cpu.display.draw_sprite(1, 0, b"\x80")
        self.window._render()
        self.source_image.put.assert_called_once()
        colors = self.source_image.put.call_args.args[0].replace("{", "")
        self.assertEqual(colors.split()[:3], ["#000000", "#ffffff", "#000000"])
        self.assertEqual(colors.count("#ffffff"), 1)

    def test_unsupported_opcode_stops_emulation(self) -> None:
        """Report the address, set the exit code, and schedule nothing."""
        self.cpu.memory.write_bytes(0x200, b"\xff\xff")
        self.cpu.sound_timer = 60
        self.window._show_sound(True)
        self.root.after.reset_mock()

        errors = io.StringIO()
        with redirect_stderr(errors):
            self.window._update()
        self.window._update_timers()

        self.assertIn("0x200", errors.getvalue())
        self.assertIn("0xffff", errors.getvalue())
        self.root.title.assert_called_with("CHIP-8 Emulator (stopped)")
        self.window._sound_label.configure.assert_called_with(text="Sound: off")
        self.root.after.assert_not_called()
        self.assertEqual(self.window.run(), 1)

    def test_destroy_cancels_pending_callbacks_once(self) -> None:
        """Cancel both callbacks for the root window but not its children."""
        self.window._on_destroy(SimpleNamespace(widget=Mock()))
        self.root.after_cancel.assert_not_called()
        self.window._on_destroy(SimpleNamespace(widget=self.root))
        self.assertEqual(
            sorted(call.args[0] for call in self.root.after_cancel.mock_calls),
            ["cpu", "timer"],
        )


class CommandLineTests(unittest.TestCase):
    """Check startup success and failure through main()."""

    def test_startup_errors_exit_with_a_message(self) -> None:
        """Report an unusable ROM or display without a traceback."""
        for load_error, tk_error, message in (
            (FileNotFoundError("no such ROM"), None, "no such ROM"),
            (ValueError("ROM is empty"), None, "ROM is empty"),
            (None, tk.TclError("no display"), "no display"),
        ):
            with self.subTest(message=message):
                errors = io.StringIO()
                with (
                    patch("sys.argv", ["chip8", "game.ch8"]),
                    patch("chip8.main.tk.Tk", side_effect=tk_error),
                    patch("chip8.memory.Memory.load_rom", side_effect=load_error),
                    redirect_stderr(errors),
                    self.assertRaises(SystemExit) as stopped,
                ):
                    main()
                self.assertEqual(stopped.exception.code, 1)
                self.assertIn(message, errors.getvalue())

    def test_main_loads_rom_and_returns_window_status(self) -> None:
        """Load the given path and pass on the window's exit status."""
        with (
            patch("sys.argv", ["chip8", "game.ch8"]),
            patch("chip8.main.tk.Tk"),
            patch("chip8.memory.Memory.load_rom") as load_rom,
            patch("chip8.main.EmulatorWindow") as window,
        ):
            window.return_value.run.return_value = 1
            self.assertEqual(main(), 1)
        load_rom.assert_called_once_with("game.ch8")
