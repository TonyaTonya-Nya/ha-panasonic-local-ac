"""Sensor platform for Panasonic Local AC (TaiSEIA 101)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    CONCENTRATION_MICROGRAMS_PER_CUBIC_METER,
    EntityCategory,
    UnitOfEnergy,
    UnitOfPower,
    UnitOfTemperature,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .client import to_signed16
from .const import (
    DOMAIN,
    SVC_ENERGY_COUNTER,
    SVC_ERROR_CODE,
    SVC_PM25,
    SVC_POWER_WATTS,
    SVC_TEMP_IN,
    SVC_TEMP_OUT,
)
from .coordinator import PanasonicLocalCoordinator


@dataclass(frozen=True)
class SensorSpec:
    key: str
    name: str
    service: int
    unit: str | None = None
    device_class: SensorDeviceClass | None = None
    state_class: SensorStateClass | None = None
    icon: str | None = None
    category: EntityCategory | None = None
    transform: Callable[[int], float | int] = lambda v: v


SENSOR_SPECS: tuple[SensorSpec, ...] = (
    SensorSpec(
        "temp_in",
        "室內溫度",
        SVC_TEMP_IN,
        unit=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        transform=to_signed16,
    ),
    SensorSpec(
        "temp_out",
        "室外溫度",
        SVC_TEMP_OUT,
        unit=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        transform=to_signed16,
    ),
    SensorSpec(
        "power_watts",
        "即時功率",
        SVC_POWER_WATTS,
        unit=UnitOfPower.WATT,
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    SensorSpec(
        "energy_total",
        "累計用電量",
        SVC_ENERGY_COUNTER,
        unit=UnitOfEnergy.KILO_WATT_HOUR,
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        transform=lambda v: round(v * 0.1, 1),
    ),
    SensorSpec(
        "pm25",
        "PM2.5",
        SVC_PM25,
        unit=CONCENTRATION_MICROGRAMS_PER_CUBIC_METER,
        device_class=SensorDeviceClass.PM25,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    SensorSpec(
        "error_code",
        "錯誤碼",
        SVC_ERROR_CODE,
        icon="mdi:alert-circle-outline",
        category=EntityCategory.DIAGNOSTIC,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: PanasonicLocalCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        PanasonicLocalSensor(coordinator, spec) for spec in SENSOR_SPECS
    )


class PanasonicLocalSensor(
    CoordinatorEntity[PanasonicLocalCoordinator], SensorEntity
):
    """Sensor entity backed by a TaiSEIA service register."""

    _attr_has_entity_name = True

    def __init__(
        self, coordinator: PanasonicLocalCoordinator, spec: SensorSpec
    ) -> None:
        super().__init__(coordinator)
        self._spec = spec
        self._attr_name = spec.name
        self._attr_native_unit_of_measurement = spec.unit
        self._attr_device_class = spec.device_class
        self._attr_state_class = spec.state_class
        if spec.icon is not None:
            self._attr_icon = spec.icon
        if spec.category is not None:
            self._attr_entity_category = spec.category
        self._attr_unique_id = f"{coordinator.metadata.unique_id}_{spec.key}"
        self._attr_device_info = coordinator.device_info

    @property
    def native_value(self) -> float | int | None:
        states = self.coordinator.data or {}
        raw = states.get(self._spec.service)
        if raw is None or raw == 0xFFFF:
            return None
        return self._spec.transform(raw)
