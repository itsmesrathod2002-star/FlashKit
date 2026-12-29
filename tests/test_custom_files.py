"""A preloader or DA file chosen by the user has to be used for the connection."""
import os
import tempfile
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

import mtk_gui

LOADERS = os.path.join(os.path.dirname(os.path.abspath(mtk_gui.__file__)), "flashkit", "Loader")
AGENT = os.path.normpath(os.path.join(LOADERS, "MTK_DA_V5.bin"))
PRELOADER = os.path.normpath(os.path.join(LOADERS, "Preloader", "0766_preloader_k62v1_64_bsp_45762BFACF.bin"))


class CustomFilesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.devhandler = mtk_gui.DeviceHandler(parent=self.app)
        self.win = mtk_gui.MainWindow(None, self.app, self.devhandler, {})
        self.addCleanup(self.win.close)
        restart = mock.patch.object(self.win, "restart_connection", side_effect=self.devhandler.reset)
        self.restart = restart.start()
        self.addCleanup(restart.stop)
        warning = mock.patch.object(mtk_gui.QMessageBox, "warning")
        self.warning = warning.start()
        self.addCleanup(warning.stop)
        self.win._connection_active = True  # waiting for a phone
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.junk = os.path.join(folder.name, "junk.bin")
        with open(self.junk, "wb") as wf:
            wf.write(b"hello" * 5000)

    def _choose(self, button, path):
        with mock.patch.object(self.win.fdialog, "open", return_value=path):
            button.click()

    @property
    def mtk(self):
        return self.devhandler.da_handler.mtk

    def test_chosen_agent_is_used(self):
        builtin = len(self.mtk.daloader.daconfig.dasetup)
        self._choose(self.win.ui.consettingsbtn, AGENT)
        self.restart.assert_called_once()
        config = self.mtk.daloader.daconfig
        self.mtk.config.chipconfig.dacode = 0x6765
        self.assertIsNotNone(config.setup())
        self.assertEqual(config.loader, AGENT)
        self.assertEqual(self.win.ui.loaderBadge.text(), "MTK_DA_V5.bin")
        self.win.ui.clearLoaderBtn.click()
        self.assertEqual(len(self.mtk.daloader.daconfig.dasetup), builtin)

    def test_chosen_preloader_reaches_the_agent(self):
        self._choose(self.win.ui.consettings2btn, PRELOADER)
        self.restart.assert_called_once()
        mtk = self.mtk
        mtk.config.chipconfig.dacode = 0x6765
        mtk.config.target_config = {"sbc": False, "sla": False, "daa": False}
        mtk.config.is_brom = True
        uploaded = []

        def upload():
            uploaded.append(mtk.daloader.daconfig.emi)
            return True

        def set_da():
            mtk.daloader.da = mock.Mock(upload_da=upload)
        with mock.patch.object(mtk.daloader, "set_da", set_da), mock.patch.object(mtk.daloader, "writestate"):
            self.assertIsNotNone(self.devhandler.da_handler.configure_da(mtk))
        self.assertTrue(uploaded[0], "no memory settings taken from the preloader")
        self.win.ui.clearPreloaderBtn.click()
        self.assertIsNone(self.mtk.config.preloader)

    def test_wrong_files_are_rejected(self):
        self._choose(self.win.ui.consettingsbtn, AGENT)
        self._choose(self.win.ui.consettings2btn, PRELOADER)
        self.restart.reset_mock()
        for button, path in ((self.win.ui.consettingsbtn, self.junk), (self.win.ui.consettingsbtn, PRELOADER),
                             (self.win.ui.consettings2btn, self.junk), (self.win.ui.consettings2btn, AGENT)):
            self.warning.reset_mock()
            self._choose(button, path)
            self.warning.assert_called_once()
        self.restart.assert_not_called()
        self.assertEqual(self.devhandler.options["loader"], AGENT)
        self.assertEqual(self.devhandler.options["preloader_filename"], PRELOADER)

    def test_phone_in_use_is_not_interrupted(self):
        self.win._connected = True
        self._choose(self.win.ui.consettings2btn, PRELOADER)
        self.restart.assert_not_called()
        self.assertIn("next connection", self.win.ui.logBox.toPlainText())
        self.win._connected = False
        self.win._set_status_state("connecting", "Connecting")
        self._choose(self.win.ui.consettingsbtn, AGENT)
        self.restart.assert_not_called()


if __name__ == "__main__":
    unittest.main()
