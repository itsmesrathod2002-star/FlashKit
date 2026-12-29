import math
import os
import sys
import threading
import time
import datetime as dt
from PySide6.QtCore import Signal, QThread, Slot, Property
from PySide6.QtWidgets import QFileDialog, QCheckBox
from traceback import print_exception
from flashkit.config.payloads import PathConfig
from flashkit.Library.Connection.devicehandler import DeviceDisconnectedError, OperationCancelled


class Args:
    """A lightweight stand-in for an argparse Namespace.

    ``handle_da_cmds`` was written to consume an argparse Namespace, where any
    option the user did not pass is ``None``. The GUI fills in the attributes it
    needs and relies on every other one defaulting to ``None`` (e.g. ``args.skip``
    being falsy). Using this instead of ``unittest.mock.Mock`` keeps that exact
    behaviour while keeping the test-only ``unittest`` package out of app startup.
    """

    def __init__(self, **kwargs):
        self.__dict__.update(kwargs)

    def __getattr__(self, name):  # only called when the attribute is not set
        return None


class TimeEstim:
    def __init__(self):
        self.init()

    @staticmethod
    def calcProcessTime(starttime, cur_iter, max_iter):
        telapsed = time.time() - starttime
        if telapsed > 0 and cur_iter > 0:
            testimated = (telapsed / cur_iter) * max_iter
            finishtime = starttime + testimated
            finishtime = dt.datetime.fromtimestamp(finishtime).strftime("%H:%M:%S")  # in time
            return int(telapsed), int(testimated - telapsed), finishtime
        else:
            return 0, 0, ""

    def init(self):
        self.prog = 0
        self.start = time.time()
        self.progtime = time.time()
        self.progpos = 0

    def update(self, pos, total):
        t0 = time.time()
        telapsed, lefttime, finishtime = self.calcProcessTime(self.start, pos, total)
        hinfo = ""
        if lefttime > 0:
            sec = lefttime
            if sec > 60:
                minutes = sec // 60
                sec = sec % 60
                if minutes >= 60:
                    h = minutes // 60
                    minutes = minutes % 60
                    hinfo = "%02dh:%02dm:%02ds" % (h, minutes, sec)
                else:
                    hinfo = "%02dm:%02ds" % (minutes, sec)
            else:
                hinfo = "%02ds" % sec

        self.prog = pos
        self.progpos = pos
        self.progtime = t0
        return hinfo


class CheckBox(QCheckBox):
    def __init__(self, *args):
        super(CheckBox, self).__init__(*args)
        self._readOnly = False

    def isReadOnly(self):
        return self._readOnly

    def mousePressEvent(self, event):
        if self.isReadOnly():
            event.accept()
        else:
            super(CheckBox, self).mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.isReadOnly():
            event.accept()
        else:
            super(CheckBox, self).mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if self.isReadOnly():
            event.accept()
        else:
            super(CheckBox, self).mouseReleaseEvent(event)

    def keyPressEvent(self, event):
        if self.isReadOnly():
            event.accept()
        else:
            super(CheckBox, self).keyPressEvent(event)

    @Slot(bool)
    def setReadOnly(self, state):
        self._readOnly = state

    readOnly = Property(bool, isReadOnly, setReadOnly)


def convert_size(size_bytes):
    if size_bytes <= 0:
        return "0B"
    size_name = ("B", "KB", "MB", "GB", "TB", "PB", "EB", "ZB", "YB")
    i = int(math.floor(math.log(size_bytes, 1024)))
    p = math.pow(1024, i)
    s = round(size_bytes / p, 2)
    return f"{s} {size_name[i]}"


