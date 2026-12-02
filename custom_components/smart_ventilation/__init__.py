"""The Smart Ventilation integration."""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers.event import async_track_state_change_event

from .const import (
    ATTR_DURATION_MINUTES,
    ATTR_LEVEL,
    CONF_BATHROOM_HUMIDITY,
    CONF_BATHROOM_TEMPERATURE,
    CONF_COOKING_ENTITIES,
    CONF_FAN,
    CONF_THERMOSTAT,
    CONF_INDOOR_CO2,
    CONF_INDOOR_HUMIDITY,
    CONF_INDOOR_TEMPERATURE,
    CONF_OUTDOOR_HUMIDITY,
    CONF_OUTDOOR_TEMPERATURE,
    DOMAIN,
    SERVICE_BOOST,
)
from .coordinator import SmartVentilationCoordinator

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [Platform.SENSOR]

INPUT_ENTITY_KEYS = (
    CONF_INDOOR_TEMPERATURE,
    CONF_INDOOR_HUMIDITY,
    CONF_OUTDOOR_TEMPERATURE,
    CONF_OUTDOOR_HUMIDITY,
    CONF_INDOOR_CO2,
    CONF_BATHROOM_HUMIDITY,
    CONF_BATHROOM_TEMPERATURE,
    CONF_COOKING_ENTITIES,
    CONF_THERMOSTAT,
)


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Set up the boost service (shared by all config entries)."""

    async def handle_boost(call: ServiceCall) -> None:
        level = float(call.data.get(ATTR_LEVEL, 70))
        minutes = float(call.data.get(ATTR_DURATION_MINUTES, 30))
        for coordinator in hass.data.get(DOMAIN, {}).values():
            if isinstance(coordinator, SmartVentilationCoordinator):
                coordinator.controller.force_boost(level, minutes, coordinator.now())
                await coordinator.async_request_refresh()

    hass.services.async_register(DOMAIN, SERVICE_BOOST, handle_boost)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Smart Ventilation from a config entry."""
    coordinator = SmartVentilationCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    tracked = [
        entity_id
        for key in INPUT_ENTITY_KEYS
        for entity_id in entry.data.get(key) or []
        if isinstance(entity_id, str)
    ]
    if tracked:
        entry.async_on_unload(
            async_track_state_change_event(hass, tracked, coordinator.handle_state_change)
        )

    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    return True


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload the entry when options change."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id)
    return unload_ok
