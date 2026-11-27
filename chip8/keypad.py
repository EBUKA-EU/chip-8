"""Track the state of the sixteen hexadecimal CHIP-8 keys."""


class Keypad:
    """Track key levels and an optional press-and-release wait."""

    def __init__(self) -> None:
        """Initialize a keypad with no keys down."""
        self.reset()

    def reset(self) -> None:
        """Release every key and discard any pending key wait."""
        self._pressed: set[int] = set()
        self._waiting = False
        self._selected: int | None = None
        self._released = False

    def is_pressed(self, key: int) -> bool:
        """Return whether the hexadecimal key is currently down."""
        return key in self._pressed

    def set_key(self, key: int, pressed: bool) -> None:
        """Update key 0 through F, or raise ValueError for an invalid key."""
        if not 0 <= key < 16:
            raise ValueError(f"Invalid CHIP-8 key: {key}")

        if pressed:
            if self._waiting and self._selected is None:
                if key not in self._pressed:
                    self._selected = key
            self._pressed.add(key)
        else:
            self._pressed.discard(key)
            if self._selected == key:
                self._released = True

    def poll_key_wait(self) -> int | None:
        """Start or continue a wait and return the selected key on release.

        A key already held when the wait starts must be pressed again.
        Return None while waiting for a new press or its release.
        """
        if self._released:
            key = self._selected
            self._waiting = False
            self._selected = None
            self._released = False
            return key
        self._waiting = True
        return None
