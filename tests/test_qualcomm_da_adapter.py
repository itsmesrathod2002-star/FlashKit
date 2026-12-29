import os
import tempfile
import unittest
from unittest.mock import MagicMock

from flashkit.qualcomm.da_adapter import QualcommDaAdapter


class Args:
    """Stand-in for the GUI's argparse-like Args (unset attrs are None)."""

    def __init__(self, **kw):
        self.__dict__.update(kw)

    def __getattr__(self, name):
        return None


class DaAdapterTest(unittest.TestCase):
    def setUp(self):
        self.client = MagicMock()
        self.logs = []
        self.adapter = QualcommDaAdapter(self.client, sendlog=self.logs.append)
        self.closed = []
        self.adapter.close = lambda: self.closed.append(True)
        self.tmp = tempfile.mkdtemp()

    def _path(self, name):
        return os.path.join(self.tmp, name)

    def test_read_writes_partition_to_file(self):
        self.client.read_partition.return_value = b"BOOTDATA"
        out = self._path("boot.bin")
        ok = self.adapter.handle_da_cmds(None, "r", Args(partitionname="boot", filename=out))
        self.assertTrue(ok)
        # lun None => the client resolves the partition's own LUN from the GPT map.
        self.client.read_partition.assert_called_once_with("boot", None, progress=None)
        with open(out, "rb") as fh:
            self.assertEqual(fh.read(), b"BOOTDATA")
        self.assertEqual(self.closed, [True])  # close() called

    def test_write_sends_file_to_partition(self):
        src = self._path("in.bin")
        with open(src, "wb") as fh:
            fh.write(b"\xaa" * 512)
        ok = self.adapter.handle_da_cmds(None, "w", Args(partitionname="boot", filename=src))
        self.assertTrue(ok)
        self.client.write_partition.assert_called_once_with("boot", b"\xaa" * 512, None, progress=None)

    def test_erase_calls_client(self):
        ok = self.adapter.handle_da_cmds(None, "e", Args(partitionname="misc"))
        self.assertTrue(ok)
        self.client.erase_partition.assert_called_once_with("misc", None)

    def test_gpt_dumps_raw_sectors(self):
        self.client.read.return_value = b"\x00" * 1024
        ok = self.adapter.handle_da_cmds(None, "gpt", Args(directory=self.tmp))
        self.assertTrue(ok)
        self.client.read.assert_called_once_with(0, 0, 34)
        self.assertTrue(os.path.exists(self._path("gpt_main0.bin")))

    def test_explicit_lun_is_honoured(self):
        self.client.read_partition.return_value = b"x"
        self.adapter.handle_da_cmds(None, "r", Args(partitionname="modem", filename=self._path("m.bin"), lun=4))
        self.client.read_partition.assert_called_once_with("modem", 4, progress=None)

    def test_progress_callback_forwarded(self):
        marker = object()
        adapter = QualcommDaAdapter(self.client, progress=marker)
        self.client.read_partition.return_value = b""
        adapter.handle_da_cmds(None, "r", Args(partitionname="boot", filename=self._path("b.bin")))
        self.client.read_partition.assert_called_once_with("boot", None, progress=marker)

    def test_unsupported_command_reports_and_fails(self):
        ok = self.adapter.handle_da_cmds(None, "rf", Args(filename=self._path("f.bin")))
        self.assertFalse(ok)
        self.assertTrue(any("not supported" in m for m in self.logs))
        self.assertEqual(self.closed, [True])  # close() still called

    def test_backend_error_is_caught(self):
        self.client.erase_partition.side_effect = RuntimeError("device gone")
        ok = self.adapter.handle_da_cmds(None, "e", Args(partitionname="misc"))
        self.assertFalse(ok)
        self.assertTrue(any("failed" in m for m in self.logs))

    def test_mtk_stub_has_expected_shape(self):
        # Panels read da_handler.mtk.daloader.daconfig.storage and rpmb helpers.
        self.assertIsNone(self.adapter.mtk.daloader.daconfig.storage)
        self.assertFalse(self.adapter.mtk.daloader.read_rpmb("x"))
        self.assertFalse(self.adapter.mtk.daloader.erase_rpmb())


if __name__ == "__main__":
    unittest.main()
