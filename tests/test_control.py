"""Unit tests for the pure control logic in custom_components.smart_ventilation.control."""

from __future__ import annotations

import importlib
import math
import os
import sys
import types

# Load const.py and control.py as a standalone package so the tests do not
# need Home Assistant installed (the real __init__.py imports HA).
COMP_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "custom_components", "smart_ventilation")
)
_pkg = types.ModuleType("smart_ventilation")
_pkg.__path__ = [COMP_DIR]
sys.modules["smart_ventilation"] = _pkg

const = importlib.import_module("smart_ventilation.const")
control = importlib.import_module("smart_ventilation.control")

MODE_BASE = const.MODE_BASE
MODE_CO2 = const.MODE_CO2
MODE_COOKING = const.MODE_COOKING
MODE_MANUAL = const.MODE_MANUAL
MODE_NIGHT = const.MODE_NIGHT
MODE_SHOWER = const.MODE_SHOWER
MODE_SUMMER = const.MODE_SUMMER
MODE_WINTER = const.MODE_WINTER
Inputs = control.Inputs
PID = control.PID
Settings = control.Settings
VentilationController = control.VentilationController
absolute_humidity = control.absolute_humidity
dew_point = control.dew_point


def make_inputs(
    t_in=21.0,
    rh_in=50.0,
    t_out=5.0,
    rh_out=85.0,
    co2=None,
    bath_rh=None,
    bath_t=None,
    cooking=False,
    hvac_mode=None,
):
    """Build an Inputs object with sensible defaults."""
    return Inputs(
        indoor_temperature=t_in,
        indoor_humidity=rh_in,
        outdoor_temperature=t_out,
        outdoor_humidity=rh_out,
        indoor_co2=co2,
        bathroom_humidity=bath_rh,
        bathroom_temperature=bath_t,
        cooking_active=cooking,
        hvac_mode=hvac_mode,
    )


def run(controller, inputs, start=0.0, step=30.0, cycles=1):
    """Run the controller for cycles, updating at start+step .. start+cycles*step."""
    out = None
    for i in range(1, cycles + 1):
        out = controller.update(inputs, start + i * step)
    return out, start + cycles * step


def test_absolute_humidity_reference():
    """AH(20C, 50%) should be about 8.65 g/m3."""
    assert math.isclose(absolute_humidity(20.0, 50.0), 8.65, abs_tol=0.05)
    # colder air holds less moisture at the same RH
    assert absolute_humidity(0.0, 80.0) < absolute_humidity(30.0, 80.0)


def test_dew_point_sane():
    """Dew point must be at or below the temperature."""
    assert dew_point(20.0, 50.0) <= 20.0
    assert math.isclose(dew_point(20.0, 100.0), 20.0, abs_tol=0.1)


def test_pid_proportional_and_clamp():
    """PID output follows the error and clamps to its output range."""
    pid = PID(kp=2.0, ki=0.0, kd=0.0, setpoint=50.0, out_min=0.0, out_max=10.0)
    assert pid.update(50.0, 30.0) == 0.0
    assert pid.update(55.0, 30.0) == 10.0  # 2*5 = 10
    assert pid.update(52.0, 30.0) == 4.0


def test_base_mode_normal_conditions():
    """Mild conditions: base mode, target within the base range."""
    c = VentilationController(Settings())
    out, _ = run(c, make_inputs(), cycles=3)
    assert out.mode == MODE_BASE
    assert 20 <= out.target <= 35


def test_never_below_fan_min():
    """Fan target never drops below fan_min, even in very dry winter air."""
    c = VentilationController(Settings())
    out, _ = run(c, make_inputs(rh_in=25.0, rh_out=40.0, t_out=0.0), cycles=3)
    assert out.target == 10
    assert out.mode == MODE_WINTER


def test_winter_dry_protection_levels():
    """Below winter_min_rh the base is capped at winter_max."""
    c = VentilationController(Settings())
    out, _ = run(c, make_inputs(rh_in=36.0), cycles=3)
    assert out.mode == MODE_WINTER
    assert out.target == 15


def test_summer_warm_humid_outside_is_capped():
    """Hot humid outdoor air must not be pulled in: summer cap applies."""
    c = VentilationController(Settings())
    # 30C/75% outside (AH ~22.7), 24C/55% inside (AH ~12): warm + much more humid
    out, _ = run(c, make_inputs(t_in=24.0, rh_in=55.0, t_out=30.0, rh_out=75.0), cycles=3)
    assert out.mode == MODE_SUMMER
    assert out.target == 20
    assert out.ah_outdoor > out.ah_indoor + 1.0


