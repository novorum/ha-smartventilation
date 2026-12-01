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
        pairs = [
            _number_option("update_interval", options, 5, 600, 5),
            _number_option("fan_min", options, 1, 100, 1),
            _number_option("base_min", options, 1, 100, 1),
            _number_option("base_max", options, 1, 100, 1),
            _number_option("rh_setpoint", options, 20, 80, 1),
            _number_option("rh_kp", options, 0, 20, 0.1),
            _number_option("rh_ki", options, 0, 5, 0.01),
            _number_option("rh_kd", options, 0, 20, 0.1),
            _number_option("co2_setpoint", options, 400, 5000, 10),
            _number_option("co2_kp", options, 0, 2, 0.01),
            _number_option("co2_ki", options, 0, 1, 0.001),
            _number_option("co2_kd", options, 0, 10, 0.1),
            _number_option("ah_margin", options, 0, 10, 0.1),
            _number_option("temp_margin", options, 0, 10, 0.1),
            _number_option("summer_max", options, 1, 100, 1),
            _number_option("night_min_indoor_temp", options, 15, 30, 0.5),
            _number_option("winter_min_rh", options, 20, 70, 1),
            _number_option("winter_max", options, 1, 100, 1),
            _number_option("winter_dry_rh", options, 15, 60, 1),
            _number_option("shower_on_delta", options, 1, 40, 1),
            _number_option("shower_off_delta", options, 0, 30, 1),
            _number_option("shower_setpoint", options, 0, 30, 1),
            _number_option("shower_kp", options, 0, 50, 0.5),
            _number_option("shower_ki", options, 0, 5, 0.01),
            _number_option("shower_kd", options, 0, 50, 0.5),
            _number_option("shower_trend_on", options, 1, 200, 1),
            _number_option("shower_max_min", options, 5, 240, 5),
            _number_option("shower_boost_max", options, 10, 100, 1),
            _number_option("bathroom_temp_delta", options, 0, 10, 0.5),
            _number_option("cook_boost", options, 10, 100, 1),
            _number_option("cook_cooldown_min", options, 0, 240, 5),
            (
                vol.Optional(
                    CONF_COOK_ACTIVE_STATES,
                    default=options.get(CONF_COOK_ACTIVE_STATES, DEFAULTS[CONF_COOK_ACTIVE_STATES]),
                ),
                TextSelector(),
            ),
        ]
        return self.async_show_form(step_id="init", data_schema=vol.Schema(dict(pairs)))
