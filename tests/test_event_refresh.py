from __future__ import annotations

import asyncio
import importlib
import sys
import types
from pathlib import Path

COMP_DIR = Path(__file__).parent.parent / "custom_components" / "smart_ventilation"


def load_coordinator():
    homeassistant = types.ModuleType("homeassistant")
    homeassistant.__path__ = []
    config_entries = types.ModuleType("homeassistant.config_entries")
    config_entries.ConfigEntry = object
    core = types.ModuleType("homeassistant.core")
    core.HomeAssistant = object
    core.State = object
    helpers = types.ModuleType("homeassistant.helpers")
    helpers.__path__ = []
    update_coordinator = types.ModuleType("homeassistant.helpers.update_coordinator")

    class DataUpdateCoordinator:
        @classmethod
        def __class_getitem__(cls, item):
            return cls

    update_coordinator.DataUpdateCoordinator = DataUpdateCoordinator
    sys.modules.update(
        {
            "homeassistant": homeassistant,
            "homeassistant.config_entries": config_entries,
            "homeassistant.core": core,
            "homeassistant.helpers": helpers,
            "homeassistant.helpers.update_coordinator": update_coordinator,
        }
    )
    package = types.ModuleType("smart_ventilation_event_test")
    package.__path__ = [str(COMP_DIR)]
    sys.modules[package.__name__] = package
    return importlib.import_module("smart_ventilation_event_test.coordinator")


coordinator_module = load_coordinator()
utils = importlib.import_module("smart_ventilation_event_test.utils")


def test_normalize_entity_ids_accepts_string_and_lists():
    assert utils.normalize_entity_ids("sensor.outdoor") == ["sensor.outdoor"]
    assert utils.normalize_entity_ids(["sensor.one", "sensor.two"]) == ["sensor.one", "sensor.two"]
    assert utils.normalize_entity_ids(("sensor.one", 4, "")) == ["sensor.one"]
    assert utils.normalize_entity_ids(None) == []
    assert utils.normalize_entity_ids("") == []


def test_normalize_entity_ids_rejects_other_types():
    assert utils.normalize_entity_ids({"entity_id": "sensor.outdoor"}) == []
    assert utils.normalize_entity_ids(42) == []


def test_state_change_callback_awaits_refresh():
    class DummyCoordinator:
        def __init__(self):
            self.refreshes = 0

        async def async_request_refresh(self):
            self.refreshes += 1

    coordinator = DummyCoordinator()
    asyncio.run(coordinator_module.SmartVentilationCoordinator.handle_state_change(coordinator, None))
    assert coordinator.refreshes == 1
    assert asyncio.iscoroutinefunction(coordinator_module.SmartVentilationCoordinator.handle_state_change)