def test_night_cooling_in_summer_evening():
    """Cool evening air is welcome when it is warm inside."""
    c = VentilationController(Settings())
    out, _ = run(c, make_inputs(t_in=26.0, rh_in=50.0, t_out=18.0, rh_out=80.0), cycles=3)
    assert out.mode == MODE_NIGHT
    assert out.target >= 20


def test_night_cooling_not_applied_in_winter():
    """Cold night air in winter must not trigger night cooling (house would chill)."""
    c = VentilationController(Settings())
    out, _ = run(c, make_inputs(t_in=21.0, rh_in=50.0, t_out=5.0, rh_out=90.0), cycles=3)
    assert out.mode != MODE_NIGHT


def test_co2_health_floor_wins():
    """High CO2 raises the ventilation floor above the comfort base."""
    c = VentilationController(Settings())
    out, _ = run(c, make_inputs(rh_in=45.0, co2=1600.0), cycles=3)
    assert out.mode == MODE_CO2
    assert out.target > 35


def test_shower_boost_relative_delta_summer():
    """Shower detection uses bathroom-vs-indoor delta, so high summer RH is fine."""
    c = VentilationController(Settings())
    # summer: both humid; shower raises bathroom RH further above indoor
    out, now = run(c, make_inputs(t_in=26.0, rh_in=65.0, bath_rh=66.0), cycles=2)
    assert not out.shower_active
    out, now = run(c, make_inputs(t_in=26.0, rh_in=65.0, bath_rh=82.0), start=now, cycles=2)
    assert out.shower_active
    assert out.mode == MODE_SHOWER
    assert out.target > out.base
    # after the shower the delta decays below the off threshold: boost ends
    out, _ = run(c, make_inputs(t_in=26.0, rh_in=65.0, bath_rh=68.0), start=now, cycles=2)
    assert not out.shower_active
    assert out.shower_boost == 0.0


def test_shower_max_duration_cap():
    """Boost ends after shower_max_min even if the delta stays high."""
    c = VentilationController(Settings(shower_max_min=1.0))
    out, now = run(c, make_inputs(rh_in=50.0, bath_rh=70.0), cycles=1)
    assert out.shower_active
    out, _ = run(c, make_inputs(rh_in=50.0, bath_rh=70.0), start=now, step=120.0, cycles=1)
    assert not out.shower_active


def test_shower_trend_noise_does_not_retrigger_during_cooldown():
    """A trend spike while the delta is back to normal must not restart the boost."""
    c = VentilationController(Settings(shower_retrigger_cooldown_min=15.0))
    out, now = run(c, make_inputs(rh_in=50.0, bath_rh=70.0), cycles=1)
    assert out.shower_active
    # delta decays below the off threshold: shower boost ends
    out, now = run(c, make_inputs(rh_in=50.0, bath_rh=54.0), start=now, cycles=1)
    assert not out.shower_active
    # quantized sensor noise wiggles the delta, producing a large trend spike
    out, now = run(c, make_inputs(rh_in=50.0, bath_rh=53.0), start=now, cycles=1)
    out, now = run(c, make_inputs(rh_in=50.0, bath_rh=55.0), start=now, cycles=1)
    assert not out.shower_active
    assert out.shower_boost == 0.0
    assert out.mode != MODE_SHOWER


def test_shower_can_retrigger_after_cooldown():
    """After the cooldown a real delta rise starts the shower boost again."""
    c = VentilationController(Settings(shower_retrigger_cooldown_min=15.0))
    out, now = run(c, make_inputs(rh_in=50.0, bath_rh=70.0), cycles=1)
    assert out.shower_active
    out, now = run(c, make_inputs(rh_in=50.0, bath_rh=54.0), start=now, cycles=1)
    assert not out.shower_active
    out, now = run(c, make_inputs(rh_in=50.0, bath_rh=54.0), start=now, step=1200.0, cycles=1)
    assert not out.shower_active
    out, _ = run(c, make_inputs(rh_in=50.0, bath_rh=70.0), start=now, cycles=1)
    assert out.shower_active
    assert out.mode == MODE_SHOWER


def test_thermostat_cool_forces_summer_mode():
    """A cooling thermostat selects summer mode even with cool dry outside air."""
    c = VentilationController(Settings())
    out, _ = run(c, make_inputs(t_in=24.0, rh_in=55.0, t_out=10.0, rh_out=50.0, hvac_mode="cool"), cycles=3)
    assert out.mode == MODE_SUMMER
    assert out.target == 20  # summer cap


