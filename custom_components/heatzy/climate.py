"""Climate sensors for Heatzy."""

from collections.abc import Callable
from dataclasses import dataclass, field
import logging
from typing import Any, ClassVar

from homeassistant.components.climate import (
    ATTR_TARGET_TEMP_HIGH,
    ATTR_TARGET_TEMP_LOW,
    PRESET_AWAY,
    PRESET_BOOST,
    PRESET_COMFORT,
    PRESET_ECO,
    PRESET_NONE,
    ClimateEntity,
    ClimateEntityDescription,
    ClimateEntityFeature,
    HVACAction,
    HVACMode,
)
from homeassistant.const import (
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
    Platform,
    UnitOfTemperature,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import HeatzyConfigEntry
from .const import (
    BLOOM,
    CFT_TEMP_H,
    CFT_TEMP_L,
    CONF_ATTRS,
    CONF_CFT_TEMP,
    CONF_CUR_MODE,
    CONF_CUR_SIGNAL,
    CONF_CUR_TEMP,
    CONF_DEROG_MODE,
    CONF_DEROG_TIME,
    CONF_ECO_TEMP,
    CONF_HEATING_STATE,
    CONF_HUMIDITY,
    CONF_MODE,
    CONF_ON_OFF,
    CONF_PRODUCT_KEY,
    CONF_TIMER_SWITCH,
    CUR_TEMP_L,
    DEFAULT_BOOST,
    DEFAULT_VACATION,
    DOMAIN,
    ECO_TEMP_H,
    ECO_TEMP_L,
    FROST_TEMP,
    GLOW,
    GLOW_BLU,
    PILOTE_PRO_V1,
    PILOTE_V1,
    PILOTE_V2,
    PILOTE_V3,
    PILOTE_V4,
    PRESET_COMFORT_1,
    PRESET_COMFORT_2,
    PRESET_VACATION,
)
from .coordinator import HeatzyDataUpdateCoordinator
from .entity import HeatzyEntity, async_setup_device_entities

# Data comes from the coordinator; actions are not limited.
PARALLEL_UPDATES = 0

_LOGGER = logging.getLogger(__name__)

# Home Assistant < 2026.11 does not provide the native_* temperature API
LEGACY_TEMPERATURE_API = not hasattr(ClimateEntity, "native_current_temperature")

# Pilot-wire orders for which the heater driven by a Pilote Pro does not heat
PILOTE_PRO_IDLE_SIGNALS = ("fro", "stop", "off")


@dataclass(frozen=True, kw_only=True)
class HeatzyClimateEntityDescription(ClimateEntityDescription):
    """Represents an Flow Sensor."""

    attr_cur_temp: str | None = None
    attr_eco_temp_high: str | None = None
    attr_eco_temp_low: str | None = None
    attr_temp_high: str | None = None
    attr_temp_low: str | None = None
    attr_stop: str = CONF_MODE
    attr_preset: str = CONF_MODE
    value_stop: str | int = "stop"
    fn: Callable[..., Any]
    ha_to_heatzy_state: dict[int | str, str | int | list[int]]
    heatzy_to_ha_state: dict[int | str, str]
    hvac_modes: ClassVar[list[HVACMode]] = [HVACMode.HEAT, HVACMode.OFF, HVACMode.AUTO]
    preset_modes: list[str] = field(default_factory=list)
    products: list[str]
    supported_features: ClimateEntityFeature = (
        ClimateEntityFeature.PRESET_MODE
        | ClimateEntityFeature.TURN_ON
        | ClimateEntityFeature.TURN_OFF
    )
    target_temperature_step: float | int | None = None
    temperature_unit = UnitOfTemperature.CELSIUS


CLIMATE_TYPES = (
    HeatzyClimateEntityDescription(
        key="pilote_v1",
        translation_key="pilote_v1",
        fn=lambda *args: HeatzyPiloteV1Thermostat(*args),
        products=PILOTE_V1,
        preset_modes=[PRESET_COMFORT, PRESET_ECO, PRESET_AWAY],
        heatzy_to_ha_state={
            "\u8212\u9002": PRESET_COMFORT,
            "\u7ecf\u6d4e": PRESET_ECO,
            "\u89e3\u51bb": PRESET_AWAY,
            "\u505c\u6b62": PRESET_NONE,
        },
        ha_to_heatzy_state={
            PRESET_COMFORT: [1, 1, 0],
            PRESET_ECO: [1, 1, 1],
            PRESET_AWAY: [1, 1, 2],
            PRESET_NONE: [1, 1, 3],
        },
        value_stop="\u505c\u6b62",
    ),
    HeatzyClimateEntityDescription(
        key="pilote_v2",
        translation_key="pilote_v2",
        products=PILOTE_V2 + PILOTE_V3,
        preset_modes=[
            PRESET_COMFORT,
            PRESET_ECO,
            PRESET_AWAY,
            PRESET_BOOST,
            PRESET_VACATION,
        ],
        fn=lambda *args: HeatzyThermostat(*args),
        heatzy_to_ha_state={
            "cft": PRESET_COMFORT,
            "eco": PRESET_ECO,
            "fro": PRESET_AWAY,
            "stop": PRESET_NONE,
        },
        ha_to_heatzy_state={
            PRESET_COMFORT: "cft",
            PRESET_ECO: "eco",
            PRESET_AWAY: "fro",
            PRESET_NONE: "stop",
        },
    ),
    HeatzyClimateEntityDescription(
        key="pilote_v4",
        translation_key="pilote_v4",
        products=PILOTE_V4,
        fn=lambda *args: HeatzyThermostat(*args),
        preset_modes=[
            PRESET_COMFORT,
            PRESET_ECO,
            PRESET_AWAY,
            PRESET_COMFORT_1,
            PRESET_COMFORT_2,
            PRESET_BOOST,
            PRESET_VACATION,
        ],
        heatzy_to_ha_state={
            "cft": PRESET_COMFORT,
            "eco": PRESET_ECO,
            "fro": PRESET_AWAY,
            "cft1": PRESET_COMFORT_1,
            "cft2": PRESET_COMFORT_2,
            "stop": PRESET_NONE,
        },
        ha_to_heatzy_state={
            PRESET_COMFORT: "cft",
            PRESET_ECO: "eco",
            PRESET_AWAY: "fro",
            PRESET_COMFORT_1: "cft1",
            PRESET_COMFORT_2: "cft2",
            PRESET_NONE: "stop",
        },
    ),
    HeatzyClimateEntityDescription(
        key="glow",
        translation_key="glow",
        products=GLOW,
        preset_modes=[
            PRESET_COMFORT,
            PRESET_ECO,
            PRESET_AWAY,
            PRESET_COMFORT_1,
            PRESET_COMFORT_2,
            PRESET_BOOST,
            PRESET_VACATION,
        ],
        fn=lambda *args: Glowv1Thermostat(*args),
        supported_features=(
            ClimateEntityFeature.PRESET_MODE
            | ClimateEntityFeature.TARGET_TEMPERATURE_RANGE
            | ClimateEntityFeature.TURN_ON
            | ClimateEntityFeature.TURN_OFF
        ),
        heatzy_to_ha_state={
            "cft": PRESET_COMFORT,
            "eco": PRESET_ECO,
            "fro": PRESET_AWAY,
            "cft1": PRESET_COMFORT_1,
            "cft2": PRESET_COMFORT_2,
            "stop": PRESET_NONE,
        },
        ha_to_heatzy_state={
            PRESET_COMFORT: "cft",
            PRESET_ECO: "eco",
            PRESET_AWAY: "fro",
            PRESET_COMFORT_1: "cft1",
            PRESET_COMFORT_2: "cft2",
            PRESET_NONE: "stop",
        },
        attr_stop=CONF_ON_OFF,
        attr_cur_temp=CUR_TEMP_L,
        attr_temp_high=CFT_TEMP_H,
        attr_temp_low=CFT_TEMP_L,
        attr_eco_temp_high=ECO_TEMP_H,
        attr_eco_temp_low=ECO_TEMP_L,
        target_temperature_step=0.1,
    ),
    HeatzyClimateEntityDescription(
        key="bloom",
        translation_key="bloom",
        products=BLOOM,
        preset_modes=[
            PRESET_COMFORT,
            PRESET_COMFORT_1,
            PRESET_COMFORT_2,
            PRESET_ECO,
            PRESET_AWAY,
            PRESET_BOOST,
            PRESET_VACATION,
        ],
        fn=lambda *args: Bloomv1Thermostat(*args),
        supported_features=(
            ClimateEntityFeature.PRESET_MODE
            | ClimateEntityFeature.TARGET_TEMPERATURE_RANGE
            | ClimateEntityFeature.TURN_ON
            | ClimateEntityFeature.TURN_OFF
        ),
        heatzy_to_ha_state={
            "cft": PRESET_COMFORT,
            "eco": PRESET_ECO,
            "fro": PRESET_AWAY,
            "cft1": PRESET_COMFORT_1,
            "cft2": PRESET_COMFORT_2,
            "stop": PRESET_NONE,
        },
        ha_to_heatzy_state={
            PRESET_COMFORT: "cft",
            PRESET_ECO: "eco",
            PRESET_AWAY: "fro",
            PRESET_COMFORT_1: "cft1",
            PRESET_COMFORT_2: "cft2",
            PRESET_NONE: "stop",
        },
        attr_cur_temp=CONF_CUR_TEMP,
        attr_temp_high=CONF_CFT_TEMP,
        attr_temp_low=CONF_ECO_TEMP,
        target_temperature_step=0.1,
    ),
    HeatzyClimateEntityDescription(
        key="pilotepro_v1",
        translation_key="pilotepro_v1",
        products=PILOTE_PRO_V1,
        fn=lambda *args: HeatzyPiloteProV1(*args),
        preset_modes=[
            PRESET_BOOST,
            PRESET_VACATION,
            PRESET_COMFORT,
            PRESET_ECO,
            PRESET_AWAY,
            PRESET_COMFORT_1,
            PRESET_COMFORT_2,
        ],
        supported_features=(
            ClimateEntityFeature.PRESET_MODE
            | ClimateEntityFeature.TARGET_TEMPERATURE_RANGE
            | ClimateEntityFeature.TURN_ON
            | ClimateEntityFeature.TURN_OFF
        ),
        heatzy_to_ha_state={
            "cft": PRESET_COMFORT,
            "eco": PRESET_ECO,
            "fro": PRESET_AWAY,
            "cft1": PRESET_COMFORT_1,
            "cft2": PRESET_COMFORT_2,
            "stop": PRESET_NONE,
        },
        ha_to_heatzy_state={
            PRESET_COMFORT: "cft",
            PRESET_ECO: "eco",
            PRESET_AWAY: "fro",
            PRESET_COMFORT_1: "cft1",
            PRESET_COMFORT_2: "cft2",
            PRESET_NONE: "stop",
        },
        attr_preset=CONF_CUR_MODE,
        attr_stop=CONF_CUR_MODE,
        attr_cur_temp=CONF_CUR_TEMP,
        attr_temp_high=CONF_CFT_TEMP,
        attr_temp_low=CONF_ECO_TEMP,
        target_temperature_step=0.5,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: HeatzyConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the climate entity of each module."""

    def build(
        coordinator: HeatzyDataUpdateCoordinator, did: str, device: dict[str, Any]
    ) -> list[HeatzyThermostat]:
        product_key = device.get(CONF_PRODUCT_KEY)
        return [
            description.fn(coordinator, description, did)
            for description in CLIMATE_TYPES
            if product_key in description.products
        ]

    async_setup_device_entities(entry, async_add_entities, build)


class HeatzyThermostat(HeatzyEntity, ClimateEntity):
    """Heatzy climate."""

    _attr_name = None
    _enable_turn_on_off_backwards_compatibility = False
    entity_description: HeatzyClimateEntityDescription

    def __init__(
        self,
        coordinator: HeatzyDataUpdateCoordinator,
        description: HeatzyClimateEntityDescription,
        did: str,
    ) -> None:
        """Init."""
        super().__init__(coordinator, description, did)
        self._attr_unique_id = did
        self._attr_native_temperature_unit = description.temperature_unit
        self._attr_supported_features = description.supported_features
        self._attr_preset_modes = description.preset_modes
        self._attr_hvac_modes = description.hvac_modes

    if LEGACY_TEMPERATURE_API:
        # Backport of the native_* temperature API for Home Assistant < 2026.11.
        # Newer versions provide it in ClimateEntity and deprecate the old names.

        @property
        def native_current_temperature(self) -> float | None:
            """Return the current temperature in the native unit."""
            return None

        @property
        def native_target_temperature(self) -> float | None:
            """Return the target temperature in the native unit."""
            return None

        @property
        def native_target_temperature_high(self) -> float | None:
            """Return the highbound target temperature in the native unit."""
            return None

        @property
        def native_target_temperature_low(self) -> float | None:
            """Return the lowbound target temperature in the native unit."""
            return None

        @property
        def temperature_unit(self) -> str:
            """Return the unit of measurement."""
            return self._attr_native_temperature_unit

        @property
        def current_temperature(self) -> float | None:
            """Return the current temperature."""
            return self.native_current_temperature

        @property
        def target_temperature(self) -> float | None:
            """Return the target temperature."""
            return self.native_target_temperature

        @property
        def target_temperature_high(self) -> float | None:
            """Return the highbound target temperature."""
            return self.native_target_temperature_high

        @property
        def target_temperature_low(self) -> float | None:
            """Return the lowbound target temperature."""
            return self.native_target_temperature_low

    @property
    def hvac_action(self) -> HVACAction | None:
        """Return hvac action ie. heating, off mode."""
        if self.hvac_mode == HVACMode.OFF:
            return HVACAction.OFF
        if (
            self.native_current_temperature
            and self.native_target_temperature
            and (self.native_current_temperature > self.native_target_temperature)
        ):
            return HVACAction.OFF
        return HVACAction.HEATING

    @property
    def hvac_mode(self) -> HVACMode:
        """Return hvac mode ie. heat, auto, off."""
        if self._attrs.get(CONF_TIMER_SWITCH) == 1:
            return HVACMode.AUTO
        if self._attrs.get(CONF_DEROG_MODE) == 1:
            return HVACMode.AUTO
        if (
            self._attrs.get(self.entity_description.attr_stop)
            == self.entity_description.value_stop
        ):
            return HVACMode.OFF

        return HVACMode.HEAT

    @property
    def preset_mode(self) -> str | None:
        """Return the current preset mode, e.g., home, away, temp."""
        if self._attrs.get(CONF_DEROG_MODE) == 1:
            return PRESET_VACATION
        if self._attrs.get(CONF_DEROG_MODE) == 2:
            return PRESET_BOOST

        return self.entity_description.heatzy_to_ha_state.get(
            self._attrs.get(self.entity_description.attr_preset)
        )

    async def async_turn_on(self) -> None:
        """Turn device on."""
        await self._async_derog_mode_off()
        await self.async_set_preset_mode(PRESET_COMFORT)

    async def async_turn_off(self) -> None:
        """Turn device off."""
        await self._async_derog_mode_off()
        await self.async_set_preset_mode(PRESET_NONE)

    async def async_turn_auto(self) -> None:
        """Presence detection derog."""
        config = {
            CONF_ATTRS: {CONF_TIMER_SWITCH: 1, CONF_DEROG_MODE: 0, CONF_DEROG_TIME: 0}
        }
        await self._handle_action(config)

    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        """Set new hvac mode."""
        if hvac_mode == HVACMode.OFF:
            await self.async_turn_off()
        elif hvac_mode == HVACMode.AUTO:
            await self.async_turn_auto()
        elif hvac_mode == HVACMode.HEAT:
            await self.async_turn_on()

    async def async_set_preset_mode(self, preset_mode: str) -> None:
        """Set new preset mode."""
        if await self._async_derog_mode_action(preset_mode) is False:
            mode = self.entity_description.ha_to_heatzy_state.get(preset_mode)
            config = {CONF_ATTRS: {CONF_MODE: mode}}
            if self._attrs.get(CONF_DEROG_MODE, 0) > 0:
                config[CONF_ATTRS].update({CONF_DEROG_MODE: 0, CONF_DEROG_TIME: 0})
            await self._handle_action(config)

    async def _async_derog_mode(self, mode: int, delay: int | None = None) -> None:
        """Derogation mode."""
        config: dict[str, Any] = {CONF_ATTRS: {CONF_DEROG_MODE: mode}}
        if delay:
            config[CONF_ATTRS][CONF_DEROG_TIME] = delay
        await self._handle_action(config)

    async def _async_derog_mode_off(self) -> None:
        """Disable derog mode."""
        if (
            self._attrs.get(CONF_DEROG_MODE, 0) > 0
            or self._attrs.get(CONF_TIMER_SWITCH, 0) == 1
        ):
            await self._handle_action(
                {
                    CONF_ATTRS: {
                        CONF_DEROG_MODE: 0,
                        CONF_DEROG_TIME: 0,
                        CONF_TIMER_SWITCH: 0,
                    }
                }
            )

    async def _async_derog_mode_action(self, derog_mode: str) -> bool:
        """Start the vacation or boost derogation chosen as preset."""
        if derog_mode == PRESET_VACATION:
            days = self._get_number_value("vacation") or DEFAULT_VACATION
            await self._async_derog_mode(1, days)
            return True
        if derog_mode == PRESET_BOOST:
            minutes = self._get_number_value("boost") or DEFAULT_BOOST
            await self._async_boost_mode(minutes)
            return True
        return False

    async def _async_vacation_mode(self, delay: int) -> None:
        """Action heatzy.vacation: frost protection for delay days."""
        await self._async_derog_mode(1, delay)

    async def _async_boost_mode(self, delay: int) -> None:
        """Action heatzy.boost: comfort for delay minutes.

        The module only starts the timer on derog_mode 2: the comfort mode must
        be sent with it, as the Heatzy app does. The module restores the
        previous mode by itself when the boost ends.
        """
        config: dict[str, Any] = {
            CONF_ATTRS: {
                CONF_MODE: self.entity_description.ha_to_heatzy_state[PRESET_COMFORT],
                CONF_DEROG_MODE: 2,
                CONF_DEROG_TIME: delay,
            }
        }
        await self._handle_action(config)

    async def _async_presence_detection(self) -> None:
        """Presence detection derog."""
        return await self._async_derog_mode(3)

    def _attr_float(self, key: str | None) -> float | None:
        """Return a data point of the module as a float, None when missing."""
        value = self._attrs.get(key) if key else None
        return None if value is None else float(value)

    def _get_number_value(self, key: str) -> int | None:
        """Return the duration set in the number entity of this module."""
        entity_id = er.async_get(self.hass).async_get_entity_id(
            Platform.NUMBER, DOMAIN, f"{self.device_id}_{key}"
        )
        state = self.hass.states.get(entity_id) if entity_id else None
        if state is None or state.state in (STATE_UNKNOWN, STATE_UNAVAILABLE):
            return None
        return int(float(state.state))


class HeatzyPiloteV1Thermostat(HeatzyThermostat):
    """Heaty Pilote v1."""

    def __init__(
        self,
        coordinator: HeatzyDataUpdateCoordinator,
        entity_description: HeatzyClimateEntityDescription,
        did: str,
    ) -> None:
        """Init."""
        super().__init__(coordinator, entity_description, did)
        self.async_control_device = coordinator.api.async_control_device

    async def async_set_preset_mode(self, preset_mode: str) -> None:
        """Set new preset mode."""
        mode = self.entity_description.ha_to_heatzy_state.get(preset_mode)
        await self._handle_action({"raw": mode})
        await self.coordinator.async_request_refresh()


class Glowv1Thermostat(HeatzyThermostat):
    """Glow, Onyx, Inea, Glow BLU."""

    # Glow BLU (Glow_Simple_ble) reports the effective mode as an integer in
    # cur_mode, and derog_mode == 1 means the schedule (PROG) is running.
    _CUR_MODE_NUM: ClassVar[dict[int, str]] = {
        0: PRESET_COMFORT,
        1: PRESET_ECO,
        2: PRESET_AWAY,
        3: PRESET_NONE,
    }

    @property
    def preset_mode(self) -> str | None:
        """Return the current preset mode."""
        cur_mode = self._attrs.get(CONF_CUR_MODE)
        if self._device.get(CONF_PRODUCT_KEY) in GLOW_BLU and isinstance(cur_mode, int):
            if self._attrs.get(CONF_ON_OFF) in (0, False):
                return PRESET_NONE
            if self._attrs.get(CONF_DEROG_MODE) == 2:
                return PRESET_BOOST
            return self._CUR_MODE_NUM.get(cur_mode)
        return super().preset_mode

    @property
    def native_current_temperature(self) -> float:
        """Return current temperature."""
        return float(self._attrs.get(self.entity_description.attr_cur_temp, 0)) / 10

    @property
    def native_target_temperature_high(self) -> float:
        """Return comfort temperature."""
        cft_temp_h = self._attrs.get(self.entity_description.attr_temp_high, 0)
        cft_temp_l = self._attrs.get(self.entity_description.attr_temp_low, 0)

        if self.preset_mode in {PRESET_AWAY, PRESET_VACATION}:
            cft_temp_h = 0
            cft_temp_l = FROST_TEMP * 10

        return float(cft_temp_l + (cft_temp_h * 256)) / 10

    @property
    def native_target_temperature_low(self) -> float:
        """Return comfort temperature."""
        eco_temp_h = self._attrs.get(self.entity_description.attr_eco_temp_high, 0)
        eco_temp_l = self._attrs.get(self.entity_description.attr_eco_temp_low, 0)

        if self.preset_mode in {PRESET_AWAY, PRESET_VACATION}:
            eco_temp_h = 0
            eco_temp_l = FROST_TEMP * 10

        return float(eco_temp_l + (eco_temp_h * 256)) / 10

    @property
    def hvac_action(self) -> HVACAction:
        """Return hvac action ie. heating, off mode."""
        if self.hvac_mode == HVACMode.OFF:
            return HVACAction.OFF
        if self.native_target_temperature and (
            self.native_current_temperature > self.native_target_temperature
        ):
            return HVACAction.OFF
        return HVACAction.HEATING

    @property
    def hvac_mode(self) -> HVACMode:
        """Return hvac operation ie. heat, cool mode."""
        if self._attrs.get(CONF_ON_OFF) == 0:
            return HVACMode.OFF
        if self._attrs.get(CONF_TIMER_SWITCH) == 1:
            return HVACMode.AUTO
        if self._attrs.get(CONF_DEROG_MODE) == 1:
            return HVACMode.AUTO

        return HVACMode.HEAT

    @property
    def native_target_temperature(self) -> float | None:
        """Return target temperature for mode."""
        # Target temp is set to Low/High/Away value according to the current [preset] mode
        if self.hvac_mode == HVACMode.OFF:
            return None
        if self.preset_mode == PRESET_ECO:
            return self.native_target_temperature_low
        if self.preset_mode == PRESET_COMFORT:
            return self.native_target_temperature_high
        if self.preset_mode in {PRESET_AWAY, PRESET_VACATION}:
            return FROST_TEMP

        return None

    async def async_turn_on(self) -> None:
        """Turn device on."""
        await self._handle_action(self._on_off_config(True))

    async def async_turn_off(self) -> None:
        """Turn device off."""
        await self._handle_action(self._on_off_config(False))

    def _on_off_config(self, on_off: bool) -> dict[str, Any]:
        """Leave the schedule and the derogations, then turn the device on or off.

        The Inea runs its schedule with timer_switch: stop it too, else the
        device stays in auto.
        """
        attrs: dict[str, Any] = {CONF_ON_OFF: on_off, CONF_DEROG_MODE: 0}
        if self._attrs.get(CONF_TIMER_SWITCH) == 1:
            attrs[CONF_TIMER_SWITCH] = 0
        return {CONF_ATTRS: attrs}

    async def async_turn_auto(self) -> None:
        """Turn device off."""
        config = {CONF_ATTRS: {CONF_ON_OFF: True, CONF_DEROG_MODE: 1}}
        await self._handle_action(config)

    async def async_set_temperature(self, **kwargs: Any) -> None:
        """Set new target temperature."""
        if (temp_eco := kwargs.get(ATTR_TARGET_TEMP_LOW)) and (
            temp_cft := kwargs.get(ATTR_TARGET_TEMP_HIGH)
        ):
            # The setpoint is split in two bytes (tenths = H * 256 + L): both must
            # be sent, or a stale H byte shifts the setpoint by 25.6 °C.
            cft_high, cft_low = divmod(round(temp_cft * 10), 256)
            eco_high, eco_low = divmod(round(temp_eco * 10), 256)
            config = {
                CONF_ATTRS: {
                    CFT_TEMP_H: cft_high,
                    CFT_TEMP_L: cft_low,
                    ECO_TEMP_H: eco_high,
                    ECO_TEMP_L: eco_low,
                }
            }

            await self._handle_action(config)

    async def async_set_preset_mode(self, preset_mode: str) -> None:
        """Set new preset mode."""
        if await self._async_derog_mode_action(preset_mode) is False:
            mode = self.entity_description.ha_to_heatzy_state.get(preset_mode)
            config = {CONF_ATTRS: {CONF_MODE: mode, CONF_ON_OFF: True}}

            if preset_mode == PRESET_AWAY:
                config[CONF_ATTRS].update({CONF_DEROG_MODE: 0, CONF_DEROG_TIME: 0})
            else:
                config[CONF_ATTRS].update({CONF_DEROG_MODE: 0, CONF_DEROG_TIME: 0})
            await self._handle_action(config)


class Bloomv1Thermostat(HeatzyThermostat):
    """Bloom."""

    @property
    def native_current_temperature(self) -> float | None:
        """Return current temperature."""
        return self._attr_float(self.entity_description.attr_cur_temp)

    @property
    def native_target_temperature_high(self) -> float | None:
        """Return comfort temperature."""
        return self._attr_float(self.entity_description.attr_temp_high)

    @property
    def native_target_temperature_low(self) -> float | None:
        """Return echo temperature."""
        return self._attr_float(self.entity_description.attr_temp_low)

    @property
    def native_target_temperature(self) -> float | None:
        """Return target temperature for mode."""
        # Target temp is set to value according to the current [preset] mode
        if self.hvac_mode == HVACMode.OFF:
            return None
        if self.preset_mode == PRESET_ECO:
            return self.native_target_temperature_low
        if self.preset_mode == PRESET_COMFORT:
            return self.native_target_temperature_high
        if self.preset_mode == PRESET_AWAY:
            return FROST_TEMP
        return None

    async def async_set_temperature(self, **kwargs: Any) -> None:
        """Set new target temperature."""
        if (temp_eco := kwargs.get(ATTR_TARGET_TEMP_LOW)) and (
            temp_cft := kwargs.get(ATTR_TARGET_TEMP_HIGH)
        ):
            config = {
                CONF_ATTRS: {CONF_CFT_TEMP: int(temp_cft), CONF_ECO_TEMP: int(temp_eco)}
            }
            await self._handle_action(config)


class HeatzyPiloteProV1(HeatzyThermostat):
    """Heatzy Pilote Pro."""

    @property
    def current_humidity(self) -> float | None:
        """Return current humidity."""
        return self._attr_float(CONF_HUMIDITY)

    @property
    def native_current_temperature(self) -> float:
        """Return current temperature."""
        return float(self._attrs.get(self.entity_description.attr_cur_temp, 0)) / 10

    @property
    def native_target_temperature_high(self) -> float:
        """Return comfort temperature."""
        return float(self._attrs.get(self.entity_description.attr_temp_high, 0)) / 10

    @property
    def native_target_temperature_low(self) -> float:
        """Return echo temperature."""
        return float(self._attrs.get(self.entity_description.attr_temp_low, 0)) / 10

    @property
    def native_target_temperature(self) -> float | None:
        """Return target temperature for mode."""
        if self.hvac_mode == HVACMode.OFF:
            return None
        if self.preset_mode == PRESET_ECO:
            return self.native_target_temperature_low
        if self.preset_mode == PRESET_COMFORT:
            return self.native_target_temperature_high
        if self.preset_mode == PRESET_AWAY:
            return FROST_TEMP
        return None

    @property
    def hvac_action(self) -> HVACAction:
        """Return hvac action ie. heating, off mode."""
        if self.hvac_mode == HVACMode.OFF:
            return HVACAction.OFF
        # cur_signal is the order actually sent on the pilot wire: the Pilote Pro
        # regulates with hysteresis by toggling the heater between a heating
        # order (cft, cft1, cft2, ...) and a non-heating one (fro / stop).
        if cur_signal := self._attrs.get(CONF_CUR_SIGNAL):
            if cur_signal in PILOTE_PRO_IDLE_SIGNALS:
                return HVACAction.OFF
            return HVACAction.HEATING
        if self._attrs.get(CONF_HEATING_STATE) == 1:
            return HVACAction.OFF
        if self.native_target_temperature and (
            self.native_current_temperature > self.native_target_temperature
        ):
            return HVACAction.OFF
        return HVACAction.HEATING

    @property
    def hvac_mode(self) -> HVACMode:
        """Return hvac mode ie. heat, auto, off."""
        if self._attrs.get(CONF_TIMER_SWITCH) == 1:
            return HVACMode.AUTO
        if self._attrs.get(CONF_DEROG_MODE) in (1, 3):
            return HVACMode.AUTO
        if (
            self._attrs.get(self.entity_description.attr_stop)
            == self.entity_description.value_stop
        ):
            return HVACMode.OFF

        return HVACMode.HEAT

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return device state attributes."""
        return {
            "current_mode": self._attrs.get(self.entity_description.attr_preset),
            "current_signal": self._attrs.get(CONF_CUR_SIGNAL),
        }

    async def async_set_temperature(self, **kwargs: Any) -> None:
        """Set new target temperature."""
        if (temp_eco := kwargs.get(ATTR_TARGET_TEMP_LOW)) and (
            temp_cft := kwargs.get(ATTR_TARGET_TEMP_HIGH)
        ):
            config = {
                CONF_ATTRS: {
                    # Setpoints are in tenths of a degree: keep the 0.5 °C step.
                    CONF_CFT_TEMP: round(temp_cft * 10),
                    CONF_ECO_TEMP: round(temp_eco * 10),
                }
            }
            await self._handle_action(config)
