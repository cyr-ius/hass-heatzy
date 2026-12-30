"""Number platform."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Final

from homeassistant.components.climate import PRESET_BOOST
from homeassistant.components.number import (
    NumberDeviceClass,
    NumberEntity,
    NumberEntityDescription,
    RestoreNumber,
)
from homeassistant.const import (
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
    EntityCategory,
    UnitOfTemperature,
    UnitOfTime,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import HeatzyConfigEntry
from .const import (
    ALL,
    CALIBRATION_PRODUCTS,
    CALIBRATION_TENTHS_PRODUCTS,
    CONF_ATTRS,
    CONF_COM_TEMP,
    CONF_PRODUCT_KEY,
    PRESET_VACATION,
)
from .coordinator import HeatzyDataUpdateCoordinator
from .entity import HeatzyEntity, async_setup_device_entities

# Data comes from the coordinator; actions are not limited.
PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class HeatzyNumberEntityDescription(NumberEntityDescription):
    """Represents an Flow Sensor."""

    attr: str
    products: list[str]
    cls: Callable[..., Any] = lambda *args: HeatzyNumber(*args)
    # Calibration only: raw com_temp value meaning "no correction", and raw
    # units per degree Celsius.
    calibration_center: int = 5
    calibration_scale: int = 1


NUMBER_TYPES: Final[tuple[HeatzyNumberEntityDescription, ...]] = (
    HeatzyNumberEntityDescription(
        key="vacation",
        translation_key="vacation",
        products=ALL,
        device_class=NumberDeviceClass.DURATION,
        native_step=1,
        native_unit_of_measurement=UnitOfTime.DAYS,
        native_min_value=1,
        native_max_value=255,
        attr=PRESET_VACATION,
    ),
    HeatzyNumberEntityDescription(
        key="boost",
        products=ALL,
        translation_key="boost",
        device_class=NumberDeviceClass.DURATION,
        native_step=1,
        native_unit_of_measurement=UnitOfTime.MINUTES,
        native_min_value=1,
        native_max_value=255,
        attr=PRESET_BOOST,
    ),
    HeatzyNumberEntityDescription(
        key="calibration",
        translation_key="calibration",
        products=CALIBRATION_PRODUCTS,
        entity_category=EntityCategory.CONFIG,
        # No TEMPERATURE device class: this is an offset (delta), not an
        # absolute temperature, so HA must not convert it to °F.
        native_step=1,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        native_min_value=-5,
        native_max_value=5,
        attr=CONF_COM_TEMP,
        cls=lambda *args: HeatzyCalibrationNumber(*args),
    ),
    HeatzyNumberEntityDescription(
        key="calibration",
        translation_key="calibration",
        products=CALIBRATION_TENTHS_PRODUCTS,
        entity_category=EntityCategory.CONFIG,
        native_step=0.1,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        native_min_value=-5,
        native_max_value=5,
        attr=CONF_COM_TEMP,
        cls=lambda *args: HeatzyCalibrationNumber(*args),
        calibration_center=50,
        calibration_scale=10,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: HeatzyConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the number entities of each module."""

    def build(
        coordinator: HeatzyDataUpdateCoordinator, did: str, device: dict[str, Any]
    ) -> list[NumberEntity]:
        product_key = device.get(CONF_PRODUCT_KEY)
        return [
            description.cls(coordinator, description, did)
            for description in NUMBER_TYPES
            if product_key in description.products
        ]

    async_setup_device_entities(entry, async_add_entities, build)


class HeatzyNumber(HeatzyEntity, RestoreNumber):
    """Number entity."""

    entity_description: HeatzyNumberEntityDescription

    def __init__(
        self,
        coordinator: HeatzyDataUpdateCoordinator,
        description: HeatzyNumberEntityDescription,
        did: str,
    ) -> None:
        """Initialize."""
        super().__init__(coordinator, description, did)
        self._resolve_state: float | None = 1

    @property
    def native_value(self) -> float | None:
        """Return the value reported by the sensor."""
        return self._resolve_state

    async def async_added_to_hass(self) -> None:
        """Restore last state."""
        if (
            last_state := await self.async_get_last_state()
        ) and last_state.state not in {STATE_UNKNOWN, STATE_UNAVAILABLE}:
            last_number_data = await self.async_get_last_number_data()
            if last_number_data:
                self._resolve_state = last_number_data.native_value

    async def async_set_native_value(self, value: float) -> None:
        """Set new value."""
        self._device[self.entity_description.attr] = value
        self._resolve_state = value
        self.async_write_ha_state()


class HeatzyCalibrationNumber(HeatzyEntity, NumberEntity):
    """Sensor temperature calibration offset (com_temp), pushed to the device.

    Glow family: com_temp is an int 0..10 in whole degrees, centred at 5:
    0 = -5 C, 5 = 0 C (no correction), 10 = +5 C.
    Pilote Pro: com_temp is an int 0..100 in tenths of a degree, centred at 50.
    """

    entity_description: HeatzyNumberEntityDescription

    @property
    def native_value(self) -> float | None:
        """Return the current calibration offset in degrees Celsius."""
        raw = self._attrs.get(self.entity_description.attr)
        if raw is None:
            return None
        description = self.entity_description
        return (
            float(raw) - description.calibration_center
        ) / description.calibration_scale

    async def async_set_native_value(self, value: float) -> None:
        """Push the new calibration offset to the device."""
        description = self.entity_description
        raw = (
            round(value * description.calibration_scale)
            + description.calibration_center
        )
        await self._handle_action({CONF_ATTRS: {description.attr: raw}})
