"""High-level Qualcomm EDL client: tie USB + Sahara + Firehose together.

This is the orchestration layer the CLI drives. A typical session is:

    client = QualcommClient()
    client.connect()
    client.setup(programmer_bytes, storage="ufs")   # Sahara upload + configure
    data = client.read_partition("boot")            # via GPT lookup
    client.reset()

The protocol pieces (:class:`~flashkit.qualcomm.sahara.Sahara`,
:class:`~flashkit.qualcomm.firehose.Firehose`) and the transport
(:class:`~flashkit.qualcomm.usb.EdlUsb`) are injectable so this layer is
testable without a device.
"""
import logging

from flashkit.Library.Partitions.gpt import gpt
from flashkit.Library.gui_utils import structhelper_io
from flashkit.qualcomm.firehose import Firehose
from flashkit.qualcomm.sahara import Sahara
from flashkit.qualcomm.usb import EdlUsb

# Sectors to pull when reading a GPT: header (LBA1) plus up to 128 128-byte
# entries (16 KiB). 34 sectors covers the 512-byte layout with margin, and more
# than covers larger sector sizes.
_GPT_SECTORS = 34


class QualcommError(Exception):
    """A Qualcomm EDL session could not be completed."""


class QualcommClient:
    def __init__(self, loglevel=logging.INFO, usb=None,
                 sahara_cls=Sahara, firehose_cls=Firehose):
        self.log = logging.getLogger("flashkit.qualcomm.client")
        self.log.setLevel(loglevel)
        self.loglevel = loglevel
        self.usb = usb if usb is not None else EdlUsb(loglevel)
        self._sahara_cls = sahara_cls
        self._firehose_cls = firehose_cls
        self.firehose = None
        self.sector_size = 512
        self.already_running = False

    # -- session setup ---------------------------------------------------
    def connect(self):
        """Open the EDL USB device. Returns True on success."""
        return self.usb.connect()

    def upload_programmer(self, programmer):
        """Run the Sahara handshake to upload the Firehose programmer bytes.

        Returns True once the loader is running (or was already running)."""
        sahara = self._sahara_cls(self.usb, loglevel=self.loglevel)
        ok = sahara.upload(programmer)
        self.already_running = sahara.already_running
        return ok

    def start_firehose(self, storage="ufs", sector_size=None):
        """Configure the running Firehose programmer. Returns the client."""
        fh = self._firehose_cls(self.usb, loglevel=self.loglevel)
        fh.configure(storage=storage)
        if sector_size:
            self.sector_size = sector_size
            fh.sector_size = sector_size
        self.firehose = fh
        return fh

    def setup(self, programmer, storage="ufs", sector_size=None):
        """connect must already have run: upload the programmer then configure."""
        self.upload_programmer(programmer)
        return self.start_firehose(storage=storage, sector_size=sector_size)

    def _fh(self):
        if self.firehose is None:
            raise QualcommError("Firehose is not configured; call setup() first")
        return self.firehose

    # -- raw sector operations ------------------------------------------
    def read(self, lun, start_sector, num_sectors, sector_size=None):
        return self._fh().read(lun, start_sector, num_sectors,
                               sector_size or self.sector_size)

    def write(self, lun, start_sector, data, sector_size=None):
        return self._fh().program(lun, start_sector, data,
                                  sector_size or self.sector_size)

    def erase(self, lun, start_sector=None, num_sectors=0, sector_size=None):
        return self._fh().erase(lun, start_sector, num_sectors,
                                sector_size or self.sector_size)

    def reset(self):
        return self._fh().reset()

    # -- partition / GPT -------------------------------------------------
    def read_gpt(self, lun=0, sector_size=None):
        """Read and parse the GPT of a physical partition (LUN)."""
        sector_size = sector_size or self.sector_size
        data = self.read(lun, 0, _GPT_SECTORS, sector_size)
        guid = gpt(structhelper_io(data), filesize=len(data), loglevel=self.loglevel)
        if not guid.parse():
            raise QualcommError("no valid GPT on LUN %d" % lun)
        return guid

    def get_partition(self, name, lun=0, sector_size=None):
        """Return (start_sector, num_sectors) for a partition, or None."""
        for part in self.read_gpt(lun, sector_size).partentries:
            if part.name == name:
                return part.sector, part.sectors
        return None

    def read_partition(self, name, lun=0, sector_size=None):
        found = self.get_partition(name, lun, sector_size)
        if found is None:
            raise QualcommError("partition %r not found on LUN %d" % (name, lun))
        start, count = found
        return self.read(lun, start, count, sector_size)

    def write_partition(self, name, data, lun=0, sector_size=None):
        found = self.get_partition(name, lun, sector_size)
        if found is None:
            raise QualcommError("partition %r not found on LUN %d" % (name, lun))
        start, _count = found
        return self.write(lun, start, data, sector_size)

    def erase_partition(self, name, lun=0, sector_size=None):
        found = self.get_partition(name, lun, sector_size)
        if found is None:
            raise QualcommError("partition %r not found on LUN %d" % (name, lun))
        start, count = found
        return self.erase(lun, str(start), count, sector_size)
