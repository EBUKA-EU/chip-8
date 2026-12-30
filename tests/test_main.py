"""Verify keyboard event handling without opening a Tk window."""

import unittest
from types import SimpleNamespace

from chip8.cpu import CPU
from chip8.main import EmulatorWindow


class KeyboardTests(unittest.TestCase):
    """Check that host key events update the CHIP-8 keypad."""

    def setUp(self) -> None:
        """Create only the window state used by the keyboard handlers."""
        self.window = EmulatorWindow.__new__(EmulatorWindow)
        self.window._cpu = CPU()
        self.window._held_keys = {}
        self.keypad = self.window._cpu.keypad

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
