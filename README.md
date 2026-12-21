# Smart Ventilation 🌀

[![Open your Home Assistant instance and add this repository to HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=novorum&repository=ha-smartventilation&category=integration)
[![Tests](https://github.com/novorum/ha-smartventilation/actions/workflows/test.yml/badge.svg)](https://github.com/novorum/ha-smartventilation/actions/workflows/test.yml)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)

Custom Home Assistant integration that controls **one mechanical ventilation fan** based on indoor/outdoor climate, optional CO2, bathroom humidity and cooking state. PID-controlled, fully configurable via the UI. Works with any `fan` entity that supports a percentage. 🧠

## ⚡ What it does

| Situation | Behaviour |
| --- | --- |
| ☀️ Summer, outside warmer **and** more humid (absolute humidity) | Cap ventilation — no warm humid air pulled in |
| 🌙 Evening/night, outside cooler than inside (house warm) | Night cooling — extra ventilation allowed |
| ❄️ Winter, indoor humidity low | Reduce ventilation — indoor air must not get too dry |
| 💧 Winter, indoor RH high and outdoor absolute humidity lower | Temporary moisture-removal boost with hysteresis and minimum dwell |
| 🚿 Showering (bathroom RH rises vs. indoor) | Boost, scaled by how humid the bathroom gets; re-arm requires a clear period and sensor dropouts end stale boosts |
| 🍳 Cooking (configurable appliances active) | Boost (configurable level + cooldown) |
| 🫁 High indoor CO2 (optional sensor) | Health floor — fresh air always guaranteed |
| 🔌 Always | Fan never below `fan_min` (default 10%) — never off |

## 📦 Install

**Button (HACS):** click the badge above → it adds this repo to HACS → install "Smart Ventilation" → restart HA.

**Manual:** copy `custom_components/smart_ventilation/` from this repository into `config/custom_components/`, restart HA, then **Settings → Devices & Services → Add Integration → Smart Ventilation**.

## ⚙️ Configuration (config flow)

| Field | Required | Purpose |
| --- | --- | --- |
| Thermostat (climate) | ✅ | indoor temperature/humidity **and** hvac mode: `heat` = winter protections, `cool`/`off` = summer cap (`off` counts as summer) |
| Outdoor temperature / humidity | ✅ | outdoor climate |
| Indoor CO2 | ❌ | health floor (PID) |
| Bathroom humidity / temperature | ❌ | shower boost (relative delta + optional temp signal) |
| Cooking appliances | ❌ (multi) | cooking boost; active states configurable (default `on,run,active,pause,actionrequired`) |
| Fan | ❌ | driven via `fan.set_percentage`; without it you still get the target % sensor |

After setup you can re-assign all entities any time via **Reconfigure** on the integration entry; it reloads automatically with the new assignment.

The relevant settings live in **Configure** (options) and are house-specific only: update interval, `fan_min`, fan deadband + command interval, base range, indoor-humidity and CO2 setpoints, high-humidity removal thresholds + cap + dwell, shower boost (start/stop difference, level, max duration, retrigger cooldown, re-arm delta + clear time, sensor-loss timeout), cooking boost + cooldown + active states. Summer/winter mode comes from the configured thermostat; advanced PID gains and climate margins stay at safe defaults.

Normal fan changes use a 2-point deadband and a 60-second minimum command interval by default. Manual and CO2 demands bypass this smoothing; identical targets are reapplied every five minutes.

## 📊 Sensors

| Entity | Icon | Shows |
| --- | --- | --- |
| `sensor.smart_ventilation_mode` | `mdi:fan-auto` | active mode as **enum** (translated states): base, CO2, summer, night cooling, winter, humidity removal, shower, cooking, manual |
| `sensor.smart_ventilation_target_speed` | `mdi:fan-chevron-up` | computed fan target (%) |
| `sensor.smart_ventilation_indoor_absolute_humidity` | `mdi:water-percent` | indoor absolute humidity (g/m³, 1 decimal) |
| `sensor.smart_ventilation_outdoor_absolute_humidity` | `mdi:water-outline` | outdoor absolute humidity (g/m³, 1 decimal) |
| `sensor.smart_ventilation_humidity_override` | `mdi:air-filter` | high-humidity removal active or inactive |
| `sensor.smart_ventilation_drying_potential` | `mdi:weather-windy` | indoor-minus-outdoor absolute humidity (g/m³, 1 decimal) |
| `sensor.smart_ventilation_shower_status` | `mdi:shower` | idle, active, cooldown, re-arm wait or sensor missing |
| `sensor.smart_ventilation_shower_stop_reason` | `mdi:shower-head` | none, humidity cleared, max duration or sensor lost |
| `sensor.smart_ventilation_shower_rearm_remaining` | `mdi:timer-sand` | minimum time before shower re-arm (minutes) |
| `sensor.smart_ventilation_shower_missing_duration` | `mdi:timer-alert` | duration of bathroom data loss during/after a boost (minutes) |

## 📊 Dashboard

See the [Lovelace example](dashboards/smart_ventilation.yaml) for colored measured/target/diagnostic cards. Rename entities to match your installation. The humidity-removal and shower-diagnostic cards use the entities added by those features.

## 🛠️ Service

`smart_ventilation.boost` — `level` (%) + `duration_minutes`: temporarily force a minimum fan level.

## 🧪 Development

Control logic (`control.py`) has no HA imports and is unit tested:

```bash
pip install -r requirements_test.txt
pytest tests/    # 45 tests
```

## 📄 License

Apache-2.0 — see [LICENSE](LICENSE).
