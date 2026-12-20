"""Pure-local async TaiSEIA 101 over UPnP SOAP client for Panasonic Taiwan AC."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
import re
import xml.etree.ElementTree as ET

from .const import (
    DEFAULT_PORT,
    REG_ALL_STATES,
    SVC_MOLD,
    SVC_MOLD_ALT,
    TYPE_AC,
    TYPE_REGISTER,
)

SOAP_NS = "urn:schemas-upnp-org:service:SwitchPower:1"
_RET_RE = re.compile(r"<RetSaanetValue>\s*([0-9A-Fa-f]*)\s*</RetSaanetValue>")
_SW_VER_RE = re.compile(r"SW_VER\s*([0-9.]+)")
_MAC_RE = re.compile(r"^[0-9A-Fa-f]{12}$")
_CL_RE = re.compile(rb"Content-Length:\s*(\d+)", re.IGNORECASE)


class TaiSeiaError(Exception):
    """Base error for TaiSEIA local transport."""


class TaiSeiaCommandError(TaiSeiaError):
    """Command rejected or invalid checksum."""


@dataclass
class DeviceMetadata:
    """Static metadata parsed from /device.xml."""

    host: str
    port: int = DEFAULT_PORT
    friendly_name: str = ""
    manufacturer: str = "Panasonic Taiwan"
    model_name: str = ""
    model_number: str = ""
    sw_version: str = ""
    udn: str = ""
    mac: str = ""

    @property
    def unique_id(self) -> str:
        if self.mac:
            return self.mac.lower()
        if self.udn:
            return self.udn.lower()
        return f"{self.host}:{self.port}"


def xor_checksum(data: bytes) -> int:
    ck = 0
    for b in data:
        ck ^= b
    return ck


def make_pdu(type_id: int, service: int, data: int = 0xFFFF, write: bool = False) -> bytes:
    sid = (0x80 | (service & 0x7F)) if write else (service & 0x7F)
    body = bytes([6, type_id & 0xFF, sid, (data >> 8) & 0xFF, data & 0xFF])
    return body + bytes([xor_checksum(body)])


def parse_all_states(resp: bytes) -> dict[int, int]:
    """Parse REG_ALL_STATES response: [len][0x00][0x08] (sid, hi, lo)* [ck]."""
    states: dict[int, int] = {}
    if len(resp) < 4:
        return states
    body = resp[3:-1]
    for i in range(0, len(body) - 2, 3):
        states[body[i]] = (body[i + 1] << 8) | body[i + 2]
    return states


def to_signed16(val: int) -> int:
    return val - 0x10000 if val >= 0x8000 else val


def _strip_ns(tag: str) -> str:
    return tag.split("}", 1)[1] if "}" in tag else tag


def parse_device_xml(xml_text: str, host: str, port: int) -> DeviceMetadata:
    start = xml_text.find("<")
    if start > 0:
        xml_text = xml_text[start:]
    root = ET.fromstring(xml_text.strip())
    fields: dict[str, str] = {}
    for elem in root.iter():
        tag = _strip_ns(elem.tag)
        if tag in (
            "friendlyName",
            "manufacturer",
            "modelName",
            "modelNumber",
            "modelDescription",
            "UDN",
        ):
            fields[tag] = (elem.text or "").strip()

    udn = fields.get("UDN", "")
    mac = ""
    if "-" in udn:
        tail = udn.rsplit("-", 1)[-1]
        if _MAC_RE.fullmatch(tail):
            mac = tail.upper()

    sw = ""
    m = _SW_VER_RE.search(fields.get("modelDescription", ""))
    if m:
        sw = m.group(1)

    return DeviceMetadata(
        host=host,
        port=port,
        friendly_name=fields.get("friendlyName", ""),
        manufacturer=fields.get("manufacturer", "Panasonic Taiwan"),
        model_name=fields.get("modelName", ""),
        model_number=fields.get("modelNumber", ""),
        sw_version=sw,
        udn=udn,
        mac=mac,
    )


class PanasonicLocalClient:
    """Async TCP HTTP/1.1 + TaiSEIA 101 SOAP client (serialized per device)."""

    def __init__(self, host: str, port: int = DEFAULT_PORT, timeout: float = 5.0) -> None:
        self.host = host
        self.port = port
        self.timeout = timeout
        self._lock = asyncio.Lock()

    async def _http_exchange(
        self, raw_request: bytes, end_marker: bytes | None = None
    ) -> str:
        reader, writer = await asyncio.wait_for(
            asyncio.open_connection(self.host, self.port),
            timeout=self.timeout,
        )
        try:
            writer.write(raw_request)
            await asyncio.wait_for(writer.drain(), timeout=self.timeout)
            buf = bytearray()
            header_end = -1
            sep_len = 4
            content_length = -1
            while True:
                try:
                    chunk = await asyncio.wait_for(reader.read(4096), timeout=self.timeout)
                except asyncio.TimeoutError:
                    if buf:
                        break
                    raise
                if not chunk:
                    break
                buf.extend(chunk)
                if header_end < 0:
                    idx_crlf = buf.find(b"\r\n\r\n")
                    idx_lf = buf.find(b"\n\n")
                    if idx_crlf >= 0 and (idx_lf < 0 or idx_crlf < idx_lf):
                        header_end = idx_crlf
                        sep_len = 4
                    elif idx_lf >= 0:
                        header_end = idx_lf
                        sep_len = 2
                    if header_end >= 0:
                        m = _CL_RE.search(bytes(buf[:header_end]))
                        if m:
                            content_length = int(m.group(1))
                if header_end >= 0 and content_length >= 0:
                    if len(buf) >= header_end + sep_len + content_length:
                        break
                if end_marker is not None and end_marker in buf:
                    break
            body = bytes(buf[header_end + sep_len :]) if header_end >= 0 else bytes(buf)
            return body.decode("utf-8", errors="replace")
        finally:
            writer.close()
            try:
                await writer.wait_closed()
            except Exception:  # noqa: BLE001
                pass

    async def async_get_device_info(self) -> DeviceMetadata:
        req = (
            f"GET /device.xml HTTP/1.1\r\n"
            f"Host: {self.host}:{self.port}\r\n"
            f"Connection: close\r\n\r\n"
        ).encode("ascii")
        async with self._lock:
            xml_text = await self._http_exchange(req, end_marker=b"</root>")
        if "<device" not in xml_text.lower():
            raise TaiSeiaError("Invalid /device.xml response")
        return parse_device_xml(xml_text, self.host, self.port)

    async def async_send_saanet(self, pdu: bytes) -> bytes:
        hex_pdu = pdu.hex().upper()
        soap = (
            '<?xml version="1.0"?>'
            '<s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/" '
            's:encodingStyle="http://schemas.xmlsoap.org/soap/encoding/">'
            "<s:Body>"
            f'<u:SetSaanet xmlns:u="{SOAP_NS}">'
            f"<NewSaanetValue>{hex_pdu}</NewSaanetValue>"
            "</u:SetSaanet></s:Body></s:Envelope>"
        )
        soap_bytes = soap.encode("utf-8")
        req = (
            f"POST /SmartHome/Control HTTP/1.1\r\n"
            f"Host: {self.host}:{self.port}\r\n"
            f'Content-Type: text/xml; charset="utf-8"\r\n'
            f'SOAPACTION: "{SOAP_NS}#SetSaanet"\r\n'
            f"Content-Length: {len(soap_bytes)}\r\n"
            f"Connection: close\r\n\r\n"
        ).encode("ascii") + soap_bytes

        last_err: Exception | None = None
        for attempt in range(2):
            try:
                async with self._lock:
                    resp_text = await self._http_exchange(
                        req, end_marker=b"</RetSaanetValue>"
                    )
                m = _RET_RE.search(resp_text)
                if not m:
                    raise TaiSeiaCommandError(f"Missing RetSaanetValue: {resp_text[:120]}")
                ret_hex = m.group(1).upper()
                if ret_hex == "FFFFFFFFFFFF":
                    raise TaiSeiaCommandError(f"Command rejected: {hex_pdu}")
                raw = bytes.fromhex(ret_hex)
                if len(raw) < 4 or raw[0] != len(raw) or xor_checksum(raw[:-1]) != raw[-1]:
                    raise TaiSeiaCommandError(f"Invalid TaiSEIA frame: {ret_hex}")
                return raw
            except TaiSeiaCommandError:
                raise
            except (OSError, asyncio.TimeoutError) as err:
                last_err = err
                if attempt == 0:
                    await asyncio.sleep(0.2)
        raise TaiSeiaError(f"Connection failed ({self.host}:{self.port}): {last_err}") from last_err

    async def async_read_all_states(self) -> dict[int, int]:
        resp = await self.async_send_saanet(make_pdu(TYPE_REGISTER, REG_ALL_STATES, 0xFFFF, write=False))
        return parse_all_states(resp)

    async def async_write_service(self, service_id: int, value: int) -> bytes:
        return await self.async_send_saanet(make_pdu(TYPE_AC, service_id, value & 0xFFFF, write=True))

    async def async_write_mold(self, enabled: bool) -> bytes:
        val = 1 if enabled else 0
        try:
            return await self.async_write_service(SVC_MOLD, val)
        except TaiSeiaCommandError:
            return await self.async_write_service(SVC_MOLD_ALT, val)
