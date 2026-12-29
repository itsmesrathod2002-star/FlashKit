"""Open the right USB transport for a detected chipset family.

This is the VID -> family -> transport routing. :func:`identify` turns a USB
vendor id into a family; this turns a family into a transport. MediaTek keeps its
existing connection stack (built inside ``Mtk``), so only Qualcomm produces a
transport here for now.
"""
import logging

from flashkit.chipset.registry import QUALCOMM, identify


def transport_for_vid(vid: int, loglevel=logging.INFO):
    """Return a transport for the device's USB vendor id, or None if the family
    has no standalone transport here (MediaTek) or the id is unknown."""
    return transport_for_family(identify(vid), loglevel)


def transport_for_family(family, loglevel=logging.INFO):
    """Return a transport for a chipset family name, or None if it has none."""
    if family == QUALCOMM:
        from flashkit.qualcomm.usb import EdlUsb
        return EdlUsb(loglevel=loglevel)
    return None
