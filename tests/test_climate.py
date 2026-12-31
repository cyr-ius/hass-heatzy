"""Tests for the Heatzy climate entities."""

import copy
from unittest.mock import AsyncMock

import probatio as vol
import pytest

from custom_components.heatzy.const import (
    CONF_ATTRS,
    CONF_DEROG_MODE,
    CONF_DEROG_TIME,
    CONF_MODE,
    CONF_ON_OFF,
    CONF_TIMER_SWITCH,
    DOMAIN,
    PRESET_COMFORT_1,
    PRESET_COMFORT_2,
    PRESET_VACATION,
)
from homeassistant.components.climate import (
    ATTR_CURRENT_HUMIDITY,
    ATTR_CURRENT_TEMPERATURE,
    ATTR_HVAC_ACTION,
    ATTR_HVAC_MODE,
    ATTR_MAX_TEMP,
    ATTR_MIN_TEMP,
    ATTR_PRESET_MODE,
    ATTR_TARGET_TEMP_HIGH,
    ATTR_TARGET_TEMP_LOW,
    DOMAIN as CLIM_DOMAIN,
    PRESET_AWAY,
    PRESET_BOOST,
    PRESET_COMFORT,
    PRESET_ECO,
    SERVICE_SET_HVAC_MODE,
    SERVICE_SET_PRESET_MODE,
    SERVICE_SET_TEMPERATURE,
    HVACMode,
)
from homeassistant.components.number import ATTR_VALUE, SERVICE_SET_VALUE
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import ATTR_ENTITY_ID, CONF_DELAY, Platform
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import ServiceValidationError


@pytest.mark.parametrize(
    "entity_id",
    [
        "climate.test_pilote_v2",
        "climate.test_pilote_v4",
        "climate.test_bloom",
        "climate.test_pilote_pro",
        "climate.test_onyx",
        "climate.test_glow",
    ],
)
async def test_current_preset(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    HeatzyClient: AsyncMock,
    entity_id: str,
):
    """Test preset state."""
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(entity_id).attributes[ATTR_PRESET_MODE] is not None


@pytest.mark.parametrize(
    "entity_id",
    [
        "climate.test_pilote_v2",
        "climate.test_pilote_v4",
        "climate.test_bloom",
        "climate.test_pilote_pro",
        "climate.test_onyx",
        "climate.test_glow",
    ],
)
async def test_set_hvac_mode(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    HeatzyClient: AsyncMock,
    service_calls: list[ServiceCall],
    entity_id: str,
):
    """Test Hvac mode."""
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    coordinator = config_entry.runtime_data

    await hass.services.async_call(
        CLIM_DOMAIN,
        SERVICE_SET_HVAC_MODE,
        {ATTR_ENTITY_ID: entity_id, ATTR_HVAC_MODE: HVACMode.HEAT},
    )
    assert len(service_calls) == 1
    await coordinator.async_refresh()
    assert hass.states.get(entity_id).state == HVACMode.HEAT

    await hass.services.async_call(
        CLIM_DOMAIN,
        SERVICE_SET_HVAC_MODE,
        {ATTR_ENTITY_ID: entity_id, ATTR_HVAC_MODE: HVACMode.OFF},
    )
    assert len(service_calls) == 2
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(entity_id).state == HVACMode.OFF

    await hass.services.async_call(
        CLIM_DOMAIN,
        SERVICE_SET_HVAC_MODE,
        {ATTR_ENTITY_ID: entity_id, ATTR_HVAC_MODE: HVACMode.AUTO},
    )
    assert len(service_calls) == 3
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(entity_id).state == HVACMode.AUTO


