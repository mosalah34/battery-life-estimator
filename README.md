# battery-life-estimator

Average current and runtime from a duty-cycle power profile, in pure Python.

A battery node does not draw one current. It sleeps, wakes, measures, transmits,
and each of those has its own current and its own duration. Guessing a runtime
from "about 20 mA" is how a project ends up with a battery life of two weeks
instead of three months. This package takes the table of states and does the
arithmetic, so the assumptions are visible and can be argued with.

Nothing here measures anything. The currents come from a datasheet or a meter,
and the answer is only as good as those numbers.

## What is in the box

| Module | Purpose |
| --- | --- |
| `power_budget/profile.py` | `Step`, `Profile`, `Estimate`, `estimate` |

## Quick start

```python
from power_budget import Profile, Step, estimate

node = Profile((
    Step("sleep", 0.01, 60_000.0),      # 0.01 mA for 60 s
    Step("measure", 20.0, 200.0),       # 20 mA for 200 ms
    Step("transmit", 120.0, 300.0),     # 120 mA for 300 ms
))

print(node.period_ms)                 # 60500.0
print(node.average_current_ma())      # 0.671...
print(node.charge_per_day_mah())      # 16.11...
print(estimate(node, 2000.0, usable_fraction=0.8))
# 0.671 mA average, 1600.0 mAh usable, 2384.2 h (99.34 days), 16.11 mAh/day
```

## What the numbers mean

- **Average current** is charge-weighted: total charge over one period divided by
  the period length. Time alone would be wrong, which is the whole point.
- **Charge per day** scales the period to 24 hours, so it says what a day of
  running costs in mAh.
- **Usable charge** is capacity times `usable_fraction`. The default is 1.0, which
  is optimistic; a regulator cut-off usually means something like 0.8, and that
  choice belongs to whoever knows the hardware, not to this package.
- **`busiest_step()`** names the step that uses the most charge, which is often
  not the step that takes the most time.

## Example output

`python examples/demo.py`:

```
Illustrative sensor node, 2000 mAh battery, 80% usable

  step       current    duration    time share   charge/period  charge share
  sleep       0.01 mA     60000 ms     99.17 %     0.000167 mAh      1.48 %
  measure    20.00 mA       200 ms      0.33 %     0.001111 mAh      9.85 %
  transmit  120.00 mA       300 ms      0.50 %     0.010000 mAh     88.67 %
  period: 60500 ms (0.0168 h)
  charge per period: 0.011278 mAh

Estimate
  average current:  0.671 mA
  usable charge:    1600.0 mAh
  charge per day:   16.11 mAh
  runtime:          2384.2 hours (99.3 days)

  the busiest step by charge is 'transmit'
  even though it is 0.50 % of the period

Sensitivity
  sleep current x10 (0.10 mA)    0.760 mA average, 87.7 days
  transmit current x2 (240 mA)   1.266 mA average, 52.7 days
```

Those currents and durations are illustrative, not measured on any device. The
run is deterministic: no clock, no randomness.

## Tests

```
python -m pytest -q
```

The suite covers step charge and duration, period length, charge-weighted average
current, charge per period and per day, the busiest step, runtime from capacity
and usable fraction, consistency between the estimate and the average current, the
readable `Estimate` string, and every validation path (bad step fields, empty
profile, bad capacity, bad usable fraction, a profile that draws no current).

## Notes and limits

- No voltage, no regulator efficiency, no temperature, no self-discharge, no
  ageing. A 3.3 V rail from a 3.7 V cell and a boost converter can easily lose 15%
  to 20%, and that is not modelled.
- The profile is a repeating period. A node with irregular wake-ups, or one whose
  radio retries, has to be averaged into steps first, by hand.
- Peaks are averaged, not checked against the battery's pulse rating or the
  regulator's maximum current. That is a separate question and this package does
  not answer it.
- Nothing here has been run on hardware, and no runtime claim is a measurement.

## Layout

```
power_budget/        package
tests/               pytest suite
examples/demo.py     the run above
```
