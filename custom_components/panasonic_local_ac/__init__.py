"""Panasonic Local AC (TaiSEIA 101) integration."""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_NAME, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady

from .client import DeviceMetadata, PanasonicLocalClient, TaiSeiaError
from .const import (
    CONF_SCAN_INTERVAL,
    DEFAULT_NAME,
    DEFAULT_PORT,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    PLATFORMS,
)
from .coordinator import PanasonicLocalCoordinator

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Panasonic Local AC from a config entry."""
    host = entry.data[CONF_HOST]
    port = int(entry.data.get(CONF_PORT, DEFAULT_PORT))
    name = entry.data.get(CONF_NAME) or entry.title or DEFAULT_NAME
    scan_interval = int(entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL))

    client = PanasonicLocalClient(host, port)
    try:
        meta = await client.async_get_device_info()
    except (TaiSeiaError, OSError) as err:
        _LOGGER.debug("Using cached metadata for %s:%s (%s)", host, port, err)
        meta = DeviceMetadata(
            host=host,
            port=port,
            model_name=entry.data.get("model_name", ""),
            model_number=entry.data.get("model_number", ""),
            sw_version=entry.data.get("sw_version", ""),
            mac=entry.data.get("mac", ""),
            udn=entry.data.get("udn", ""),
        )

    coordinator = PanasonicLocalCoordinator(
        hass=hass,
        client=client,
        metadata=meta,
        device_name=name,
        scan_interval=scan_interval,
    )
    try:
        await coordinator.async_config_entry_first_refresh()
    except Exception as err:  # noqa: BLE001
        raise ConfigEntryNotReady(f"Unable to reach {host}:{port}: {err}") from err

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    entry.async_on_unload(entry.add_update_listener(_async_reload_entry))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def _async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data.get(DOMAIN, {}).pop(entry.entry_id, None)
    return unload_ok
