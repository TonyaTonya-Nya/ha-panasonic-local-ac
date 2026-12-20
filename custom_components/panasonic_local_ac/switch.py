"""Switch platform for Panasonic Local AC (TaiSEIA 101)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import (
    DOMAIN,
    SVC_BUZZER,
    SVC_ECONAVI,
    SVC_MOLD,
    SVC_MOLD_ALT,
    SVC_NANOE,
    SVC_SELF_CLEAN,
    SVC_SLEEP,
    SVC_TURBO,
)
from .coordinator import PanasonicLocalCoordinator


@dataclass(frozen=True)
class SwitchSpec:
    key: str
    name: str
    service: int
    icon: str
    inverted: bool = False
    is_mold: bool = False
    category: EntityCategory | None = None


SWITCH_SPECS: tuple[SwitchSpec, ...] = (
    SwitchSpec("nanoe", "nanoeX", SVC_NANOE, "mdi:atom"),
    SwitchSpec("econavi", "ECONAVI", SVC_ECONAVI, "mdi:leaf"),
    SwitchSpec("mold", "乾燥防霉", SVC_MOLD, "mdi:water-off", is_mold=True),
    SwitchSpec("self_clean", "自體淨", SVC_SELF_CLEAN, "mdi:broom"),
    SwitchSpec("turbo", "急速", SVC_TURBO, "mdi:clock-fast"),
    SwitchSpec("sleep", "舒眠", SVC_SLEEP, "mdi:sleep"),
    # 0x1E: 0 = sound enabled, 1 = muted -> inverted so ON = 操作提示音開啟
    SwitchSpec(
        "buzzer",
        "操作提示音",
        SVC_BUZZER,
        "mdi:volume-high",
        inverted=True,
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
        PanasonicLocalSwitch(coordinator, spec) for spec in SWITCH_SPECS
    )


class PanasonicLocalSwitch(
    CoordinatorEntity[PanasonicLocalCoordinator], SwitchEntity
):
    """Switch entity backed by a TaiSEIA service register."""

    _attr_has_entity_name = True

    def __init__(
        self, coordinator: PanasonicLocalCoordinator, spec: SwitchSpec
    ) -> None:
        super().__init__(coordinator)
        self._spec = spec
        self._attr_name = spec.name
        self._attr_icon = spec.icon
        self._attr_unique_id = f"{coordinator.metadata.unique_id}_{spec.key}"
        self._attr_device_info = coordinator.device_info
        if spec.category is not None:
            self._attr_entity_category = spec.category

    @property
    def is_on(self) -> bool | None:
        states = self.coordinator.data or {}
        raw = states.get(self._spec.service)
        if raw is None and self._spec.is_mold:
            raw = states.get(SVC_MOLD_ALT)
        if raw is None:
            return None
        val = bool(raw)
        return (not val) if self._spec.inverted else val

    async def async_turn_on(self, **kwargs: Any) -> None:
        if self._spec.is_mold:
            await self.coordinator.async_set_mold(True)
            return
        await self.coordinator.async_set_service(
            self._spec.service, 0 if self._spec.inverted else 1
        )

    async def async_turn_off(self, **kwargs: Any) -> None:
        if self._spec.is_mold:
            await self.coordinator.async_set_mold(False)
            return
        await self.coordinator.async_set_service(
            self._spec.service, 1 if self._spec.inverted else 0
        )
