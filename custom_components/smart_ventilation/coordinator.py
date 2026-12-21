"""Data update coordinator for Smart Ventilation."""

from __future__ import annotations

import logging
import time
from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, State, callback
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from .const import (
    CONF_BATHROOM_HUMIDITY,
    CONF_BATHROOM_TEMPERATURE,
    CONF_COOKING_ENTITIES,
    CONF_COOK_ACTIVE_STATES,
    CONF_FAN,
    CONF_INDOOR_CO2,
    CONF_OUTDOOR_HUMIDITY,
    CONF_OUTDOOR_TEMPERATURE,
    CONF_THERMOSTAT,
    DEFAULT_COOK_ACTIVE_STATES,
    DEFAULTS,
    DOMAIN,
)
from .control import Inputs, Output, VentilationController, settings_from_options
from .fan import FanCommandRateLimiter

_LOGGER = logging.getLogger(__name__)

FAN_SERVICE = "fan"
FAN_SET_PERCENTAGE = "set_percentage"
FAN_REAPPLY_SECONDS = 300


def _state_float(hass: HomeAssistant, entity_id: str | None) -> float | None:
    """Return the numeric state of an entity, or None if unavailable."""
    if not entity_id:
        return None
    state = hass.states.get(entity_id)
    if state is None or state.state in ("unknown", "unavailable", ""):
        return None
    try:
        return float(state.state)
    except ValueError:
        return None


def _attr_float(attributes: dict, key: str) -> float | None:
    """Return a numeric attribute value, or None if missing/invalid."""
    value = attributes.get(key)
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _hvac_mode(hass: HomeAssistant, entity_id: str | None) -> str | None:
    """Return 'heat' or 'cool' from a climate entity, or None if unavailable.

    'off' counts as summer (cool), so ventilation stays capped when the
    thermostat is off.
    """
    if not entity_id:
        return None
    state = hass.states.get(entity_id)
    if state is None or state.state in ("unknown", "unavailable", ""):
        return None
    action = str(state.attributes.get("hvac_action", "")).lower()
    if action in ("heating", "cooling"):
        return "heat" if action == "heating" else "cool"
    if state.state == "heat":
        return "heat"
    if state.state in ("cool", "off"):
        return "cool"
    return None


class SmartVentilationCoordinator(DataUpdateCoordinator[Output]):
    """Poll the configured sensors and drive the fan."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Initialize the coordinator."""
        interval = float(entry.options.get("update_interval", DEFAULTS["update_interval"]))
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{entry.entry_id}",
            update_interval=timedelta(seconds=max(interval, 5)),
        )
        self.entry = entry
        self.controller = VentilationController(settings_from_options(entry.options))
        self.fan_entity_id = entry.data.get(CONF_FAN)
        active_states = entry.options.get(CONF_COOK_ACTIVE_STATES, DEFAULT_COOK_ACTIVE_STATES)
        if isinstance(active_states, str):
            active_states = [s.strip().lower() for s in active_states.split(",") if s.strip()]
        self.cook_active_states = {str(s).lower() for s in active_states}
        self.fan_rate_limiter = FanCommandRateLimiter(
            deadband=float(entry.options.get("fan_deadband", DEFAULTS["fan_deadband"])),
            command_interval=float(
                entry.options.get("fan_command_interval", DEFAULTS["fan_command_interval"])
            ),
            reapply_interval=FAN_REAPPLY_SECONDS,
        )

    def now(self) -> float:
        """Return a monotonic timestamp for the controller."""
        return time.monotonic()

    @callback
    def handle_state_change(self, event) -> None:
        """Refresh soon when a tracked input entity changes."""
        self.async_request_refresh()

    def _read_inputs(self) -> Inputs:
        data = self.entry.data
        cooking_entities = data.get(CONF_COOKING_ENTITIES) or []
        if isinstance(cooking_entities, str):
            cooking_entities = [cooking_entities]
        cooking_active = any(
            (state := self.hass.states.get(entity)) is not None
            and state.state.lower() in self.cook_active_states
            for entity in cooking_entities
        )
        thermostat = self.hass.states.get(data.get(CONF_THERMOSTAT))
        thermostat_attrs = thermostat.attributes if thermostat is not None else {}
        return Inputs(
            indoor_temperature=_attr_float(thermostat_attrs, "current_temperature"),
            indoor_humidity=_attr_float(thermostat_attrs, "current_humidity"),
            outdoor_temperature=_state_float(self.hass, data.get(CONF_OUTDOOR_TEMPERATURE)),
            outdoor_humidity=_state_float(self.hass, data.get(CONF_OUTDOOR_HUMIDITY)),
            indoor_co2=_state_float(self.hass, data.get(CONF_INDOOR_CO2)),
            bathroom_humidity=_state_float(self.hass, data.get(CONF_BATHROOM_HUMIDITY)),
            bathroom_temperature=_state_float(self.hass, data.get(CONF_BATHROOM_TEMPERATURE)),
            cooking_active=cooking_active,
            hvac_mode=_hvac_mode(self.hass, data.get(CONF_THERMOSTAT)),
        )

    async def _async_update_data(self) -> Output:
        output = self.controller.update(self._read_inputs(), self.now())
        await self._apply_fan(output)
        return output

    async def _apply_fan(self, output: Output) -> None:
        """Send the target percentage to the fan, rate limited."""
        if not self.fan_entity_id:
            return
        now = time.monotonic()
        if not self.fan_rate_limiter.should_apply(output.target, output.mode, now):
            return
        await self.hass.services.async_call(
            FAN_SERVICE,
            FAN_SET_PERCENTAGE,
            {"entity_id": self.fan_entity_id, "percentage": output.target},
            blocking=True,
        )
        self.fan_rate_limiter.mark_applied(output.target, now)
