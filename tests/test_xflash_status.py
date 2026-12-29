import struct
import unittest
from unittest.mock import MagicMock

from flashkit.Library.DA.xflash.xflash_lib import DAXFlash


def _make_xflash(reads):
    xf = object.__new__(DAXFlash)
    xf.usbread = MagicMock(side_effect=reads)
    xf.error = MagicMock()
    return xf


class XFlashStatusTest(unittest.TestCase):
    def test_returns_minus_one_on_empty_header(self):
        xf = _make_xflash([b""])

        self.assertEqual(xf.status(), -1)
        xf.error.assert_called_once_with("Status header error: Too few data (0/12)")

    def test_returns_minus_one_on_short_header(self):
        xf = _make_xflash([b"\xef\xee\xee\xfe"])

        self.assertEqual(xf.status(), -1)
        xf.error.assert_called_once_with("Status header error: Too few data (4/12)")

    def test_returns_minus_one_on_none_header(self):
        xf = _make_xflash([None])

        self.assertEqual(xf.status(), -1)
        xf.error.assert_called_once_with("Status header error: Too few data (0/12)")

    def test_valid_status_zero(self):
        hdr = struct.pack("<III", 0xFEEEEEEF, 0, 4)
        body = struct.pack("<I", 0)
        xf = _make_xflash([hdr, body])

        self.assertEqual(xf.status(), 0)
        xf.error.assert_not_called()

    def test_readflash_handles_short_final_ack(self):
        xf = _make_xflash([b""])
        xf.daconfig = MagicMock()
        xf.daconfig.storage.get_storage.return_value = (1, 1, 0)
        xf.mtk = MagicMock()
        xf.mtk.config.guiprogress = None
        xf.mtk.port.cdc.get_read_packetsize.return_value = 512
        xf.get_packet_length = MagicMock(return_value=None)
        xf.cmd_read_data = MagicMock(return_value=False)

        result = xf.readflash(0, 0, "", parttype="user", display=False)

        self.assertEqual(result, b"")
        xf.error.assert_called_once_with("Timeout or short read on final ack header (0/12)")


if __name__ == "__main__":
    unittest.main()
