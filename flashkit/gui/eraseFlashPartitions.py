import sys
from PySide6.QtCore import QObject, Signal
from flashkit.gui.toolkit import FDialog, trap_exc_during_debug, asyncThread, Args

sys.excepthook = trap_exc_during_debug


def _get_flash_size(storage, parttype: str) -> int:
    if storage is None:
        return 0
    if parttype == "user":
        return int(getattr(storage, "flashsize", 0) or 0)
    flashtype = getattr(storage, "flashtype", "")
    if flashtype == "ufs" and getattr(storage, "ufs", None) is not None:
        if parttype in ("rpmb", "boot1"):
            return int(getattr(storage.ufs, "lu1_size", 0) or 0)
        if parttype == "boot2":
            return int(getattr(storage.ufs, "lu2_size", 0) or 0)
    elif getattr(storage, "emmc", None) is not None:
        if parttype == "rpmb":
            return int(getattr(storage.emmc, "rpmb_size", 0) or 0)
        if parttype == "boot1":
            return int(getattr(storage.emmc, "boot1_size", 0) or 0)
        if parttype == "boot2":
            return int(getattr(storage.emmc, "boot2_size", 0) or 0)
    return 0


class EraseFlashWindow(QObject):
    enableButtonsSignal = Signal()
    disableButtonsSignal = Signal()

    def __init__(self, ui, parent, da_handler, sendToLog):
        super(EraseFlashWindow, self).__init__(parent)
        self.mtkClass = da_handler.mtk
        self.parent = parent
        self.sendToLog = sendToLog
        self.fdialog = FDialog(parent)
        self.da_handler = da_handler
        self.ui = ui
        self._worker = None

    def erasePartDone(self):
        self.sendToLogSignal.emit("erase done!")

    def selectAll(self):
        if not self.parent.erasepartitionCheckboxes:
            return
        checked = self.ui.eraseselectallpartitionscheckbox.isChecked()
        for entry in self.parent.erasepartitionCheckboxes.values():
            if not entry['box'].parentWidget().isHidden():  # filtered out by the search
                entry['box'].setChecked(checked)

    def erasePartition(self):
        if not self.parent.erasepartitionCheckboxes:
            self.sendToLog(self.tr("No partitions loaded."))
            return
        selected = [
            (partition, int(entry['size']))
            for partition, entry in self.parent.erasepartitionCheckboxes.items()
            if entry['box'].isChecked()
        ]
        if not selected:
            self.sendToLog(self.tr("No partitions selected to erase."))
            return

        self.parent.Status["rpmb"] = False
        self.disableButtonsSignal.emit()
        thread = asyncThread(parent=self.parent, n=0, function=self.erasePartitionAsync, parameters=[selected])
        thread.sendToLogSignal.connect(self.sendToLog)
        thread.deviceLostSignal.connect(self.parent.on_device_lost)
        thread.failedSignal.connect(self.parent.on_operation_failed)
        thread.update_status_text.connect(self.parent.update_status_text)
        thread.sendUpdateSignal.connect(self.parent.updateState)
        thread.sendToProgressSignal.connect(self.parent.updateProgress)
        self._worker = thread
        thread.start()

    def eraseFlash(self, parttype):
        storage = getattr(getattr(self.mtkClass, "daloader", None), "daconfig", None)
        storage = getattr(storage, "storage", None)
        self.parttype = parttype
        self.flashsize = _get_flash_size(storage, parttype)
        self.parent.Status["rpmb"] = (parttype == "rpmb")
        self.parent.Status["totalsize"] = self.flashsize
        self.parent.Status["currentPartitionSize"] = self.flashsize
        self.parent.Status["currentPartitionSizeDone"] = 0
        self.parent.Status["currentPartition"] = parttype
        self.disableButtonsSignal.emit()
        thread = asyncThread(parent=self, n=0, function=self.eraseFlashAsync, parameters=[parttype, self.flashsize])
        thread.sendToLogSignal.connect(self.sendToLog)
        thread.deviceLostSignal.connect(self.parent.on_device_lost)
        thread.failedSignal.connect(self.parent.on_operation_failed)
        thread.update_status_text.connect(self.parent.update_status_text)
        thread.sendUpdateSignal.connect(self.parent.updateState)
        thread.sendToProgressSignal.connect(self.parent.updateProgress)
        self._worker = thread
        thread.start()

    def eraseFlashAsync(self, toolkit, parameters):
        parttype, flashsize = parameters
        self.parent.timeEst.init()
        self.parent.timeEstTotal.init()
        self.sendToLogSignal = toolkit.sendToLogSignal
        self.parent.Status["done"] = False
        orig_close = self.da_handler.close
        try:
            self.da_handler.close = self.erasePartDone  # Ignore the normally used sys.exit
            self.parent.Status["currentPartitionSize"] = flashsize
            self.parent.Status["currentPartitionSizeDone"] = 0
            self.parent.Status["currentPartition"] = parttype
            if parttype == "rpmb":
                result = self.mtkClass.daloader.erase_rpmb()
            else:
                variables = Args()
                variables.partitionname = parttype
                variables.parttype = parttype
                result = self.da_handler.handle_da_cmds(self.mtkClass, "e", variables)
            if result is False:
                raise RuntimeError(f"Couldn't erase {parttype}")
        finally:
            self.da_handler.close = orig_close
            self.parent.Status["done"] = True
            self.enableButtonsSignal.emit()

    def erasePartitionAsync(self, toolkit, parameters):
        (selected,) = parameters
        self.parent.timeEst.init()
        self.parent.timeEstTotal.init()
        self.sendToLogSignal = toolkit.sendToLogSignal
        self.parent.Status["done"] = False
        totalsize = sum(size for _, size in selected)
        self.parent.Status["totalsize"] = totalsize
        self.parent.Status["allPartitions"] = {
            partition: {"size": size, "done": False}
            for partition, size in selected
        }
        orig_close = self.da_handler.close
        try:
            self.da_handler.close = self.erasePartDone  # Ignore the normally used sys.exit
            failed = []
            for partition, psize in selected:
                variables = Args()
                variables.partitionname = partition
                variables.parttype = None
                self.parent.Status["currentPartitionSize"] = psize
                self.parent.Status["currentPartitionSizeDone"] = 0
                self.parent.Status["currentPartition"] = partition
                if self.da_handler.handle_da_cmds(self.mtkClass, "e", variables) is False:
                    failed.append(partition)
                self.parent.Status["allPartitions"][partition]['done'] = True
            if failed:
                raise RuntimeError(f"Couldn't erase {', '.join(failed)}")
        finally:
            self.da_handler.close = orig_close
            self.parent.Status["done"] = True
            self.enableButtonsSignal.emit()
