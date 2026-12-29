import contextlib
import io
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock

import mtk
from flashkit.Library.DA.mtk_da_handler import DaHandler
from flashkit.Library.mtk_main import ArgHandler
from flashkit.config.brom_config import hwconfig
from flashkit.config.mtk_config import MtkConfig

MB = 0x100000


class WipeTest(unittest.TestCase):
    PARTITIONS = {"a": SimpleNamespace(name="a", sector=1000, sectors=100),
                  "big": SimpleNamespace(name="big", sector=8192, sectors=10240)}

    def _run(self, call, write_ok=True, pagesize=512):
        handler = object.__new__(DaHandler)
        handler.config = SimpleNamespace(pagesize=pagesize)
        handler.mtk = MagicMock()
        handler.error = MagicMock()
        handler.info = MagicMock()
        loader = handler.mtk.daloader
        loader.detect_partition.side_effect = lambda name, parttype: [True, self.PARTITIONS[name]]
        loader.writeflash.return_value = write_ok
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            call(handler)
        writes = []
        for item in loader.writeflash.call_args_list:
            self.assertEqual(item.kwargs["wdata"], b"\x00" * item.kwargs["length"])
            writes.append((item.kwargs["addr"], item.kwargs["length"]))
        return writes, handler.error.call_count, out.getvalue()

    def test_count_larger_than_partition_writes_nothing(self):
        writes, errors, _ = self._run(lambda h: h.da_es(["a"], None, 101))
        self.assertEqual((writes, errors), ([], 1))

    def test_whole_partition_and_not_a_byte_more(self):
        for pagesize in (512, 4096):
            writes, errors, out = self._run(lambda h: h.da_es(["a"], None, 100), pagesize=pagesize)
            self.assertEqual((writes, errors), ([(1000 * pagesize, 100 * pagesize)], 0))
            self.assertIn("Formatted sector 1000 with sector count 100.", out)

    def test_large_count_wipes_every_chunk(self):
        start = 8192 * 512
        chunks = [(start, 2 * MB), (start + 2 * MB, 2 * MB), (start + 4 * MB, MB)]
        for call in (lambda h: h.da_es(["big"], None, 10240), lambda h: h.da_ess(8192, 10240, None)):
            writes, _, out = self._run(call)
            self.assertEqual(writes, chunks)
            self.assertIn("Formatted sector 8192 with sector count 10240.", out)

    def test_every_partition_gets_the_full_count(self):
        writes, _, _ = self._run(lambda h: h.da_es(["a", "big"], None, 50))
        self.assertEqual(writes, [(1000 * 512, 50 * 512), (8192 * 512, 50 * 512)])

    def test_failed_write_stops_and_is_reported(self):
        writes, _, out = self._run(lambda h: h.da_es(["big"], None, 10240), write_ok=False)
        self.assertEqual(len(writes), 1)
        self.assertIn("Failed to format", out)
        self.assertNotIn("Formatted", out)


class PokeTest(unittest.TestCase):
    def test_poke_from_the_command_line(self):
        for data, expected in (("0x12345678", b"\x78\x56\x34\x12"), ("00ff", b"\x00\xff")):
            handler = object.__new__(DaHandler)
            handler.info = MagicMock()
            handler.mtk = MagicMock()
            handler.mtk.daloader.config.generatekeys = False
            # what mtk.py's parser yields for "da poke": no filename attribute
            args = SimpleNamespace(subcmd="poke", address="0x200000", data=data)
            handler.handle_da_cmds(handler.mtk, "da", args)
            handler.mtk.daloader.poke.assert_called_once_with(addr=0x200000, data=expected)


class ChipOptionsTest(unittest.TestCase):
    OPTIONS = {"--da_addr": "da_payload_addr", "--brom_addr": "brom_payload_addr", "--uart_addr": "uart",
               "--wdt": "watchdog", "--var1": "var1"}

    def _config(self, *argv):
        config = MtkConfig(loglevel=20)
        ArgHandler(mtk.create_base_parser().parse_args(list(argv)), config)
        return config

    def test_options_survive_chip_detection(self):
        for option, name in self.OPTIONS.items():
            with self.subTest(option):
                config = self._config(option, "0x1234")
                self.assertEqual(getattr(config.chipconfig, name), 0x1234)
                before = getattr(hwconfig[0x717], name)
                config.init_hwcode(0x717)
                self.assertEqual(getattr(config.chipconfig, name), 0x1234)
                self.assertEqual(getattr(hwconfig[0x717], name), before)

    def test_defaults_without_options(self):
        config = self._config()
        config.init_hwcode(0x717)
        self.assertIs(config.chipconfig, hwconfig[0x717])


if __name__ == "__main__":
    unittest.main()
