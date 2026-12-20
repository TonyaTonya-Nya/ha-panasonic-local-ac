"""Binary sensor platform for Panasonic Local AC (TaiSEIA 101)."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, SVC_FILTER_ALERT
from .coordinator import PanasonicLocalCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: PanasonicLocalCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([PanasonicFilterAlertSensor(coordinator)])


class PanasonicFilterAlertSensor(
    CoordinatorEntity[PanasonicLocalCoordinator], BinarySensorEntity
):
    """Filter cleaning notification diagnostic sensor."""

    _attr_has_entity_name = True
    _attr_name = "濾網清洗通知"
    _attr_device_class = BinarySensorDeviceClass.PROBLEM
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:air-filter"

    def __init__(self, coordinator: PanasonicLocalCoordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.metadata.unique_id}_filter_alert"
        self._attr_device_info = coordinator.device_info

    @property
    def is_on(self) -> bool | None:
        states = self.coordinator.data or {}
        raw = states.get(SVC_FILTER_ALERT)
        if raw is None:
            return None
        return bool(raw)
