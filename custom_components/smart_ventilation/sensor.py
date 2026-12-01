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
            CurrentSpeedSensor(coordinator, entry),
            AbsoluteHumiditySensor(coordinator, entry, indoor=True),
            AbsoluteHumiditySensor(coordinator, entry, indoor=False),
        ]
    )


class ModeSensor(SmartVentilationEntity, SensorEntity):
    """Shows the current ventilation mode."""

    _attr_translation_key = "mode"

    def __init__(self, coordinator: SmartVentilationCoordinator, entry: ConfigEntry) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_mode"

    @property
    def native_value(self) -> str | None:
        """Return the current mode."""
        if self.coordinator.data is None:
            return None
        return self.coordinator.data.mode


class TargetSpeedSensor(SmartVentilationEntity, SensorEntity):
    """Shows the target fan percentage computed by the controller."""

    _attr_translation_key = "target_speed"
    _attr_native_unit_of_measurement = "%"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 0

    def __init__(self, coordinator: SmartVentilationCoordinator, entry: ConfigEntry) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_target_speed"

    @property
    def native_value(self) -> float | None:
        """Return the target percentage."""
        if self.coordinator.data is None:
            return None
        return float(self.coordinator.data.target)


class CurrentSpeedSensor(SmartVentilationEntity, SensorEntity):
    """Shows the current fan percentage of the configured fan entity."""

    _attr_translation_key = "current_speed"
    _attr_native_unit_of_measurement = "%"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 0

    def __init__(self, coordinator: SmartVentilationCoordinator, entry: ConfigEntry) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_current_speed"

    @property
    def native_value(self) -> float | None:
        """Return the fan's current percentage (0 when off, None without fan)."""
        fan = self.coordinator.fan_entity_id
        if not fan:
            return None
        state = self.hass.states.get(fan)
        if state is None:
            return None
        percentage = state.attributes.get("percentage")
        if percentage is None:
            return 0.0 if state.state == "off" else None
        try:
            return float(percentage)
        except (TypeError, ValueError):
            return None


class AbsoluteHumiditySensor(SmartVentilationEntity, SensorEntity):
    """Shows indoor or outdoor absolute humidity in g/m3."""

    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UNIT_G_PER_M3
    _attr_suggested_display_precision = 1

    def __init__(
        self, coordinator: SmartVentilationCoordinator, entry: ConfigEntry, *, indoor: bool
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, entry)
        self._indoor = indoor
        self._attr_translation_key = (
            "indoor_absolute_humidity" if indoor else "outdoor_absolute_humidity"
        )
        self._attr_unique_id = (
            f"{entry.entry_id}_{'indoor' if indoor else 'outdoor'}_absolute_humidity"
        )

    @property
    def native_value(self) -> float | None:
        """Return the absolute humidity."""
        if self.coordinator.data is None:
            return None
        return self.coordinator.data.ah_indoor if self._indoor else self.coordinator.data.ah_outdoor
