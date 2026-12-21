"""Sensors for Smart Ventilation."""

from __future__ import annotations

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    HUMIDITY_OVERRIDE_ACTIVE,
    HUMIDITY_OVERRIDE_INACTIVE,
    HUMIDITY_OVERRIDE_OPTIONS,
    MODE_PRIORITY,
    SHOWER_STATUS_OPTIONS,
    SHOWER_STOP_OPTIONS,
    UNIT_G_PER_M3,
)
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
            HumidityOverrideSensor(coordinator, entry),
            DryingPotentialSensor(coordinator, entry),
            ShowerStatusSensor(coordinator, entry),
            ShowerStopReasonSensor(coordinator, entry),
            ShowerRearmSensor(coordinator, entry),
            ShowerMissingSensor(coordinator, entry),
        ]
    )


class ModeSensor(SmartVentilationEntity, SensorEntity):
    """Shows the current ventilation mode as an enum."""

    _attr_translation_key = "mode"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = MODE_PRIORITY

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


class ShowerStatusSensor(SmartVentilationEntity, SensorEntity):
    _attr_translation_key = "shower_status"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = SHOWER_STATUS_OPTIONS

    def __init__(self, coordinator: SmartVentilationCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_shower_status"

    @property
    def native_value(self) -> str | None:
        if self.coordinator.data is None:
            return None
        return self.coordinator.data.shower_status


class ShowerStopReasonSensor(SmartVentilationEntity, SensorEntity):
    _attr_translation_key = "shower_stop_reason"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = SHOWER_STOP_OPTIONS

    def __init__(self, coordinator: SmartVentilationCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_shower_stop_reason"

    @property
    def native_value(self) -> str | None:
        if self.coordinator.data is None:
            return None
        return self.coordinator.data.shower_stop_reason


class ShowerRearmSensor(SmartVentilationEntity, SensorEntity):
    _attr_translation_key = "shower_rearm_remaining"
    _attr_native_unit_of_measurement = "min"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 1

    def __init__(self, coordinator: SmartVentilationCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_shower_rearm_remaining"

    @property
    def native_value(self) -> float | None:
        if self.coordinator.data is None:
            return None
        return round(self.coordinator.data.shower_rearm_remaining, 1)


class ShowerMissingSensor(SmartVentilationEntity, SensorEntity):
    _attr_translation_key = "shower_missing_duration"
    _attr_native_unit_of_measurement = "min"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 1

    def __init__(self, coordinator: SmartVentilationCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_shower_missing_duration"

    @property
    def native_value(self) -> float | None:
        if self.coordinator.data is None:
            return None
        return round(self.coordinator.data.shower_missing_duration, 1)


class HumidityOverrideSensor(SmartVentilationEntity, SensorEntity):
    _attr_translation_key = "humidity_override"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = HUMIDITY_OVERRIDE_OPTIONS

    def __init__(self, coordinator: SmartVentilationCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_humidity_override"

    @property
    def native_value(self) -> str | None:
        if self.coordinator.data is None:
            return None
        return (
            HUMIDITY_OVERRIDE_ACTIVE
            if self.coordinator.data.humidity_override_active
            else HUMIDITY_OVERRIDE_INACTIVE
        )


class DryingPotentialSensor(SmartVentilationEntity, SensorEntity):
    _attr_translation_key = "drying_potential"
    _attr_native_unit_of_measurement = UNIT_G_PER_M3
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 1

    def __init__(self, coordinator: SmartVentilationCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_drying_potential"

    @property
    def native_value(self) -> float | None:
        if self.coordinator.data is None or self.coordinator.data.drying_potential is None:
            return None
        return round(self.coordinator.data.drying_potential, 1)
