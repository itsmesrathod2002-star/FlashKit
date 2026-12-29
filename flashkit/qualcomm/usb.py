"""USB transport for Qualcomm EDL, built on FlashKit's shared UsbClass.

Ported in spirit from qdl's ``src/usb.c`` (see THIRD_PARTY_NOTICES.md): the EDL
service is a vendor-specific interface (class and subclass ``0xff``) that exposes
one bulk IN/OUT endpoint pair. qdl matches any product id under vendor
``0x05c6``; we list the common ones and let UsbClass pick the 0xff interface.

This module only moves bytes. The Sahara and Firehose protocols (later phases)
are layered on top of :class:`EdlUsb`.
"""
import logging

from flashkit.Library.Connection.usblib import UsbClass
from flashkit.chipset.registry import QUALCOMM_VID

# Common EDL product ids: 0x9008 runs Firehose, 0x900e exposes a crash dump.
# The vendor id is the reliable signal, so more ids can be added here without
# touching the protocol code.
EDL_PIDS = (0x9008, 0x900E)

# The EDL/Sahara service is a vendor-specific USB interface.
EDL_INTERFACE_CLASS = 0xFF


def edl_portconfig():
    """UsbClass port config for EDL: vendor 0x05c6, each known product id with
    auto interface selection (-1, resolved by interface class)."""
    return {QUALCOMM_VID: {pid: -1 for pid in EDL_PIDS}}


class EdlUsb:
    """A bulk USB pipe to a Qualcomm device in EDL mode.

    Wraps the shared :class:`UsbClass` so Sahara/Firehose can stay transport
    agnostic. Pass an already-built ``cdc`` to inject a fake in tests.
    """

    def __init__(self, loglevel=logging.INFO, cdc=None):
        self.cdc = cdc if cdc is not None else UsbClass(
            loglevel=loglevel, portconfig=edl_portconfig(), devclass=EDL_INTERFACE_CLASS)
        self.connected = False

    def connect(self) -> bool:
        """Open the device and claim its EDL interface. False if not found."""
        self.connected = bool(self.cdc.connect())
        return self.connected

    def read(self, length=None, timeout=100) -> bytes:
        return self.cdc.usbread(length, timeout)

    def write(self, data, timeout=None) -> int:
        return self.cdc.usbwrite(data)

    @property
    def max_packet_size(self) -> int:
        """Bulk IN max packet size; the unit Sahara/Firehose read in."""
        return self.cdc.EP_IN.wMaxPacketSize

    def is_present(self) -> bool:
        """Whether the EDL device is still on the bus (for the presence monitor)."""
        try:
            return self.cdc.is_present()
        except Exception:
            return False

    def close(self):
        self.cdc.close()
        self.connected = False