def test_thermostat_heat_enables_winter_protection():
    """A heating thermostat enables winter dry-air protection."""
    c = VentilationController(Settings())
    out, _ = run(c, make_inputs(rh_in=36.0, t_out=20.0, hvac_mode="heat"), cycles=3)
    assert out.mode == MODE_WINTER
    assert out.target == 15
    out, _ = run(c, make_inputs(rh_in=25.0, t_out=20.0, hvac_mode="heat"), start=90.0, cycles=3)
    assert out.mode == MODE_WINTER
    assert out.target == 10  # very dry: fan minimum


def test_thermostat_heat_no_winter_when_humid():
    """Heating mode with comfortable indoor humidity stays in base mode."""
    c = VentilationController(Settings())
    out, _ = run(c, make_inputs(rh_in=60.0, t_out=20.0, hvac_mode="heat"), cycles=3)
    assert out.mode == MODE_BASE


def test_no_thermostat_keeps_heuristic_fallback():
    """Without a thermostat the temperature-based heuristic still works."""
    c = VentilationController(Settings())
    out, _ = run(c, make_inputs(t_in=24.0, rh_in=55.0, t_out=30.0, rh_out=75.0, hvac_mode=None), cycles=3)
    assert out.mode == MODE_SUMMER


def test_cooking_boost_and_cooldown():
    """Cooking raises the target and keeps boosting during the cooldown."""
    c = VentilationController(Settings())
    out, now = run(c, make_inputs(cooking=True), cycles=1)
    assert out.mode == MODE_COOKING
    assert out.target == 55
    out, now = run(c, make_inputs(cooking=False), start=now, step=600.0, cycles=1)
    assert out.cooking  # still within 20 min cooldown
    out, _ = run(c, make_inputs(cooking=False), start=now, step=900.0, cycles=1)
    assert not out.cooking


def test_manual_boost_service():
    """force_boost forces a minimum level for the given duration."""
    c = VentilationController(Settings())
    c.force_boost(80.0, 30.0, now=0.0)
    out, now = run(c, make_inputs(), start=0.0, cycles=2)
    assert out.mode == MODE_MANUAL
    assert out.target == 80
    out, _ = run(c, make_inputs(), start=now, step=2000.0, cycles=1)
    assert out.mode != MODE_MANUAL
    assert out.target < 80


def test_missing_sensors_fall_back_safely():
    """With missing optional sensors the controller still returns a sane target."""
    c = VentilationController(Settings())
    out, _ = run(c, make_inputs(co2=None, bath_rh=None, cooking=False), cycles=2)
    assert out.target >= 10
    assert out.mode == MODE_BASE

def test_mode_stays_shower_while_active_even_when_boost_is_zero():
    """While the boost is active the mode stays shower, even if the PID output
    momentarily clamps to 0 (delta between off_delta and the setpoint)."""
    c = VentilationController(Settings())
    out, now = run(c, make_inputs(rh_in=50.0, bath_rh=70.0), cycles=1)
    assert out.shower_active
    # delta decays to 8: above off_delta (6) so the boost stays active, but
    # below the setpoint (10) so the PID output eventually clamps to 0
    out, _ = run(c, make_inputs(rh_in=50.0, bath_rh=58.0), start=now, cycles=3)
    assert out.shower_active
    assert out.shower_boost == 0.0
    assert out.mode == MODE_SHOWER


def test_windowed_trend_ignores_fast_sensor_noise():
    """Fast +-1% wiggles in the delta must not look like a shower trend.

    The old per-update trend turned 1% quantization noise arriving 30 s apart
    into spikes of 120 %/h and triggered the boost on noise."""
    c = VentilationController(Settings())
    now = 0.0
    out = None
    for i in range(10):
        bath = 60.0 if i % 2 == 0 else 61.0  # delta alternates 10 / 11
        out, now = run(c, make_inputs(rh_in=50.0, bath_rh=bath), start=now, cycles=1)
    assert not out.shower_active
    assert out.shower_boost == 0.0
    assert out.mode != MODE_SHOWER


