# Smart Ventilation (custom Home Assistant integration)

A custom Home Assistant integration that controls **one mechanical ventilation fan** (type C, e.g. a Zehnder ComfoFan driven by an ESPHome `fan` entity) intelligently, based on the indoor and outdoor climate plus optional CO2, bathroom humidity and cooking appliances.

## Features

- **Climate-aware base level** computed from indoor/outdoor temperature and humidity (absolute humidity via the Magnus formula):
  - **Summer:** when it is warmer *and* more humid outside (absolute humidity margin), ventilation is capped so no warm humid air is pulled in.
  - **Night cooling:** in the evening/night, when outdoor air is cooler than indoor air (and the house is warm), ventilation may rise to flush heat out.
  - **Winter:** when indoor humidity drops below a threshold the base is reduced (capped, then to the minimum) so the indoor air does not get too dry — while a CO2-based health floor always guarantees enough fresh air.
- **Three PID controllers:**
  1. indoor humidity → base ventilation level,
  2. indoor CO2 → health minimum (only when a CO2 sensor is configured),
  3. bathroom-vs-indoor humidity delta → shower boost (relative, so it also works when absolute summer humidity is high).
- **Shower boost:** starts on a humidity delta or a fast humidity rise, scales with how humid the bathroom is, ends when the delta decays (with a max duration as safety).
- **Cooking boost:** configurable level + cooldown, triggered by the state of configurable cooking appliances (e.g. Bosch Home Connect `operating status`).
- **Mode sensor** showing the active mode (`base`, `health - co2`, `summer - limited`, `night cooling`, `winter - dry protection`, `boost - shower`, `boost - cooking`, `manual boost`).
- **Target speed sensor** with the computed fan percentage (also when no fan is configured).
- Absolute humidity sensors (indoor/outdoor, g/m³).
- The fan **never goes below `fan_min`** (default 10%).
- `smart_ventilation.boost` service to force a level for a duration.

## Installation

### HACS
1. Add this repository as a **custom repository** (category: Integration) in HACS.
2. Install "Smart Ventilation" and restart Home Assistant.

### Manual
1. Copy `custom_components/smart_ventilation/` into your Home Assistant `config/custom_components/` directory.
2. Restart Home Assistant.

## Configuration

Go to **Settings → Devices & Services → Add Integration → Smart Ventilation** and assign:

| Field | Required | Purpose |
| --- | --- | --- |
| Indoor temperature | yes | indoor climate |
| Indoor humidity | yes | indoor climate |
| Outdoor temperature | yes | outdoor climate |
| Outdoor humidity | yes | outdoor climate |
| Indoor CO2 | no | health floor (PID) |
| Bathroom humidity | no | shower boost (relative delta) |
| Bathroom temperature | no | extra shower indicator |
| Cooking appliances | no (multiple) | cooking boost; active states configurable |
| Fan | no | fan to drive via `fan.set_percentage` (e.g. an ESPHome fan) |

All behaviour is tunable under the integration's **Configure** (options): PID gains and setpoints, margins, summer cap, winter thresholds, shower deltas, cooking boost level/cooldown, update interval, and the minimum fan speed.

## Sensors created

- `sensor.smart_ventilation_mode` — current mode (icon `mdi:fan-auto`)
- `sensor.smart_ventilation_target_speed` — target fan % (icon `mdi:fan-chevron-up`)
- `sensor.smart_ventilation_indoor_absolute_humidity` / `..._outdoor_absolute_humidity` — g/m³ (icons `mdi:water-percent` / `mdi:water-outline`)

## Example: ESPHome fan

Keep the ESPHome device as plain hardware (a `speed` fan with an output):

```yaml
fan:
  - platform: speed
    name: "Zehnder ComfoFan Silent"
    id: zehnder
    output: dac
```

Then select `fan.thermostaat_zehnder_comfofan_silent` (or your entity) as the fan in the config flow. The integration calls `fan.set_percentage` and never goes below `fan_min`.

## Development

The control logic in `custom_components/smart_ventilation/control.py` has no Home Assistant imports and is unit tested:

```bash
pip install -r requirements_test.txt
pytest tests/
```

## License

Apache License 2.0 — see [LICENSE](LICENSE).
