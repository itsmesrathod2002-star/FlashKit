"""Identify which chipset family a connected USB device belongs to.

Matching is by USB vendor id, which is enough to tell the families apart:
MediaTek BootROM/preloader devices versus Qualcomm EDL devices. The product id
is intentionally not used for Qualcomm (new ids keep appearing).
"""
from typing import Optional

from flashkit.config.usb_ids import default_ids, serial_adapter_vids

MEDIATEK = "mediatek"
QUALCOMM = "qualcomm"

# Qualcomm Emergency Download (EDL / Sahara+Firehose). 0x9008 is the common
# Firehose product id and 0x900e a crash-dump id, but the vendor id alone is the
# reliable match.
QUALCOMM_VID = 0x05C6

# MediaTek vendor ids come from the autodetect table (0x0E8D plus a few OEM
# rebrands). That table also lists USB-UART bridge chips, which are never a
# phone, so they are excluded here.
MEDIATEK_VIDS = frozenset(default_ids) - serial_adapter_vids


def identify(vid: int) -> Optional[str]:
    """Return the chipset family (:data:`MEDIATEK` / :data:`QUALCOMM`) for a USB
    vendor id, or ``None`` if it isn't a device FlashKit flashes."""
    if vid == QUALCOMM_VID:
        return QUALCOMM
    if vid in MEDIATEK_VIDS:
        return MEDIATEK
    return None
