"""Estimate runtime for a made-up battery sensor node.

The currents and durations are illustrative, not measured on any device. Change
them to your own numbers; the arithmetic is the point.

Run with:  python examples/demo.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from power_budget import Profile, Step, estimate

CAPACITY_MAH = 2000.0
USABLE = 0.8


def make_profile(sleep_ma=0.01, transmit_ma=120.0):
    return Profile(
        (
            Step("sleep", sleep_ma, 60_000.0),
            Step("measure", 20.0, 200.0),
            Step("transmit", transmit_ma, 300.0),
        ),
        name="sensor node",
    )


def show(profile):
    period = profile.period_ms
    total_charge = profile.charge_per_period_mah()
    print("  step       current    duration    time share   charge/period  charge share")
    for step in profile.steps:
        print(
            "  %-9s %6.2f mA  %8.0f ms  %8.2f %%   %10.6f mAh  %8.2f %%"
            % (
                step.name,
                step.current_ma,
                step.duration_ms,
                step.total_ms / period * 100.0,
                step.charge_mah,
                step.charge_mah / total_charge * 100.0,
            )
        )
    print("  period: %.0f ms (%.4f h)" % (period, profile.period_hours))
    print("  charge per period: %.6f mAh" % total_charge)
    print()


def main():
    profile = make_profile()
    print("Illustrative sensor node, %.0f mAh battery, %.0f%% usable" % (CAPACITY_MAH, USABLE * 100))
    print()
    show(profile)

    result = estimate(profile, CAPACITY_MAH, usable_fraction=USABLE)
    print("Estimate")
    print("  average current:  %.3f mA" % result.average_current_ma)
    print("  usable charge:    %.1f mAh" % result.usable_charge_mah)
    print("  charge per day:   %.2f mAh" % result.charge_per_day_mah)
    print("  runtime:          %.1f hours (%.1f days)" % (result.runtime_hours, result.runtime_days))
    print()
    print("  the busiest step by charge is %r" % profile.busiest_step().name)
    print("  even though it is %.2f %% of the period"
          % (profile.busiest_step().total_ms / profile.period_ms * 100.0))
    print()

    print("Sensitivity")
    for label, changed in (
        ("sleep current x10 (0.10 mA)", make_profile(sleep_ma=0.10)),
        ("transmit current x2 (240 mA)", make_profile(transmit_ma=240.0)),
    ):
        other = estimate(changed, CAPACITY_MAH, usable_fraction=USABLE)
        print(
            "  %-30s %.3f mA average, %.1f days"
            % (label, other.average_current_ma, other.runtime_days)
        )


if __name__ == "__main__":
    main()
