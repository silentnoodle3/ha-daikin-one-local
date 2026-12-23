"""Tests for the silentnoodle3 fork fixes (v0.1.2.2).

Fixture data is from a One Touch on firmware 4.1.6 with emergency heat
available (availableModes 0-4), captured 2026-12-23.
"""
import pytest
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import State
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util.unit_system import US_CUSTOMARY_SYSTEM
from pytest_homeassistant_custom_component.common import MockConfigEntry, mock_restore_cache

from custom_components.daikin_one_local.const import CONF_HIDE_EMERGENCY, DOMAIN

HOST = "192.168.1.31"
BASE = f"http://{HOST}"
ROOT = {"api_ver": 1, "type": "residential", "model": "ONETOUCH", "brand": "DK", "firmware": "4.1.6"}
INFO = {"name": "Main Room", "mode": 1, "availableModes": [0, 1, 2, 3, 4], "state": 5, "fan": 0,
        "fanState": 0, "tempUnits": 0, "spaceTemp": 22.8, "heatSetpoint": 21.1, "coolSetpoint": 24.4,
        "coolSetpointMax": 32.2, "coolSetpointMin": 11.7, "heatSetpointMax": 30.5,
        "heatSetpointMin": 10, "setpointDelta": 1.7, "spaceHum": 50}
EID = "climate.main_room"


async def _setup(hass, aioclient_mock, options=None, **overrides):
    hass.config.units = US_CUSTOMARY_SYSTEM
    aioclient_mock.get(f"{BASE}/", json=ROOT)
    aioclient_mock.get(f"{BASE}/query/info", json={**INFO, **overrides})
    aioclient_mock.post(f"{BASE}/control", text="")
    e = MockConfigEntry(domain=DOMAIN, data={CONF_HOST: HOST, CONF_PORT: 80}, options=options or {})
    e.add_to_hass(hass)
    assert await hass.config_entries.async_setup(e.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(EID) is not None
    return e


def _posts(aioclient_mock):
    return [c[2] for c in aioclient_mock.mock_calls if c[0] == "POST"]


async def _call(hass, service, **data):
    await hass.services.async_call("climate", service, {"entity_id": EID, **data}, blocking=True)


# ---- turn_on -------------------------------------------------------------

async def test_turn_on_without_history_uses_auto_not_cool(hass, aioclient_mock):
    """Thermostat off at HA start, no saved state: turn_on picks Auto (was Cool)."""
    await _setup(hass, aioclient_mock, mode=0)
    await _call(hass, "turn_on")
    assert _posts(aioclient_mock)[-1] == {"mode": "3"}


async def test_turn_on_resumes_last_mode(hass, aioclient_mock):
    await _setup(hass, aioclient_mock, mode=1)  # heating
    await _call(hass, "turn_off")
    assert _posts(aioclient_mock)[-1] == {"mode": "0"}
    await _call(hass, "turn_on")
    assert _posts(aioclient_mock)[-1] == {"mode": "1"}


async def test_turn_on_mode_survives_ha_restart(hass, aioclient_mock):
    """Thermostat off at HA start; last mode is restored from HA's saved state."""
    mock_restore_cache(hass, [State(EID, "off", {"last_on_mode": "heat"})])
    await _setup(hass, aioclient_mock, mode=0)
    assert hass.states.get(EID).attributes["last_on_mode"] == "heat"
    await _call(hass, "turn_on")
    assert _posts(aioclient_mock)[-1] == {"mode": "1"}


async def test_bad_restored_mode_is_ignored(hass, aioclient_mock):
    mock_restore_cache(hass, [State(EID, "off", {"last_on_mode": "nonsense"})])
    await _setup(hass, aioclient_mock, mode=0)
    await _call(hass, "turn_on")
    assert _posts(aioclient_mock)[-1] == {"mode": "3"}


# ---- presets -------------------------------------------------------------

async def test_preset_none_in_cool_changes_nothing(hass, aioclient_mock):
    """Was: switched Cool to Heat."""
    await _setup(hass, aioclient_mock, mode=2)
    await _call(hass, "set_preset_mode", preset_mode="none")
    assert _posts(aioclient_mock) == []


async def test_preset_none_leaves_emergency_heat_for_heat(hass, aioclient_mock):
    await _setup(hass, aioclient_mock, mode=4)
    assert hass.states.get(EID).attributes["preset_mode"] == "emergency_heat"
    await _call(hass, "set_preset_mode", preset_mode="none")
    assert _posts(aioclient_mock)[-1] == {"mode": "1"}


async def test_emergency_preset_shown_by_default(hass, aioclient_mock):
    await _setup(hass, aioclient_mock)
    assert hass.states.get(EID).attributes["preset_modes"] == ["none", "emergency_heat"]
    await _call(hass, "set_preset_mode", preset_mode="emergency_heat")
    assert _posts(aioclient_mock)[-1] == {"mode": "4"}


async def test_hidden_emergency_preset_cannot_be_selected(hass, aioclient_mock):
    await _setup(hass, aioclient_mock, options={CONF_HIDE_EMERGENCY: True})
    assert "preset_modes" not in hass.states.get(EID).attributes
    with pytest.raises(ServiceValidationError):
        await _call(hass, "set_preset_mode", preset_mode="emergency_heat")
    assert _posts(aioclient_mock) == []


async def test_options_flow_sets_hide_emergency(hass, aioclient_mock):
    e = await _setup(hass, aioclient_mock)
    r = await hass.config_entries.options.async_init(e.entry_id)
    r = await hass.config_entries.options.async_configure(
        r["flow_id"], {"scan_interval": 30, CONF_HIDE_EMERGENCY: True})
    await hass.async_block_till_done()
    assert e.options[CONF_HIDE_EMERGENCY] is True
    assert "preset_modes" not in hass.states.get(EID).attributes  # reloaded with it hidden


# ---- reboot sentinel setpoints ---------------------------------------------

async def test_reboot_sentinel_setpoints_ignored(hass, aioclient_mock):
    await _setup(hass, aioclient_mock, mode=3, heatSetpoint=255, coolSetpoint=255,
                 heatSetpointMax=255, coolSetpointMax=255)
    a = hass.states.get(EID).attributes
    assert a["target_temp_low"] is None and a["target_temp_high"] is None
    assert a["max_temp"] < 100  # fell back to the other limit or default, not 491 F
