"""Base entity for Smart Ventilation."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, NAME
from .coordinator import SmartVentilationCoordinator


class SmartVentilationEntity(CoordinatorEntity[SmartVentilationCoordinator]):
    """Common base for all Smart Ventilation entities."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: SmartVentilationCoordinator, entry: ConfigEntry) -> None:
        """Initialize the entity."""
        super().__init__(coordinator)
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=NAME,
            manufacturer="novorum",
            entry_type=DeviceEntryType.SERVICE,
        )
