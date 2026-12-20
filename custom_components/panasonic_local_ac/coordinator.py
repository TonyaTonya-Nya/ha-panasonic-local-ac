"""DataUpdateCoordinator for Panasonic Local AC."""

from __future__ import annotations

import asyncio
from datetime import timedelta
import logging

from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .client import DeviceMetadata, PanasonicLocalClient, TaiSeiaError
from .const import DEFAULT_SCAN_INTERVAL, DOMAIN

_LOGGER = logging.getLogger(__name__)


class PanasonicLocalCoordinator(DataUpdateCoordinator[dict[int, int]]):
    """Polls ALL_STATES from a local Panasonic TaiSEIA AC."""

    def __init__(
        self,
        hass: HomeAssistant,
        client: PanasonicLocalClient,
        metadata: DeviceMetadata,
        device_name: str,
        scan_interval: int = DEFAULT_SCAN_INTERVAL,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{metadata.unique_id}",
            update_interval=timedelta(seconds=max(10, int(scan_interval))),
        )
        self.client = client
        self.metadata = metadata
        self.device_name = device_name

    @property
    def device_info(self) -> DeviceInfo:
        info = DeviceInfo(
            identifiers={(DOMAIN, self.metadata.unique_id)},
            name=self.device_name,
            manufacturer=self.metadata.manufacturer or "Panasonic Taiwan",
            model=self.metadata.model_number or self.metadata.model_name or "TaiSEIA AC",
            sw_version=self.metadata.sw_version or None,
        )
        return info

    async def _async_update_data(self) -> dict[int, int]:
        try:
            return await self.client.async_read_all_states()
        except TaiSeiaError as err:
            raise UpdateFailed(str(err)) from err

    async def async_set_service(self, service_id: int, value: int) -> None:
        await self.client.async_write_service(service_id, value)
        await asyncio.sleep(0.25)
        await self.async_request_refresh()

    async def async_set_services(self, commands: list[tuple[int, int]]) -> None:
        for service_id, value in commands:
            await self.client.async_write_service(service_id, value)
            await asyncio.sleep(0.15)
        await asyncio.sleep(0.15)
        await self.async_request_refresh()

    async def async_set_mold(self, enabled: bool) -> None:
        await self.client.async_write_mold(enabled)
        await asyncio.sleep(0.25)
        await self.async_request_refresh()
