"""Average current and runtime from a duty-cycle power profile.

A battery-powered node spends its life in a few states: asleep, awake and
measuring, transmitting. Each state has a current and a duration. This package
turns that table into an average current, the charge used per day, and a runtime
for a given battery capacity.

The arithmetic is straightforward; the value is that it is explicit, so the
assumptions can be argued with instead of guessed at. Pure Python, no
dependencies.
"""

from .profile import Estimate, Profile, Step, estimate

__all__ = ["Step", "Profile", "Estimate", "estimate"]

__version__ = "0.1.0"
