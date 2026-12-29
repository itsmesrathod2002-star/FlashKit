"""Sahara protocol: upload a Firehose programmer to a Qualcomm device in EDL.

A Python port of the image-transfer path of qdl's ``src/sahara.c`` (see
THIRD_PARTY_NOTICES.md). Sahara is the small binary handshake the BootROM/PBL
speaks before any flashing: it HELLOs, then repeatedly asks the host to READ a
range of an image, and the host streams the signed programmer (.mbn/.elf) back.
Once the device reports END_OF_IMAGE and acknowledges DONE, the programmer is
running and the Firehose protocol takes over.

This port handles the common single-programmer upload. Memory-debug/ramdump and
command-mode info reads from qdl are intentionally left out.

All packets are little-endian. Field layouts and lengths are taken from
sahara.c; the length field always equals the whole packet size.
"""
import logging
import struct

# Command ids (host <-> device).
HELLO = 0x01
HELLO_RESP = 0x02
READ_DATA = 0x03
END_OF_IMAGE = 0x04
DONE = 0x05
DONE_RESP = 0x06
RESET = 0x07
RESET_RESP = 0x08
READ_DATA64 = 0x12

# Packet lengths (whole packet, header included).
HELLO_LENGTH = 0x30
READ_DATA_LENGTH = 0x14
READ_DATA64_LENGTH = 0x20
END_OF_IMAGE_LENGTH = 0x10
DONE_LENGTH = 0x08
DONE_RESP_LENGTH = 0x0C

SAHARA_VERSION = 2
SAHARA_SUCCESS = 0

# Operating modes the device announces in HELLO.
MODE_IMAGE_TX_PENDING = 0x0
MODE_IMAGE_TX_COMPLETE = 0x1
MODE_MEMORY_DEBUG = 0x2
MODE_COMMAND = 0x3

# DONE_RESP image-transfer status.
TX_PENDING = 0
TX_COMPLETE = 1

_MODE_NAMES = {
    MODE_IMAGE_TX_PENDING: "image transfer pending",
    MODE_IMAGE_TX_COMPLETE: "image transfer complete",
    MODE_MEMORY_DEBUG: "memory debug",
    MODE_COMMAND: "command",
}

# A single bulk read is enough for any command packet; the largest is 0x30.
_READ_SIZE = 0x1000


class SaharaError(Exception):
    """A Sahara exchange failed or the device reported an error."""


class Sahara:
    """Drive the Sahara handshake over an :class:`~flashkit.qualcomm.usb.EdlUsb`
    (anything with ``read(length)`` and ``write(data)``)."""

    def __init__(self, usb, loglevel=logging.INFO):
        self.usb = usb
        self.log = logging.getLogger("flashkit.qualcomm.sahara")
        self.log.setLevel(loglevel)
        # Set by :meth:`upload` when the device was already past Sahara.
        self.already_running = False

    # -- packet builders -------------------------------------------------
    @staticmethod
    def _hello_resp(version, mode):
        # cmd, length, version, compatible, status, mode, reserved[6] = 12 u32
        return struct.pack("<12I", HELLO_RESP, HELLO_LENGTH, version, 1,
                           SAHARA_SUCCESS, mode, 0, 0, 0, 0, 0, 0)

    @staticmethod
    def _done():
        return struct.pack("<2I", DONE, DONE_LENGTH)

    # -- main flow -------------------------------------------------------
    def upload(self, programmer: bytes, mode: int = MODE_IMAGE_TX_PENDING) -> bool:
        """Stream ``programmer`` (the signed Firehose loader bytes) to the device.

        Returns True once the device acknowledges the transfer, or when the
        device is already running a Firehose programmer (``already_running`` is
        then set). Raises :class:`SaharaError` on a protocol failure.
        """
        self.already_running = False
        first = True
        while True:
            data = bytes(self.usb.read(_READ_SIZE))

            if first:
                # No HELLO (timeout) or an XML reply both mean a Firehose
                # programmer is already running - nothing to upload.
                if not data or data[:5] == b"<?xml":
                    self.already_running = True
                    return True
            if not data:
                raise SaharaError("no response from device during Sahara")
            first = False

            if len(data) < 8:
                raise SaharaError("short Sahara packet (%d bytes)" % len(data))
            cmd, length = struct.unpack_from("<2I", data)
            if length != len(data):
                raise SaharaError(
                    "Sahara length %d does not match %d bytes received" % (length, len(data)))

            if cmd == HELLO:
                self._handle_hello(data, mode)
            elif cmd == READ_DATA:
                self._handle_read(data, programmer, wide=False)
            elif cmd == READ_DATA64:
                self._handle_read(data, programmer, wide=True)
            elif cmd == END_OF_IMAGE:
                self._handle_eoi(data)
            elif cmd == DONE_RESP:
                return self._handle_done_resp(data)
            else:
                # Unsolicited/unsupported (e.g. memory debug); ignore and wait.
                self.log.debug("ignoring Sahara cmd 0x%x", cmd)

    # -- handlers --------------------------------------------------------
    def _handle_hello(self, data: bytes, expected_mode: int):
        if len(data) != HELLO_LENGTH:
            raise SaharaError("unexpected HELLO length %d" % len(data))
        version, _compatible, _max_len, dev_mode = struct.unpack_from("<4I", data, 8)
        self.log.debug("HELLO version=%d mode=%d", version, dev_mode)
        if dev_mode != expected_mode:
            raise SaharaError(
                "device is in %s mode, not %s" % (
                    _MODE_NAMES.get(dev_mode, hex(dev_mode)),
                    _MODE_NAMES.get(expected_mode, hex(expected_mode))))
        self.usb.write(self._hello_resp(SAHARA_VERSION, expected_mode))

    def _handle_read(self, data: bytes, programmer: bytes, wide: bool):
        if wide:
            if len(data) != READ_DATA64_LENGTH:
                raise SaharaError("unexpected READ_DATA64 length %d" % len(data))
            _image, offset, length = struct.unpack_from("<3Q", data, 8)
        else:
            if len(data) != READ_DATA_LENGTH:
                raise SaharaError("unexpected READ_DATA length %d" % len(data))
            _image, offset, length = struct.unpack_from("<3I", data, 8)

        size = len(programmer)
        if offset > size or length > size - offset:
            raise SaharaError(
                "device requested bytes [%d:%d] outside the %d-byte programmer"
                % (offset, offset + length, size))
        self.usb.write(programmer[offset:offset + length])

    def _handle_eoi(self, data: bytes):
        if len(data) != END_OF_IMAGE_LENGTH:
            raise SaharaError("unexpected END_OF_IMAGE length %d" % len(data))
        _image, status = struct.unpack_from("<2I", data, 8)
        if status != SAHARA_SUCCESS:
            raise SaharaError("device reported end-of-image error 0x%x" % status)
        self.usb.write(self._done())

    def _handle_done_resp(self, data: bytes) -> bool:
        if len(data) != DONE_RESP_LENGTH:
            raise SaharaError("unexpected DONE_RESP length %d" % len(data))
        (status,) = struct.unpack_from("<I", data, 8)
        self.log.debug("DONE_RESP status=%d", status)
        # With a single programmer, DONE_RESP ends the transfer: the loader is
        # now executing regardless of the pending/complete status value.
        return True
