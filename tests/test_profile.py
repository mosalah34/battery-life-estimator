import pytest

from power_budget import Estimate, Profile, Step, estimate


def node_profile():
    return Profile(
        (
            Step("sleep", 0.01, 60_000.0),
            Step("measure", 20.0, 200.0),
            Step("transmit", 120.0, 300.0),
        ),
        name="sensor node",
    )


def test_step_charge_and_total_time():
    step = Step("active", 10.0, 1000.0, count=3)
    assert step.total_ms == 3000.0
    assert step.charge_mah == pytest.approx(10.0 * 3000.0 / 3_600_000.0)


def test_period_length():
    profile = node_profile()
    assert profile.period_ms == pytest.approx(60_500.0)
    assert profile.period_hours == pytest.approx(60_500.0 / 3_600_000.0)


def test_average_current_is_charge_weighted():
    profile = Profile((Step("half", 0.0, 1000.0), Step("load", 10.0, 1000.0)))
    assert profile.average_current_ma() == pytest.approx(5.0)


def test_average_current_of_a_mostly_sleeping_node_is_small():
    profile = node_profile()
    # 0.01 mA for 60 s, 20 mA for 0.2 s, 120 mA for 0.3 s over 60.5 s
    expected = (0.01 * 60_000 + 20 * 200 + 120 * 300) / 60_500.0
    assert profile.average_current_ma() == pytest.approx(expected)
    assert profile.average_current_ma() < 1.0


def test_charge_per_period_and_per_day():
    profile = Profile((Step("load", 2.0, 3_600_000.0),))
    assert profile.charge_per_period_mah() == pytest.approx(2.0)
    assert profile.charge_per_day_mah() == pytest.approx(48.0)


def test_busiest_step_is_the_one_using_most_charge():
    profile = node_profile()
    # 0.3 s of transmit costs far more charge than 60 s of sleep.
    assert profile.busiest_step().name == "transmit"


def test_runtime_from_capacity():
    profile = Profile((Step("load", 1.0, 3_600_000.0),))
    result = estimate(profile, 2000.0, usable_fraction=0.8)
    assert isinstance(result, Estimate)
    assert result.usable_charge_mah == pytest.approx(1600.0)
    assert result.runtime_hours == pytest.approx(1600.0)
    assert result.runtime_days == pytest.approx(1600.0 / 24.0)


def test_runtime_matches_the_average_current():
    profile = node_profile()
    result = estimate(profile, 2000.0, usable_fraction=0.8)
    assert result.average_current_ma == pytest.approx(profile.average_current_ma())
    assert result.runtime_hours == pytest.approx(
        result.usable_charge_mah / profile.average_current_ma()
    )


def test_estimate_string_is_readable():
    result = estimate(Profile((Step("load", 1.0, 3_600_000.0),)), 100.0)
    text = str(result)
    assert "1.000 mA average" in text
    assert "100.0 h" in text


def test_step_validation():
    with pytest.raises(ValueError):
        Step("", 1.0, 1.0)
    with pytest.raises(ValueError):
        Step("x", -1.0, 1.0)
    with pytest.raises(ValueError):
        Step("x", 1.0, 0.0)
    with pytest.raises(ValueError):
        Step("x", 1.0, 1.0, count=0)


def test_profile_validation():
    with pytest.raises(ValueError):
        Profile(())
    with pytest.raises(TypeError):
        Profile(("sleep",))


def test_estimate_validation():
    profile = Profile((Step("load", 1.0, 1000.0),))
    with pytest.raises(ValueError):
        estimate(profile, 0.0)
    with pytest.raises(ValueError):
        estimate(profile, 100.0, usable_fraction=0.0)
    with pytest.raises(ValueError):
        estimate(profile, 100.0, usable_fraction=1.5)
    with pytest.raises(TypeError):
        estimate("profile", 100.0)


def test_a_profile_with_no_current_has_no_finite_runtime():
    profile = Profile((Step("idle", 0.0, 1000.0),))
    assert profile.average_current_ma() == 0.0
    with pytest.raises(ValueError):
        estimate(profile, 100.0)
