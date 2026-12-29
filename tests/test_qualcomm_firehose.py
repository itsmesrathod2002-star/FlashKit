import unittest

from flashkit.qualcomm.firehose import Firehose, FirehoseError


class FakeUsb:
    """Scripted EDL pipe: queued read() items (bytes), recorded write()s."""

    def __init__(self, reads):
        self._reads = list(reads)
        self.writes = []

    def read(self, length=None, timeout=100):
        return self._reads.pop(0) if self._reads else b""

    def write(self, data, timeout=None):
        self.writes.append(bytes(data))
        return len(data)


def resp(value="ACK", rawmode=None, **attrs):
    extra = "".join(' %s="%s"' % (k, v) for k, v in attrs.items())
    raw = ' rawmode="true"' if rawmode else ""
    return ('<?xml version="1.0" ?><data><response value="%s"%s%s/></data>'
            % (value, raw, extra)).encode()


def log(text):
    return ('<?xml version="1.0" ?><data><log value="%s"/></data>' % text).encode()


class ConfigureTest(unittest.TestCase):
    def test_configure_returns_supported_payload(self):
        usb = FakeUsb([resp("ACK", MaxPayloadSizeToTargetInBytes="1048576",
                             MaxPayloadSizeToTargetInBytesSupported="8192")])
        fh = Firehose(usb)
        self.assertEqual(fh.configure(storage="ufs", payload_size=1048576), 8192)
        self.assertEqual(fh.max_payload_size, 8192)
        sent = usb.writes[0].decode()
        self.assertIn('<configure ', sent)
        self.assertIn('MemoryName="ufs"', sent)
        self.assertIn('MaxPayloadSizeToTargetInBytes="1048576"', sent)

    def test_unknown_storage_rejected(self):
        with self.assertRaises(FirehoseError):
            Firehose(FakeUsb([])).configure(storage="floppy")

    def test_nak_raises(self):
        usb = FakeUsb([resp("NAK", MaxPayloadSizeToTargetInBytes="1")])
        with self.assertRaises(FirehoseError):
            Firehose(usb).configure(storage="emmc")

    def test_logs_consumed_before_response(self):
        usb = FakeUsb([log("init storage"), log("ready"),
                       resp("ACK", MaxPayloadSizeToTargetInBytes="4096")])
        self.assertEqual(Firehose(usb).configure(storage="emmc"), 4096)


class ReadTest(unittest.TestCase):
    def test_read_streams_sectors(self):
        payload = bytes(range(256)) * 2  # 512 bytes = one 512-sector
        usb = FakeUsb([resp("ACK", rawmode=True), payload, resp("ACK")])
        fh = Firehose(usb)
        fh.max_payload_size = 4096
        got = fh.read(lun=0, start_sector=34, num_sectors=1, sector_size=512)
        self.assertEqual(got, payload)
        sent = usb.writes[0].decode()
        self.assertIn('<read ', sent)
        self.assertIn('start_sector="34"', sent)
        self.assertIn('num_partition_sectors="1"', sent)
        self.assertIn('physical_partition_number="0"', sent)

    def test_read_reassembles_fragmented_data(self):
        usb = FakeUsb([resp("ACK", rawmode=True), b"A" * 300, b"B" * 212, resp("ACK")])
        got = Firehose(usb).read(0, 0, 1, sector_size=512)
        self.assertEqual(got, b"A" * 300 + b"B" * 212)

    def test_read_reports_cumulative_progress(self):
        usb = FakeUsb([resp("ACK", rawmode=True), b"A" * 300, b"B" * 212, resp("ACK")])
        seen = []
        Firehose(usb).read(0, 0, 1, sector_size=512, progress=seen.append)
        self.assertEqual(seen, [300, 512])

    def test_read_without_rawmode_raises(self):
        usb = FakeUsb([resp("ACK")])  # ACK but no rawmode
        with self.assertRaises(FirehoseError):
            Firehose(usb).read(0, 0, 1, sector_size=512)

    def test_read_truncates_trailing_padding(self):
        usb = FakeUsb([resp("ACK", rawmode=True), b"X" * 600, resp("ACK")])
        got = Firehose(usb).read(0, 0, 1, sector_size=512)
        self.assertEqual(len(got), 512)


class ProgramTest(unittest.TestCase):
    def test_program_chunks_by_payload(self):
        data = bytes(1536)  # 3 sectors of 512
        usb = FakeUsb([resp("ACK"), resp("ACK")])
        fh = Firehose(usb)
        fh.max_payload_size = 1024  # 2 sectors per chunk
        self.assertEqual(fh.program(1, 0, data, sector_size=512), 3)
        # writes: XML, chunk(1024), chunk(512)
        self.assertEqual([len(w) for w in usb.writes[1:]], [1024, 512])
        self.assertIn('num_partition_sectors="3"', usb.writes[0].decode())

    def test_program_reports_cumulative_progress(self):
        data = bytes(1536)  # 3 sectors of 512
        usb = FakeUsb([resp("ACK"), resp("ACK")])
        fh = Firehose(usb)
        fh.max_payload_size = 1024  # 2 sectors per chunk -> 1024 then 512
        seen = []
        fh.program(1, 0, data, sector_size=512, progress=seen.append)
        self.assertEqual(seen, [1024, 1536])

    def test_program_rejects_unaligned_data(self):
        with self.assertRaises(FirehoseError):
            Firehose(FakeUsb([])).program(0, 0, b"x" * 100, sector_size=512)

    def test_program_final_nak_raises(self):
        usb = FakeUsb([resp("ACK"), resp("NAK")])
        with self.assertRaises(FirehoseError):
            Firehose(usb).program(0, 0, bytes(512), sector_size=512)


class EraseResetTest(unittest.TestCase):
    def test_erase_range(self):
        usb = FakeUsb([resp("ACK")])
        self.assertTrue(Firehose(usb).erase(2, start_sector="10", num_sectors=5, sector_size=512))
        sent = usb.writes[0].decode()
        self.assertIn('<erase ', sent)
        self.assertIn('start_sector="10"', sent)
        self.assertIn('num_partition_sectors="5"', sent)

    def test_erase_whole_partition_omits_range(self):
        usb = FakeUsb([resp("ACK")])
        Firehose(usb).erase(0, sector_size=512)
        sent = usb.writes[0].decode()
        self.assertNotIn("num_partition_sectors", sent)
        self.assertNotIn("start_sector", sent)

    def test_reset(self):
        usb = FakeUsb([resp("ACK")])
        self.assertTrue(Firehose(usb).reset())
        self.assertIn('value="reset"', usb.writes[0].decode())

    def test_slot_attribute_added_when_set(self):
        usb = FakeUsb([resp("ACK")])
        fh = Firehose(usb)
        fh.slot = 1
        fh.erase(0, sector_size=512)
        self.assertIn('slot="1"', usb.writes[0].decode())


if __name__ == "__main__":
    unittest.main()
