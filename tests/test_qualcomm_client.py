import struct
import unittest

import edl
from flashkit.chipset.detect import detect_family
from flashkit.qualcomm import sahara
from flashkit.qualcomm.client import QualcommClient, QualcommError


class FakeDev:
    def __init__(self, vid):
        self.idVendor = vid


class DetectTest(unittest.TestCase):
    def test_detects_qualcomm(self):
        self.assertEqual(detect_family(lambda: [FakeDev(0x05C6)]), "qualcomm")

    def test_detects_mediatek(self):
        self.assertEqual(detect_family(lambda: [FakeDev(0x0E8D)]), "mediatek")

    def test_first_recognised_wins_over_noise(self):
        devs = [FakeDev(0x1234), FakeDev(0x05C6)]
        self.assertEqual(detect_family(lambda: devs), "qualcomm")

    def test_nothing_connected(self):
        self.assertIsNone(detect_family(lambda: []))

    def test_scan_failure_is_none(self):
        def boom():
            raise OSError("no libusb")
        self.assertIsNone(detect_family(boom))


class FakeUsb:
    """Records writes; returns queued reads."""

    def __init__(self):
        self._reads = []
        self.writes = []
        self.connected_called = False

    def queue(self, *items):
        self._reads.extend(items)
        return self

    def connect(self):
        self.connected_called = True
        return True

    def read(self, length=None, timeout=100):
        return self._reads.pop(0) if self._reads else b""

    def write(self, data, timeout=None):
        self.writes.append(bytes(data))
        return len(data)


def sahara_sequence(programmer_len):
    """Minimal Sahara flow: HELLO -> one READ -> EOI -> DONE_RESP."""
    return [
        struct.pack("<12I", sahara.HELLO, sahara.HELLO_LENGTH, 2, 1, 0,
                    sahara.MODE_IMAGE_TX_PENDING, 0, 0, 0, 0, 0, 0),
        struct.pack("<5I", sahara.READ_DATA, sahara.READ_DATA_LENGTH, 0, 0, programmer_len),
        struct.pack("<4I", sahara.END_OF_IMAGE, sahara.END_OF_IMAGE_LENGTH, 0, 0),
        struct.pack("<3I", sahara.DONE_RESP, sahara.DONE_RESP_LENGTH, sahara.TX_COMPLETE),
    ]


def ack(**attrs):
    extra = "".join(' %s="%s"' % (k, v) for k, v in attrs.items())
    return ('<?xml version="1.0" ?><data><response value="ACK"%s/></data>' % extra).encode()


class ClientSetupTest(unittest.TestCase):
    def test_full_setup_pipeline(self):
        programmer = bytes(2048)
        usb = FakeUsb()
        usb.queue(*sahara_sequence(len(programmer)))
        usb.queue(ack(MaxPayloadSizeToTargetInBytes="1048576"))  # configure

        client = QualcommClient(usb=usb)
        self.assertTrue(client.connect())
        self.assertTrue(usb.connected_called)
        fh = client.setup(programmer, storage="ufs", sector_size=512)
        self.assertIsNotNone(client.firehose)
        self.assertEqual(client.sector_size, 512)
        # The programmer bytes were streamed back during Sahara.
        self.assertIn(programmer, usb.writes)
        # configure XML was sent.
        self.assertTrue(any(b"<configure " in w for w in usb.writes))
        self.assertIs(fh, client.firehose)

    def test_operations_before_setup_raise(self):
        with self.assertRaises(QualcommError):
            QualcommClient(usb=FakeUsb()).read(0, 0, 1)


