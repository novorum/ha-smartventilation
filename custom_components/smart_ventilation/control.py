"""Pure control logic for Smart Ventilation.

This module intentionally has no Home Assistant imports so it can be unit
tested with plain pytest (see tests/test_control.py).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from .const import (
    DEFAULTS,
    MODE_BASE,
    MODE_CO2,
    MODE_COOKING,
    MODE_HUMIDITY,
    MODE_MANUAL,
    MODE_NIGHT,
    MODE_SHOWER,
    MODE_SUMMER,
    MODE_WINTER,
    SHOWER_STATUS_ACTIVE,
    SHOWER_STATUS_COOLDOWN,
    SHOWER_STATUS_IDLE,
    SHOWER_STATUS_MISSING,
    SHOWER_STATUS_REARM,
    SHOWER_STOP_HUMIDITY,
    SHOWER_STOP_MAX,
    SHOWER_STOP_NONE,
    SHOWER_STOP_SENSOR,
)

# Trend window for shower detection. The delta trend is computed over this
# window instead of between two consecutive updates: every tracked input
# change triggers a refresh, so updates can arrive seconds apart and the old
# per-update trend turned 1% quantization noise into spikes of hundreds of
# %/h. A real shower raises the delta by several % within a few minutes
# (observed ~240 %/h over 5 min), while 1% noise over 5 min is only 12 %/h.
TREND_WINDOW_S: float = 300.0
TREND_MIN_SPAN_S: float = 60.0
PID_RESET_GAP_S: float = 300.0


def absolute_humidity(temp_c: float, rh: float) -> float:
    """Return absolute humidity in g/m3 using the Magnus formula."""
    es = 6.112 * math.exp(17.67 * temp_c / (temp_c + 243.5))
    return 216.7 * es * rh / 100.0 / (273.15 + temp_c)


def dew_point(temp_c: float, rh: float) -> float:
    """Return the dew point in degrees Celsius."""
    a, b = 17.67, 243.5
    alpha = math.log(rh / 100.0) + a * temp_c / (b + temp_c)
    return b * alpha / (a - alpha)


class PID:
    """Discrete PID controller with output clamping and simple anti-windup."""

    def __init__(
        self,
        kp: float,
        ki: float,
        kd: float,
        setpoint: float,
        out_min: float,
        out_max: float,
    ) -> None:
        """Initialize the controller. Error is measurement - setpoint."""
        self.kp = kp
        self.ki = ki
        self.kd = kd
        self.setpoint = setpoint
        self.out_min = out_min
        self.out_max = out_max
        self.integral = 0.0
        self.prev_error: float | None = None

    def reset(self) -> None:
        """Reset the integral and derivative state."""
        self.integral = 0.0
        self.prev_error = None

    def update(self, measurement: float, dt: float) -> float:
        """Update with a new measurement and return the clamped output."""
        error = measurement - self.setpoint
        if dt > 0:
            self.integral += error * dt
        derivative = 0.0
        if self.prev_error is not None and dt > 0:
            derivative = (error - self.prev_error) / dt
        self.prev_error = error
        output = self.kp * error + self.ki * self.integral + self.kd * derivative
        if self.ki != 0:
            proportional = self.kp * error + self.kd * derivative
            self.integral = min(
                max(self.integral, (self.out_min - proportional) / self.ki),
                (self.out_max - proportional) / self.ki,
            )
            output = proportional + self.ki * self.integral
        return min(max(output, self.out_min), self.out_max)


@dataclass
class Inputs:
    """Raw sensor inputs for one control cycle. None means unavailable."""

    indoor_temperature: float | None
    indoor_humidity: float | None
    outdoor_temperature: float | None
    outdoor_humidity: float | None
    indoor_co2: float | None = None
    bathroom_humidity: float | None = None
    bathroom_temperature: float | None = None
    cooking_active: bool = False
    hvac_mode: str | None = None


@dataclass
class Settings:
    """Tunable settings, mirrored 1:1 from the option keys in const.py."""

    update_interval: float = DEFAULTS["update_interval"]
    fan_min: float = DEFAULTS["fan_min"]
    fan_deadband: float = DEFAULTS["fan_deadband"]
    fan_command_interval: float = DEFAULTS["fan_command_interval"]
    base_min: float = DEFAULTS["base_min"]
    base_max: float = DEFAULTS["base_max"]
    rh_setpoint: float = DEFAULTS["rh_setpoint"]
    humidity_on_rh: float = DEFAULTS["humidity_on_rh"]
    humidity_off_rh: float = DEFAULTS["humidity_off_rh"]
    humidity_max: float = DEFAULTS["humidity_max"]
    humidity_min_dwell_min: float = DEFAULTS["humidity_min_dwell_min"]
    rh_kp: float = DEFAULTS["rh_kp"]
    rh_ki: float = DEFAULTS["rh_ki"]
    rh_kd: float = DEFAULTS["rh_kd"]
    co2_setpoint: float = DEFAULTS["co2_setpoint"]
    co2_kp: float = DEFAULTS["co2_kp"]
    co2_ki: float = DEFAULTS["co2_ki"]
    co2_kd: float = DEFAULTS["co2_kd"]
    ah_margin: float = DEFAULTS["ah_margin"]
    temp_margin: float = DEFAULTS["temp_margin"]
    summer_max: float = DEFAULTS["summer_max"]
    night_min_indoor_temp: float = DEFAULTS["night_min_indoor_temp"]
    winter_min_rh: float = DEFAULTS["winter_min_rh"]
    winter_max: float = DEFAULTS["winter_max"]
    winter_dry_rh: float = DEFAULTS["winter_dry_rh"]
    shower_on_delta: float = DEFAULTS["shower_on_delta"]
    shower_off_delta: float = DEFAULTS["shower_off_delta"]
    shower_setpoint: float = DEFAULTS["shower_setpoint"]
    shower_kp: float = DEFAULTS["shower_kp"]
    shower_ki: float = DEFAULTS["shower_ki"]
    shower_kd: float = DEFAULTS["shower_kd"]
    shower_trend_on: float = DEFAULTS["shower_trend_on"]
    shower_max_min: float = DEFAULTS["shower_max_min"]
    shower_boost_max: float = DEFAULTS["shower_boost_max"]
    shower_retrigger_cooldown_min: float = DEFAULTS["shower_retrigger_cooldown_min"]
    shower_rearm_delta: float = DEFAULTS["shower_rearm_delta"]
    shower_rearm_clear_min: float = DEFAULTS["shower_rearm_clear_min"]
    shower_missing_timeout_min: float = DEFAULTS["shower_missing_timeout_min"]
    bathroom_temp_delta: float = DEFAULTS["bathroom_temp_delta"]
    cook_boost: float = DEFAULTS["cook_boost"]
    cook_cooldown_min: float = DEFAULTS["cook_cooldown_min"]


@dataclass
class Output:
    """Result of one control cycle."""

    target: int
    mode: str
    base: float
    co2_floor: float
    shower_boost: float
    shower_active: bool
    cooking: bool
    ah_indoor: float | None
    ah_outdoor: float | None
    delta_rh: float | None
    shower_status: str = SHOWER_STATUS_IDLE
    shower_stop_reason: str = SHOWER_STOP_NONE
    shower_rearm_remaining: float = 0.0
    shower_missing_duration: float = 0.0
    humidity_override_active: bool = False
    drying_potential: float | None = None


def settings_from_options(options: dict) -> Settings:
    """Build Settings from a config entry options dict, using defaults."""
    return Settings(**{key: options.get(key, default) for key, default in DEFAULTS.items() if key != "cook_active_states"})


@dataclass
class VentilationController:
    """Stateful controller: call update() once per cycle with a monotonic now."""

    settings: Settings
    humidity_override_active: bool = False
    humidity_override_since: float | None = None
    last_update: float | None = None
    delta_hist: list[tuple[float, float]] = field(default_factory=list)
    shower_active: bool = False
    shower_since: float = 0.0
    shower_off_since: float | None = None
    shower_clear_since: float | None = None
    shower_missing_since: float | None = None
    shower_stop_reason: str = SHOWER_STOP_NONE
    shower_rearm_remaining: float = 0.0
    shower_missing_duration: float = 0.0
    cook_until: float = 0.0
    manual_boost_until: float = 0.0
    manual_boost: float = 0.0
    pid_rh: PID = field(init=False)
    pid_co2: PID = field(init=False)
    pid_shower: PID = field(init=False)

    def __post_init__(self) -> None:
        """Create the three PID controllers."""
        s = self.settings
        mid = (s.base_min + s.base_max) / 2.0
        self.pid_rh = PID(
            s.rh_kp, s.rh_ki, s.rh_kd, s.rh_setpoint, -(mid - s.base_min), s.base_max - mid
        )
        self.pid_co2 = PID(s.co2_kp, s.co2_ki, s.co2_kd, s.co2_setpoint, 0.0, 100.0 - s.fan_min)
        self.pid_shower = PID(s.shower_kp, s.shower_ki, s.shower_kd, s.shower_setpoint, 0.0, s.shower_boost_max)

    def force_boost(self, level: float, minutes: float, now: float) -> None:
        """Force a minimum fan level for a number of minutes (service call)."""
        self.manual_boost = min(max(level, self.settings.fan_min), 100.0)
        self.manual_boost_until = now + minutes * 60.0

    def update(self, inputs: Inputs, now: float) -> Output:
        """Run one control cycle and return the resulting Output."""
        s = self.settings
        dt = 0.0 if self.last_update is None else max(now - self.last_update, 0.0)
        if dt > PID_RESET_GAP_S:
            self.pid_shower.reset()
        self.last_update = now

        rh_in = inputs.indoor_humidity
        t_in = inputs.indoor_temperature
        t_out = inputs.outdoor_temperature
        rh_out = inputs.outdoor_humidity

        ah_in = absolute_humidity(t_in, rh_in) if t_in is not None and rh_in is not None else None
        ah_out = absolute_humidity(t_out, rh_out) if t_out is not None and rh_out is not None else None

        mid = (s.base_min + s.base_max) / 2.0
        if rh_in is not None:
            base = mid + self.pid_rh.update(rh_in, dt)
            base = min(max(base, s.base_min), s.base_max)
        else:
            self.pid_rh.reset()
            base = s.base_min

        summer = False
        night = False
        heating = False
        if inputs.hvac_mode == "cool":
            summer = True
        elif inputs.hvac_mode == "heat":
            heating = True
        elif ah_in is not None and ah_out is not None and t_in is not None and t_out is not None:
            if ah_out > ah_in + s.ah_margin and t_out > t_in + s.temp_margin:
                summer = True
            elif t_out < t_in - s.temp_margin:
                if t_in >= s.night_min_indoor_temp:
                    night = True
                heating = True

        if summer:
            base = min(base, s.summer_max)
        elif heating and rh_in is not None and rh_in < s.winter_dry_rh:
            base = s.fan_min
        elif heating and rh_in is not None and rh_in < s.winter_min_rh:
            base = min(base, s.winter_max)

        if inputs.indoor_co2 is not None:
            co2_floor = s.fan_min + self.pid_co2.update(inputs.indoor_co2, dt)
            co2_floor = min(max(co2_floor, s.fan_min), 100.0)
        else:
            self.pid_co2.reset()
            co2_floor = s.fan_min

        effective_base = max(base, co2_floor)

        drying_potential = (
            ah_in - ah_out
            if ah_in is not None and ah_out is not None
            else None
        )
        drying = drying_potential is not None and drying_potential > s.ah_margin
        if heating and rh_in is not None and drying_potential is not None:
            if not self.humidity_override_active and rh_in >= s.humidity_on_rh and drying:
                self.humidity_override_active = True
                self.humidity_override_since = now
            elif self.humidity_override_active:
                if not drying:
                    self.humidity_override_active = False
                    self.humidity_override_since = None
                elif (
                    rh_in <= s.humidity_off_rh
                    and self.humidity_override_since is not None
                    and now - self.humidity_override_since >= s.humidity_min_dwell_min * 60.0
                ):
                    self.humidity_override_active = False
                    self.humidity_override_since = None
        else:
            self.humidity_override_active = False
            self.humidity_override_since = None

        delta: float | None = None
        trend = 0.0
        previously_cleared = False
        if inputs.bathroom_humidity is not None and rh_in is not None:
            delta = inputs.bathroom_humidity - rh_in
            self.delta_hist.append((now, delta))
            cutoff = now - TREND_WINDOW_S
            while len(self.delta_hist) > 1 and self.delta_hist[0][0] < cutoff:
                self.delta_hist.pop(0)
            if len(self.delta_hist) >= 2:
                t0, d0 = self.delta_hist[0]
                span = now - t0
                if span >= TREND_MIN_SPAN_S:
                    trend = (delta - d0) / span * 3600.0
            previously_cleared = (
                self.shower_clear_since is not None
                and now - self.shower_clear_since >= s.shower_rearm_clear_min * 60.0
            )
            if delta < s.shower_rearm_delta:
                if self.shower_clear_since is None:
                    self.shower_clear_since = now
            else:
                self.shower_clear_since = None
            if self.shower_missing_since is not None:
                self.shower_missing_since = None
                self.pid_shower.reset()
            self.shower_missing_duration = 0.0
        else:
            self.delta_hist.clear()
            self.shower_clear_since = None
            if self.shower_active or self.shower_missing_since is not None:
                if self.shower_missing_since is None:
                    self.shower_missing_since = now
                self.shower_missing_duration = (now - self.shower_missing_since) / 60.0
            else:
                self.shower_missing_duration = 0.0

        bath_temp_trigger = (
            inputs.bathroom_temperature is not None
            and t_in is not None
            and inputs.bathroom_temperature - t_in >= s.bathroom_temp_delta
        )

        first_trigger = self.shower_off_since is None
        cooldown_remaining = (
            0.0
            if first_trigger
            else max(
                0.0,
                s.shower_retrigger_cooldown_min * 60.0 - (now - self.shower_off_since),
            ) / 60.0
        )
        if delta is not None and not self.shower_active:
            clear_allowed = (
                first_trigger
                or s.shower_rearm_clear_min <= 0.0
                or previously_cleared
            )
            if cooldown_remaining <= 0.0 and clear_allowed:
                if first_trigger:
                    starts = (
                        delta >= s.shower_on_delta
                        or (trend >= s.shower_trend_on and delta >= s.shower_off_delta)
                        or bath_temp_trigger
                    )
                else:
                    starts = delta >= s.shower_on_delta
                if starts:
                    self.shower_active = True
                    self.shower_since = now
                    self.shower_stop_reason = SHOWER_STOP_NONE
                    self.shower_clear_since = None
                    self.shower_missing_since = None
                    self.shower_missing_duration = 0.0
                    self.pid_shower.reset()

        stop_reason = None
        if self.shower_active:
            if self.shower_missing_duration > s.shower_missing_timeout_min:
                stop_reason = SHOWER_STOP_SENSOR
            elif now - self.shower_since > s.shower_max_min * 60.0:
                stop_reason = SHOWER_STOP_MAX
            elif delta is not None and delta < s.shower_off_delta and not bath_temp_trigger:
                stop_reason = SHOWER_STOP_HUMIDITY
            if stop_reason is not None:
                self.shower_active = False
                self.shower_off_since = now
                self.shower_stop_reason = stop_reason
                self.shower_clear_since = (
                    now
                    if delta is not None and delta < s.shower_rearm_delta
                    else None
                )
                self.pid_shower.reset()

        first_trigger = self.shower_off_since is None
        cooldown_remaining = (
            0.0
            if first_trigger
            else max(
                0.0,
                s.shower_retrigger_cooldown_min * 60.0 - (now - self.shower_off_since),
            ) / 60.0
        )
        if self.shower_active or first_trigger:
            rearm_remaining = 0.0
        else:
            if s.shower_rearm_clear_min <= 0.0:
                clear_remaining = 0.0
            elif self.shower_clear_since is None:
                clear_remaining = s.shower_rearm_clear_min
            else:
                clear_remaining = max(
                    0.0,
                    s.shower_rearm_clear_min * 60.0 - (now - self.shower_clear_since),
                ) / 60.0
            rearm_remaining = max(cooldown_remaining, clear_remaining)
        self.shower_rearm_remaining = rearm_remaining

        if delta is None and (self.shower_active or self.shower_missing_since is not None):
            shower_status = SHOWER_STATUS_MISSING
        elif self.shower_active:
            shower_status = SHOWER_STATUS_ACTIVE
        elif first_trigger:
            shower_status = SHOWER_STATUS_IDLE
        elif cooldown_remaining > 0.0:
            shower_status = SHOWER_STATUS_COOLDOWN
        elif rearm_remaining > 0.0:
            shower_status = SHOWER_STATUS_REARM
        else:
            shower_status = SHOWER_STATUS_IDLE

        if self.shower_active and delta is not None:
            shower_boost = self.pid_shower.update(delta, dt)
        else:
            self.pid_shower.reset()
            shower_boost = 0.0

        if inputs.cooking_active:
            self.cook_until = now + s.cook_cooldown_min * 60.0
        cooking = now < self.cook_until

        manual = self.manual_boost if now < self.manual_boost_until else 0.0

        target = effective_base + shower_boost
        if self.humidity_override_active:
            target = max(target, s.humidity_max)
        if cooking:
            target = max(target, s.cook_boost)
        target = max(target, manual)
        target = min(max(target, s.fan_min), 100.0)

        if manual > 0:
            mode = MODE_MANUAL
        elif self.shower_active:
            # Stay in shower mode for the whole boost, even if the PID output
            # momentarily clamps to 0 around the setpoint. The old
            # "shower_boost > 0" check made the mode flip between shower and
            # base while the boost was still active.
            mode = MODE_SHOWER
        elif cooking:
            mode = MODE_COOKING
        elif summer:
            mode = MODE_SUMMER
        elif night:
            mode = MODE_NIGHT
        elif heating and rh_in is not None and rh_in < s.winter_min_rh:
            mode = MODE_WINTER
        elif co2_floor > base + 0.5:
            mode = MODE_CO2
        elif self.humidity_override_active:
            mode = MODE_HUMIDITY
        else:
            mode = MODE_BASE

        return Output(
            target=int(round(target)),
            mode=mode,
            base=base,
            co2_floor=co2_floor,
            shower_boost=shower_boost,
            shower_active=self.shower_active,
            cooking=cooking,
            ah_indoor=ah_in,
            ah_outdoor=ah_out,
            delta_rh=delta,
            shower_status=shower_status,
            shower_stop_reason=self.shower_stop_reason,
            shower_rearm_remaining=rearm_remaining,
            shower_missing_duration=self.shower_missing_duration,
            humidity_override_active=self.humidity_override_active,
            drying_potential=drying_potential,
        )
