import os
import tempfile
import time
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

import mtk_gui
from flashkit.gui.eraseFlashPartitions import EraseFlashWindow, _get_flash_size as erase_flash_size
from flashkit.gui.readFlashPartitions import ReadFlashWindow
from flashkit.gui.themes import LIGHT_THEME
from flashkit.gui.toolkit import FDialog, TimeEstim
from flashkit.gui.toolsMenu import UnlockMenu, generateKeysMenu
from flashkit.gui.writeFlashPartitions import WriteFlashWindow, _get_flash_size as write_flash_size


def _make_win(app):
    phone_info = {"chipset": "", "bootMode": "", "daInit": False, "cdcInit": False, "cantConnect": False}
    dh = MagicMock()
    dh.da_handler.mtk.config.hwcode = 0x989
    dh.da_handler.mtk.config.meid = bytes.fromhex("00112233445566778899aabbccddeeff")
    dh.da_handler.mtk.config.socid = bytes.fromhex("aa" * 32)
    dh.da_handler.mtk.config.loader = None
    dh.da_handler.mtk.config.preloader = None
    dh.da_handler.mtk.config.preloader_filename = None
    dh.da_handler.mtk.serialportname = None
    dh.da_handler.mtk.daloader.daconfig.storage = SimpleNamespace(
        flashtype="emmc",
        ufs=None,
        emmc=SimpleNamespace(cid=b"\x00\x00\x00ABCDEF", user_size=0x1000000, boot1_size=0x400000, boot2_size=0x200000, rpmb_size=0x100000),
        flashsize=0x1000000,
    )
    gpt = SimpleNamespace(sectorsize=4096, partentries=[SimpleNamespace(name="boot_a", sectors=16)])
    dh.da_handler.mtk.daloader.get_gpt.return_value = (b"", gpt)
    app.setStyleSheet(LIGHT_THEME)
    return mtk_gui.MainWindow(thread=MagicMock(), app=app, devhandler=dh, phoneInfo=phone_info, is_dark=False), dh, phone_info


class GuiModulesAuditTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_fdialog_opendir_and_open_filter(self):
        win, _, _ = _make_win(self.app)
        dlg = FDialog(win)
        with patch.object(dlg.fdialog, "getExistingDirectory", return_value="") as mock_dir:
            self.assertIsNone(dlg.opendir("Select folder"))
            mock_dir.assert_called_once()
        with patch.object(dlg.fdialog, "getOpenFileName", return_value=("", "")) as mock_open:
            self.assertIsNone(dlg.open("boot.bin"))
            self.assertIn("*.img", mock_open.call_args.args[3])
        win.close()

    def test_time_estim_uses_60_minutes_per_hour(self):
        est = TimeEstim()
        est.start = time.time() - 7200  # 2h elapsed at 50% -> 2h left (120m)
        txt = est.update(50, 100)
        self.assertTrue(txt.startswith("01h:") or txt.startswith("02h:"), f"Unexpected ETA: {txt}")

    def test_emmc_boot_size_attributes(self):
        storage = SimpleNamespace(
            flashtype="emmc",
            ufs=None,
            emmc=SimpleNamespace(boot1_size=0x400000, boot2_size=0x200000, rpmb_size=0x100000),
            flashsize=0x1000000,
        )
        self.assertEqual(write_flash_size(storage, "boot1"), 0x400000)
        self.assertEqual(write_flash_size(storage, "boot2"), 0x200000)
        self.assertEqual(erase_flash_size(storage, "boot1"), 0x400000)
        self.assertEqual(erase_flash_size(storage, "rpmb"), 0x100000)

    def test_erase_rpmb_calls_erase_rpmb_not_read_rpmb(self):
        win, dh, _ = _make_win(self.app)
        ew = EraseFlashWindow(win.ui, win, dh.da_handler, win.sendToLog)
        toolkit = MagicMock()
        ew.eraseFlashAsync(toolkit, ["rpmb", 0x100000])
        dh.da_handler.mtk.daloader.erase_rpmb.assert_called_once_with()
        dh.da_handler.mtk.daloader.read_rpmb.assert_not_called()
        win.close()

    def test_read_partition_cancel_does_not_leave_buttons_disabled(self):
        win, dh, _ = _make_win(self.app)
        win.getpartitions()
        win.readpartitionCheckboxes["boot_a"]["box"].setChecked(True)
        rw = ReadFlashWindow(win.ui, win, dh.da_handler, win.sendToLog)
        with patch.object(rw.fdialog, "opendir", return_value=None):
            rw.dumpPartition()
        self.assertTrue(win.ui.readpartitionsbtn.isEnabled())
        self.assertTrue(win.ui.readpreloaderbtn.isEnabled())
        win.close()

    def test_write_partition_empty_selection_logs_warning_safely(self):
        win, dh, _ = _make_win(self.app)
        win.getpartitions()
        ww = WriteFlashWindow(win.ui, win, dh.da_handler, win.sendToLog)
        ww.writePartition()
        self.assertTrue(win.ui.writepartbtn.isEnabled())
        self.assertIn("No partitions selected", win.ui.logBox.toPlainText())
        win.close()

    def test_unlock_and_keys_handle_none_results_safely(self):
        win, dh, _ = _make_win(self.app)
        um = UnlockMenu(win.ui, win, dh.da_handler, win.sendToLog)
        um.updateLock({"result": None})
        self.assertIn("no status", win.ui.partProgressText.text().lower())

        km = generateKeysMenu(win.ui, win, dh.da_handler, win.sendToLog)
        km.hwparamFolder = "tmp"
        km.updateKeys({})
        self.assertEqual(win.ui.keystatuslabel.text(), "No keys returned.")

        km.updateKeys({"k1": "v1", "k2": None, "k3": "v3"})
        self.assertEqual(win.ui.keytable.rowCount(), 2)
        win.close()

    def test_update_state_handles_empty_and_zero_sizes(self):
        win, _, _ = _make_win(self.app)
        win.Status = {}
        win.updateState()  # must not raise KeyError

        win.Status = {"totalsize": 0, "currentPartitionSize": 0, "currentPartitionSizeDone": 0, "currentPartition": "boot", "allPartitions": {}}
        win.updateState()  # must not raise ZeroDivisionError

        win.Status = {"currentPartitionSize": 100, "currentPartitionSizeDone": 250, "currentPartition": "boot"}
        win.updateState()
        self.assertEqual(win.ui.partProgress.value(), 100)
        self.assertEqual(win.ui.fullProgress.value(), 100)
        win.close()

    def _with_partitions(self):
        win, dh, _ = _make_win(self.app)
        win.updateGui({"chipset": "MT6833", "bootMode": "Bootrom mode", "daInit": True, "gpt": SimpleNamespace(
            sectorsize=512, partentries=[SimpleNamespace(name=n, sectors=8) for n in ("boot", "nvram", "logo")])})
        self.addCleanup(win.close)
        return win

    def test_changes_need_confirmation(self):
        win = self._with_partitions()
        actions = [
            (win.ui.erasepreloaderbtn, win.eraseflash, "eraseFlash"), (win.ui.eraserpmbbtn, win.eraseflash, "eraseFlash"),
            (win.ui.eraseboot2btn, win.eraseflash, "eraseFlash"), (win.ui.erasepartitionsbtn, win.eraseflash, "erasePartition"),
            (win.ui.writeflashbtn, win.writeflash, "writeFlash"), (win.ui.writepreloaderbtn, win.writeflash, "writeFlash"),
            (win.ui.writeboot2btn, win.writeflash, "writeFlash"), (win.ui.writerpmbbtn, win.writeflash, "writeFlash"),
            (win.ui.writepartbtn, win.writeflash, "writePartition"),
            (win.ui.unlockbutton, win.unlock, "unlock"), (win.ui.lockbutton, win.unlock, "unlock")]
        win.erasepartitionCheckboxes["nvram"]["box"].setChecked(True)
        win.writepartitionCheckboxes["boot"]["box"][0].setChecked(True)
        for button, tool, method in actions:
            with patch.object(tool, method) as run, patch.object(win, "_confirm", return_value=False) as confirm:
                button.click()
                confirm.assert_called_once()
                run.assert_not_called()
                confirm.return_value = True
                button.click()
                run.assert_called_once()

    def test_menus_offer_everything(self):
        win = self._with_partitions()
        texts = [a.text() for m in (win.ui.menuFile, win.ui.menuView) for a in m.actions()]
        for text in ("&Quit", "Dark Mode", "Show log panel"):
            self.assertIn(text, texts)
        win.ui.action_ShowLog.trigger()
        self.assertTrue(win.ui.logPanel.isHidden())
        win.showDebugInfo()
        self.assertFalse(win.ui.logPanel.isHidden())

    def test_known_translations_are_used(self):
        from PySide6.QtCore import QTranslator
        from flashkit.gui.main_window_ui import translate
        translator = QTranslator()
        self.assertTrue(translator.load(os.path.join(os.path.dirname(__file__), "..", "flashkit/gui/i18n/de_DE.qm")))
        self.app.installTranslator(translator)
        self.addCleanup(self.app.removeTranslator, translator)
        self.assertEqual(translate("Load folder"), "Dateien aus Verzeichnis befüllen")
        self.assertEqual(translate("Unlock"), "Entsperren")

    def test_total_progress_from_the_first_partition(self):
        win = self._with_partitions()
        win.Status = {"allPartitions": {"boot": {"size": 10, "done": False}}, "totalsize": 30,
                      "currentPartition": "boot", "currentPartitionSize": 10, "currentPartitionSizeDone": 5}
        win.updateState()
        self.assertFalse(win.ui.fullProgress.isHidden())

    def test_lock_result_stays_visible(self):
        win = self._with_partitions()
        win.unlock.updateLock({"result": (True, "Successfully wrote seccfg.")})
        self.assertEqual(win.ui.partProgressText.text(), "Successfully wrote seccfg.")

    def test_unique_data_is_pointed_out(self):
        win = self._with_partitions()
        self.assertIn("IMEI", win._partition_warnings(["boot", "nvram"]))
        self.assertEqual(win._partition_warnings(["boot"]), "")

    def test_select_all_respects_search(self):
        win = self._with_partitions()
        win.ui.searchErase.setText("boot")
        win.ui.eraseselectallpartitionscheckbox.click()
        self.assertEqual(win._checked_partitions(win.erasepartitionCheckboxes), ["boot"])
        win.ui.searchErase.setText("xyz")
        self.assertFalse(win._no_match_labels[id(win._erase_rows)][0].isHidden())

    def test_partition_map_selects(self):
        win = self._with_partitions()
        win.ui.readMap.clicked.emit("logo")
        self.assertEqual(win._checked_partitions(win.readpartitionCheckboxes), ["logo"])
        self.assertEqual(win.ui.readMap._selected, {"logo"})
        win.ui.readMap.resize(600, 46)
        for name, _size, rect in win.ui.readMap._segments():
            self.assertEqual(win.ui.readMap._at(rect.center().x())[0], name)

    def test_dropped_images_are_assigned_by_name(self):
        win = self._with_partitions()
        with tempfile.TemporaryDirectory() as folder:
            paths = [os.path.join(folder, n) for n in ("boot.img", "logo.txt", "other.img")]
            for path in paths:
                open(path, "wb").close()
            win.assign_images(paths)
        self.assertEqual(win._checked_partitions(win.writepartitionCheckboxes), ["boot"])
        self.assertEqual(win.ui.pageStack.currentIndex(), 2)

    def test_scene_and_steps_show_connected(self):
        win, _, pi = _make_win(self.app)
        pi.update({"chipset": "MT6833", "bootMode": "Bootrom mode", "daInit": True, "cdcInit": True})
        win.updateGui(pi.copy())
        self.assertEqual(win.ui.scene.state, "connected")
        self.assertEqual(win.ui.steps.current, len(win.ui.steps.STEPS))
        win.close()


if __name__ == "__main__":
    unittest.main()
