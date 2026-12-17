"""Duty-cycle power budget.

Everything here is an estimate from declared numbers. It does not measure
anything: the currents come from a datasheet or a meter, and the result is only
as good as those inputs.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Tuple

MS_PER_HOUR = 3_600_000.0
MS_PER_DAY = 86_400_000.0


@dataclass(frozen=True)
class Step:
    """One state in the duty cycle."""

    name: str
    current_ma: float
    duration_ms: float
    count: int = 1

    def __post_init__(self) -> None:
        if not self.name:
            raise ValueError("step name must not be empty")
        if self.current_ma < 0:
            raise ValueError("current_ma must be >= 0 for %s" % self.name)
        if self.duration_ms <= 0:
            raise ValueError("duration_ms must be > 0 for %s" % self.name)
        if self.count < 1:
            raise ValueError("count must be >= 1 for %s" % self.name)

    @property
    def total_ms(self) -> float:
        return float(self.duration_ms) * self.count

    @property
    def charge_mah(self) -> float:
        """Charge used by this step in one period."""
        return float(self.current_ma) * self.total_ms / MS_PER_HOUR


@dataclass(frozen=True)
class Profile:
    """A repeating period made of steps."""

    steps: Tuple[Step, ...]
    name: str = ""

    def __post_init__(self) -> None:
        if not self.steps:
            raise ValueError("a profile needs at least one step")
        for step in self.steps:
            if not isinstance(step, Step):
                raise TypeError("profile entries must be Step instances")

    @property
    def period_ms(self) -> float:
        return sum(step.total_ms for step in self.steps)

    @property
    def period_hours(self) -> float:
        return self.period_ms / MS_PER_HOUR

    def charge_per_period_mah(self) -> float:
        return sum(step.charge_mah for step in self.steps)

    def average_current_ma(self) -> float:
        """Charge-weighted mean current over one period."""
        return self.charge_per_period_mah() / self.period_hours

    def charge_per_day_mah(self) -> float:
        periods_per_day = MS_PER_DAY / self.period_ms
        return self.charge_per_period_mah() * periods_per_day

    def busiest_step(self) -> Step:
        """The step that uses the most charge per period."""
        return max(self.steps, key=lambda step: step.charge_mah)


@dataclass(frozen=True)
class Estimate:
    """The result, kept as named fields so a log line can print them."""

    average_current_ma: float
    usable_charge_mah: float
    runtime_hours: float
    runtime_days: float
    charge_per_day_mah: float

    def __str__(self) -> str:
        return (
            "%.3f mA average, %.1f mAh usable, %.1f h (%.2f days), %.2f mAh/day"
            % (
                self.average_current_ma,
                self.usable_charge_mah,
                self.runtime_hours,
                self.runtime_days,
                self.charge_per_day_mah,
            )
        )


def estimate(
    profile: Profile, capacity_mah: float, usable_fraction: float = 1.0
) -> Estimate:
    """Runtime for a battery of ``capacity_mah``.

    ``usable_fraction`` accounts for the part of the capacity a regulator cannot
    use; 0.8 is a common rough figure, but it is a choice, not a measurement, and
    it is the caller's to make.
    """
    if not isinstance(profile, Profile):
        raise TypeError("profile must be a Profile")
    if capacity_mah <= 0:
        raise ValueError("capacity_mah must be > 0")
    if not 0.0 < usable_fraction <= 1.0:
        raise ValueError("usable_fraction must be in (0.0, 1.0]")
    average = profile.average_current_ma()
    if average <= 0.0:
        raise ValueError("the profile draws no current, runtime is unbounded")
    usable = float(capacity_mah) * float(usable_fraction)
    hours = usable / average
    return Estimate(
        average_current_ma=average,
        usable_charge_mah=usable,
        runtime_hours=hours,
        runtime_days=hours / 24.0,
        charge_per_day_mah=profile.charge_per_day_mah(),
    )
