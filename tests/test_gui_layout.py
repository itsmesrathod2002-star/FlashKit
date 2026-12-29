import os
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

import mtk_gui
from flashkit.gui.themes import DARK_THEME, LIGHT_THEME


def _make_devhandler():
    dh = MagicMock()
    dh.da_handler.mtk.config.hwcode = 0x989
    dh.da_handler.mtk.config.meid = bytes.fromhex("00112233445566778899aabbccddeeff")
    dh.da_handler.mtk.config.socid = bytes.fromhex("aa" * 32)
    dh.da_handler.mtk.config.loader = None
    dh.da_handler.mtk.config.preloader = None
    dh.da_handler.mtk.config.preloader_filename = None
    dh.da_handler.mtk.serialportname = None
    storage = SimpleNamespace(
        flashtype="ufs",
        ufs=SimpleNamespace(
            cid=b"\xad\x01H9HQ15ACPMBDAR",
            lu0_size=0x1DCB000000,
            lu1_size=0x400000,
            lu2_size=0x400000,
        ),
        emmc=None,
    )
    dh.da_handler.mtk.daloader.daconfig.storage = storage
    gpt = SimpleNamespace(
        sectorsize=4096,
        partentries=[
            SimpleNamespace(name="boot_a", sectors=16384),
            SimpleNamespace(name="super", sectors=262144),
            SimpleNamespace(name="userdata", sectors=524288),
        ],
    )
    dh.da_handler.mtk.daloader.get_gpt.return_value = (b"", gpt)
    return dh


class ModernGuiLayoutTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def _create_window(self, is_dark=False):
        phone_info = {"chipset": "", "bootMode": "", "daInit": False, "cdcInit": False, "cantConnect": False}
        dh = _make_devhandler()
        thread = MagicMock()
        self.app.setStyleSheet(DARK_THEME if is_dark else LIGHT_THEME)
        win = mtk_gui.MainWindow(thread=thread, app=self.app, devhandler=dh, phoneInfo=phone_info, is_dark=is_dark)
        return win, phone_info

    def test_theme_toggle_syncs_header_and_menu(self):
        win, _ = self._create_window(is_dark=False)
        self.assertFalse(win.dark_mode_action.isChecked())
        self.assertEqual(win.ui.themeToggleBtn.text(), "Dark Mode")

        win.ui.themeToggleBtn.setChecked(True)
        self.assertTrue(win._is_dark)
        self.assertTrue(win.dark_mode_action.isChecked())
        self.assertEqual(win.ui.themeToggleBtn.text(), "Light Mode")

        win.dark_mode_action.setChecked(False)
        win.toggle_dark_mode(False)
        self.assertFalse(win._is_dark)
        self.assertFalse(win.ui.themeToggleBtn.isChecked())
        self.assertEqual(win.ui.themeToggleBtn.text(), "Dark Mode")
        win.close()

    def test_cant_connect_false_does_not_show_error(self):
        win, phone_info = self._create_window(is_dark=False)
        win.updateGui(phone_info.copy())
        self.assertNotIn("Error", win.ui.phoneInfoTextbox.text())
        self.assertEqual(win.ui.statusPill.property("state"), "waiting")

        phone_info["cantConnect"] = True
        win.updateGui(phone_info.copy())
        self.assertIn("Error", win.ui.phoneInfoTextbox.text())
        self.assertEqual(win.ui.statusPill.property("state"), "error")
        win.close()

    def test_connected_state_populates_device_card_and_partitions(self):
        win, phone_info = self._create_window(is_dark=False)
        phone_info.update({
            "chipset": "MT6833 (Dimensity 700 5G k6833)",
            "bootMode": "Bootrom mode",
            "daInit": True,
            "cdcInit": True,
            "cantConnect": False,
        })
        win.updateGui(phone_info.copy())

        self.assertEqual(win.ui.statusPill.property("state"), "connected")
        self.assertFalse(win.ui.deviceCard.isHidden())
        self.assertTrue(win.ui.guideCard.isHidden())
        self.assertEqual(win.ui.pageStack.currentIndex(), 1)
        self.assertTrue(all(btn.isEnabled() for btn in win.ui.navButtons))
        self.assertEqual(win.ui.deviceMetricLabels["hwcode"].text(), "0x989")
        self.assertEqual(win.ui.deviceMetricLabels["storage"].text(), "UFS")

        # Masking IDs hides middle characters without losing raw clipboard value
        win.ui.maskIdsCheck.setChecked(True)
        self.assertIn("•", win.ui.deviceMetricLabels["meid"].text())
        win._copy_device_metric("meid")
        self.assertEqual(self.app.clipboard().text(), "00112233445566778899AABBCCDDEEFF")

        # Partition search & selection summary
        self.assertEqual(len(win.readpartitionCheckboxes), 3)
        win.ui.searchRead.setText("boot")
        self.assertFalse(win._read_rows["boot_a"].isHidden())
        self.assertTrue(win._read_rows["super"].isHidden())

        win.readpartitionCheckboxes["boot_a"]["box"].setChecked(True)
        self.assertIn("1 selected", win.ui.readSummary.text())
        win.close()

    def test_log_controls_and_sidebar_navigation(self):
        win, _ = self._create_window(is_dark=True)
        win.sendToLog("Device detected :)")
        win.sendToLog("Error reading test")
        self.assertEqual(win.ui.logCountLabel.text(), "2 lines")

        win.copy_log()
        self.assertIn("Device detected :)", self.app.clipboard().text())

        win.toggle_log_collapsed()
        self.assertTrue(win.ui.logBox.isHidden())
        win.toggle_log_collapsed()
        self.assertFalse(win.ui.logBox.isHidden())

        win.clear_log()
        self.assertEqual(win.ui.logCountLabel.text(), "0 lines")

        win.ui.navButtons[0].setEnabled(True)
        win.ui.navGroup.button(0).click()
        self.assertEqual(win.ui.pageStack.currentIndex(), 0)
        win.close()

    def test_connection_page_scrolls_and_log_splitter_drags_upward(self):
        win, phone_info = self._create_window(is_dark=True)
        phone_info.update({
            "chipset": "MT6833 (Dimensity 700 5G k6833)",
            "bootMode": "Bootrom mode",
            "daInit": True,
            "cdcInit": True,
            "cantConnect": False,
        })
        win.resize(1140, 640)
        win.updateGui(phone_info.copy())
        win.ui.navGroup.button(0).click()
        win.show()
        self.app.processEvents()

        # Verify Connection and Flash Tools pages are wrapped in QScrollArea
        from PySide6.QtWidgets import QScrollArea
        self.assertIsInstance(win.ui.pageStack.widget(0), QScrollArea)
        self.assertIsInstance(win.ui.pageStack.widget(4), QScrollArea)

        # Drag log panel upward to ~60% of splitter height
        total = sum(win.ui.mainSplitter.sizes())
        target_log = int(total * 0.6)
        win.ui.mainSplitter.setSizes([total - target_log, target_log])
        self.app.processEvents()
        self.assertGreaterEqual(win.ui.mainSplitter.sizes()[1], int(total * 0.5))

        # Metric cells stay at full readable height (never squished vertically)
        for key in ("chipset", "hwcode", "bootmode", "storage", "flash_id", "capacity", "meid", "socid"):
            self.assertGreaterEqual(win.ui.deviceMetricLabels[key].height(), 16)
        self.assertGreaterEqual(win.ui.copyMeidBtn.height(), 24)
        self.assertGreaterEqual(win.ui.copySocidBtn.height(), 24)
        win.close()


class BackendCapabilityTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def _window(self, family):
        dh = _make_devhandler()
        dh.family = family
        phone_info = {"chipset": "", "bootMode": "", "daInit": False, "cdcInit": False, "cantConnect": False}
        return mtk_gui.MainWindow(thread=MagicMock(), app=self.app, devhandler=dh,
                                  phoneInfo=phone_info, is_dark=False)

    def test_qualcomm_disables_mediatek_only_controls(self):
        win = self._window(mtk_gui.QUALCOMM)
        win._apply_backend_capabilities()
        for name in mtk_gui.MainWindow._MTK_ONLY_WIDGETS:
            self.assertFalse(getattr(win.ui, name).isEnabled(), name)
        self.assertFalse(win.ui.navButtons[5].isEnabled())  # Keys page off the nav
        # Partition read/write/erase stay available on Qualcomm.
        self.assertTrue(win.ui.readpartitionsbtn.isEnabled())
        self.assertTrue(win.ui.writepartbtn.isEnabled())
        self.assertTrue(win.ui.erasepartitionsbtn.isEnabled())
        win.close()

    def test_mediatek_keeps_every_control(self):
        win = self._window("mediatek")
        win._apply_backend_capabilities()
        for name in mtk_gui.MainWindow._MTK_ONLY_WIDGETS:
            self.assertTrue(getattr(win.ui, name).isEnabled(), name)
        self.assertTrue(win.ui.navButtons[5].isEnabled())
        win.close()


if __name__ == "__main__":
    unittest.main()
