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
        self.phone_info = {"chipset": "", "daInit": False, "cantConnect": False, "family": None}

    def tearDown(self):
        mtk_gui.detect_family = self._orig_detect

    def _run(self):
        mtk_gui.getDevInfo(self.thread, [None, self.phone_info, self.devhandler])

    def test_qualcomm_device_short_circuits_to_edl(self):
        mtk_gui.detect_family = lambda: QUALCOMM
        self._run()
        self.assertEqual(self.phone_info["family"], QUALCOMM)
        self.assertTrue(self.phone_info["cantConnect"])
        self.assertIn("edl.py", self.phone_info["errorText"])
        # The MediaTek handshake must NOT run for a Qualcomm device.
        self.devhandler.da_handler.mtk.preloader.init.assert_not_called()
        # The UI was told about it.
        self.thread.sendUpdateSignal.emit.assert_called()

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
