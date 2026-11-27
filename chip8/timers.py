"""Convert elapsed monotonic time into CHIP-8 timer ticks."""

TIMER_HZ = 60
NANOSECONDS_PER_SECOND = 1_000_000_000


class TimerClock:
    """Track the 60 Hz timer phase independently of CPU speed."""

    def __init__(self, start_ns: int) -> None:
        """Start measuring from a monotonic timestamp in nanoseconds."""
        self._start_ns = start_ns
        self._emitted_ticks = 0

    def ticks_due(self, now_ns: int) -> int:
        """Return new whole ticks due at the current monotonic timestamp.

        Pass timestamps from the same clock in nondecreasing order.
        """
        elapsed_ns = now_ns - self._start_ns
        # Count from the start so fractional ticks survive irregular polling.
        total_ticks = elapsed_ns * TIMER_HZ // NANOSECONDS_PER_SECOND
        new_ticks = total_ticks - self._emitted_ticks
        self._emitted_ticks = total_ticks
        return new_ticks