@pytest.mark.parametrize(
    "entity_id",
    [
        "climate.test_pilote_v2",
        "climate.test_pilote_v4",
        "climate.test_bloom",
        "climate.test_pilote_pro",
        "climate.test_onyx",
        "climate.test_glow",
    ],
)
async def test_set_preset(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    HeatzyClient: AsyncMock,
    service_calls: list[ServiceCall],
    entity_id: str,
):
    """Test number."""
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    coordinator = config_entry.runtime_data

    await hass.services.async_call(
        CLIM_DOMAIN,
        SERVICE_SET_PRESET_MODE,
        {ATTR_ENTITY_ID: entity_id, ATTR_PRESET_MODE: PRESET_COMFORT},
    )
    assert len(service_calls) == 1
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(entity_id).attributes[ATTR_PRESET_MODE] == PRESET_COMFORT

    await hass.services.async_call(
        CLIM_DOMAIN,
        SERVICE_SET_PRESET_MODE,
        {ATTR_ENTITY_ID: entity_id, ATTR_PRESET_MODE: PRESET_AWAY},
    )
    assert len(service_calls) == 2
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(entity_id).attributes[ATTR_PRESET_MODE] == PRESET_AWAY

    await hass.services.async_call(
        CLIM_DOMAIN,
        SERVICE_SET_PRESET_MODE,
        {ATTR_ENTITY_ID: entity_id, ATTR_PRESET_MODE: PRESET_ECO},
    )
    assert len(service_calls) == 3
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(entity_id).attributes[ATTR_PRESET_MODE] == PRESET_ECO


@pytest.mark.parametrize(
    "entity_id", ["climate.test_pilote_v2", "climate.test_pilote_v4"]
)
async def test_derogation_vacation(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    HeatzyClient: AsyncMock,
    service_calls: list[ServiceCall],
    entity_id: str,
):
    """Test number."""

    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    coordinator = config_entry.runtime_data

    await hass.services.async_call(
        CLIM_DOMAIN,
        SERVICE_SET_PRESET_MODE,
        {ATTR_ENTITY_ID: entity_id, ATTR_PRESET_MODE: PRESET_VACATION},
    )
    assert len(service_calls) == 1
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    climate_state = hass.states.get(entity_id)
    assert climate_state.attributes[ATTR_PRESET_MODE] == PRESET_VACATION
    assert climate_state.state == HVACMode.AUTO


@pytest.mark.parametrize(
    "entity_id",
    [
        "climate.test_bloom",
        "climate.test_pilote_pro",
        "climate.test_onyx",
        "climate.test_glow",
    ],
)
async def test_derogation_vacation_temp(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    HeatzyClient: AsyncMock,
    service_calls: list[ServiceCall],
    entity_id: str,
):
    """Test number."""

    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    coordinator = config_entry.runtime_data

    await hass.services.async_call(
        CLIM_DOMAIN,
        SERVICE_SET_PRESET_MODE,
        {ATTR_ENTITY_ID: entity_id, ATTR_PRESET_MODE: PRESET_VACATION},
    )
    assert len(service_calls) == 1
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(entity_id).attributes[ATTR_PRESET_MODE] == PRESET_VACATION
    assert hass.states.get(entity_id).attributes[ATTR_TARGET_TEMP_LOW] is not None


@pytest.mark.parametrize(
    "entity_id",
    [
        "climate.test_pilote_v2",
        "climate.test_pilote_v4",
        "climate.test_bloom",
        "climate.test_pilote_pro",
        "climate.test_onyx",
        "climate.test_glow",
    ],
)
async def test_derogation_boost(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    HeatzyClient: AsyncMock,
    service_calls: list[ServiceCall],
    entity_id: str,
):
    """Test number."""

    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    coordinator = config_entry.runtime_data

    await hass.services.async_call(
        CLIM_DOMAIN,
        SERVICE_SET_PRESET_MODE,
        {ATTR_ENTITY_ID: entity_id, ATTR_PRESET_MODE: PRESET_BOOST},
    )
    assert len(service_calls) == 1
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(entity_id).attributes[ATTR_PRESET_MODE] == PRESET_BOOST


@pytest.mark.parametrize("service", ["boost", "vacation"])
@pytest.mark.parametrize("delay", [0, 256])
async def test_derogation_service_delay_out_of_range(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    HeatzyClient: AsyncMock,
    service: str,
    delay: int,
):
    """Reject a derogation delay that does not fit on one byte (1..255)."""
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    with pytest.raises(vol.Invalid):
        await hass.services.async_call(
            DOMAIN,
            service,
            {ATTR_ENTITY_ID: "climate.test_pilote_v2", CONF_DELAY: delay},
            blocking=True,
        )


