"""Store and draw the CHIP-8 monochrome display."""

DISPLAY_WIDTH = 64
DISPLAY_HEIGHT = 32


class Display:
    """Own a row-major pixel buffer with one byte per pixel."""

    def __init__(self) -> None:
        """Initialize the display with every pixel off."""
        self.clear()

    @property
    def pixels(self) -> bytes:
        """Return a snapshot, with pixel (x, y) at y * DISPLAY_WIDTH + x."""
        return bytes(self._pixels)

    def clear(self) -> None:
        """Turn off all pixels."""
        self._pixels = bytearray(DISPLAY_WIDTH * DISPLAY_HEIGHT)

    def draw_sprite(self, x: int, y: int, rows: bytes) -> bool:
        """XOR eight-bit sprite rows at (x, y) and report erased pixels.

        Wrap the starting coordinates into the display and clip any part
        of the sprite that extends past the right or bottom edge.
        """
        x %= DISPLAY_WIDTH
        y %= DISPLAY_HEIGHT
        collision = False
        for row in rows[:DISPLAY_HEIGHT - y]:
            for column in range(min(8, DISPLAY_WIDTH - x)):
                # Bit 7 is the leftmost pixel. A zero bit leaves it unchanged.
                if row & (0x80 >> column):
                    pixel = y * DISPLAY_WIDTH + x + column
                    self._pixels[pixel] ^= 1
                    if self._pixels[pixel] == 0:
                        collision = True
            y += 1
        return collision
