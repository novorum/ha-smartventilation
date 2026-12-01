# Smart Ventilation 🌬️

[![Open your Home Assistant instance and add this repository to HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=novorum&repository=ha-smartventilation&category=integration)
[![Tests](https://github.com/novorum/ha-smartventilation/actions/workflows/test.yml/badge.svg)](https://github.com/novorum/ha-smartventilation/actions/workflows/test.yml)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)

Custom Home Assistant integration that drives **one mechanical ventilation fan** (e.g. a Zehnder ComfoFan via ESPHome) based on indoor/outdoor climate, optional CO2, bathroom humidity and cooking state. PID-controlled, fully configurable via the UI. 🧠

## ⚡ What it does

| Situation | Behaviour |
| --- | --- |
| ☀️ Summer, outside warmer **and** more humid (absolute humidity) | Cap ventilation — no warm humid air pulled in |
| 🌙 Evening/night, outside cooler than inside (house warm) | Night cooling — extra ventilation allowed |
| ❄️ Winter, indoor humidity low | Reduce ventilation — indoor air must not get too dry |
| 🚿 Showering (bathroom RH rises vs. indoor) | Boost, scaled by how humid the bathroom gets |
| 🍳 Cooking (configurable appliances active) | Boost (configurable level + cooldown) |
| 🫁 High indoor CO2 (optional sensor) | Health floor — fresh air always guaranteed |
| 🔌 Always | Fan never below `fan_min` (default 10%) — never off |

## 📦 Install

**Button (HACS):** click the badge above → it adds this repo to HACS → install "Smart Ventilation" → restart HA.

**Manual:** copy `custom_components/smart_ventilation/` into `config/custom_components/`, restart HA, then **Settings → Devices & Services → Add Integration → Smart Ventilation**.

**Try just a branch/PR (e.g. this draft PR's branch)?** The button always installs the *default branch* (`main`) — HACS cannot pick a branch in the UI. For a specific branch, check it out manually:

```bash
# option 1: git
cd /config/custom_components
git clone --depth 1 --branch vibe/smart-ventilation-0ce7bf https://github.com/novorum/ha-smartventilation.git tmp_sv
mv tmp_sv/custom_components/smart_ventilation . && rm -rf tmp_sv

# option 2: zip of the branch
# https://github.com/novorum/ha-smartventilation/archive/refs/heads/vibe/smart-ventilation-0ce7bf.zip
# → unzip → copy custom_components/smart_ventilation into /config/custom_components/
```

Then restart HA and add the integration. Once the PR is merged to `main`, the button installs it directly.

## ⚙️ Configuration (config flow)

| Field | Required | Purpose |
| --- | --- | --- |
| Indoor temperature / humidity | ✅ | indoor climate |
| Outdoor temperature / humidity | ✅ | outdoor climate |
| Indoor CO2 | ❌ | health floor (PID) |
| Bathroom humidity / temperature | ❌ | shower boost (relative delta + optional temp signal) |
| Cooking appliances | ❌ (multi) | cooking boost; active states configurable (default `on,run,active,pause,actionrequired`) |
| Fan | ❌ | driven via `fan.set_percentage`; without it you still get the target % sensor |

All tuning lives in **Configure** (options): update interval, `fan_min`, base range, PID gains/setpoints per controller, AH/temp margins, summer cap, night-cooling threshold, winter RH thresholds, shower deltas/trend/max duration, cooking boost + cooldown.

## 📊 Sensors

| Sensor | Icon | Shows |
| --- | --- | --- |
| `..._mode` | `mdi:fan-auto` | active mode: `base`, `health - co2`, `summer - limited`, `night cooling`, `winter - dry protection`, `boost - shower`, `boost - cooking`, `manual boost` |
| `..._target_speed` | `mdi:fan-chevron-up` | computed fan target (%) |
| `..._indoor_absolute_humidity` / `..._outdoor_absolute_humidity` | `mdi:water-percent` / `mdi:water-outline` | absolute humidity (g/m³) |

## 🛠️ Service

`smart_ventilation.boost` — `level` (%) + `duration_minutes`: temporarily force a minimum fan level.

## 🔧 Example ESPHome fan (plain hardware)

```yaml
output:
  - platform: ledc
    pin: GPIO16
    id: dac
fan:
  - platform: speed
    name: "Zehnder ComfoFan Silent"
    id: zehnder
    output: dac
```

Select that fan entity in the config flow; the integration drives it via `fan.set_percentage`.

## 🧪 Development

Control logic (`control.py`) has no HA imports and is unit tested:

```bash
pip install -r requirements_test.txt
pytest tests/    # 15 tests
```

## 📄 License

Apache-2.0 — see [LICENSE](LICENSE).
