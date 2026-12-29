"""Auto-detect the connected chipset family by scanning USB vendor ids.

This is the "auto-detect by VID" entry step: enumerate what's on the bus and ask
:func:`~flashkit.chipset.registry.identify` which family each device belongs to.
The first recognised device wins.
"""
import logging

from flashkit.chipset.registry import identify

log = logging.getLogger("flashkit.chipset.detect")


def _default_finder():
    import usb.core
    return usb.core.find(find_all=True)


def detect_family(finder=None):
    """Return the family (``"mediatek"`` / ``"qualcomm"``) of the first
    recognised USB device, or ``None`` if none is connected.

    ``finder`` is a no-arg callable returning an iterable of objects with an
    ``idVendor`` attribute; it defaults to a live ``usb.core`` scan and exists
    so tests can inject fake devices.
    """
    finder = finder or _default_finder
    try:
        devices = finder() or []
    except Exception as err:  # a missing libusb backend, etc.
        log.debug("USB scan failed: %s", err)
        return None
    for dev in devices:
        family = identify(getattr(dev, "idVendor", None))
        if family:
            log.debug("detected %s device (VID 0x%04x)", family, dev.idVendor)
            return family
    return None
