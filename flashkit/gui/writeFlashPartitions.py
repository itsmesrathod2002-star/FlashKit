import os
import sys
from PySide6.QtCore import QObject, Signal
from flashkit.gui.toolkit import trap_exc_during_debug, asyncThread, FDialog, Args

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


class WriteFlashWindow(QObject):
    enableButtonsSignal = Signal()
    disableButtonsSignal = Signal()

    def __init__(self, ui, parent, da_handler, sendToLog):
        super(WriteFlashWindow, self).__init__(parent)
        self.mtkClass = da_handler.mtk
        self.parent = parent
        self.sendToLog = sendToLog
        self.fdialog = FDialog(parent)
        self.da_handler = da_handler
        self.ui = ui
        self._worker = None

    def writePartDone(self):
        self.sendToLogSignal.emit("write done!")

    def selectFiles(self):
        if not self.parent.writepartitionCheckboxes:
            self.sendToLog(self.tr("No partitions loaded."))
            return
        folder = self.fdialog.opendir(self.tr("Select input directory"))
        if not folder:
            return
        self.folder = folder
        try:
            files = set(os.listdir(folder))
        except OSError as err:
            self.sendToLog(self.tr(f"Cannot read folder: {err}"))
            return
        matched = 0
        for partition, entry in self.parent.writepartitionCheckboxes.items():
            checkbox, lineedit, button = entry['box']
            for ext in (".bin", ".img"):
                candidate = partition + ext
                if candidate in files:
                    full_path = os.path.join(folder, candidate)
                    if os.path.isfile(full_path):
                        lineedit.setText(full_path)
                        lineedit.setDisabled(False)
                        checkbox.setChecked(True)
                        matched += 1
                        break
        self.sendToLog(self.tr(f"Loaded {matched} matching partition image(s)."))

    def writePartition(self):
        if not self.parent.writepartitionCheckboxes:
            self.sendToLog(self.tr("No partitions loaded."))
            return
        selected = []
        for partition, entry in self.parent.writepartitionCheckboxes.items():
            checkbox, lineedit, button = entry['box']
            if checkbox.isChecked():
                fpath = lineedit.text().strip()
                if not fpath or not os.path.isfile(fpath):
                    self.sendToLog(self.tr(f"Missing image file for {partition}: {fpath or '(empty)'}"))
                    return
                size = min(int(entry['size']), os.stat(fpath).st_size)
                selected.append((partition, fpath, size))
        if not selected:
            self.sendToLog(self.tr("No partitions selected to write."))
            return

        self.parent.Status["rpmb"] = False
        self.disableButtonsSignal.emit()
        thread = asyncThread(parent=self, n=0, function=self.writePartitionAsync, parameters=[selected])
        thread.sendToLogSignal.connect(self.sendToLog)
        thread.deviceLostSignal.connect(self.parent.on_device_lost)
        thread.failedSignal.connect(self.parent.on_operation_failed)
        thread.update_status_text.connect(self.parent.update_status_text)
        thread.sendUpdateSignal.connect(self.parent.updateState)
        thread.sendToProgressSignal.connect(self.parent.updateProgress)
        self._worker = thread
        thread.start()

    def openFile(self, partition, checkbox, lineedit):
        fname = self.fdialog.open(partition + ".bin")
        if fname is None:
            checkbox.setChecked(False)
            lineedit.setText("")
            lineedit.setDisabled(True)
            return ""
        checkbox.setChecked(True)
        lineedit.setText(fname)
        lineedit.setDisabled(False)
        return fname

    def writePartitionAsync(self, toolkit, parameters):
        (selected,) = parameters
        self.parent.timeEst.init()
        self.parent.timeEstTotal.init()
        self.sendToLogSignal = toolkit.sendToLogSignal
        self.parent.Status["done"] = False
        totalsize = sum(size for _, _, size in selected)
        self.parent.Status["totalsize"] = totalsize
        self.parent.Status["allPartitions"] = {
            partition: {"size": size, "done": False}
            for partition, _, size in selected
        }
        orig_close = self.da_handler.close
        try:
            self.da_handler.close = self.writePartDone  # Ignore the normally used sys.exit
            failed = []
            for partition, fpath, size in selected:
                variables = Args()
                variables.partitionname = partition
                variables.filename = fpath
                variables.parttype = "user"
                self.parent.Status["currentPartitionSize"] = size
                self.parent.Status["currentPartitionSizeDone"] = 0
                self.parent.Status["currentPartition"] = partition
                self.parent.Status["currentPartitionFile"] = fpath
                if self.da_handler.handle_da_cmds(self.mtkClass, "w", variables) is False:
                    failed.append(partition)
                self.parent.Status["allPartitions"][partition]['done'] = True
            if failed:
                raise RuntimeError(f"Couldn't write {', '.join(failed)}")
        finally:
            self.da_handler.close = orig_close
            self.parent.Status["done"] = True
            self.enableButtonsSignal.emit()

    def writeFlash(self, parttype):
        write_file = self.fdialog.open(parttype + ".bin")
        if not write_file or not os.path.isfile(write_file):
            return

        storage = getattr(getattr(self.mtkClass, "daloader", None), "daconfig", None)
        storage = getattr(storage, "storage", None)
        self.writeFile = write_file
        self.parttype = parttype
        self.flashsize = _get_flash_size(storage, parttype)
        file_size = os.stat(write_file).st_size
        self.parent.Status["rpmb"] = (parttype == "rpmb")
        self.parent.Status["totalsize"] = file_size
        self.parent.Status["currentPartitionSize"] = file_size
        self.parent.Status["currentPartitionSizeDone"] = 0
        self.parent.Status["currentPartition"] = parttype
        self.disableButtonsSignal.emit()
        thread = asyncThread(parent=self, n=0, function=self.writeFlashAsync, parameters=[parttype, write_file, file_size])
        thread.sendToLogSignal.connect(self.sendToLog)
        thread.deviceLostSignal.connect(self.parent.on_device_lost)
        thread.failedSignal.connect(self.parent.on_operation_failed)
        thread.update_status_text.connect(self.parent.update_status_text)
        thread.sendUpdateSignal.connect(self.parent.updateState)
        thread.sendToProgressSignal.connect(self.parent.updateProgress)
        self._worker = thread
        thread.start()

    def writeFlashAsync(self, toolkit, parameters):
        parttype, write_file, file_size = parameters
        self.parent.timeEst.init()
        self.parent.timeEstTotal.init()
        self.sendToLogSignal = toolkit.sendToLogSignal
        self.parent.Status["done"] = False
        orig_close = self.da_handler.close
        try:
            self.da_handler.close = self.writePartDone  # Ignore the normally used sys.exit
            variables = Args()
            variables.filename = write_file
            variables.parttype = parttype
            self.parent.Status["writeFile"] = write_file
            self.parent.Status["currentPartitionSize"] = file_size
            self.parent.Status["currentPartitionSizeDone"] = 0
            self.parent.Status["currentPartition"] = parttype
            if parttype == "rpmb":
                result = self.mtkClass.daloader.write_rpmb(write_file)
            else:
                result = self.da_handler.handle_da_cmds(self.mtkClass, "wf", variables)
            if result is False:
                raise RuntimeError(f"Couldn't write {parttype}")
        finally:
            self.da_handler.close = orig_close
            self.parent.Status["done"] = True
            self.enableButtonsSignal.emit()