@pytest.mark.parametrize(
    "entity_id",
    [
        "climate.test_onyx",
        "climate.test_bloom",
        "climate.test_pilote_v4",
        "climate.test_pilote_pro",
        "climate.test_glow",
    ],
)
async def test_set_preset_comfort1_2(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    HeatzyClient: AsyncMock,
    service_calls: list[ServiceCall],
    entity_id: str,
):
    """Test number."""

    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    coordinator = config_entry.runtime_data

    await hass.services.async_call(
        CLIM_DOMAIN,
        SERVICE_SET_PRESET_MODE,
        {ATTR_ENTITY_ID: entity_id, ATTR_PRESET_MODE: PRESET_COMFORT_1},
    )
    assert len(service_calls) == 1
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(entity_id).attributes[ATTR_PRESET_MODE] == PRESET_COMFORT_1

    await hass.services.async_call(
        CLIM_DOMAIN,
        SERVICE_SET_PRESET_MODE,
        {ATTR_ENTITY_ID: entity_id, ATTR_PRESET_MODE: PRESET_COMFORT_2},
    )
    assert len(service_calls) == 2
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(entity_id).attributes[ATTR_PRESET_MODE] == PRESET_COMFORT_2


@pytest.mark.parametrize(
    "entity_id",
    [
        "climate.test_onyx",
        "climate.test_bloom",
        "climate.test_glow",
        "climate.test_pilote_pro",
    ],
)
async def test_set_temperature(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    HeatzyClient: AsyncMock,
    service_calls: list[ServiceCall],
    entity_id: str,
):
    """Test number."""

    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    coordinator = config_entry.runtime_data
    await hass.services.async_call(
        CLIM_DOMAIN,
        SERVICE_SET_TEMPERATURE,
        {
            ATTR_ENTITY_ID: entity_id,
            ATTR_TARGET_TEMP_LOW: 10,
            ATTR_TARGET_TEMP_HIGH: 15,
        },
    )
    assert len(service_calls) == 1
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(entity_id).attributes[ATTR_TARGET_TEMP_LOW] == 10.0


@pytest.mark.parametrize(
    ("entity_id", "did", "attrs", "low", "high"),
    [
        (
            # Wi-Fi Glow: tenths = H * 256 + L.
            "climate.test_glow",
            "WRXYsodT9jmamVfRV8WFxy",
            {"cft_tempH": 1, "cft_tempL": 9, "eco_tempH": 0, "eco_tempL": 175},
            17.5,
            26.5,
        ),
        (
            # Glow BLU (Heatzy codec): above 25.5 °C, tenths = H * 100 + L.
            "climate.test_glow_blu",
            "GlowBluSimpleBle0000001",
            {"cft_tempH": 1, "cft_tempL": 165, "eco_tempH": 0, "eco_tempL": 175},
            17.5,
            26.5,
        ),
        (
            "climate.test_onyx",
            "9CcWqEuIrfQTysYKpGB7uQ",
            {"cft_tempH": 0, "cft_tempL": 205, "eco_tempH": 0, "eco_tempL": 160},
            16,
            20.5,
        ),
        (
            # Half degrees must not be truncated.
            "climate.test_pilote_pro",
            "6wHqU2TvH0YUUZVhdfLhi6",
            {"cft_temp": 195, "eco_temp": 165},
            16.5,
            19.5,
        ),
    ],
)
async def test_set_temperature_payload(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    HeatzyClient: AsyncMock,
    entity_id: str,
    did: str,
    attrs: dict[str, int],
    low: float,
    high: float,
):
    """Setpoints are sent in tenths, split in two bytes on the Glow family."""

    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    await hass.services.async_call(
        CLIM_DOMAIN,
        SERVICE_SET_TEMPERATURE,
        {
            ATTR_ENTITY_ID: entity_id,
            ATTR_TARGET_TEMP_LOW: low,
            ATTR_TARGET_TEMP_HIGH: high,
        },
        blocking=True,
    )
    HeatzyClient.websocket.async_control_device.assert_awaited_with(
        did, {"attrs": attrs}
    )

    coordinator = config_entry.runtime_data
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    state = hass.states.get(entity_id)
    assert state.attributes[ATTR_TARGET_TEMP_LOW] == low
    assert state.attributes[ATTR_TARGET_TEMP_HIGH] == high


