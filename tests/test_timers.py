"""Verify elapsed-time scheduling and CHIP-8 timer countdown."""

import unittest
from unittest.mock import Mock, patch

from chip8.cpu import CPU
from chip8.main import EmulatorWindow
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

    def test_overdue_ticks_precede_cpu_timer_access(self) -> None:
        """A delayed timer callback cannot age newly assigned counters."""
        cpu = CPU()
        cpu.delay_timer = 60
        # Read delay into V1, set both counters to 60, then loop.
        cpu.memory.write_bytes(
            0x200, bytes.fromhex("F1 07 60 3C F0 15 F0 18 12 08")
        )
        # Exercise callback ordering without opening a Tk window.
        window = EmulatorWindow.__new__(EmulatorWindow)
        window._cpu = cpu
        window._root = Mock()
        window._exit_code = 0
        window._timer_clock = TimerClock(0)
        window._render = Mock()
        window._show_sound = Mock()

        with patch("chip8.main.monotonic_ns", return_value=1_000_000_000):
            window._update()
            window._update_timers()

        self.assertEqual(cpu.registers[1], 0)
        self.assertEqual((cpu.delay_timer, cpu.sound_timer), (60, 60))
