from __future__ import annotations

import importlib
import sys
import types
from pathlib import Path

COMP_DIR = Path(__file__).parent.parent / "custom_components" / "smart_ventilation"
package = types.ModuleType("smart_ventilation_fan_test")
package.__path__ = [str(COMP_DIR)]
sys.modules[package.__name__] = package
fan_module = importlib.import_module("smart_ventilation_fan_test.fan")
const = importlib.import_module("smart_ventilation_fan_test.const")
FanCommandRateLimiter = fan_module.FanCommandRateLimiter


def test_initial_target_is_applied():
    limiter = FanCommandRateLimiter(deadband=2.0, command_interval=60.0)
    assert limiter.should_apply(35, const.MODE_BASE, 0.0)


def test_identical_target_is_reapplied_after_five_minutes():
    limiter = FanCommandRateLimiter(deadband=2.0, command_interval=60.0)
    limiter.mark_applied(35, 0.0)
    assert not limiter.should_apply(35, const.MODE_BASE, 299.0)
    assert limiter.should_apply(35, const.MODE_BASE, 300.0)


def test_deadband_suppresses_small_changes():
    limiter = FanCommandRateLimiter(deadband=2.0, command_interval=60.0)
    limiter.mark_applied(35, 0.0)
    assert not limiter.should_apply(36, const.MODE_BASE, 60.0)
    assert limiter.should_apply(37, const.MODE_BASE, 60.0)


def test_command_interval_limits_normal_changes():
    limiter = FanCommandRateLimiter(deadband=2.0, command_interval=60.0)
    limiter.mark_applied(20, 0.0)
    assert not limiter.should_apply(90, const.MODE_SHOWER, 30.0)
    assert limiter.should_apply(90, const.MODE_SHOWER, 60.0)


def test_manual_and_co2_changes_bypass_smoothing():
    limiter = FanCommandRateLimiter(deadband=2.0, command_interval=60.0)
    limiter.mark_applied(35, 0.0)
    assert limiter.should_apply(36, const.MODE_MANUAL, 1.0)
    limiter.mark_applied(36, 1.0)
    assert limiter.should_apply(100, const.MODE_CO2, 2.0)


def test_zero_deadband_and_interval_allow_immediate_changes():
    limiter = FanCommandRateLimiter(deadband=0.0, command_interval=0.0)
    limiter.mark_applied(35, 0.0)
    assert limiter.should_apply(36, const.MODE_BASE, 0.0)
