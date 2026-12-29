import struct
import unittest

from flashkit.qualcomm import sahara
from flashkit.qualcomm.sahara import Sahara, SaharaError


class FakeUsb:
    """A scripted EDL pipe: hands out queued read() packets, records write()s."""

    def __init__(self, reads):
        self._reads = list(reads)
        self.writes = []

    def read(self, length=None, timeout=100):
        return self._reads.pop(0) if self._reads else b""

    def write(self, data, timeout=None):
        self.writes.append(bytes(data))
        return len(data)


def hello(mode=sahara.MODE_IMAGE_TX_PENDING, version=2):
    return struct.pack("<12I", sahara.HELLO, sahara.HELLO_LENGTH, version, 1,
                       0, mode, 0, 0, 0, 0, 0, 0)


def read_data(offset, length, image=0):
    return struct.pack("<5I", sahara.READ_DATA, sahara.READ_DATA_LENGTH,
                       image, offset, length)


def read_data64(offset, length, image=0):
    return struct.pack("<2I", sahara.READ_DATA64, sahara.READ_DATA64_LENGTH) + \
        struct.pack("<3Q", image, offset, length)


def end_of_image(status=0, image=0):
    return struct.pack("<4I", sahara.END_OF_IMAGE, sahara.END_OF_IMAGE_LENGTH,
                       image, status)


def done_resp(status=sahara.TX_COMPLETE):
    return struct.pack("<3I", sahara.DONE_RESP, sahara.DONE_RESP_LENGTH, status)


class SaharaUploadTest(unittest.TestCase):
    PROG = bytes(range(256)) * 4  # 1024-byte "programmer"

    def test_full_upload_in_two_chunks(self):
        usb = FakeUsb([
            hello(),
            read_data(0, 600),
            read_data(600, 424),
            end_of_image(0),
            done_resp(sahara.TX_COMPLETE),
        ])
        self.assertTrue(Sahara(usb).upload(self.PROG))
        # HELLO_RESP, chunk1, chunk2, DONE
        self.assertEqual(len(usb.writes), 4)
        # HELLO_RESP: correct cmd, length, echoed mode.
        cmd, length = struct.unpack_from("<2I", usb.writes[0])
        self.assertEqual(cmd, sahara.HELLO_RESP)
        self.assertEqual(length, sahara.HELLO_LENGTH)
        self.assertEqual(len(usb.writes[0]), sahara.HELLO_LENGTH)
        # The streamed bytes reassemble into the programmer.
        self.assertEqual(usb.writes[1] + usb.writes[2], self.PROG)
        # DONE after a clean end-of-image.
        self.assertEqual(struct.unpack_from("<2I", usb.writes[3]),
                         (sahara.DONE, sahara.DONE_LENGTH))

    def test_read_data64(self):
        usb = FakeUsb([hello(), read_data64(0, 1024), end_of_image(0), done_resp()])
        self.assertTrue(Sahara(usb).upload(self.PROG))
        self.assertEqual(usb.writes[1], self.PROG)

    def test_end_of_image_error_raises(self):
        usb = FakeUsb([hello(), read_data(0, 1024), end_of_image(status=0x1b)])
        with self.assertRaises(SaharaError):
            Sahara(usb).upload(self.PROG)

    def test_read_past_end_raises(self):
        usb = FakeUsb([hello(), read_data(0, len(self.PROG) + 1)])
        with self.assertRaises(SaharaError):
            Sahara(usb).upload(self.PROG)

    def test_mode_mismatch_raises(self):
        usb = FakeUsb([hello(mode=sahara.MODE_MEMORY_DEBUG)])
        with self.assertRaises(SaharaError):
            Sahara(usb).upload(self.PROG)

    def test_length_mismatch_raises(self):
        bad = struct.pack("<2I", sahara.HELLO, 0x30) + b"\x00" * 4  # claims 0x30, is 12
        usb = FakeUsb([bad])
        with self.assertRaises(SaharaError):
            Sahara(usb).upload(self.PROG)

    def test_already_in_firehose_via_xml(self):
        usb = FakeUsb([b"<?xml version=\"1.0\"?><data/>"])
        s = Sahara(usb)
        self.assertTrue(s.upload(self.PROG))
        self.assertTrue(s.already_running)
        self.assertEqual(usb.writes, [])  # nothing uploaded

    def test_already_running_on_first_read_timeout(self):
        usb = FakeUsb([])  # empty first read == timeout
        s = Sahara(usb)
        self.assertTrue(s.upload(self.PROG))
        self.assertTrue(s.already_running)

    def test_timeout_mid_transfer_raises(self):
        usb = FakeUsb([hello()])  # HELLO then silence
        with self.assertRaises(SaharaError):
            Sahara(usb).upload(self.PROG)


if __name__ == "__main__":
    unittest.main()
