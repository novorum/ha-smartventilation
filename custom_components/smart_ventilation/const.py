"""Constants for the Smart Ventilation integration."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "smart_ventilation"
NAME: Final = "Smart Ventilation"

# Config flow: entity assignment
CONF_OUTDOOR_TEMPERATURE: Final = "outdoor_temperature"
CONF_OUTDOOR_HUMIDITY: Final = "outdoor_humidity"
CONF_INDOOR_CO2: Final = "indoor_co2"
CONF_BATHROOM_HUMIDITY: Final = "bathroom_humidity"
CONF_BATHROOM_TEMPERATURE: Final = "bathroom_temperature"
CONF_COOKING_ENTITIES: Final = "cooking_entities"
CONF_FAN: Final = "fan"
CONF_THERMOSTAT: Final = "thermostat"

# Options
CONF_UPDATE_INTERVAL: Final = "update_interval"
CONF_FAN_MIN: Final = "fan_min"
CONF_FAN_DEADBAND: Final = "fan_deadband"
CONF_FAN_COMMAND_INTERVAL: Final = "fan_command_interval"
CONF_BASE_MIN: Final = "base_min"
CONF_BASE_MAX: Final = "base_max"
CONF_RH_SETPOINT: Final = "rh_setpoint"
CONF_RH_KP: Final = "rh_kp"
CONF_RH_KI: Final = "rh_ki"
CONF_RH_KD: Final = "rh_kd"
CONF_CO2_SETPOINT: Final = "co2_setpoint"
CONF_CO2_KP: Final = "co2_kp"
CONF_CO2_KI: Final = "co2_ki"
CONF_CO2_KD: Final = "co2_kd"
CONF_AH_MARGIN: Final = "ah_margin"
CONF_TEMP_MARGIN: Final = "temp_margin"
CONF_SUMMER_MAX: Final = "summer_max"
CONF_NIGHT_MIN_INDOOR_TEMP: Final = "night_min_indoor_temp"
CONF_WINTER_MIN_RH: Final = "winter_min_rh"
CONF_WINTER_MAX: Final = "winter_max"
CONF_WINTER_DRY_RH: Final = "winter_dry_rh"
CONF_SHOWER_ON_DELTA: Final = "shower_on_delta"
CONF_SHOWER_OFF_DELTA: Final = "shower_off_delta"
CONF_SHOWER_SETPOINT: Final = "shower_setpoint"
CONF_SHOWER_KP: Final = "shower_kp"
CONF_SHOWER_KI: Final = "shower_ki"
CONF_SHOWER_KD: Final = "shower_kd"
CONF_SHOWER_TREND_ON: Final = "shower_trend_on"
CONF_SHOWER_MAX_MIN: Final = "shower_max_min"
CONF_SHOWER_BOOST_MAX: Final = "shower_boost_max"
CONF_SHOWER_RETRIGGER_COOLDOWN_MIN: Final = "shower_retrigger_cooldown_min"
CONF_BATHROOM_TEMP_DELTA: Final = "bathroom_temp_delta"
CONF_COOK_BOOST: Final = "cook_boost"
CONF_COOK_COOLDOWN_MIN: Final = "cook_cooldown_min"
CONF_COOK_ACTIVE_STATES: Final = "cook_active_states"

DEFAULT_UPDATE_INTERVAL: Final = 30
DEFAULT_FAN_MIN: Final = 10.0
DEFAULT_FAN_DEADBAND: Final = 2.0
DEFAULT_FAN_COMMAND_INTERVAL: Final = 60.0
DEFAULT_BASE_MIN: Final = 20.0
DEFAULT_BASE_MAX: Final = 35.0
DEFAULT_RH_SETPOINT: Final = 50.0
DEFAULT_RH_KP: Final = 1.5
DEFAULT_RH_KI: Final = 0.02
DEFAULT_RH_KD: Final = 0.0
DEFAULT_CO2_SETPOINT: Final = 900.0
DEFAULT_CO2_KP: Final = 0.05
DEFAULT_CO2_KI: Final = 0.001
DEFAULT_CO2_KD: Final = 0.0
DEFAULT_AH_MARGIN: Final = 1.0
DEFAULT_TEMP_MARGIN: Final = 1.0
DEFAULT_SUMMER_MAX: Final = 20.0
DEFAULT_NIGHT_MIN_INDOOR_TEMP: Final = 22.0
DEFAULT_WINTER_MIN_RH: Final = 40.0
DEFAULT_WINTER_MAX: Final = 15.0
DEFAULT_WINTER_DRY_RH: Final = 32.0
DEFAULT_SHOWER_ON_DELTA: Final = 12.0
DEFAULT_SHOWER_OFF_DELTA: Final = 6.0
DEFAULT_SHOWER_SETPOINT: Final = 10.0
DEFAULT_SHOWER_KP: Final = 4.0
DEFAULT_SHOWER_KI: Final = 0.05
DEFAULT_SHOWER_KD: Final = 0.5
# %/h rise of the bathroom-vs-indoor delta over the 300 s trend window.
# A real shower rises ~240 %/h over 5 min; 1% sensor noise over 5 min is 12 %/h.
DEFAULT_SHOWER_TREND_ON: Final = 60.0
DEFAULT_SHOWER_MAX_MIN: Final = 75.0
DEFAULT_SHOWER_BOOST_MAX: Final = 70.0
DEFAULT_SHOWER_RETRIGGER_COOLDOWN_MIN: Final = 15.0
DEFAULT_BATHROOM_TEMP_DELTA: Final = 1.5
DEFAULT_COOK_BOOST: Final = 55.0
DEFAULT_COOK_COOLDOWN_MIN: Final = 20.0
DEFAULT_COOK_ACTIVE_STATES: Final = "on,run,active,pause,actionrequired"

DEFAULTS: Final = {
    CONF_UPDATE_INTERVAL: DEFAULT_UPDATE_INTERVAL,
    CONF_FAN_MIN: DEFAULT_FAN_MIN,
    CONF_FAN_DEADBAND: DEFAULT_FAN_DEADBAND,
    CONF_FAN_COMMAND_INTERVAL: DEFAULT_FAN_COMMAND_INTERVAL,
    CONF_BASE_MIN: DEFAULT_BASE_MIN,
    CONF_BASE_MAX: DEFAULT_BASE_MAX,
    CONF_RH_SETPOINT: DEFAULT_RH_SETPOINT,
    CONF_RH_KP: DEFAULT_RH_KP,
    CONF_RH_KI: DEFAULT_RH_KI,
    CONF_RH_KD: DEFAULT_RH_KD,
    CONF_CO2_SETPOINT: DEFAULT_CO2_SETPOINT,
    CONF_CO2_KP: DEFAULT_CO2_KP,
    CONF_CO2_KI: DEFAULT_CO2_KI,
    CONF_CO2_KD: DEFAULT_CO2_KD,
    CONF_AH_MARGIN: DEFAULT_AH_MARGIN,
    CONF_TEMP_MARGIN: DEFAULT_TEMP_MARGIN,
    CONF_SUMMER_MAX: DEFAULT_SUMMER_MAX,
    CONF_NIGHT_MIN_INDOOR_TEMP: DEFAULT_NIGHT_MIN_INDOOR_TEMP,
    CONF_WINTER_MIN_RH: DEFAULT_WINTER_MIN_RH,
    CONF_WINTER_MAX: DEFAULT_WINTER_MAX,
    CONF_WINTER_DRY_RH: DEFAULT_WINTER_DRY_RH,
    CONF_SHOWER_ON_DELTA: DEFAULT_SHOWER_ON_DELTA,
    CONF_SHOWER_OFF_DELTA: DEFAULT_SHOWER_OFF_DELTA,
    CONF_SHOWER_SETPOINT: DEFAULT_SHOWER_SETPOINT,
    CONF_SHOWER_KP: DEFAULT_SHOWER_KP,
    CONF_SHOWER_KI: DEFAULT_SHOWER_KI,
    CONF_SHOWER_KD: DEFAULT_SHOWER_KD,
    CONF_SHOWER_TREND_ON: DEFAULT_SHOWER_TREND_ON,
    CONF_SHOWER_MAX_MIN: DEFAULT_SHOWER_MAX_MIN,
    CONF_SHOWER_BOOST_MAX: DEFAULT_SHOWER_BOOST_MAX,
    CONF_SHOWER_RETRIGGER_COOLDOWN_MIN: DEFAULT_SHOWER_RETRIGGER_COOLDOWN_MIN,
    CONF_BATHROOM_TEMP_DELTA: DEFAULT_BATHROOM_TEMP_DELTA,
    CONF_COOK_BOOST: DEFAULT_COOK_BOOST,
    CONF_COOK_COOLDOWN_MIN: DEFAULT_COOK_COOLDOWN_MIN,
    CONF_COOK_ACTIVE_STATES: DEFAULT_COOK_ACTIVE_STATES,
}

# Ventilation modes (priority order, highest first)
MODE_MANUAL: Final = "manual boost"
MODE_SHOWER: Final = "boost - shower"
MODE_COOKING: Final = "boost - cooking"
MODE_SUMMER: Final = "summer - limited"
MODE_NIGHT: Final = "night cooling"
MODE_WINTER: Final = "winter - dry protection"
MODE_CO2: Final = "health - co2"
MODE_BASE: Final = "base"

MODE_PRIORITY: Final = [
    MODE_MANUAL,
    MODE_SHOWER,
    MODE_COOKING,
    MODE_SUMMER,
    MODE_NIGHT,
    MODE_WINTER,
    MODE_CO2,
    MODE_BASE,
]

# Services
SERVICE_BOOST: Final = "boost"
ATTR_LEVEL: Final = "level"
ATTR_DURATION_MINUTES: Final = "duration_minutes"

UNIT_G_PER_M3: Final = "g/m³"