class asyncThread(QThread):
    sendToLogSignal = Signal(str)
    sendUpdateSignal = Signal(dict)
    sendToProgressSignal = Signal(object)
    update_status_text = Signal(str)
    deviceLostSignal = Signal()
    failedSignal = Signal(str)

    def __init__(self, parent, n, function, parameters):
        super(asyncThread, self).__init__(parent)
        # self.n = n
        self.parameters = parameters
        self.function = function

    def run(self):
        try:
            self.function(self, self.parameters)
        except OperationCancelled:
            pass
        except DeviceDisconnectedError:
            self.sendToLogSignal.emit("Error: The phone was disconnected during the operation.")
            self.deviceLostSignal.emit()
        except SystemExit:
            # The library ends the process on fatal errors, which would close the whole app
            self.sendToLogSignal.emit("Error: The operation was aborted, see the messages above.")
            self.failedSignal.emit("Operation failed, see the log.")
        except Exception as e:
            self.sendToLogSignal.emit(f"Error: {type(e).__name__}: {str(e)}")
            self.failedSignal.emit(f"Operation failed: {str(e)}")


class PresenceMonitor(QThread):
    """Watches in the background if the phone is still plugged in."""
    lostSignal = Signal()

    def __init__(self, parent, is_present, is_busy, interval=1.0):
        super().__init__(parent)
        self._is_present = is_present
        self._is_busy = is_busy
        self._interval = interval
        self._stop = threading.Event()

    def stop(self):
        self._stop.set()

    def run(self):
        misses = 0
        while not self._stop.wait(self._interval):
            if self._is_busy():
                # Transfers detect an unplugged phone themselves
                misses = 0
                continue
            misses = 0 if self._is_present() else misses + 1
            if misses >= 2:  # ignore a single failed scan
                if not self._stop.is_set():
                    self.lostSignal.emit()
                return

class FDialog:
    def __init__(self, parent):
        pc = PathConfig()
        self.parent = parent
        self.fdialog = QFileDialog(parent)
        self.lastpath = os.path.dirname(os.path.dirname(pc.scriptpath))
        self.fdialog.setDirectory(self.lastpath)

    def save(self, filename=""):
        fname = os.path.join(self.lastpath, filename)
        self.fdialog.setDirectory(self.lastpath)
        self.fdialog.selectFile(fname)
        ret = self.fdialog.getSaveFileName(self.parent, self.parent.tr("Select output file"), fname,
                                           "Binary dump (*.bin)")
        if ret:
            fname = ret[0]
            if fname != "":
                self.lastpath = os.path.dirname(fname)
                return fname
        return None

    def open(self, filename=""):
        fname = os.path.join(self.lastpath, filename)
        self.fdialog.setDirectory(self.lastpath)
        self.fdialog.selectFile(fname)
        ret = self.fdialog.getOpenFileName(
            self.parent,
            self.parent.tr("Select input file"),
            fname,
            "Binary/Image files (*.bin *.img);;All files (*)",
        )
        if ret:
            if isinstance(ret, tuple):
                fname = os.path.normpath(ret[0])  # fixes backslash problem on windows
                if ret[0] != "":
                    self.lastpath = os.path.dirname(fname)
                    return fname
        return None

    def opendir(self, caption):
        options = QFileDialog.Option(0)
        if sys.platform.startswith('freebsd') or sys.platform.startswith('linux'):
            options |= QFileDialog.Option.DontUseNativeDialog
            options |= QFileDialog.Option.DontUseCustomDirectoryIcons
        fname = os.path.join(self.lastpath)
        self.fdialog.setDirectory(self.lastpath)
        fdir = self.fdialog.getExistingDirectory(self.parent, self.parent.tr(caption), fname, options=options)
        if not fdir:
            return None
        fdir = os.path.normpath(fdir)  # fixes backslash problem on windows
        if fdir != "" and fdir != ".":
            self.lastpath = fdir
            return fdir
        return None


def trap_exc_during_debug(type_, value, traceback):
    print_exception(type_, value, traceback)
    # sendToLog("Error: "+str(value))
    # when app raises uncaught exception, print info
    # print("OH NO")
    # print(args)
    # print(traceback.print_tb(exc_traceback))
    # print(traceback.format_exc())