@pytest.mark.parametrize(
    "entity_id",
    [
        "climate.test_bloom",
        "climate.test_pilote_pro",
        "climate.test_onyx",
        "climate.test_glow",
    ],
)
async def test_current_temp(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    HeatzyClient: AsyncMock,
    entity_id: str,
):
    """Test number."""

    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(entity_id).attributes[ATTR_CURRENT_TEMPERATURE] is not None


@pytest.mark.parametrize("entity_id", ["climate.test_pilote_pro"])
async def test_current_humidity(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    HeatzyClient: AsyncMock,
    entity_id: str,
):
    """Test number."""

    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(entity_id).attributes[ATTR_CURRENT_HUMIDITY] is not None


async def test_glow_blu_preset_from_cur_mode(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    HeatzyClient: AsyncMock,
):
    """Glow BLU: preset comes from numeric cur_mode, derog_mode 1 is PROG."""
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    state = hass.states.get("climate.test_glow_blu")
    assert state is not None
    assert state.state == HVACMode.AUTO
    assert state.attributes[ATTR_PRESET_MODE] == PRESET_COMFORT
    assert state.attributes[ATTR_CURRENT_TEMPERATURE] == 17.4
    assert state.attributes[ATTR_TARGET_TEMP_HIGH] == 19.0
    assert state.attributes[ATTR_TARGET_TEMP_LOW] == 16.0


@pytest.mark.parametrize(
    ("attrs", "expected"),
    [
        ({"cur_mode": 1, "derog_mode": 0}, PRESET_ECO),
        ({"cur_mode": 2, "derog_mode": 0}, PRESET_AWAY),
        ({"cur_mode": 3, "derog_mode": 0}, "none"),
        ({"cur_mode": 0, "derog_mode": 2}, PRESET_BOOST),
        ({"cur_mode": 0, "on_off": False}, "none"),
    ],
)
async def test_glow_blu_preset_mapping(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    HeatzyClient: AsyncMock,
    attrs: dict,
    expected: str,
):
    """Glow BLU: numeric cur_mode mapping."""
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    coordinator = config_entry.runtime_data
    coordinator.data["GlowBluSimpleBle0000001"]["attrs"].update(attrs)
    coordinator.async_update_listeners()
    await hass.async_block_till_done()

    state = hass.states.get("climate.test_glow_blu")
    assert state.attributes[ATTR_PRESET_MODE] == expected


@pytest.mark.parametrize(
    ("attrs", "expected"),
    [
        # cur_signal reflects the real pilot-wire order (issue #76)
        ({"cur_mode": "eco", "cur_signal": "fro", "heating_state": 0}, "off"),
        ({"cur_mode": "eco", "cur_signal": "cft", "heating_state": 1}, "heating"),
        ({"cur_mode": "cft", "cur_signal": "cft1", "heating_state": 0}, "heating"),
        ({"cur_mode": "cft", "cur_signal": "stop", "heating_state": 0}, "off"),
        # Without cur_signal, fall back on heating_state / temperatures
        ({"cur_mode": "cft", "cur_signal": None, "heating_state": 1}, "off"),
        ({"cur_mode": "cft", "cur_signal": None, "heating_state": 0}, "heating"),
        # Stopped device is always off
        ({"cur_mode": "stop", "mode": "stop", "cur_signal": "cft"}, "off"),
    ],
)
async def test_pilote_pro_hvac_action(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    HeatzyClient: AsyncMock,
    attrs: dict,
    expected: str,
):
    """Pilote Pro: hvac_action follows cur_signal when available."""
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    coordinator = config_entry.runtime_data
    coordinator.data["6wHqU2TvH0YUUZVhdfLhi6"]["attrs"].update(
        {"mode": "cft", "timer_switch": 0, "derog_mode": 0, **attrs}
    )
    coordinator.async_update_listeners()
    await hass.async_block_till_done()

    state = hass.states.get("climate.test_pilote_pro")
    assert state.attributes[ATTR_HVAC_ACTION] == expected


async def test_presence_action(
    hass: HomeAssistant, config_entry: ConfigEntry, HeatzyClient: AsyncMock
) -> None:
    """Start the presence detection derogation (derog_mode 3)."""
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    await hass.services.async_call(
        DOMAIN,
        "presence",
        {ATTR_ENTITY_ID: "climate.test_pilote_pro"},
        blocking=True,
    )
    HeatzyClient.websocket.async_control_device.assert_awaited_with(
        "6wHqU2TvH0YUUZVhdfLhi6", {CONF_ATTRS: {CONF_DEROG_MODE: 3}}
    )


