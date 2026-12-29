from PySide6.QtCore import Slot, QObject, Signal
from PySide6.QtWidgets import QTableWidgetItem
from flashkit.gui.toolkit import trap_exc_during_debug, asyncThread, FDialog
from flashkit.Library.DA.mtk_da_handler import DaHandler
import os
import sys
import json

sys.excepthook = trap_exc_during_debug


class UnlockMenu(QObject):
    enableButtonsSignal = Signal()
    disableButtonsSignal = Signal()

    def __init__(self, ui, parent, da_handler: DaHandler, sendToLog):
        super(UnlockMenu, self).__init__(parent)
        self.parent = parent
        self.ui = ui
        self.fdialog = FDialog(parent)
        self.mtkClass = da_handler.mtk
        self.sendToLog = sendToLog
        self.da_handler = da_handler
        self._worker = None

    @Slot(dict)
    def updateLock(self, payload):
        result_tuple = payload.get("result") if isinstance(payload, dict) else None
        if isinstance(result_tuple, (tuple, list)) and len(result_tuple) >= 2:
            message = str(result_tuple[1])
        else:
            message = self.tr("Bootloader operation finished with no status.")
        self.sendToLog(self.tr(message))
        self.enableButtonsSignal.emit()
        self.ui.partProgressText.setText(message)  # after "Done."

    def unlock(self, unlockflag):
        self.disableButtonsSignal.emit()
        self.ui.partProgressText.setText(self.tr(f"Running bootloader {unlockflag}..."))
        thread = asyncThread(self.parent, 0, self.UnlockAsync, [unlockflag])
        thread.sendToLogSignal.connect(self.sendToLog)
        thread.deviceLostSignal.connect(self.parent.on_device_lost)
        thread.failedSignal.connect(self.parent.on_operation_failed)
        thread.sendUpdateSignal.connect(self.updateLock)
        self._worker = thread
        thread.start()

    def UnlockAsync(self, toolkit, parameters):
        res = None
        try:
            toolkit.sendToLogSignal.emit(self.tr("Bootloader: ") + parameters[0])
            res = self.mtkClass.daloader.seccfg(parameters[0])
        finally:
            self.parent.Status["result"] = res
            self.parent.Status["done"] = True
            toolkit.sendUpdateSignal.emit({"result": res})


class generateKeysMenu(QObject):
    enableButtonsSignal = Signal()
    disableButtonsSignal = Signal()

    def __init__(self, ui, parent, da_handler: DaHandler, sendToLog):
        super(generateKeysMenu, self).__init__(parent)
        self.parent = parent
        self.ui = ui
        self.fdialog = FDialog(parent)
        self.mtkClass = da_handler.mtk
        self.sendToLog = sendToLog
        self.da_handler = da_handler
        self.hwparamFolder = ""
        self._worker = None

    @Slot(dict)
    def updateKeys(self, payload):
        result = payload if isinstance(payload, dict) else {}
        if not result:
            self.ui.keystatuslabel.setText(self.tr("No keys returned."))
            self.sendToLog(self.tr("Key generation returned no data."))
            self.enableButtonsSignal.emit()
            return

        path = os.path.join(self.hwparamFolder, "hwparam.json")
        self.ui.keystatuslabel.setText(self.tr(f"Keys saved to {path}."))
        items = [(str(k), str(v)) for k, v in result.items() if v is not None]
        self.ui.keytable.setSortingEnabled(False)
        self.ui.keytable.setRowCount(len(items))
        self.ui.keytable.setColumnCount(2)
        for row_idx, (key, val) in enumerate(items):
            self.ui.keytable.setItem(row_idx, 0, QTableWidgetItem(key))
            self.ui.keytable.setItem(row_idx, 1, QTableWidgetItem(val))
        self.ui.keytable.setSortingEnabled(True)
        self.sendToLog(self.tr("Keys generated!"))
        self.enableButtonsSignal.emit()

    def generateKeys(self):
        hwparamFolder = self.fdialog.opendir(self.tr("Select output directory"))
        if not hwparamFolder:
            return
        self.ui.keystatuslabel.setText(self.tr("Generating..."))
        self.mtkClass.config.set_hwparam_path(hwparamFolder)
        self.hwparamFolder = hwparamFolder
        self.disableButtonsSignal.emit()
        thread = asyncThread(self.parent, 0, self.generateKeysAsync, [hwparamFolder])
        thread.sendToLogSignal.connect(self.sendToLog)
        thread.deviceLostSignal.connect(self.parent.on_device_lost)
        thread.failedSignal.connect(self.parent.on_operation_failed)
        thread.sendUpdateSignal.connect(self.updateKeys)
        self._worker = thread
        thread.start()

    def generateKeysAsync(self, toolkit, parameters):
        res = None
        try:
            toolkit.sendToLogSignal.emit(self.tr("Generating keys"))
            res = self.mtkClass.daloader.keys()
            if isinstance(res, dict) and res:
                with open(os.path.join(parameters[0], "hwparam.json"), "w", encoding="utf-8") as wf:
                    wf.write(json.dumps(res))
        finally:
            self.parent.Status["result"] = res
            self.parent.Status["done"] = True
            toolkit.sendUpdateSignal.emit(res if isinstance(res, dict) else {})
