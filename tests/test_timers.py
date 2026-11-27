"""Verify elapsed-time scheduling and CHIP-8 timer countdown."""

import unittest

from chip8.cpu import CPU
from chip8.timers import TimerClock


class TimerTests(unittest.TestCase):
    """Check timers with deterministic timestamps and CPU state."""

    def test_clock_keeps_fractional_ticks_and_catches_up(self) -> None:
        """An irregular schedule still yields exactly sixty ticks per second."""
        start = 123_456_789
        clock = TimerClock(start)
        for elapsed_ns, expected in (
            (16_666_666, 0),
            (16_666_667, 1),
            (16_666_667, 0),
            (50_000_000, 2),
            (1_000_000_000, 57),
            (2_000_000_000, 60),
        ):
            with self.subTest(elapsed_ns=elapsed_ns):
                self.assertEqual(clock.ticks_due(start + elapsed_ns), expected)

    def test_cpu_counts_each_timer_down_to_zero(self) -> None:
        """Apply elapsed ticks to both timers independently of CPU steps."""
        cpu = CPU()
        cpu.delay_timer = 60
        cpu.sound_timer = 2
        cpu.tick_timers(1)
        self.assertEqual((cpu.delay_timer, cpu.sound_timer), (59, 1))
        cpu.tick_timers(3)
        self.assertEqual((cpu.delay_timer, cpu.sound_timer), (56, 0))
        cpu.tick_timers(60)
        self.assertEqual((cpu.delay_timer, cpu.sound_timer), (0, 0))
        with self.assertRaises(ValueError):
            cpu.tick_timers(-1)
