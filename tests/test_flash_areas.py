"""The buttons of the flash tools have to reach the phone, and failures have to be reported."""
import os
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

from flashkit.config.brom_config import DAmodes
from flashkit.gui.eraseFlashPartitions import EraseFlashWindow
from flashkit.gui.readFlashPartitions import ReadFlashWindow
from flashkit.gui.writeFlashPartitions import WriteFlashWindow
from flashkit.Library.DA.mtk_da_handler import DaHandler
from flashkit.Library.DA.mtk_daloader import DAloader
from flashkit.Library.DA.xflash.extension.xflash import XFlashExt
from flashkit.Library.DA.xmlflash.extension.v6 import XmlFlashExt


class FlashAreaTest(unittest.TestCase):
    def setUp(self):
        self.loader = mock.MagicMock()
        self.loader.config.generatekeys = False
        self.handler = DaHandler.__new__(DaHandler)
        self.handler.mtk = SimpleNamespace(daloader=self.loader, config=SimpleNamespace(hwparam_path="", hwcode=0))
        self.handler.config = SimpleNamespace(pagesize=512)
        self.handler.info = self.handler.error = lambda *args, **kwargs: None
        self.loader.detect_partition.return_value = [True, SimpleNamespace(name="boot", sector=8, sectors=2)]
        self.loader.get_partition_data.return_value = [SimpleNamespace(name="boot", sector=8, sectors=2)]
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.image = os.path.join(folder.name, "boot.bin")
        with open(self.image, "wb") as wf:
            wf.write(bytes(1024))

    def _tool(self, cls):
        tool = SimpleNamespace(da_handler=self.handler, mtkClass=self.handler.mtk, enableButtonsSignal=mock.Mock(),
                               parent=SimpleNamespace(Status={}, timeEst=mock.Mock(), timeEstTotal=mock.Mock()),
                               dumpPartDone=None, writePartDone=None, erasePartDone=None)
        return lambda method, *args: getattr(cls, method)(tool, mock.Mock(), list(args))

    def test_erase_boot_areas(self):
        for area in ("boot1", "boot2"):
            self.loader.formatflash.reset_mock()
            self._tool(EraseFlashWindow)("eraseFlashAsync", area, 0x400000)
            self.loader.formatflash.assert_called_once()
            self.assertEqual(self.loader.formatflash.call_args.kwargs["parttype"], area)

    def test_failures_are_reported(self):
        operations = [
            (EraseFlashWindow, "eraseFlashAsync", ("boot1", 1), "formatflash"),
            (EraseFlashWindow, "eraseFlashAsync", ("rpmb", 1), "erase_rpmb"),
            (EraseFlashWindow, "erasePartitionAsync", ([("boot", 1024)],), "formatflash"),
            (WriteFlashWindow, "writeFlashAsync", ("boot1", self.image, 1024), "writeflash"),
            (WriteFlashWindow, "writeFlashAsync", ("rpmb", self.image, 1024), "write_rpmb"),
            (WriteFlashWindow, "writePartitionAsync", ([("boot", self.image, 1024)],), "writeflash"),
            (ReadFlashWindow, "dumpFlashAsync", ("boot1", self.image, False), "readflash"),
            (ReadFlashWindow, "dumpFlashAsync", ("rpmb", self.image, False), "read_rpmb"),
            (ReadFlashWindow, "dumpPartitionAsync", ([("boot", 1024)], os.path.dirname(self.image), False), "readflash")]
        for cls, method, args, command in operations:
            with self.subTest(method=method, command=command):
                getattr(self.loader, command).return_value = True
                self._tool(cls)(method, *args)
                getattr(self.loader, command).assert_called()
                getattr(self.loader, command).return_value = False
                with self.assertRaises(RuntimeError):
                    self._tool(cls)(method, *args)

    def test_rpmb_commands_accept_default_arguments(self):
        for mode, name in ((DAmodes.XFLASH, "xft"), (DAmodes.XML, "xmlft")):
            loader = DAloader.__new__(DAloader)
            loader.flashmode = mode
            extension = mock.Mock()
            setattr(loader, name, extension)
            loader.erase_rpmb()
            extension.erase_rpmb.assert_called_once_with(0, 0)
            loader.write_rpmb("rpmb.bin")
            extension.write_rpmb.assert_called_once_with("rpmb.bin", 0, 0)
            self.assertEqual(loader.str_to_int("0x10"), 16)
            self.assertEqual(loader.str_to_int("10"), 10)

    def test_erase_rpmb_covers_the_whole_area(self):
        for cls in (XFlashExt, XmlFlashExt):
            for flashtype, size, expected in (("emmc", 0x4000, 0x4000), ("ufs", 0, 512 * 256 * 256)):
                with self.subTest(cls=cls.__name__, flashtype=flashtype):
                    emmc = SimpleNamespace(rpmb_size=size)
                    storage = SimpleNamespace(flashtype=flashtype, emmc=emmc, ufs=SimpleNamespace(block_size=4096))
                    ext = mock.Mock()
                    ext.xflash.emmc = emmc
                    ext.xflash.daconfig.storage = ext.mtk.daloader.daconfig.storage = storage
                    ext.mtk.config.guiprogress = None
                    ext.custom_rpmb_write.return_value = True
                    self.assertTrue(cls.erase_rpmb(ext, 0, 0, display=False))
                    written = sum(len(call.kwargs["data"]) for call in ext.custom_rpmb_write.call_args_list)
                    self.assertEqual(written, expected)


if __name__ == "__main__":
    unittest.main()
