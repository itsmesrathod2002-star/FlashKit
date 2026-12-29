"""Firehose protocol: flash a Qualcomm device once the programmer is running.

A Python port of the core of qdl's ``src/firehose.c`` (see THIRD_PARTY_NOTICES.md).
Firehose is an XML command protocol: the host sends
``<?xml ...?><data><cmd .../></data>`` and the programmer answers with one or
more ``<data>`` documents carrying ``<log value="..."/>`` lines and a final
``<response value="ACK|NAK" .../>``. A read or program request is ACKed with
``rawmode="true"``, after which sector data streams as raw bulk bytes.

Ported here: configure, read, program (write), erase, reset - i.e. transfer by
LUN (physical partition) and sector. Left out: VIP signing, UFS provisioning,
skip-block, patch/digest, ramdump. GPT handling is not here either: it is just a
read of the first sectors parsed by FlashKit's existing partition code.

Transport assumption: libusb/WinUSB preserves bulk-transfer boundaries, so each
read returns exactly one XML document. qdl's extra framing for stream transports
(Windows COM via QUD, virtio-console) is intentionally omitted.
"""
import logging
import xml.etree.ElementTree as ET

# Storage back-ends the configure command understands (MemoryName).
STORAGE_TYPES = ("emmc", "nand", "nvme", "spinor", "ufs", "sata")

DEFAULT_SECTOR_SIZE = 512
DEFAULT_PAYLOAD_SIZE = 1024 * 1024
_READ_SIZE = 4096


class FirehoseError(Exception):
    """A Firehose command failed, was NAKed, or returned no usable response."""


class _Response:
    __slots__ = ("ack", "rawmode", "attrs", "logs")

    def __init__(self, ack, rawmode, attrs, logs):
        self.ack = ack
        self.rawmode = rawmode
        self.attrs = attrs
        self.logs = logs