class ClientPartitionTest(unittest.TestCase):
    def _client_with_firehose(self):
        client = QualcommClient(usb=FakeUsb())

        class FakeFirehose:
            def __init__(self):
                self.calls = []

            def read(self, lun, start, count, ss, progress=None):
                self.calls.append(("read", lun, start, count, ss))
                return b"\x00" * (count * ss)

            def program(self, lun, start, data, ss, progress=None):
                self.calls.append(("program", lun, start, len(data), ss))
                return len(data) // ss

            def erase(self, lun, start, count, ss):
                self.calls.append(("erase", lun, start, count, ss))
                return True

        client.firehose = FakeFirehose()
        return client

    def test_get_partition_uses_gpt(self):
        client = self._client_with_firehose()
        # Stub read_gpt with a fake GPT carrying one partition.
        class Part:
            name, sector, sectors = "boot", 100, 20

        class G:
            partentries = [Part()]
        client.read_gpt = lambda lun=0, sector_size=None: G()

        self.assertEqual(client.get_partition("boot"), (100, 20))
        self.assertIsNone(client.get_partition("missing"))

    def test_read_partition_reads_resolved_range(self):
        client = self._client_with_firehose()
        client.get_partition = lambda name, lun=0, sector_size=None: (100, 20)
        client.read_partition("boot")
        self.assertEqual(client.firehose.calls[0], ("read", 0, 100, 20, 512))

    def test_read_partition_missing_raises(self):
        client = self._client_with_firehose()
        client.get_partition = lambda name, lun=0, sector_size=None: None
        with self.assertRaises(QualcommError):
            client.read_partition("nope")


def _part(name, sector, sectors):
    p = type("Part", (), {})()
    p.name, p.sector, p.sectors = name, sector, sectors
    return p


class ScanPartitionsTest(unittest.TestCase):
    """A UFS device spreads partitions across LUNs; each must resolve to its own."""

    def _client(self):
        from unittest.mock import MagicMock
        client = QualcommClient(usb=MagicMock())
        self.gpts = {
            0: [_part("boot", 10, 2), _part("system", 100, 50)],
            4: [_part("modem", 20, 3)],
        }

        def fake_read_gpt(lun=0, sector_size=None):
            if lun in self.gpts:
                g = type("G", (), {})()
                g.partentries = self.gpts[lun]
                return g
            raise QualcommError("no GPT on LUN %d" % lun)

        client.read_gpt = fake_read_gpt
        return client

    def test_scan_builds_name_to_lun_map(self):
        client = self._client()
        client.scan_partitions(max_lun=6)
        self.assertEqual(client.partitions["boot"], (0, 10, 2))
        self.assertEqual(client.partitions["modem"], (4, 20, 3))
        self.assertEqual(client.luns, [0, 4])

    def test_combined_gpt_spans_luns_and_tags_lun(self):
        client = self._client()
        client.scan_partitions()
        tagged = {p.name: p.lun for p in client.combined_gpt().partentries}
        self.assertEqual(tagged, {"boot": 0, "system": 0, "modem": 4})

    def test_operation_resolves_to_partition_lun(self):
        client = self._client()
        client.scan_partitions()
        calls = []
        client.read = lambda lun, start, count, ss=None, progress=None: calls.append((lun, start, count)) or b""
        client.read_partition("modem")
        self.assertEqual(calls[-1], (4, 20, 3))  # modem lives on LUN 4
        client.read_partition("boot")
        self.assertEqual(calls[-1], (0, 10, 2))

    def test_explicit_lun_overrides_the_map(self):
        client = self._client()
        client.scan_partitions()
        calls = []
        client.read = lambda lun, start, count, ss=None, progress=None: calls.append((lun, start, count)) or b""
        # Force LUN 0; get_partition reads LUN 0's GPT where "boot" lives.
        client.read_partition("boot", lun=0)
        self.assertEqual(calls[-1], (0, 10, 2))


class CliRouteTest(unittest.TestCase):
    def test_route_qualcomm_proceeds(self):
        self.assertEqual(edl.route("qualcomm"), (True, 0, None))

    def test_route_mediatek_advises_mtk(self):
        proceed, code, msg = edl.route("mediatek")
        self.assertFalse(proceed)
        self.assertEqual(code, 2)
        self.assertIn("mtk.py", msg)

    def test_route_none_errors(self):
        proceed, code, _ = edl.route(None)
        self.assertFalse(proceed)
        self.assertEqual(code, 1)

    def test_parser_builds_all_commands(self):
        parser = edl.build_parser()
        for argv in (["printgpt"], ["r", "boot", "out.bin"], ["rl", "0", "0", "8", "o"],
                     ["w", "boot", "in.bin"], ["e", "boot"], ["reset"]):
            self.assertEqual(parser.parse_args(argv).cmd, argv[0])


if __name__ == "__main__":
    unittest.main()
