"""Climate platform for Panasonic Local AC (TaiSEIA 101)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.climate import (
    ClimateEntity,
    ClimateEntityFeature,
    HVACMode,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import ATTR_TEMPERATURE, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .client import to_signed16
from .const import (
    DOMAIN,
    FAN_MODES,
    MODE_AUTO,
    MODE_COMFORT_COOL,
    MODE_COOL,
    MODE_DRY,
    MODE_FAN_ONLY,
    MODE_HEAT,
    SVC_FAN,
    SVC_MODE,
    SVC_POWER,
    SVC_SLEEP,
    SVC_SWING_LR,
    SVC_SWING_UD,
    SVC_TEMP_IN,
    SVC_TEMP_SET,
    SVC_TURBO,
    SWING_LR_MODES,
    SWING_UD_MODES,
)
from .coordinator import PanasonicLocalCoordinator

PRESET_NONE = "none"
PRESET_COMFORT_COOL = "舒適冷房"
PRESET_TURBO = "急速"
PRESET_SLEEP = "舒眠"

MODE_TO_HVAC = {
    MODE_COOL: HVACMode.COOL,
    MODE_DRY: HVACMode.DRY,
    MODE_FAN_ONLY: HVACMode.FAN_ONLY,
    MODE_AUTO: HVACMode.AUTO,
    MODE_HEAT: HVACMode.HEAT,
    MODE_COMFORT_COOL: HVACMode.COOL,
}

HVAC_TO_MODE = {
    HVACMode.COOL: MODE_COOL,
    HVACMode.DRY: MODE_DRY,
    HVACMode.FAN_ONLY: MODE_FAN_ONLY,
    HVACMode.AUTO: MODE_AUTO,
    HVACMode.HEAT: MODE_HEAT,
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: PanasonicLocalCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([PanasonicLocalClimate(coordinator)])


class PanasonicLocalClimate(
    CoordinatorEntity[PanasonicLocalCoordinator], ClimateEntity
):
    """Representation of a local Panasonic TaiSEIA Air Conditioner."""

    _attr_has_entity_name = True
    _attr_name = None
    _attr_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_min_temp = 16.0
    _attr_max_temp = 30.0
    _attr_target_temp_step = 1.0
    _attr_hvac_modes = [
        HVACMode.OFF,
        HVACMode.COOL,
        HVACMode.DRY,
        HVACMode.FAN_ONLY,
        HVACMode.AUTO,
        HVACMode.HEAT,
    ]
    _attr_fan_modes = FAN_MODES
    _attr_swing_modes = SWING_UD_MODES
    _attr_swing_horizontal_modes = SWING_LR_MODES
    _attr_preset_modes = [
        PRESET_NONE,
        PRESET_COMFORT_COOL,
        PRESET_TURBO,
        PRESET_SLEEP,
    ]
    _enable_turn_on_off_backwards_compatibility = False

    def __init__(self, coordinator: PanasonicLocalCoordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.metadata.unique_id}_climate"
        self._attr_device_info = coordinator.device_info
        features = (
            ClimateEntityFeature.TARGET_TEMPERATURE
            | ClimateEntityFeature.FAN_MODE
            | ClimateEntityFeature.SWING_MODE
            | ClimateEntityFeature.PRESET_MODE
            | ClimateEntityFeature.TURN_ON
            | ClimateEntityFeature.TURN_OFF
        )
        horiz = getattr(ClimateEntityFeature, "SWING_HORIZONTAL_MODE", 0)
        self._attr_supported_features = features | horiz

    @property
    def _states(self) -> dict[int, int]:
        return self.coordinator.data or {}

    @property
    def hvac_mode(self) -> HVACMode:
        if not self._states.get(SVC_POWER, 0):
            return HVACMode.OFF
        return MODE_TO_HVAC.get(self._states.get(SVC_MODE, MODE_COOL), HVACMode.AUTO)

    @property
    def current_temperature(self) -> float | None:
        raw = self._states.get(SVC_TEMP_IN)
        if raw is None or raw == 0xFFFF:
            return None
        return float(to_signed16(raw))

    @property
    def target_temperature(self) -> float | None:
        raw = self._states.get(SVC_TEMP_SET)
        if raw is None or raw == 0xFFFF:
            return None
        return float(raw)

    @property
    def fan_mode(self) -> str | None:
        idx = self._states.get(SVC_FAN, 0)
        if 0 <= idx < len(FAN_MODES):
            return FAN_MODES[idx]
        return FAN_MODES[0]

    @property
    def swing_mode(self) -> str | None:
        idx = self._states.get(SVC_SWING_UD, 0)
        if 0 <= idx < len(SWING_UD_MODES):
            return SWING_UD_MODES[idx]
        return SWING_UD_MODES[0]

    @property
    def swing_horizontal_mode(self) -> str | None:
        idx = self._states.get(SVC_SWING_LR, 0)
        if 0 <= idx < len(SWING_LR_MODES):
            return SWING_LR_MODES[idx]
        return SWING_LR_MODES[0]

    @property
    def preset_mode(self) -> str:
        if self._states.get(SVC_TURBO, 0):
            return PRESET_TURBO
        if self._states.get(SVC_SLEEP, 0):
            return PRESET_SLEEP
        if self._states.get(SVC_MODE) == MODE_COMFORT_COOL:
            return PRESET_COMFORT_COOL
        return PRESET_NONE

    async def async_turn_on(self) -> None:
        await self.coordinator.async_set_service(SVC_POWER, 1)

    async def async_turn_off(self) -> None:
        await self.coordinator.async_set_service(SVC_POWER, 0)

    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        if hvac_mode == HVACMode.OFF:
            await self.coordinator.async_set_service(SVC_POWER, 0)
            return
        target_mode = HVAC_TO_MODE.get(hvac_mode)
        if target_mode is None:
            return
        cmds: list[tuple[int, int]] = []
        if not self._states.get(SVC_POWER, 0):
            cmds.append((SVC_POWER, 1))
        cmds.append((SVC_MODE, target_mode))
        await self.coordinator.async_set_services(cmds)

    async def async_set_temperature(self, **kwargs: Any) -> None:
        temp = kwargs.get(ATTR_TEMPERATURE)
        if temp is None:
            return
        clamped = max(16, min(30, int(round(float(temp)))))
        cmds: list[tuple[int, int]] = []
        hvac_mode = kwargs.get("hvac_mode")
        if hvac_mode is not None and hvac_mode in HVAC_TO_MODE:
            if not self._states.get(SVC_POWER, 0):
                cmds.append((SVC_POWER, 1))
            cmds.append((SVC_MODE, HVAC_TO_MODE[hvac_mode]))
        cmds.append((SVC_TEMP_SET, clamped))
        await self.coordinator.async_set_services(cmds)

    async def async_set_fan_mode(self, fan_mode: str) -> None:
        if fan_mode in FAN_MODES:
            await self.coordinator.async_set_service(SVC_FAN, FAN_MODES.index(fan_mode))

    async def async_set_swing_mode(self, swing_mode: str) -> None:
        if swing_mode in SWING_UD_MODES:
            await self.coordinator.async_set_service(
                SVC_SWING_UD, SWING_UD_MODES.index(swing_mode)
            )

    async def async_set_swing_horizontal_mode(self, swing_horizontal_mode: str) -> None:
        if swing_horizontal_mode in SWING_LR_MODES:
            await self.coordinator.async_set_service(
                SVC_SWING_LR, SWING_LR_MODES.index(swing_horizontal_mode)
            )

    async def async_set_preset_mode(self, preset_mode: str) -> None:
        if preset_mode == PRESET_COMFORT_COOL:
            cmds = []
            if not self._states.get(SVC_POWER, 0):
                cmds.append((SVC_POWER, 1))
            cmds.append((SVC_MODE, MODE_COMFORT_COOL))
            await self.coordinator.async_set_services(cmds)
        elif preset_mode == PRESET_TURBO:
            await self.coordinator.async_set_service(SVC_TURBO, 1)
        elif preset_mode == PRESET_SLEEP:
            await self.coordinator.async_set_service(SVC_SLEEP, 1)
        elif preset_mode == PRESET_NONE:
            cmds: list[tuple[int, int]] = []
            if self._states.get(SVC_TURBO, 0):
                cmds.append((SVC_TURBO, 0))
            if self._states.get(SVC_SLEEP, 0):
                cmds.append((SVC_SLEEP, 0))
            if self._states.get(SVC_MODE) == MODE_COMFORT_COOL:
                cmds.append((SVC_MODE, MODE_COOL))
            if cmds:
                await self.coordinator.async_set_services(cmds)