async def test_pilote_v1_set_preset(
    hass: HomeAssistant, config_entry: ConfigEntry, HeatzyClient: AsyncMock
) -> None:
    """Pilote V1 takes raw commands through the REST API."""
    # The entity binds the REST method at creation: mock it before the setup.
    HeatzyClient.async_control_device = AsyncMock()
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    await hass.services.async_call(
        CLIM_DOMAIN,
        SERVICE_SET_PRESET_MODE,
        {ATTR_ENTITY_ID: "climate.test_pilote_v1", ATTR_PRESET_MODE: PRESET_ECO},
        blocking=True,
    )
    did, config = HeatzyClient.async_control_device.await_args.args
    assert did == "AKcJWxXqnqrlTip2CB6buh"
    assert "raw" in config


@pytest.mark.parametrize(
    ("service", "attrs"),
    [
        ("boost", {CONF_MODE: "cft", CONF_DEROG_MODE: 2}),
        ("vacation", {CONF_DEROG_MODE: 1}),
    ],
)
async def test_action_uses_given_delay(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    HeatzyClient: AsyncMock,
    service: str,
    attrs: dict,
) -> None:
    """The action sends its own delay, not the duration of the number entity."""
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    await hass.services.async_call(
        DOMAIN,
        service,
        {ATTR_ENTITY_ID: "climate.test_pilote_v2", CONF_DELAY: 30},
        blocking=True,
    )
    assert HeatzyClient.websocket.async_control_device.await_args.args[1] == {
        CONF_ATTRS: {**attrs, CONF_DEROG_TIME: 30}
    }


@pytest.mark.parametrize(
    ("entity_id", "did"),
    [
        ("climate.test_pilote_v3", "PiloteSocTest000000001"),
        ("climate.test_pilote_v4", "w5kwiwansHT0BlDiNQtzu7"),
        ("climate.test_pilote_pro", "6wHqU2TvH0YUUZVhdfLhi6"),
        ("climate.test_glow", "WRXYsodT9jmamVfRV8WFxy"),
    ],
)
async def test_boost_action_sets_comfort(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    HeatzyClient: AsyncMock,
    entity_id: str,
    did: str,
) -> None:
    """The boost sends the comfort mode with the timer (issue #116)."""
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    await hass.services.async_call(
        DOMAIN, "boost", {ATTR_ENTITY_ID: entity_id, CONF_DELAY: 5}, blocking=True
    )
    HeatzyClient.websocket.async_control_device.assert_awaited_with(
        did, {CONF_ATTRS: {CONF_MODE: "cft", CONF_DEROG_MODE: 2, CONF_DEROG_TIME: 5}}
    )


async def test_boost_preset_sets_comfort(
    hass: HomeAssistant, config_entry: ConfigEntry, HeatzyClient: AsyncMock
) -> None:
    """The boost preset also sends the comfort mode (issue #116)."""
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    await hass.services.async_call(
        CLIM_DOMAIN,
        SERVICE_SET_PRESET_MODE,
        {ATTR_ENTITY_ID: "climate.test_pilote_v3", ATTR_PRESET_MODE: PRESET_BOOST},
        blocking=True,
    )
    attrs = HeatzyClient.websocket.async_control_device.await_args.args[1][CONF_ATTRS]
    assert attrs[CONF_MODE] == "cft"
    assert attrs[CONF_DEROG_MODE] == 2

    await config_entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    state = hass.states.get("climate.test_pilote_v3")
    assert state.attributes[ATTR_PRESET_MODE] == PRESET_BOOST


