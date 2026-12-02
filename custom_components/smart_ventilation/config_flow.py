"""Config flow for Smart Ventilation."""

from __future__ import annotations

import voluptuous as vol

from homeassistant.components.sensor import SensorDeviceClass
from homeassistant.config_entries import ConfigEntry, ConfigFlow, OptionsFlow
from homeassistant.helpers.selector import (
    EntitySelector,
    EntitySelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    TextSelector,
)

from .const import (
    CONF_BATHROOM_HUMIDITY,
    CONF_BATHROOM_TEMPERATURE,
    CONF_COOKING_ENTITIES,
    CONF_COOK_ACTIVE_STATES,
    CONF_FAN,
    CONF_INDOOR_CO2,
    CONF_INDOOR_HUMIDITY,
    CONF_INDOOR_TEMPERATURE,
    CONF_OUTDOOR_HUMIDITY,
    CONF_OUTDOOR_TEMPERATURE,
    DEFAULTS,
    DOMAIN,
)


def _number_option(key: str, options: dict, minimum: float, maximum: float, step: float = 0.5):
    """Build a (key, selector) pair for a numeric option with the current default."""
    return (
        vol.Optional(key, default=options.get(key, DEFAULTS[key])),
        NumberSelector(
            NumberSelectorConfig(min=minimum, max=maximum, step=step, mode=NumberSelectorMode.BOX)
        ),
    )


# Only the user-relevant options are exposed; PID gains and margins keep their
# safe defaults (see DEFAULTS in const.py).
_NUMBER_OPTIONS = [
    ("update_interval", 5, 600, 5),
    ("fan_min", 1, 100, 1),
    ("base_min", 1, 100, 1),
    ("base_max", 1, 100, 1),
    ("rh_setpoint", 20, 80, 1),
    ("co2_setpoint", 400, 5000, 10),
    ("summer_max", 1, 100, 1),
    ("night_min_indoor_temp", 15, 30, 0.5),
    ("winter_min_rh", 20, 70, 1),
    ("winter_dry_rh", 15, 60, 1),
    ("shower_on_delta", 1, 40, 1),
    ("shower_off_delta", 0, 30, 1),
    ("shower_max_min", 5, 240, 5),
    ("shower_boost_max", 10, 100, 1),
    ("shower_retrigger_cooldown_min", 0, 120, 5),
    ("cook_boost", 10, 100, 1),
    ("cook_cooldown_min", 0, 240, 5),
]


class SmartVentilationConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle the initial config flow: assign sensors and the fan."""

    VERSION = 1

    async def async_step_user(self, user_input: dict | None = None):
        """Ask for the entities to use."""
        if user_input is not None:
            unique = user_input.get(CONF_INDOOR_HUMIDITY) or user_input.get(CONF_FAN) or DOMAIN
            await self.async_set_unique_id(unique)
            self._abort_if_unique_id_configured()
            return self.async_create_entry(title="Smart Ventilation", data=user_input)

        schema = vol.Schema(
            {
                vol.Required(CONF_INDOOR_TEMPERATURE): EntitySelector(
                    EntitySelectorConfig(domain="sensor", device_class=SensorDeviceClass.TEMPERATURE)
                ),
                vol.Required(CONF_INDOOR_HUMIDITY): EntitySelector(
                    EntitySelectorConfig(domain="sensor", device_class=SensorDeviceClass.HUMIDITY)
                ),
                vol.Required(CONF_OUTDOOR_TEMPERATURE): EntitySelector(
                    EntitySelectorConfig(domain="sensor", device_class=SensorDeviceClass.TEMPERATURE)
                ),
                vol.Required(CONF_OUTDOOR_HUMIDITY): EntitySelector(
                    EntitySelectorConfig(domain="sensor", device_class=SensorDeviceClass.HUMIDITY)
                ),
                vol.Optional(CONF_INDOOR_CO2): EntitySelector(
                    EntitySelectorConfig(domain="sensor", device_class=SensorDeviceClass.CO2)
                ),
                vol.Optional(CONF_BATHROOM_HUMIDITY): EntitySelector(
                    EntitySelectorConfig(domain="sensor", device_class=SensorDeviceClass.HUMIDITY)
                ),
                vol.Optional(CONF_BATHROOM_TEMPERATURE): EntitySelector(
                    EntitySelectorConfig(domain="sensor", device_class=SensorDeviceClass.TEMPERATURE)
                ),
                vol.Optional(CONF_COOKING_ENTITIES): EntitySelector(
                    EntitySelectorConfig(
                        domain=["sensor", "binary_sensor", "switch"], multiple=True
                    )
                ),
                vol.Optional(CONF_FAN): EntitySelector(
                    EntitySelectorConfig(domain="fan")
                ),
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema)

    @staticmethod
    def async_get_options_flow(config_entry: ConfigEntry) -> SmartVentilationOptionsFlow:
        """Return the options flow."""
        return SmartVentilationOptionsFlow(config_entry)


class SmartVentilationOptionsFlow(OptionsFlow):
    """Handle the options flow: all tuning parameters."""

    def __init__(self, config_entry: ConfigEntry) -> None:
        """Store the config entry."""
        self._config_entry = config_entry

    async def async_step_init(self, user_input: dict | None = None):
        """Show the options form."""
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        options = self._config_entry.options
        pairs = [_number_option(key, options, lo, hi, step) for key, lo, hi, step in _NUMBER_OPTIONS]
        pairs.append(
            (
                vol.Optional(
                    CONF_COOK_ACTIVE_STATES,
                    default=options.get(CONF_COOK_ACTIVE_STATES, DEFAULTS[CONF_COOK_ACTIVE_STATES]),
                ),
                TextSelector(),
            )
        )
        return self.async_show_form(step_id="init", data_schema=vol.Schema(dict(pairs)))
