"""Sensors for Smart Ventilation."""

from __future__ import annotations

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import UNIT_G_PER_M3
from .coordinator import SmartVentilationCoordinator
from .entity import SmartVentilationEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the Smart Ventilation sensors."""
    coordinator: SmartVentilationCoordinator = hass.data[entry.domain][entry.entry_id]
    async_add_entities(
        [
            ModeSensor(coordinator, entry),
            TargetSpeedSensor(coordinator, entry),
            AbsoluteHumiditySensor(coordinator, entry, indoor=True),
            AbsoluteHumiditySensor(coordinator, entry, indoor=False),
        ]
    )


class ModeSensor(SmartVentilationEntity, SensorEntity):
    """Shows the current ventilation mode."""

    _attr_name = "Mode"
    _attr_icon = "mdi:fan-auto"

    @property
    def native_value(self) -> str | None:
        """Return the current mode."""
        if self.coordinator.data is None:
            return None
        return self.coordinator.data.mode


class TargetSpeedSensor(SmartVentilationEntity, SensorEntity):
    """Shows the target fan percentage computed by the controller."""

    _attr_name = "Target speed"
    _attr_icon = "mdi:fan-chevron-up"
    _attr_native_unit_of_measurement = "%"
    _attr_state_class = SensorStateClass.MEASUREMENT

    @property
    def native_value(self) -> float | None:
        """Return the target percentage."""
        if self.coordinator.data is None:
            return None
        return float(self.coordinator.data.target)


class AbsoluteHumiditySensor(SmartVentilationEntity, SensorEntity):
    """Shows indoor or outdoor absolute humidity in g/m3."""

    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UNIT_G_PER_M3

    def __init__(
        self, coordinator: SmartVentilationCoordinator, entry: ConfigEntry, *, indoor: bool
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, entry)
        self._indoor = indoor
        self._attr_name = "Indoor absolute humidity" if indoor else "Outdoor absolute humidity"
        self._attr_icon = "mdi:water-percent" if indoor else "mdi:water-outline"
        self._attr_unique_id = f"{entry.entry_id}_{'indoor' if indoor else 'outdoor'}_absolute_humidity"

    @property
    def native_value(self) -> float | None:
        """Return the absolute humidity."""
        if self.coordinator.data is None:
            return None
        return self.coordinator.data.ah_indoor if self._indoor else self.coordinator.data.ah_outdoor
