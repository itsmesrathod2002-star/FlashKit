import os
import sys
import threading
import time
import unittest
from types import SimpleNamespace
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QMessageBox

import mtk_gui
from flashkit.Library.Connection import usblib
from flashkit.Library.Connection.devicehandler import ConnectProblem, DeviceDisconnectedError
from flashkit.Library.Connection.seriallib import SerialClass
from flashkit.gui.toolkit import asyncThread

GPT = SimpleNamespace(sectorsize=512, partentries=[SimpleNamespace(name="boot_a", sectors=16)])


class ConnectionLifecycleTest(unittest.TestCase):
    """Drives the real window and worker threads with a simulated phone."""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.plugged = threading.Event()
        self.da_ok = True
        self.init_error = None
        self.problem = None
        self.gpt_threads = []
        test = self

        def init(preloader, *_, **__):
            port = preloader.mtk.port
            port._report_state("waiting")
            while not test.plugged.wait(0.02):
                if test.problem:
                    port._report_state("problem", test.problem)
                port.cdc.check_cancelled()
            port.cdc._usb_id = (0x0E8D, 3, 1, 5)
            port._report_state("detected")
            if test.init_error:
                raise test.init_error
            preloader.mtk.config.init_hwcode(0x766)
            preloader.mtk.config.target_config = {"sbc": False, "sla": False, "daa": False}
            port.cdc.connected = True
            return True

        def configure(handler, mtk):
            mtk.daloader.get_gpt = lambda *a: (test.gpt_threads.append(threading.get_ident()), (b"", GPT))[1]
            mtk.config.is_brom = True
            return mtk if test.da_ok else None

        for target, name, new in (
                (mtk_gui.Mtk.__init__.__globals__["Preloader"], "init", init),
                (mtk_gui.DaHandler, "configure_da", configure),
                (usblib.UsbClass, "is_present", lambda cdc: test.plugged.is_set()),
                (usblib.UsbClass, "close", lambda cdc, reset=False: setattr(cdc, "connected", False))):
            patcher = mock.patch.object(target, name, new)
            patcher.start()
            self.addCleanup(patcher.stop)

        self.handler = mtk_gui.DeviceHandler(parent=self.app)
        self.win = mtk_gui.MainWindow(thread=None, app=self.app, devhandler=self.handler, phoneInfo={})
        self.handler.sendToLogSignal.connect(self.win.sendToLog)
        self.win.setdevhandler(self.handler)
        self.addCleanup(self.win.shutdown)
        self.win.start_connection()

    def wait_for(self, condition, message, timeout=8):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            self.app.processEvents()
            if condition():
                return
            time.sleep(0.01)
        self.fail(message)

    def pill(self):
        return self.win.ui.statusPill.property("state")

    def connect_phone(self):
        self.plugged.set()
        self.wait_for(lambda: self.pill() == "connected", "not connected")

    def test_connect_unplug_reconnect(self):
        self.wait_for(lambda: self.pill() == "waiting", "not waiting")
        self.connect_phone()
        self.assertNotIn(threading.get_ident(), self.gpt_threads)
        self.assertEqual(list(self.win.readpartitionCheckboxes), ["boot_a"])
        first_mtk = self.handler.da_handler.mtk

        self.plugged.clear()
        self.wait_for(lambda: self.pill() == "waiting", "unplugging not detected")
        self.assertIn("disconnected", self.win.ui.phoneInfoTextbox.text())
        self.assertFalse(any(b.isEnabled() for b in self.win.ui.navButtons[1:]))
        self.assertEqual(self.win.ui.pageStack.currentIndex(), 0)

        self.connect_phone()
        self.assertIsNot(self.handler.da_handler.mtk, first_mtk)
        self.assertIs(self.win.readflash.mtkClass, self.handler.da_handler.mtk)
        with mock.patch.object(self.win.unlock, "unlock") as unlock, \
                mock.patch.object(self.win, "_confirm", side_effect=[False, True]):
            self.win.ui.unlockbutton.click()
            unlock.assert_not_called()
            self.win.ui.unlockbutton.click()
            unlock.assert_called_once_with("unlock")  # not once per connection

    def test_failure_offers_retry(self):
        self.da_ok = False
        self.plugged.set()
        self.wait_for(lambda: self.pill() == "error", "error not shown")
        self.assertFalse(self.win.ui.retryBtn.isHidden())
        self.assertIn("download agent", self.win.ui.phoneDebugInfoTextbox.text())
        self.da_ok = True
        self.wait_for(lambda: not self.win._connection_active, "worker still running")
        self.win.ui.retryBtn.click()
        self.wait_for(lambda: self.pill() == "connected", "retry failed")
        self.assertTrue(self.win.ui.retryBtn.isHidden())

    def test_library_exit_and_exceptions_are_shown(self):
        for error in (SystemExit(1), DeviceDisconnectedError(), ValueError("bad")):
            self.init_error = error
            self.plugged.set()
            self.wait_for(lambda: self.pill() == "error" and not self.win._connection_active, repr(error))
            self.plugged.clear()
            self.wait_for(lambda: self.pill() == "waiting", "no automatic restart after unplugging")

    def test_serial_port_change_rebuilds_connection(self):
        self.assertIsInstance(self.handler.da_handler.mtk.port.cdc, usblib.UsbClass)
        self.win.ui.iotcheck.click()
        with mock.patch.object(mtk_gui.SerialPortDialog, "get_serial_port", return_value="COM9"):
            self.win.openserialportdialog()
        self.wait_for(lambda: isinstance(self.handler.da_handler.mtk.port.cdc, SerialClass), "still USB")
        self.assertEqual(self.handler.da_handler.mtk.port.cdc.portname, "COM9")
        self.assertTrue(self.handler.da_handler.mtk.config.iot)
        self.win.clearSerialPort()
        self.wait_for(lambda: isinstance(self.handler.da_handler.mtk.port.cdc, usblib.UsbClass), "still serial")

    def test_problem_is_shown(self):
        self.problem = ConnectProblem.MULTIPLE
        self.wait_for(lambda: self.pill() == "error", "problem not shown")
        self.assertIn("More than one phone", self.win.ui.phoneInfoTextbox.text())

    def _run_operation(self, function):
        def worker(*args):
            try:
                function(*args)
            finally:
                self.win.readflash.enableButtonsSignal.emit()  # same order as the real workers

        self.win.disablebuttons()
        thread = asyncThread(self.win, 0, worker, [])
        thread.sendToLogSignal.connect(self.win.sendToLog)
        thread.deviceLostSignal.connect(self.win.on_device_lost)
        thread.failedSignal.connect(self.win.on_operation_failed)
        self.win.readflash._worker = thread
        thread.start()

    def test_unplug_during_operation(self):
        self.connect_phone()

        def operation(*_):
            self.plugged.clear()
            raise DeviceDisconnectedError()

        self.wait_for(lambda: not self.win._connection_active, "worker still running")
        self._run_operation(operation)
        self.wait_for(lambda: self.pill() == "waiting", "app didn't recover")

    def test_library_exit_in_operation_keeps_app_alive(self):
        self.connect_phone()
        self._run_operation(lambda *_: sys.exit(1))
        self.wait_for(lambda: "failed" in self.win.ui.partProgressText.text(), "failure not shown")
        self.assertEqual(self.pill(), "connected")

    def test_close_asks_during_operation(self):
        self.connect_phone()
        self.win.show()
        self.win.disablebuttons()
        with mock.patch.object(QMessageBox, "warning", return_value=QMessageBox.StandardButton.No) as warning:
            self.assertFalse(self.win.close())
            warning.return_value = QMessageBox.StandardButton.Yes
            self.assertTrue(self.win.close())

    def test_shutdown_while_waiting_is_fast(self):
        started = time.monotonic()
        self.win.shutdown()
        self.assertLess(time.monotonic() - started, 2)


if __name__ == "__main__":
    unittest.main()
