"""Extract of the shortcut controller used on the 2:09.657 run, points 287–378."""
from collections import deque

import numpy as np


class TreeJump:
    """One instance per lap. Input coordinates come from the scenery tracker."""
    def __init__(self, params):
        self.p = params
        self.offsets = []
        self.pulse_index = 0
        self.matches = deque(maxlen=4)
        self.jumped = False
        self.shift = 0.0

    def takeoff_point(self, point, match):
        """The six-image matcher estimates time relative to takeoff, in 50 ms ticks."""
        if self.jumped or not 336 < point < 357:
            return point
        tick, shift, quality = match
        # Bring earlier estimates forward to the current tick before averaging.
        self.matches = deque(((t + 1, x) for t, x in self.matches), maxlen=4)
        if quality > 0.88 and -10.5 < tick < 3.95:
            self.matches.append((tick, shift))
        elif self.matches:
            self.matches.popleft()

        reliable = len(self.matches) >= 2
        if reliable:
            estimate = np.mean([t for t, _ in self.matches])
            ready = estimate >= self.p["when"] or point >= 353
        else:
            ready = point >= 350
        if ready:
            if reliable:
                self.shift = float(np.mean([x for _, x in self.matches]))
            self.jumped = True
            return 350.0
        return 349.99 if point >= 350 else point

    def drive(self, point, dx=None, match=None):
        """Return (stick, buttons). At 287–292 the ordinary driver still has control."""
        if not 287 < point < 378:
            raise ValueError("This excerpt only covers the approach and jump.")
        if point < 292:
            self.offsets.append(dx)
            return None
        if len(self.offsets) < 2:
            raise ValueError("This excerpt needs two or more entry observations.")

        s = self.takeoff_point(point, match)
        p = self.p
        press_r = False
        if self.pulse_index < len(p["pulse"]) and s < 311:
            # Solve predicted_offset = bias + slope * entry_offset + response * dose.
            bias, slope, response = p["fit"]
            dose = (p["target"] - bias - slope * np.mean(self.offsets)) / response
            turn = -np.clip(dose, p["min"], 5.0) * p["pulse"][self.pulse_index]
            self.pulse_index += 1
        elif s < p["takeoff"]:
            turn = 0.0
            press_r = True
        else:
            # Only the portion of the original steering curves up to point 378.
            turn = np.interp(s, [350, 358, 378], [0, 0, -0.20])
            turn -= p["turn"] * np.interp(s, [350, 352, 370, 385], [0, 0.3, 0.6, 0.76])
            if s < p["takeoff"] + 7:
                turn = p["flick"] + np.clip(0.08 * self.shift, -0.30, 0.17)
            press_r = p["kick"] <= s < p["kick"] + 6

        buttons = "A"
        if press_r:
            buttons += "R"
        if p["boost"] < s < p["boost"] + 6:
            buttons += "L"
        return max(0, min(255, round(128 + 128 * turn))), buttons
