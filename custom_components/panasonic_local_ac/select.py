"""Select platform for Panasonic Local AC (TaiSEIA 101)."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import (
    DOMAIN,
    INDICATOR_OPTIONS,
    MOTION_OPTIONS,
    SVC_INDICATOR,
    SVC_MOTION,
)
from .coordinator import PanasonicLocalCoordinator


@dataclass(frozen=True)
class SelectSpec:
    key: str
    name: str
    service: int
    icon: str
    options_map: dict[int, str]
    category: EntityCategory | None = None


SELECT_SPECS: tuple[SelectSpec, ...] = (
    SelectSpec("motion", "動向感應", SVC_MOTION, "mdi:motion-sensor", MOTION_OPTIONS),
    SelectSpec(
        "indicator",
        "機體燈光",
        SVC_INDICATOR,
        "mdi:brightness-6",
        INDICATOR_OPTIONS,
        category=EntityCategory.CONFIG,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: PanasonicLocalCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        PanasonicLocalSelect(coordinator, spec) for spec in SELECT_SPECS
    )


class PanasonicLocalSelect(
    CoordinatorEntity[PanasonicLocalCoordinator], SelectEntity
):
    """Select entity backed by a TaiSEIA service register."""

    _attr_has_entity_name = True

    def __init__(
        self, coordinator: PanasonicLocalCoordinator, spec: SelectSpec
    ) -> None:
        super().__init__(coordinator)
        self._spec = spec
        self._attr_name = spec.name
        self._attr_icon = spec.icon
        self._attr_options = list(spec.options_map.values())
        self._label_to_val = {v: k for k, v in spec.options_map.items()}
        self._attr_unique_id = f"{coordinator.metadata.unique_id}_{spec.key}"
        self._attr_device_info = coordinator.device_info
        if spec.category is not None:
            self._attr_entity_category = spec.category

    @property
    def current_option(self) -> str | None:
        states = self.coordinator.data or {}
        raw = states.get(self._spec.service)
        if raw is None:
            return None
        return self._spec.options_map.get(raw)

    async def async_select_option(self, option: str) -> None:
        val = self._label_to_val.get(option)
        if val is not None:
            await self.coordinator.async_set_service(self._spec.service, val)
