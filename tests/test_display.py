"""Verify direct pixel-buffer behavior at display edges."""

import unittest

from chip8.display import Display


class DisplayTests(unittest.TestCase):
    """Check display dimensions and sprite clipping."""

    def test_draw_wraps_origin_and_clips_sprite(self) -> None:
        """Wrap the origin to the last pixel and clip all other bits."""
        display = Display()
        self.assertEqual(display.pixels, bytes(64 * 32))
        self.assertFalse(display.draw_sprite(127, 63, b"\xff\xff"))
        self.assertEqual(display.pixels, bytes(64 * 32 - 1) + b"\x01")
        self.assertTrue(display.draw_sprite(63, 31, b"\x80"))
        self.assertEqual(display.pixels, bytes(64 * 32))
