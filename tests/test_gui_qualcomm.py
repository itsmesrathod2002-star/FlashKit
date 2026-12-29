"""The GUI connection worker must recognise a Qualcomm EDL device and route it
to the EDL tool instead of running the MediaTek handshake on it."""
import os
import unittest
from unittest.mock import MagicMock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import mtk_gui
from flashkit.chipset.registry import QUALCOMM


class GetDevInfoQualcommTest(unittest.TestCase):
    def setUp(self):
        self._orig_detect = mtk_gui.detect_family
        self.thread = MagicMock()
        self.devhandler = MagicMock()
        self.devhandler.options = {"qc_loader": None, "qc_storage": "ufs"}
        self.phone_info = {"chipset": "", "daInit": False, "cantConnect": False, "family": None}

    def tearDown(self):
        mtk_gui.detect_family = self._orig_detect

    def _run(self):
        mtk_gui.getDevInfo(self.thread, [None, self.phone_info, self.devhandler])

    def test_qualcomm_without_loader_asks_for_one(self):
        mtk_gui.detect_family = lambda: QUALCOMM
        self._run()
        self.assertEqual(self.phone_info["family"], QUALCOMM)
        self.assertTrue(self.phone_info["cantConnect"])
        self.assertIn("Firehose", self.phone_info["errorText"])
        # The MediaTek handshake must NOT run for a Qualcomm device.
        self.devhandler.da_handler.mtk.preloader.init.assert_not_called()
        self.thread.sendUpdateSignal.emit.assert_called()

    def test_qualcomm_with_loader_builds_adapter_and_reads_gpt(self):
        import flashkit.qualcomm.client as client_mod
        import flashkit.qualcomm.da_adapter as adapter_mod
        mtk_gui.detect_family = lambda: QUALCOMM
        self.devhandler.options = {"qc_loader": __file__, "qc_storage": "emmc"}
        fake_client = MagicMock()
        fake_client.connect.return_value = True
        fake_client.combined_gpt.return_value = "GPT_OBJECT"
        orig_c, orig_a = client_mod.QualcommClient, adapter_mod.QualcommDaAdapter
        client_mod.QualcommClient = lambda *a, **k: fake_client
        adapter_mod.QualcommDaAdapter = lambda *a, **k: "ADAPTER"
        try:
            self._run()
        finally:
            client_mod.QualcommClient = orig_c
            adapter_mod.QualcommDaAdapter = orig_a
        self.assertTrue(self.phone_info.get("daInit"))
        self.assertEqual(self.phone_info.get("gpt"), "GPT_OBJECT")
        self.assertEqual(self.phone_info.get("family"), QUALCOMM)
        fake_client.connect.assert_called_once()
        fake_client.setup.assert_called_once()
        fake_client.scan_partitions.assert_called_once()  # all LUNs scanned
        self.assertEqual(self.devhandler.qc_adapter, "ADAPTER")

    def test_detection_failure_falls_back_to_mediatek_path(self):
        # A USB backend error must not block the MediaTek flow.
        def boom():
            raise OSError("no backend")
        mtk_gui.detect_family = boom
        # The MediaTek success path reassigns da_handler.mtk, so capture it first.
        mtk = self.devhandler.da_handler.mtk
        self._run()
        self.assertNotEqual(self.phone_info.get("family"), QUALCOMM)
        mtk.preloader.init.assert_called()  # the handshake was attempted

    def test_mediatek_device_does_not_take_qualcomm_branch(self):
        mtk_gui.detect_family = lambda: "mediatek"
        mtk = self.devhandler.da_handler.mtk
        self._run()
        self.assertNotEqual(self.phone_info.get("family"), QUALCOMM)
        mtk.preloader.init.assert_called()


if __name__ == "__main__":
    unittest.main()
