# Input.py
# Rotary encoder input handler for CircuitPython
# Encoder: A=GP2, B=GP3, Button=GP4 (see settings.py)

import board
import digitalio
import rotaryio


class RotaryEncoder:
    """Rotary encoder with push-button on GP2/GP3/GP4."""

    def __init__(self, pin_a=board.GP3, pin_b=board.GP4, pin_btn=board.GP2):
        self._encoder = rotaryio.IncrementalEncoder(pin_a, pin_b)
        self._last_position = self._encoder.position

        self._btn = digitalio.DigitalInOut(pin_btn)
        self._btn.direction = digitalio.Direction.INPUT
        self._btn.pull = digitalio.Pull.UP  # active-low

        self._btn_last = self._btn.value   # True = not pressed
        self._btn_pressed = False          # edge-detected press event

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def update(self):
        """Poll encoder and button. Call once per main-loop iteration."""
        # --- button edge detection ---
        current = self._btn.value
        if self._btn_last and not current:   # falling edge → pressed
            self._btn_pressed = True
        self._btn_last = current

    @property
    def delta(self):
        """Return encoder movement since last call (±N steps) and reset."""
        pos = self._encoder.position
        diff = pos - self._last_position
        self._last_position = pos
        return diff

    @property
    def pressed(self):
        """Return True once per button press (edge-detected, auto-clears)."""
        if self._btn_pressed:
            self._btn_pressed = False
            return True
        return False

    @property
    def held(self):
        """Return True while button is physically held down."""
        return not self._btn.value
