"""Number platform (timers) for Panasonic Local AC (TaiSEIA 101)."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, SVC_TIMER_OFF, SVC_TIMER_ON
from .coordinator import PanasonicLocalCoordinator


@dataclass(frozen=True)
class TimerSpec:
    key: str
    name: str
    service: int
    icon: str


TIMER_SPECS: tuple[TimerSpec, ...] = (
    TimerSpec("timer_on", "定時開機", SVC_TIMER_ON, "mdi:timer-play-outline"),
    TimerSpec("timer_off", "定時關機", SVC_TIMER_OFF, "mdi:timer-off-outline"),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: PanasonicLocalCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        PanasonicLocalTimerNumber(coordinator, spec) for spec in TIMER_SPECS
    )


class PanasonicLocalTimerNumber(
    CoordinatorEntity[PanasonicLocalCoordinator], NumberEntity
):
    """Countdown timer entity (0-1440 minutes, 0 cancels timer)."""

    _attr_has_entity_name = True
    _attr_mode = NumberMode.BOX
    _attr_native_min_value = 0.0
    _attr_native_max_value = 1440.0
    _attr_native_step = 1.0
    _attr_native_unit_of_measurement = UnitOfTime.MINUTES
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(
        self, coordinator: PanasonicLocalCoordinator, spec: TimerSpec
    ) -> None:
        super().__init__(coordinator)
        self._spec = spec
        self._attr_name = spec.name
        self._attr_icon = spec.icon
        self._attr_unique_id = f"{coordinator.metadata.unique_id}_{spec.key}"
        self._attr_device_info = coordinator.device_info

    @property
    def native_value(self) -> float | None:
        states = self.coordinator.data or {}
        raw = states.get(self._spec.service)
        if raw is None or raw == 0xFFFF:
            return 0.0
        return float(max(0, min(1440, raw)))

    async def async_set_native_value(self, value: float) -> None:
        minutes = max(0, min(1440, int(round(value))))
        await self.coordinator.async_set_service(self._spec.service, minutes)