def test_after_off_retrigger_needs_on_delta_not_trend():
    """After a finished boost and cooldown, only delta >= shower_on_delta
    restarts the shower boost; a trend rise alone no longer retriggers."""
    c = VentilationController(Settings(shower_retrigger_cooldown_min=15.0))
    out, now = run(c, make_inputs(rh_in=50.0, bath_rh=70.0), cycles=1)
    assert out.shower_active
    out, now = run(c, make_inputs(rh_in=50.0, bath_rh=54.0), start=now, cycles=1)
    assert not out.shower_active  # delta 4 < off_delta: boost ends
    # cooldown (15 min) has passed; delta 8 is below on_delta (12) and must
    # not retrigger even though it rose from 4
    out, now = run(c, make_inputs(rh_in=50.0, bath_rh=58.0), start=now, step=1200.0, cycles=1)
    assert not out.shower_active
    assert out.shower_boost == 0.0
    assert out.mode != MODE_SHOWER
    # a clearly elevated delta does retrigger
    out, _ = run(c, make_inputs(rh_in=50.0, bath_rh=63.0), start=now, cycles=1)
    assert out.shower_active
    assert out.mode == MODE_SHOWER


def test_max_duration_retrigger_requires_clear_period():
    c = VentilationController(Settings(shower_max_min=1.0))
    out, now = run(c, make_inputs(rh_in=50.0, bath_rh=70.0), cycles=1)
    assert out.shower_active
    out, now = run(c, make_inputs(rh_in=50.0, bath_rh=70.0), start=now, step=90.0, cycles=1)
    assert not out.shower_active
    assert out.shower_stop_reason == const.SHOWER_STOP_MAX
    out, now = run(c, make_inputs(rh_in=50.0, bath_rh=70.0), start=now, step=900.0, cycles=1)
    assert not out.shower_active
    assert out.shower_status == const.SHOWER_STATUS_REARM
    out, now = run(c, make_inputs(rh_in=50.0, bath_rh=58.0), start=now, step=600.0, cycles=1)
    assert not out.shower_active
    out, now = run(c, make_inputs(rh_in=50.0, bath_rh=58.0), start=now, step=600.0, cycles=1)
    assert out.shower_status == const.SHOWER_STATUS_IDLE
    out, now = run(c, make_inputs(rh_in=50.0, bath_rh=70.0), start=now, step=30.0, cycles=1)
    assert out.shower_active


def test_missing_bathroom_data_stops_shower_after_timeout():
    c = VentilationController(Settings(shower_missing_timeout_min=5.0))
    out, now = run(c, make_inputs(rh_in=50.0, bath_rh=70.0), cycles=1)
    assert out.shower_active
    out, now = run(c, make_inputs(rh_in=50.0, bath_rh=None), start=now, cycles=1)
    assert out.shower_active
    assert out.shower_status == const.SHOWER_STATUS_MISSING
    out, now = run(c, make_inputs(rh_in=50.0, bath_rh=None), start=now, step=300.0, cycles=1)
    assert out.shower_active
    out, now = run(c, make_inputs(rh_in=50.0, bath_rh=None), start=now, step=30.0, cycles=1)
    assert not out.shower_active
    assert out.shower_stop_reason == const.SHOWER_STOP_SENSOR
    assert out.shower_missing_duration > 5.0
    assert out.mode != MODE_SHOWER
    out, now = run(c, make_inputs(rh_in=50.0, bath_rh=70.0), start=now, step=30.0, cycles=1)
    assert not out.shower_active
    assert out.shower_missing_duration == 0.0


def test_max_duration_is_evaluated_while_sensor_is_missing():
    c = VentilationController(Settings(shower_max_min=1.0, shower_missing_timeout_min=60.0))
    out, now = run(c, make_inputs(rh_in=50.0, bath_rh=70.0), cycles=1)
    out, now = run(c, make_inputs(rh_in=50.0, bath_rh=None), start=now, step=90.0, cycles=1)
    assert not out.shower_active
    assert out.shower_stop_reason == const.SHOWER_STOP_MAX


def test_short_sensor_gap_resets_shower_pid_before_recovery():
    c = VentilationController(Settings())
    out, now = run(c, make_inputs(rh_in=50.0, bath_rh=80.0), cycles=1)
    assert out.shower_boost == 70.0
    out, now = run(c, make_inputs(rh_in=50.0, bath_rh=None), start=now, cycles=1)
    assert out.shower_active
    out, now = run(c, make_inputs(rh_in=50.0, bath_rh=66.0), start=now, cycles=1)
    assert out.shower_active
    assert 0.0 < out.shower_boost < 70.0


def test_optional_bathroom_sensor_absence_does_not_create_missing_alarm():
    c = VentilationController(Settings())
    out, _ = run(c, make_inputs(bath_rh=None, bath_t=None), cycles=2)
    assert out.shower_status == const.SHOWER_STATUS_IDLE
    assert out.shower_missing_duration == 0.0
    assert out.shower_rearm_remaining == 0.0
    assert out.shower_stop_reason == const.SHOWER_STOP_NONE