async def test_glow_schedule_is_auto(
    hass: HomeAssistant, config_entry: ConfigEntry, HeatzyClient: AsyncMock
) -> None:
    """Inea / Glow: timer_switch 1 means the schedule runs (issue #117)."""
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    coordinator = config_entry.runtime_data
    coordinator.data["WRXYsodT9jmamVfRV8WFxy"]["attrs"].update(
        {CONF_ON_OFF: 1, CONF_TIMER_SWITCH: 1, CONF_DEROG_MODE: 0}
    )
    coordinator.async_update_listeners()
    await hass.async_block_till_done()
    assert hass.states.get("climate.test_glow").state == HVACMode.AUTO

    coordinator.data["WRXYsodT9jmamVfRV8WFxy"]["attrs"].update({CONF_ON_OFF: 0})
    coordinator.async_update_listeners()
    await hass.async_block_till_done()
    assert hass.states.get("climate.test_glow").state == HVACMode.OFF


@pytest.mark.parametrize(
    ("hvac_mode", "on_off"), [(HVACMode.HEAT, True), (HVACMode.OFF, False)]
)
async def test_glow_leave_schedule(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    HeatzyClient: AsyncMock,
    hvac_mode: HVACMode,
    on_off: bool,
) -> None:
    """Inea / Glow: heat and off stop the schedule (issue #117)."""
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    coordinator = config_entry.runtime_data
    coordinator.data["WRXYsodT9jmamVfRV8WFxy"]["attrs"].update(
        {CONF_ON_OFF: 1, CONF_TIMER_SWITCH: 1, CONF_DEROG_MODE: 0}
    )
    coordinator.async_update_listeners()
    await hass.async_block_till_done()

    await hass.services.async_call(
        CLIM_DOMAIN,
        SERVICE_SET_HVAC_MODE,
        {ATTR_ENTITY_ID: "climate.test_glow", ATTR_HVAC_MODE: hvac_mode},
        blocking=True,
    )
    HeatzyClient.websocket.async_control_device.assert_awaited_with(
        "WRXYsodT9jmamVfRV8WFxy",
        {CONF_ATTRS: {CONF_ON_OFF: on_off, CONF_DEROG_MODE: 0, CONF_TIMER_SWITCH: 0}},
    )
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get("climate.test_glow").state == hvac_mode


async def test_glow_turn_on_without_schedule(
    hass: HomeAssistant, config_entry: ConfigEntry, HeatzyClient: AsyncMock
) -> None:
    """Inea / Glow: timer_switch is only sent when the schedule runs."""
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    await hass.services.async_call(
        CLIM_DOMAIN,
        SERVICE_SET_HVAC_MODE,
        {ATTR_ENTITY_ID: "climate.test_glow", ATTR_HVAC_MODE: HVACMode.HEAT},
        blocking=True,
    )
    HeatzyClient.websocket.async_control_device.assert_awaited_with(
        "WRXYsodT9jmamVfRV8WFxy",
        {CONF_ATTRS: {CONF_ON_OFF: True, CONF_DEROG_MODE: 0}},
    )


async def test_vacation_preset_uses_number_value(
    hass: HomeAssistant, config_entry: ConfigEntry, HeatzyClient: AsyncMock
) -> None:
    """The vacation preset takes the duration set in the number entity."""
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    await hass.services.async_call(
        Platform.NUMBER,
        SERVICE_SET_VALUE,
        {ATTR_ENTITY_ID: "number.test_pilote_v2_vacation", ATTR_VALUE: 12},
        blocking=True,
    )
    await hass.services.async_call(
        CLIM_DOMAIN,
        SERVICE_SET_PRESET_MODE,
        {ATTR_ENTITY_ID: "climate.test_pilote_v2", ATTR_PRESET_MODE: PRESET_VACATION},
        blocking=True,
    )
    assert HeatzyClient.websocket.async_control_device.await_args.args[1] == {
        CONF_ATTRS: {CONF_DEROG_MODE: 1, CONF_DEROG_TIME: 12}
    }


async def test_new_module_added_without_reload(
    hass: HomeAssistant, config_entry: ConfigEntry, HeatzyClient: AsyncMock
) -> None:
    """A module added to the account gets its entities at the next update."""
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    coordinator = config_entry.runtime_data

    data = copy.deepcopy(coordinator.data)
    new = copy.deepcopy(data["gizrKSNGrryMk9gAjWKFD3"])
    new.update(did="newModule", dev_alias="NEW_MODULE")
    data["newModule"] = new
    coordinator.async_set_updated_data(data)
    await hass.async_block_till_done()

    assert hass.states.get("climate.new_module") is not None


