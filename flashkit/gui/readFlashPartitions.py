import os
import sys
from PySide6.QtCore import QObject, Signal
from flashkit.gui.toolkit import convert_size, FDialog, trap_exc_during_debug, asyncThread, Args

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


class ReadFlashWindow(QObject):
    enableButtonsSignal = Signal()
    disableButtonsSignal = Signal()

    def __init__(self, ui, parent, da_handler, sendToLog):
        super(ReadFlashWindow, self).__init__(parent)
        self.mtkClass = da_handler.mtk
        self.parent = parent
        self.sendToLog = sendToLog
        self.Status = {}
        self.fdialog = FDialog(parent)
        self.da_handler = da_handler
        self.ui = parent.ui
        self._worker = None

    def dumpPartDone(self):
        self.sendToLogSignal.emit("dump done!")

    def selectAll(self):
        if not self.parent.readpartitionCheckboxes:
            return
        checked = self.ui.readselectallcheckbox.isChecked()
        for entry in self.parent.readpartitionCheckboxes.values():
            if not entry['box'].parentWidget().isHidden():  # filtered out by the search
                entry['box'].setChecked(checked)

    def dumpPartition(self):
        if not self.parent.readpartitionCheckboxes:
            self.sendToLog(self.tr("No partitions loaded."))
            return
        selected = [
            (partition, int(entry['size']))
            for partition, entry in self.parent.readpartitionCheckboxes.items()
            if entry['box'].isChecked()
        ]
        dump_gpt = self.ui.readDumpGPTCheckbox.isChecked()
        if not selected and not dump_gpt:
            self.sendToLog(self.tr("No partitions selected to read."))
            return

        dump_folder = self.fdialog.opendir(self.tr("Select output directory"))
        if not dump_folder:
            return

        self.dumpFolder = dump_folder
        self.parent.Status["rpmb"] = False
        self.disableButtonsSignal.emit()
        thread = asyncThread(
            parent=self.parent,
            n=0,
            function=self.dumpPartitionAsync,
            parameters=[selected, dump_folder, dump_gpt],
        )
        thread.sendToLogSignal.connect(self.sendToLog)
        thread.deviceLostSignal.connect(self.parent.on_device_lost)
        thread.failedSignal.connect(self.parent.on_operation_failed)
        thread.update_status_text.connect(self.parent.update_status_text)
        thread.sendUpdateSignal.connect(self.parent.updateState)
        thread.sendToProgressSignal.connect(self.parent.updateProgress)
        self._worker = thread
        thread.start()

    def dumpPartitionAsync(self, toolkit, parameters):
        selected, dump_folder, dump_gpt = parameters
        self.parent.timeEst.init()
        self.parent.timeEstTotal.init()
        self.sendToLogSignal = toolkit.sendToLogSignal
        self.parent.Status["done"] = False
        self.parent.Status["allPartitions"] = {}
        totalsize = sum(size for _, size in selected) + (17 if dump_gpt else 0)
        self.parent.Status["totalsize"] = totalsize
        orig_close = self.da_handler.close
        try:
            self.da_handler.close = self.dumpPartDone  # Ignore the normally used sys.exit
            failed = []
            for partition, psize in selected:
                variables = Args()
                variables.partitionname = partition
                variables.filename = os.path.join(dump_folder, partition + ".bin")
                variables.parttype = None
                variables.offset = None
                variables.length = None
                self.parent.Status["currentPartitionSize"] = psize
                self.parent.Status["currentPartitionSizeDone"] = 0
                self.parent.Status["currentPartition"] = partition
                self.parent.Status["currentPartitionFile"] = variables.filename
                self.parent.Status["allPartitions"][partition] = {"size": psize, "done": False}
                if self.da_handler.handle_da_cmds(self.mtkClass, "r", variables) is False:
                    failed.append(partition)
                self.parent.Status["allPartitions"][partition]['done'] = True
            if dump_gpt:
                variables = Args()
                variables.directory = dump_folder
                variables.parttype = None
                self.parent.Status["allPartitions"]["GPT"] = {"size": 17, "done": False}
                self.parent.Status["currentPartitionSize"] = 17
                self.parent.Status["currentPartitionSizeDone"] = 0
                self.parent.Status["currentPartition"] = "GPT"
                self.da_handler.handle_da_cmds(self.mtkClass, "gpt", variables)
                self.parent.Status["allPartitions"]["GPT"]['done'] = True
            if failed:
                raise RuntimeError(f"Couldn't read {', '.join(failed)}")
        finally:
            self.da_handler.close = orig_close
            self.parent.Status["done"] = True
            self.enableButtonsSignal.emit()

    def dumpFlash(self, parttype):
        storage = getattr(getattr(self.mtkClass, "daloader", None), "daconfig", None)
        storage = getattr(storage, "storage", None)
        self.parttype = parttype
        self.flashsize = _get_flash_size(storage, parttype)
        dump_file = self.fdialog.save(self.parttype + ".bin")
        if not dump_file:
            return

        self.dumpFile = dump_file
        dump_gpt = self.ui.readDumpGPTCheckbox.isChecked()
        self.parent.Status["rpmb"] = (parttype == "rpmb")
        self.parent.Status["totalsize"] = self.flashsize
        self.parent.Status["currentPartitionSize"] = self.flashsize
        self.parent.Status["currentPartitionSizeDone"] = 0
        self.parent.Status["currentPartition"] = parttype
        self.parent.ui.progressCard.setVisible(True)
        self.ui.partProgressText.setText(self.tr("Ready to dump ") + convert_size(self.flashsize))
        self.disableButtonsSignal.emit()
        thread = asyncThread(
            parent=self.parent,
            n=0,
            function=self.dumpFlashAsync,
            parameters=[parttype, dump_file, dump_gpt],
        )
        thread.sendToLogSignal.connect(self.sendToLog)
        thread.deviceLostSignal.connect(self.parent.on_device_lost)
        thread.failedSignal.connect(self.parent.on_operation_failed)
        thread.update_status_text.connect(self.parent.update_status_text)
        thread.sendUpdateSignal.connect(self.parent.updateState)
        thread.sendToProgressSignal.connect(self.parent.updateProgress)
        self._worker = thread
        thread.start()

    def dumpFlashAsync(self, toolkit, parameters):
        parttype, dump_file, dump_gpt = parameters
        self.parent.timeEst.init()
        self.parent.timeEstTotal.init()
        self.sendToLogSignal = toolkit.sendToLogSignal
        self.parent.Status["done"] = False
        orig_close = self.da_handler.close
        try:
            self.da_handler.close = self.dumpPartDone  # Ignore the normally used sys.exit
            variables = Args()
            variables.filename = dump_file
            variables.parttype = parttype
            variables.offset = None
            variables.length = None
            self.parent.Status["dumpFile"] = variables.filename
            if parttype == "rpmb":
                result = self.mtkClass.daloader.read_rpmb(variables.filename)
            else:
                result = self.da_handler.handle_da_cmds(self.mtkClass, "rf", variables)
            if result is False:
                raise RuntimeError(f"Couldn't read {parttype}")
            if dump_gpt:
                gpt_vars = Args()
                gpt_vars.directory = os.path.dirname(dump_file)
                gpt_vars.parttype = None
                self.da_handler.handle_da_cmds(self.mtkClass, "gpt", gpt_vars)
        finally:
            self.da_handler.close = orig_close
            self.parent.Status["done"] = True
            self.enableButtonsSignal.emit()