def test_observed_shower_sequence_blocks_cooldown_retrigger():
    c = VentilationController(Settings())
    out = c.update(make_inputs(rh_in=49.4, bath_rh=84.083), 0.0)
    assert out.shower_active
    out = c.update(make_inputs(rh_in=49.8, bath_rh=92.06), 4500.0)
    assert out.shower_active
    out = c.update(make_inputs(rh_in=49.8, bath_rh=92.06), 4800.0)
    assert not out.shower_active
    assert out.shower_stop_reason == const.SHOWER_STOP_MAX
    out = c.update(make_inputs(rh_in=49.8, bath_rh=74.12), 5700.0)
    assert not out.shower_active
    assert out.shower_status == const.SHOWER_STATUS_REARM
    out = c.update(make_inputs(rh_in=50.7, bath_rh=60.46), 6000.0)
    out = c.update(make_inputs(rh_in=50.7, bath_rh=60.46), 6600.0)
    assert not out.shower_active
    assert out.shower_status == const.SHOWER_STATUS_IDLE
    out = c.update(make_inputs(rh_in=50.7, bath_rh=67.36), 6900.0)
    assert out.shower_active

def test_high_humidity_removal_activates_with_drying_potential():
    c = VentilationController(Settings())
    out, _ = run(
        c,
        make_inputs(t_in=20.5, rh_in=56.0, t_out=5.0, rh_out=80.0, hvac_mode="heat"),
        cycles=1,
    )
    assert out.humidity_override_active
    assert out.drying_potential > 1.0
    assert out.target == 45
    assert out.mode == const.MODE_HUMIDITY


def test_high_humidity_removal_requires_drier_outdoor_air():
    c = VentilationController(Settings())
    out, _ = run(
        c,
        make_inputs(t_in=20.5, rh_in=56.0, t_out=20.0, rh_out=90.0, hvac_mode="heat"),
        cycles=1,
    )
    assert not out.humidity_override_active
    assert out.drying_potential < 0.0
    assert out.target == 35
    assert out.mode == MODE_BASE


def test_high_humidity_removal_hysteresis_and_minimum_dwell():
    c = VentilationController(Settings())
    inputs = make_inputs(t_in=20.5, rh_in=56.0, t_out=5.0, rh_out=80.0, hvac_mode="heat")
    out, now = run(c, inputs, cycles=1)
    assert out.humidity_override_active
    out, now = run(c, make_inputs(t_in=20.5, rh_in=54.0, t_out=5.0, rh_out=80.0, hvac_mode="heat"), start=now, cycles=1)
    assert out.humidity_override_active
    out, now = run(c, make_inputs(t_in=20.5, rh_in=51.0, t_out=5.0, rh_out=80.0, hvac_mode="heat"), start=now, cycles=1)
    assert out.humidity_override_active
    out, now = run(c, make_inputs(t_in=20.5, rh_in=51.0, t_out=5.0, rh_out=80.0, hvac_mode="heat"), start=now, step=600.0, cycles=1)
    assert not out.humidity_override_active


def test_high_humidity_removal_stops_immediately_without_drying():
    c = VentilationController(Settings())
    out, now = run(c, make_inputs(t_in=20.5, rh_in=56.0, t_out=5.0, rh_out=80.0, hvac_mode="heat"), cycles=1)
    assert out.humidity_override_active
    out, now = run(c, make_inputs(t_in=20.5, rh_in=56.0, t_out=20.0, rh_out=90.0, hvac_mode="heat"), start=now, cycles=1)
    assert not out.humidity_override_active


def test_high_humidity_removal_preserves_co2_priority():
    c = VentilationController(Settings())
    out, _ = run(
        c,
        make_inputs(t_in=20.5, rh_in=56.0, t_out=5.0, rh_out=80.0, co2=2000.0, hvac_mode="heat"),
        cycles=1,
    )
    assert out.humidity_override_active
    assert out.target >= 65
    assert out.mode == MODE_CO2


def test_high_humidity_removal_preserves_manual_priority():
    c = VentilationController(Settings())
    c.force_boost(80.0, 30.0, now=0.0)
    out, _ = run(c, make_inputs(t_in=20.5, rh_in=56.0, t_out=5.0, rh_out=80.0, hvac_mode="heat"), cycles=1)
    assert out.humidity_override_active
    assert out.target == 80
    assert out.mode == MODE_MANUAL


if __name__ == "__main__":
    failures = 0
    for name, fn in sorted(list(globals().items())):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"PASS {name}")
            except AssertionError as exc:
                failures += 1
                print(f"FAIL {name}: {exc}")
    sys.exit(1 if failures else 0)