@pytest.mark.parametrize(
    ("entity_id", "low", "high", "key"),
    [
        ("climate.test_glow_blu", 12, 14, "comfort_out_of_range"),
        ("climate.test_glow_blu", 20, 22, "eco_out_of_range"),
        ("climate.test_pilote_pro", 12, 14.5, "comfort_out_of_range"),
        ("climate.test_pilote_pro", 19.5, 22, "eco_out_of_range"),
    ],
)
async def test_set_temperature_out_of_range(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    HeatzyClient: AsyncMock,
    entity_id: str,
    low: float,
    high: float,
    key: str,
):
    """Setpoints outside the device range are refused without any command."""

    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    HeatzyClient.websocket.async_control_device.reset_mock()

    with pytest.raises(ServiceValidationError) as err:
        await hass.services.async_call(
            CLIM_DOMAIN,
            SERVICE_SET_TEMPERATURE,
            {
                ATTR_ENTITY_ID: entity_id,
                ATTR_TARGET_TEMP_LOW: low,
                ATTR_TARGET_TEMP_HIGH: high,
            },
            blocking=True,
        )
    assert err.value.translation_key == key
    HeatzyClient.websocket.async_control_device.assert_not_awaited()


@pytest.mark.parametrize(
    ("entity_id", "did", "attrs", "current", "high", "min_temp", "max_temp"),
    [
        (
            # Glow BLU (Heatzy codec): tenths = H * 100 + L.
            "climate.test_glow_blu",
            "GlowBluSimpleBle0000001",
            {"cur_tempH": 1, "cur_tempL": 160, "cft_tempH": 1, "cft_tempL": 180},
            26.0,
            28.0,
            7,
            30,
        ),
        (
            # Wi-Fi Glow keeps tenths = H * 256 + L and the room temperature in L.
            "climate.test_glow",
            "WRXYsodT9jmamVfRV8WFxy",
            {"cur_tempH": 0, "cur_tempL": 196, "cft_tempH": 1, "cft_tempL": 9},
            19.6,
            26.5,
            7,
            35,
        ),
    ],
)
async def test_glow_temperatures_above_25_5(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    HeatzyClient: AsyncMock,
    entity_id: str,
    did: str,
    attrs: dict[str, int],
    current: float,
    high: float,
    min_temp: float,
    max_temp: float,
):
    """The two temperature bytes are joined per Glow generation."""

    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    coordinator = config_entry.runtime_data

    data = copy.deepcopy(coordinator.data)
    data[did]["attrs"].update(attrs)
    coordinator.async_set_updated_data(data)
    await hass.async_block_till_done()

    state = hass.states.get(entity_id)
    assert state.attributes[ATTR_CURRENT_TEMPERATURE] == current
    assert state.attributes[ATTR_TARGET_TEMP_HIGH] == high
    assert state.attributes[ATTR_MIN_TEMP] == min_temp
    assert state.attributes[ATTR_MAX_TEMP] == max_temp


async def test_glow_blu_set_temperature_in_away(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    HeatzyClient: AsyncMock,
):
    """In away, the frost value shown is not sent back as a setpoint."""

    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    coordinator = config_entry.runtime_data

    data = copy.deepcopy(coordinator.data)
    data["GlowBluSimpleBle0000001"]["attrs"].update(cur_mode=2, derog_mode=0)
    coordinator.async_set_updated_data(data)
    await hass.async_block_till_done()
    state = hass.states.get("climate.test_glow_blu")
    assert state.attributes[ATTR_PRESET_MODE] == PRESET_AWAY
    assert state.attributes[ATTR_TARGET_TEMP_LOW] == 7.0

    await hass.services.async_call(
        CLIM_DOMAIN,
        SERVICE_SET_TEMPERATURE,
        {
            ATTR_ENTITY_ID: "climate.test_glow_blu",
            ATTR_TARGET_TEMP_LOW: 7,
            ATTR_TARGET_TEMP_HIGH: 21,
        },
        blocking=True,
    )
    HeatzyClient.websocket.async_control_device.assert_awaited_with(
        "GlowBluSimpleBle0000001",
        {"attrs": {"cft_tempH": 0, "cft_tempL": 210, "eco_tempH": 0, "eco_tempL": 160}},
    )
