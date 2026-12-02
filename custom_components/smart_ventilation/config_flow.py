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
    CONF_THERMOSTAT,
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


# Only house-specific options are exposed; season (summer/winter) comes from
# the configured thermostat and PID gains/margins keep their safe defaults
# (see DEFAULTS in const.py).
_NUMBER_OPTIONS = [
    ("update_interval", 5, 600, 5),
    ("fan_min", 1, 100, 1),
    ("base_min", 1, 100, 1),
    ("base_max", 1, 100, 1),
    ("rh_setpoint", 20, 80, 1),
    ("co2_setpoint", 400, 5000, 10),
    ("shower_on_delta", 1, 40, 1),
    ("shower_off_delta", 0, 30, 1),
    ("shower_max_min", 5, 240, 5),
    ("shower_boost_max", 10, 100, 1),
    ("shower_retrigger_cooldown_min", 0, 120, 5),
    ("cook_boost", 10, 100, 1),
    ("cook_cooldown_min", 0, 240, 5),
]


def _entity_schema(defaults: dict | None = None) -> vol.Schema:
    """Build the entity-assignment schema, prefilled from defaults when given."""
    defaults = defaults or {}

    def field(key: str, selector, required: bool = False):
        if required and key not in defaults:
            return (vol.Required(key), selector)
        return (vol.Optional(key, default=defaults.get(key)), selector)

    return vol.Schema(
        {
            field(
                CONF_INDOOR_TEMPERATURE,
                EntitySelector(
                    EntitySelectorConfig(domain="sensor", device_class=SensorDeviceClass.TEMPERATURE)
                ),
                required=True,
            ),
            field(
                CONF_INDOOR_HUMIDITY,
                EntitySelector(
                    EntitySelectorConfig(domain="sensor", device_class=SensorDeviceClass.HUMIDITY)
                ),
                required=True,
            ),
            field(
                CONF_OUTDOOR_TEMPERATURE,
                EntitySelector(
                    EntitySelectorConfig(domain="sensor", device_class=SensorDeviceClass.TEMPERATURE)
                ),
                required=True,
            ),
            field(
                CONF_OUTDOOR_HUMIDITY,
                EntitySelector(
                    EntitySelectorConfig(domain="sensor", device_class=SensorDeviceClass.HUMIDITY)
                ),
                required=True,
            ),
            field(
                CONF_INDOOR_CO2,
                EntitySelector(
                    EntitySelectorConfig(domain="sensor", device_class=SensorDeviceClass.CO2)
                ),
            ),
            field(
                CONF_BATHROOM_HUMIDITY,
                EntitySelector(
                    EntitySelectorConfig(domain="sensor", device_class=SensorDeviceClass.HUMIDITY)
                ),
            ),
            field(
                CONF_BATHROOM_TEMPERATURE,
                EntitySelector(
                    EntitySelectorConfig(domain="sensor", device_class=SensorDeviceClass.TEMPERATURE)
                ),
            ),
            field(
                CONF_COOKING_ENTITIES,
                EntitySelector(
                    EntitySelectorConfig(
                        domain=["sensor", "binary_sensor", "switch"], multiple=True
                    )
                ),
            ),
            field(
                CONF_FAN,
                EntitySelector(EntitySelectorConfig(domain="fan")),
            ),
            field(
                CONF_THERMOSTAT,
                EntitySelector(EntitySelectorConfig(domain="climate")),
            ),
        }
    )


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

        return self.async_show_form(step_id="user", data_schema=_entity_schema())

    async def async_step_reconfigure(self, user_input: dict | None = None):
        """Allow re-assigning the sensors and fan after the initial setup."""
        entry = self._get_reconfigure_entry()
        if user_input is not None:
            return self.async_update_reload_and_abort(entry, data=user_input)
        return self.async_show_form(
            step_id="reconfigure", data_schema=_entity_schema(entry.data)
        )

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
