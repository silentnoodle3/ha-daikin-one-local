# Daikin One Local (silentnoodle3 fork)

> **This is a personal fork** of [saxonthebeach908/ha-daikin-one-local](https://github.com/saxonthebeach908/ha-daikin-one-local), forked at upstream v0.1.2 (commit `552a202`). Upstream code was reviewed before forking. Changes are made only here, by pull request, and upstream updates are merged only after review. Credit for the original integration goes to saxonthebeach908 (MIT License).
>
> ### Fork changes
>
> - **0.1.2.2**
>   - `climate.turn_on` resumes the last mode used, remembered across HA restarts. With no history it picks Auto. (Upstream defaulted to Cool.)
>   - Preset "none" only acts when leaving emergency heat, which goes back to Heat. (Upstream switched Cool or Auto to Heat.)
>   - Setpoints and their limits are ignored while the thermostat reports 255 after a reboot, as upstream already does for temperature and humidity.
>   - New option **Hide the emergency heat preset** (off by default). When on, nothing in HA can select emergency heat.
> - **0.1.2.1**: branding only (name, code owner, links).


Home Assistant integration for Daikin One+ and One Touch thermostats using Daikin's official **Local API v1**. Control and status stay on your LAN, with no cloud account.

## Requirements

- A Daikin One+ or One Touch thermostat. Tested on firmware 4.1.6.
- Local API enabled on the thermostat at **Settings > Wi-Fi > Local API**.
- A fixed IP address for the thermostat. Set a DHCP reservation on your router.

## Installation (HACS)

1. In HACS, open the menu, choose **Custom repositories**, and add `https://github.com/silentnoodle3/ha-daikin-one-local` as type **Integration**.
2. Install **Daikin One Local (silentnoodle3 fork)** and restart Home Assistant.
3. Go to **Settings > Devices & services > Add integration > Daikin One Local (fork)** and enter the thermostat's IP address. The port is 80.

## What you get

| Entity | Notes |
|---|---|
| Climate | Off, Heat, Cool and Auto (heat/cool range), depending on the modes the thermostat reports. Fan modes are Auto, On and Circulate. Emergency heat appears as a preset where it is supported, unless hidden in the integration's options. |
| Indoor temperature | The thermostat's reported space temperature, which includes the average of any remote sensors. |
| Indoor humidity | Created only when the thermostat reports humidity. |
| Equipment state | Cooling, overcool for dehumidification, heating, fan, idle, waiting, or auxiliary heat. |

Setpoints are sent in Celsius as the API requires. When the thermostat is set to Fahrenheit, values are rounded to whole degrees so that 77°F does not land as 76.9°F.

## Limitations of the Local API

- The API has no access to schedules, dehumidification targets, individual remote sensors or dealer settings. Manage those on the thermostat or in the Daikin One Home app.
- The API has no authentication. Anyone on your network can control the thermostat. Keep it on a trusted network or VLAN.
- Polling only. The default interval is 30 seconds and can be changed in the integration's options, along with hiding the emergency heat preset.

## API reference

| Method | Path | Purpose |
|---|---|---|
| GET | `/` | Model, brand, firmware, API version |
| GET | `/query/info` | Current state |
| POST | `/control` | `mode`, `fan`, `heatSetpoint`, `coolSetpoint` (°C), form-encoded. Returns 200 with an empty body on success. |
| POST | `/settings` | `tempUnits`, `setpointDelta` |

Enums: mode 0 off, 1 heat, 2 cool, 3 auto, 4 emergency heat, 5 fan, 6 dry. Fan 0 auto, 1 on, 2 scheduled. State 1 cool, 2 overcool for dehumidification, 3 heat, 4 fan, 5 idle, 6 waiting to cool, 7 waiting to heat, 8 aux heat.

## Development

```
pip install pytest-homeassistant-custom-component
pytest
```

Not affiliated with or endorsed by Daikin.
