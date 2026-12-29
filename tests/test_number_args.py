import contextlib
import io
import os
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import mtk
import stage2
from flashkit.Library.DA.mtk_da_handler import DaHandler
from flashkit.Library.utils import getint


class GetIntTest(unittest.TestCase):
    def test_valid(self):
        for text, value in (("16", 16), ("0x10", 16), ("ff", 255), ("0", 0), (32, 32), (None, 0)):
            self.assertEqual(getint(text), value, text)

    def test_invalid_is_never_zero(self):
        for text in ("0x80O0", "", "abcxyz", "-5", "-0x5", "1.5"):
            with self.subTest(text), self.assertRaises(ValueError):
                getint(text)


class CommandLineTest(unittest.TestCase):
    """The device code must only be reached when every number is valid."""

    def _run(self, module, device_class, *argv):
        with patch.object(sys, "argv", ["prog", *argv]), patch.object(module, device_class) as device, \
                patch.object(module.os, "mkdir"), contextlib.redirect_stderr(io.StringIO()):
            device.return_value.connect.return_value = False
            try:
                module.main()
                code = 0
            except SystemExit as err:
                code = err.code
        return device.called, code

    def test_bad_input_never_reaches_the_device(self):
        for argv in (("wo", "0x80O0", "0x100", "f.bin"), ("wo", "0x8000", "0x1O0", "f.bin"),
                     ("ess", "1O", "5z"), ("ess", "10", "5z"), ("es", "cache", "5z"), ("ro", "zz", "1", "f.bin"),
                     ("rf", "--offset", "zz", "f.bin"), ("da", "poke", "0xZ", "00"), ("printgpt", "--appid", "xyz"),
                     ("multi", "printgpt;ess 1O 5"), ("printgpt", "--vid", "zz")):
            with self.subTest(argv):
                self.assertEqual(self._run(mtk, "Main", *argv), (False, 2))

    def test_good_input_still_works(self):
        for argv in (("wo", "0x8000", "256", "f.bin"), ("ess", "10", "0x5"), ("es", "cache", "ff"),
                     ("rf", "--offset", "200", "f.bin"), ("rf", "f.bin"), ("da", "poke", "0x200000", "00"),
                     ("printgpt", "--appid", "00ff", "--vid", "0x0e8d"), ("multi", "printgpt;ess 10 5;")):
            with self.subTest(argv):
                self.assertTrue(self._run(mtk, "Main", *argv)[0])

    def test_bad_script_line_never_reaches_the_device(self):
        with tempfile.TemporaryDirectory() as folder:
            script = os.path.join(folder, "s.txt")
            with open(script, "w") as wf:
                wf.write("printgpt\ness 1O 5\n")
            self.assertEqual(self._run(mtk, "Main", "script", script), (False, 2))

    def test_stage2(self):
        for argv in (("memwrite", "0x80O0", "0x1"), ("memwrite", "0x8000", "0x1O"), ("memwrite", "0x8000", "zz"),
                     ("memread", "0x0", "1z"), ("data", "--start", "zz")):
            with self.subTest(argv):
                self.assertEqual(self._run(stage2, "Stage2", *argv), (False, 2))
        for argv in (("memwrite", "0x8000", "0x1"), ("memwrite", "0x8000", "00ff"), ("data",)):
            with self.subTest(argv):
                self.assertTrue(self._run(stage2, "Stage2", *argv)[0])


class HandlerTest(unittest.TestCase):
    """Backstop for callers that don't come through the argument parser."""

    def _handler(self):
        handler = object.__new__(DaHandler)
        for name in ("da_es", "da_ess", "da_wo", "error", "close", "info"):
            setattr(handler, name, MagicMock())
        device = MagicMock()
        device.daloader.config.generatekeys = False
        return handler, device

    def test_missing_sector_count_does_not_erase(self):
        args = SimpleNamespace(partitionname="cache", startsector="0", sectors=None, parttype=None)
        for cmd in ("es", "ess"):
            handler, device = self._handler()
            handler.handle_da_cmds(device, cmd, args)
            handler.error.assert_called_once()
            handler.da_es.assert_not_called()
            handler.da_ess.assert_not_called()

    def test_bad_address_does_not_write(self):
        handler, device = self._handler()
        args = SimpleNamespace(offset="0x80O0", length="1", filename=__file__, parttype=None)
        with self.assertRaises(ValueError):
            handler.handle_da_cmds(device, "wo", args)
        handler.da_wo.assert_not_called()


if __name__ == "__main__":
    unittest.main()