class Firehose:
    """Firehose client over an :class:`~flashkit.qualcomm.usb.EdlUsb` (anything
    with ``read(length)`` and ``write(data)``)."""

    def __init__(self, usb, loglevel=logging.INFO):
        self.usb = usb
        self.log = logging.getLogger("flashkit.qualcomm.firehose")
        self.log.setLevel(loglevel)
        self.max_payload_size = DEFAULT_PAYLOAD_SIZE
        self.sector_size = DEFAULT_SECTOR_SIZE
        self.slot = None

    # -- XML plumbing ----------------------------------------------------
    @staticmethod
    def _build(tag, attrs):
        parts = ['<?xml version="1.0" ?><data><', tag]
        for key, value in attrs.items():
            if value is None:
                continue
            parts.append(' %s="%s"' % (key, value))
        parts.append("/></data>")
        return "".join(parts).encode("ascii")

    def _send(self, tag, attrs):
        self.usb.write(self._build(tag, attrs))

    @staticmethod
    def _parse_doc(text):
        """Return (tag, attrs) of the first element inside <data>, or None."""
        start = text.find("<?xml")
        if start < 0:
            start = text.find("<data")
        if start < 0:
            return None
        end = text.find("</data>")
        envelope = text[start:end + len("</data>")] if end >= 0 else text[start:]
        try:
            root = ET.fromstring(envelope)
        except ET.ParseError:
            return None
        child = next((c for c in root), None)
        if child is None:
            return None
        return child.tag, child.attrib

    def _read_response(self):
        """Consume messages until a <response> is seen; collect <log> lines."""
        logs = []
        while True:
            data = bytes(self.usb.read(_READ_SIZE))
            if not data:
                raise FirehoseError("no response from programmer")
            parsed = self._parse_doc(data.decode("ascii", "replace"))
            if parsed is None:
                raise FirehoseError("unparseable Firehose response: %r" % data[:64])
            tag, attrs = parsed
            if tag == "log":
                logs.append(attrs.get("value", ""))
                continue
            value = attrs.get("value", "")
            return _Response(value == "ACK", attrs.get("rawmode") == "true", attrs, logs)

    def _command(self, tag, attrs):
        """Send a command and require an ACK. Returns the response."""
        self._send(tag, attrs)
        resp = self._read_response()
        if not resp.ack:
            raise FirehoseError("%s was NAKed: %s" % (tag, resp.logs or resp.attrs))
        return resp

    # -- commands --------------------------------------------------------
    def configure(self, storage="ufs", payload_size=DEFAULT_PAYLOAD_SIZE,
                  skip_storage_init=False, zlp_aware=True):
        """Negotiate storage type and payload size. Returns the max payload size
        the device accepts, which later reads/writes are chunked by."""
        if storage not in STORAGE_TYPES:
            raise FirehoseError("unknown storage type %r" % storage)
        resp = self._command("configure", {
            "MemoryName": storage,
            "MaxPayloadSizeToTargetInBytes": payload_size,
            "Verbose": 0,
            "ZlpAwareHost": 1 if zlp_aware else 0,
            "SkipStorageInit": 1 if skip_storage_init else 0,
        })
        # On ACK the device may offer a larger size it actually supports.
        size = resp.attrs.get("MaxPayloadSizeToTargetInBytesSupported") \
            or resp.attrs.get("MaxPayloadSizeToTargetInBytes")
        if size:
            self.max_payload_size = int(size)
        return self.max_payload_size

    def _geometry(self, sector_size):
        sector_size = sector_size or self.sector_size
        if not sector_size:
            raise FirehoseError("sector size is unknown; call configure first")
        return sector_size

    def read(self, lun, start_sector, num_sectors, sector_size=None, progress=None):
        """Read ``num_sectors`` from physical partition ``lun``. Returns bytes.

        ``progress`` is an optional callback invoked with the cumulative number
        of bytes read, for a progress indicator."""
        sector_size = self._geometry(sector_size)
        attrs = {
            "SECTOR_SIZE_IN_BYTES": sector_size,
            "num_partition_sectors": num_sectors,
            "physical_partition_number": lun,
            "start_sector": start_sector,
        }
        if self.slot is not None:
            attrs["slot"] = self.slot
        resp = self._command("read", attrs)
        if not resp.rawmode:
            raise FirehoseError("device did not enter rawmode for read")

        want = num_sectors * sector_size
        out = bytearray()
        while len(out) < want:
            chunk = bytes(self.usb.read(want - len(out)))
            if not chunk:
                raise FirehoseError(
                    "short read: got %d of %d bytes" % (len(out), want))
            out += chunk
            if progress:
                progress(min(len(out), want))

        tail = self._read_response()
        if not tail.ack:
            raise FirehoseError("read failed after data: %s" % (tail.logs or tail.attrs))
        return bytes(out[:want])

    def program(self, lun, start_sector, data, sector_size=None, progress=None):
        """Write ``data`` (a multiple of the sector size) to ``lun`` starting at
        ``start_sector``. Streams in max-payload chunks.

        ``progress`` is an optional callback invoked with the cumulative number
        of bytes written."""
        sector_size = self._geometry(sector_size)
        if len(data) % sector_size:
            raise FirehoseError(
                "data length %d is not a multiple of sector size %d"
                % (len(data), sector_size))
        num_sectors = len(data) // sector_size
        attrs = {
            "SECTOR_SIZE_IN_BYTES": sector_size,
            "num_partition_sectors": num_sectors,
            "physical_partition_number": lun,
            "start_sector": start_sector,
        }
        if self.slot is not None:
            attrs["slot"] = self.slot
        self._command("program", attrs)

        step = max(1, self.max_payload_size // sector_size) * sector_size
        for pos in range(0, len(data), step):
            self.usb.write(data[pos:pos + step])
            if progress:
                progress(min(pos + step, len(data)))

        resp = self._read_response()
        if not resp.ack:
            raise FirehoseError("program failed: %s" % (resp.logs or resp.attrs))
        return num_sectors

    def erase(self, lun, start_sector=None, num_sectors=0, sector_size=None):
        """Erase ``num_sectors`` at ``start_sector`` of ``lun``; with neither,
        erase the whole physical partition."""
        sector_size = self._geometry(sector_size)
        attrs = {
            "SECTOR_SIZE_IN_BYTES": sector_size,
            "physical_partition_number": lun,
        }
        if num_sectors > 0:
            attrs["num_partition_sectors"] = num_sectors
            attrs["start_sector"] = start_sector
        if self.slot is not None:
            attrs["slot"] = self.slot
        self._command("erase", attrs)
        return True

    def reset(self, delay_seconds=10):
        """Ask the device to reboot."""
        self._command("power", {"value": "reset", "DelayInSeconds": delay_seconds})
        return True
