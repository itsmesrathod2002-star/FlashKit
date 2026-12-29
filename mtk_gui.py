#!/usr/bin/env python3
# MTK Flash Client (c) B.Kerler, G.Kreileman 2021.
# Licensed under GPLv3 License
import sys
import time
import threading
import logging
import ctypes
from binascii import hexlify
from functools import partial
from PySide6.QtCore import Qt, Signal, QObject, QSize, QTranslator, QLocale, QLibraryInfo, Slot, QCoreApplication, \
    QSettings, QTimer
from PySide6.QtGui import QTextOption, QAction, QActionGroup
from PySide6.QtWidgets import QMainWindow, QApplication, QWidget, QCheckBox, QVBoxLayout, QHBoxLayout, QLineEdit, \
    QPushButton, QDialog, QListWidgetItem, QLabel, QFileDialog, QButtonGroup, QScrollArea, \
    QMessageBox

from flashkit.Library.mtk_class import Mtk
from flashkit.Library.Connection.devicehandler import DeviceDisconnectedError, OperationCancelled
from flashkit.Library.DA.mtk_da_handler import DaHandler
from flashkit.chipset.detect import detect_family
from flashkit.chipset.registry import QUALCOMM
from flashkit.Library.Partitions.gpt import GptSettings
from flashkit.Library.mtk_main import Main
from flashkit.config.mtk_config import MtkConfig

from flashkit.gui.readFlashPartitions import ReadFlashWindow
from flashkit.gui.writeFlashPartitions import WriteFlashWindow
from flashkit.gui.eraseFlashPartitions import EraseFlashWindow
from flashkit.gui.toolsMenu import generateKeysMenu, UnlockMenu
from flashkit.gui.toolkit import asyncThread, PresenceMonitor, trap_exc_during_debug, convert_size, CheckBox, FDialog, TimeEstim, Args
from flashkit.config.payloads import PathConfig
from flashkit.gui.main_window_ui import Ui_MainWindow, translate
from flashkit.gui.qc_serial_dialog_ui import Ui_SerialPortDialog
from flashkit.gui.icon_loader import svg_icon, svg_pixmap, app_logo_icon
from flashkit.gui.log_highlighter import LogHighlighter
from flashkit.gui.themes import DARK_THEME, LIGHT_THEME, palette
import os
import serial.tools.list_ports


lock = threading.Lock()

os.environ['QT_MAC_WANTS_LAYER'] = '1'  # This fixes a bug in pyside2 on MacOS Big Sur
# TO do Move all GUI modifications to signals!
# install exception hook: without this, uncaught exception would cause application to exit
sys.excepthook = trap_exc_during_debug

# Initiate MTK classes
variables = Args()
variables.cmd = "stage"
variables.debugmode = True
path = PathConfig()
# if sys.platform.startswith('darwin'):
#    config.ptype = "kamakiri" #Temp for Mac testing
MtkTool = Main(variables)

class SerialPortDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.ui = Ui_SerialPortDialog()
        self.ui.setupUi(self)
        self.ui.dialogTitle.setProperty("qcRole", "pageTitle")
        self.ui.dialogSubtitle.setProperty("qcRole", "subtitle")
        self.ui.ok_button.setProperty("qcRole", "primaryBtn")
        fg = palette(getattr(parent, "_is_dark", False))["text"]
        self.ui.refresh_button.setIcon(svg_icon("act_refresh", 15, fg))
        self.port_list = self.ui.port_list
        self.ok_button = self.ui.ok_button
        self.selected_port = ""

        self.ui.refresh_button.clicked.connect(self.refresh_ports)
        self.ui.ok_button.clicked.connect(self.accept)
        self.ui.cancel_button.clicked.connect(self.reject)
        self.port_list.itemSelectionChanged.connect(self.update_ok_button)
        self.refresh_ports()

    def refresh_ports(self):
        self.port_list.clear()
        ports = serial.tools.list_ports.comports()

        if not ports:
            item = QListWidgetItem("No serial ports found")
            item.setFlags(Qt.ItemFlag.NoItemFlags)  # Make it unselectable
            self.port_list.addItem(item)
            self.ok_button.setEnabled(False)
            return

        for port in sorted(ports, key=lambda x: x.device):
            # Show device name and description
            display_text = f"{port.device}"
            if port.description and port.description != "n/a":
                display_text += f" - {port.description}"
            if port.manufacturer:
                display_text += f" ({port.manufacturer})"

            item = QListWidgetItem(display_text)
            item.setData(Qt.ItemDataRole.UserRole, port.device)  # Store actual device path
            self.port_list.addItem(item)

        # Select first port by default if available
        if self.port_list.count() > 0:
            self.port_list.setCurrentRow(0)

        self.update_ok_button()

    def update_ok_button(self):
        has_selection = self.port_list.currentItem() is not None and \
                        self.port_list.currentItem().data(Qt.ItemDataRole.UserRole) is not None
        self.ok_button.setEnabled(has_selection)

    def accept(self):
        current_item = self.port_list.currentItem()
        if current_item and current_item.data(Qt.ItemDataRole.UserRole):
            self.selected_port = current_item.data(Qt.ItemDataRole.UserRole)
        super().accept()

    def reject(self):
        self.selected_port = ""
        super().reject()

    @staticmethod
    def get_serial_port(parent=None):
        """
        Static method to show the dialog and return the selected port.
        Returns:
            str: Selected port (e.g., '/dev/ttyUSB0' or 'COM3'), or '' if cancelled/no selection
        """
        dialog = SerialPortDialog(parent)
        result = dialog.exec()
        return dialog.selected_port if result == QDialog.DialogCode.Accepted else ""

class DeviceHandler(QObject):
    sendToLogSignal = Signal(str)
    update_status_text = Signal(str)
    sendToProgressSignal = Signal(object)
    connectionStateSignal = Signal(str, str, str)  # state, title, text
    da_handler = None

    def __init__(self, parent, preloader: str = None, loader: str = None, loglevel=logging.INFO, *args, **kwargs):
        logchannel = kwargs.pop("logchannel", "UART")
        super().__init__(parent, *args, **kwargs)
        self.loglevel = loglevel
        self.logchannel = logchannel
        # Choices of the user, they survive a reconnect. Everything else is
        # rebuilt per connection, so no data of the previous phone is reused.
        self.options = {"loader": loader, "preloader": preloader, "preloader_filename": None,
                        "iot": False, "serialportname": None,
                        "qc_loader": None, "qc_storage": "ufs"}
        self.cancel_event = threading.Event()
        # Qualcomm EDL state, set by the connection worker when one is found.
        self.family = None
        self.qc_client = None
        self.qc_adapter = None
        self.reset()

    def set_option(self, name, value):
        self.options[name] = value

    @property
    def active_backend(self):
        """The backend the GUI panels should drive: the Qualcomm adapter when a
        Qualcomm device is connected, otherwise the MediaTek DA handler."""
        if self.family == QUALCOMM and self.qc_adapter is not None:
            return self.qc_adapter
        return self.da_handler

    def reset(self):
        """Prepare a new connection."""
        self.close_port()
        self.cancel_event = threading.Event()
        self.family = None
        self.qc_client = None
        self.qc_adapter = None
        config = MtkConfig(loglevel=logging.INFO, gui=self.sendToLogSignal, guiprogress=self.sendToProgressSignal,
                           update_status_text=self.update_status_text)
        config.connection_state = self.connectionStateSignal
        config.cancel_event = self.cancel_event
        config.gpt_settings = GptSettings(gpt_num_part_entries='0', gpt_part_entry_size='0',
                                          gpt_part_entry_start_lba='0')  # This actually sets the right GPT settings..
        config.reconnect = True
        config.uartloglevel = 2
        config.logchannel = self.logchannel
        config.loader = self.options["loader"]
        config.preloader = self.options["preloader"]
        config.preloader_filename = self.options["preloader_filename"]
        config.iot = self.options["iot"]
        config.write_preloader_to_file = False
        mtk = Mtk(config=config, loglevel=logging.INFO, serialportname=self.options["serialportname"])
        self.da_handler = DaHandler(mtk, self.loglevel)

    def cancel(self):
        self.cancel_event.set()

    def is_present(self) -> bool:
        if self.family == QUALCOMM and self.qc_client is not None:
            return self.qc_client.usb.is_present()
        return self.da_handler.mtk.port.cdc.is_present()

    def close_port(self):
        if self.qc_client is not None:
            try:
                self.qc_client.usb.close()
            except Exception as err:
                self.sendToLogSignal.emit(f"Closing the EDL port failed: {err}")
        if self.da_handler is not None:
            try:
                self.da_handler.mtk.port.close()
            except Exception as err:
                self.sendToLogSignal.emit(f"Closing the port failed: {err}")


QUALCOMM_NO_LOADER_HINT = (
    "Qualcomm EDL device detected (USB 05c6). Select a signed Firehose programmer "
    "for this device under File ▸ \"Select Qualcomm EDL loader…\", then reconnect.")


def _connect_qualcomm(thread, devhandler, update):
    """Bring up a Qualcomm EDL device: upload the Firehose programmer, configure
    it, read the partition table, and expose the panels' Qualcomm backend."""
    loader = devhandler.options.get("qc_loader")
    if not loader or not os.path.exists(loader):
        update(cantConnect=True, family=QUALCOMM, errorText=QUALCOMM_NO_LOADER_HINT)
        return
    from flashkit.qualcomm.client import QualcommClient
    from flashkit.qualcomm.da_adapter import QualcommDaAdapter

    storage = devhandler.options.get("qc_storage", "ufs")
    sector_size = 4096 if storage == "ufs" else 512
    try:
        client = QualcommClient(loglevel=devhandler.loglevel)
        devhandler.qc_client = client
        devhandler.family = QUALCOMM
        if not client.connect():
            update(cantConnect=True, family=QUALCOMM,
                   errorText="Couldn't open the Qualcomm EDL device. Reconnect it in EDL (9008) mode.")
            return
        update(cdcInit=True, family=QUALCOMM, chipset="Qualcomm EDL")
        with open(loader, "rb") as fh:
            programmer = fh.read()
        client.setup(programmer, storage=storage, sector_size=sector_size)
        # Scan every LUN so partitions from all of them are listed, each tagged
        # with its LUN; operations then resolve to the right LUN automatically.
        client.scan_partitions()
        gpt = client.combined_gpt()
        devhandler.qc_adapter = QualcommDaAdapter(
            client, sendlog=thread.sendToLogSignal.emit,
            progress=devhandler.sendToProgressSignal.emit)
        update(daInit=True, family=QUALCOMM, chipset="Qualcomm EDL (Firehose)",
               bootMode="EDL mode", gpt=gpt)
    except Exception as err:
        thread.sendToLogSignal.emit(f"Qualcomm connection error: {type(err).__name__}: {err}")
        devhandler.close_port()
        update(cantConnect=True, family=QUALCOMM,
               errorText="Couldn't bring up the Qualcomm device. Check the loader and storage type, then reconnect.")


def getDevInfo(thread, parameters):
    """Worker: wait for a phone, connect, upload the DA and read the partition table."""
    _loglevel, phone_info, devhandler = parameters
    da_handler = devhandler.da_handler
    mtk = da_handler.mtk

    def update(**values):
        with lock:
            phone_info.update(values)
            info = phone_info.copy()
        thread.sendUpdateSignal.emit(info)

    def chipset(mtk_class):
        chipconfig = mtk_class.config.chipconfig
        return f"{chipconfig.name} ({chipconfig.description})"

    # Vendor auto-detect: a Qualcomm device speaks EDL, not the MediaTek
    # protocol, so running the MediaTek handshake on it would only fail
    # confusingly. Route it to the EDL backend instead.
    try:
        family = detect_family()
    except Exception:
        family = None
    if family == QUALCOMM:
        _connect_qualcomm(thread, devhandler, update)
        return

    error = None
    try:
        # Always do a fresh handshake: a saved .state may belong to another phone
        if not mtk.preloader.init():
            error = "The phone doesn't respond correctly. Unplug it, power it off and reconnect."
        else:
            update(cdcInit=True, chipset=chipset(mtk))
            mtk = da_handler.connect(mtk)
            if mtk is not None:
                mtk = da_handler.configure_da(mtk)
            if mtk is None:
                error = "Couldn't start the download agent (DA). See the log, then reconnect the phone."
            else:
                da_handler.mtk = mtk
                mtk.port.cdc.raise_on_disconnect = True
                _, gpt = mtk.daloader.get_gpt()
                if mtk.config.is_brom:
                    boot_mode = "Bootrom mode"
                elif mtk.config.chipconfig.damode:
                    boot_mode = "DA mode"
                else:
                    boot_mode = "Preloader mode"
                update(daInit=True, chipset=chipset(mtk), bootMode=boot_mode, gpt=gpt)
    except OperationCancelled:
        devhandler.close_port()
        return
    except DeviceDisconnectedError:
        error = "The phone was disconnected while connecting. Check the cable and reconnect it."
    except SystemExit:
        error = "Connecting failed. See the log, then reconnect the phone."
    except Exception as err:
        thread.sendToLogSignal.emit(f"Connection error: {type(err).__name__}: {err}")
        error = "Connecting failed. See the log, then reconnect the phone."
    if error is not None:
        devhandler.close_port()
        update(cantConnect=True, errorText=error)


def load_translations(application):
    # Load application translations and the QT base translations for the current locale
    locale = QLocale.system()
    translator = QTranslator(application)
    directory = os.path.dirname(__file__)
    lang = f'flashkit/gui/i18n/{locale.name()}'
    if locale.name() == "en_NL":
        lang = lang.replace("en_NL", "nl_NL")
    # lang = 'flashkit/gui/i18n/fr_FR'
    # lang = 'flashkit/gui/i18n/de_DE'
    # lang = 'flashkit/gui/i18n/en_GB'
    # lang = 'flashkit/gui/i18n/es_ES'
    if translator.load(lang, directory):
        application.installTranslator(translator)

    translations_path = QLibraryInfo.path(QLibraryInfo.TranslationsPath)
    base_translator = QTranslator(application)
    if base_translator.load(locale, "qtbase", "_", translations_path):
        application.installTranslator(base_translator)


# Can't be restored from a firmware package
UNIQUE_PARTITIONS = {"nvram", "nvdata", "nvcfg", "persist", "proinfo", "protect1", "protect2", "protect_f",
                     "protect_s", "seccfg"}
# The phone doesn't start without them
BOOT_PARTITIONS = {"preloader", "preloader_a", "preloader_b", "pgpt", "lk", "lk_a", "lk_b", "tee1", "tee2"}


class MainWindow(QMainWindow):
    def __init__(self, thread, app, devhandler:DeviceHandler, phoneInfo, loglevel=logging.INFO, is_dark=False):
        super(MainWindow, self).__init__()
        self.phoneInfo = phoneInfo
        self.loglevel = loglevel
        self.app = app
        self._is_dark = is_dark
        self._log_expanded = True
        self._log_line_count = 0
        self._last_log_message = ""
        self._saved_log_height = 190
        self._device_info_raw = {}
        self._read_rows = {}
        self._write_rows = {}
        self._erase_rows = {}
        self._write_clear_btns = []
        self._no_match_labels = {}
        self.readpartitionCheckboxes = None
        self.writepartitionCheckboxes = None
        self.erasepartitionCheckboxes = None
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)
        self.ui.splitter = self.ui.mainSplitter
        self.ui.tabWidget = self.ui.pageStack
        self.ui.debugtab = self.ui.logPanel
        self.ui.logBox.setWordWrapMode(QTextOption.WrapMode.NoWrap)
        self.ui.logHighlighter = LogHighlighter(self.ui.logBox.document(), is_dark=is_dark)

        # Wrap fixed-content pages (Connection & Flash Tools) in QScrollArea so
        # Device Information values never clip and Live Log can always be dragged upward.
        self._wrap_page_in_scroll(0, self.ui.connectPage, "connectScrollArea")
        self._wrap_page_in_scroll(4, self.ui.tab, "toolsScrollArea")
        self.ui.pageStack.setCurrentIndex(0)
        self.ui.pageContainer.setMinimumHeight(140)
        self.ui.logPanel.setMinimumHeight(96)
        self.ui.mainSplitter.setHandleWidth(4)
        self.ui.mainSplitter.setStretchFactor(0, 4)
        self.ui.mainSplitter.setStretchFactor(1, 1)
        self.ui.mainSplitter.setSizes([560, 190])

        # Navigation button group
        self.ui.navGroup = QButtonGroup(self)
        self.ui.navGroup.setExclusive(True)
        for idx, btn in enumerate(self.ui.navButtons):
            self.ui.navGroup.addButton(btn, idx)

        self.ui.retryBtn.clicked.connect(self.restart_connection)
        self.ui.showLogBtn.clicked.connect(self.showDebugInfo)
        self.ui.statusPill.clicked.connect(self.ui.navConnectionBtn.click)

        self.ui.deviceMetricLabels = {
            "chipset": self.ui.valChipset,
            "hwcode": self.ui.valHwcode,
            "bootmode": self.ui.valBootmode,
            "storage": self.ui.valStorage,
            "flash_id": self.ui.valFlashId,
            "capacity": self.ui.valCapacity,
            "meid": self.ui.valMeid,
            "socid": self.ui.valSocid,
        }
        self.ui.deviceCopyButtons = {
            "meid": self.ui.copyMeidBtn,
            "socid": self.ui.copySocidBtn,
        }

        self._search_actions = [
            self.ui.searchRead.addAction(svg_icon("act_search", 15, "#73837F"), QLineEdit.ActionPosition.LeadingPosition),
            self.ui.searchWrite.addAction(svg_icon("act_search", 15, "#73837F"), QLineEdit.ActionPosition.LeadingPosition),
            self.ui.searchErase.addAction(svg_icon("act_search", 15, "#73837F"), QLineEdit.ActionPosition.LeadingPosition),
        ]
        self._apply_icons(is_dark)

        self.fdialog = FDialog(self)
        self.ui.logoPic.setPixmap(svg_pixmap("app_logo", size=34))
        self.setAcceptDrops(True)
        self._progress_timer = QTimer(self)
        self._progress_timer.setSingleShot(True)
        self._progress_timer.setInterval(6000)
        self._progress_timer.timeout.connect(lambda: self.ui.progressCard.setVisible(False))
        self.Status = {}
        self.timeEst = TimeEstim()
        self.timeEstTotal = TimeEstim()
        self.ui.action_Quit.triggered.connect(self.close)
        self.ui.action_Preloader.triggered.connect(self.selectPreloader)
        self.ui.action_Loader.triggered.connect(self.selectDaLoader)
        self.ui.action_Port.triggered.connect(self.openserialportdialog)
        self.ui.action_SaveLog.triggered.connect(self.save_log)
        self.ui.action_ShowLog.toggled.connect(self.set_log_visible)
        self.dark_mode_action = QAction("Dark Mode", self, checkable=True)
        self.dark_mode_action.setChecked(is_dark)
        self.dark_mode_action.triggered.connect(self.toggle_dark_mode)
        self.ui.menuView.addAction(self.dark_mode_action)

        # Qualcomm EDL: pick the signed Firehose programmer and storage type.
        self.ui.menuFile.addSeparator()
        self.qc_loader_action = QAction("Select Qualcomm EDL loader…", self)
        self.qc_loader_action.triggered.connect(self.selectQualcommLoader)
        self.ui.menuFile.addAction(self.qc_loader_action)
        qc_storage_menu = self.ui.menuFile.addMenu("Qualcomm storage")
        qc_group = QActionGroup(self)
        qc_group.setExclusive(True)
        for storage in ("ufs", "emmc", "nvme", "spinor", "sata"):
            act = QAction(storage, self, checkable=True)
            act.setChecked(storage == "ufs")  # the DeviceHandler default
            act.triggered.connect(lambda _checked=False, s=storage: self._set_qc_storage(s))
            qc_group.addAction(act)
            qc_storage_menu.addAction(act)

        self.ui.themeToggleBtn.setChecked(is_dark)
        self.ui.themeToggleBtn.setText("Light Mode" if is_dark else "Dark Mode")
        self.ui.themeToggleBtn.toggled.connect(self.toggle_dark_mode)

        # Navigation rail
        self.ui.navGroup.idClicked.connect(self.ui.pageStack.setCurrentIndex)

        # Live log panel controls
        self.ui.logCollapseBtn.clicked.connect(self.toggle_log_collapsed)
        self.ui.logCopyBtn.clicked.connect(self.copy_log)
        self.ui.logClearBtn.clicked.connect(self.clear_log)
        self.ui.logSaveBtn.clicked.connect(self.save_log)

        # Connection option pickers + clear buttons
        self.ui.consettingsbtn.clicked.connect(self.selectDaLoader)
        self.ui.consettings2btn.clicked.connect(self.selectPreloader)
        self.ui.clearPreloaderBtn.clicked.connect(self.clearPreloader)
        self.ui.clearLoaderBtn.clicked.connect(self.clearDaLoader)
        self.ui.clearSerialBtn.clicked.connect(self.clearSerialPort)
        self.ui.iotcheck.clicked.connect(self.selectIoT)
        self.ui.serialportbtn.clicked.connect(self.openserialportdialog)

        # Partition map: selects in Read/Erase, jumps to the row in Write
        self.ui.readMap.clicked.connect(lambda name: self._toggle_partition(self.readpartitionCheckboxes, name))
        self.ui.eraseMap.clicked.connect(lambda name: self._toggle_partition(self.erasepartitionCheckboxes, name))
        self.ui.writeMap.clicked.connect(self._show_write_row)

        # Partition search filters
        self.ui.searchRead.textChanged.connect(lambda q: self._filter_rows(self._read_rows, q, self.ui.readMap))
        self.ui.searchWrite.textChanged.connect(lambda q: self._filter_rows(self._write_rows, q, self.ui.writeMap))
        self.ui.searchErase.textChanged.connect(lambda q: self._filter_rows(self._erase_rows, q, self.ui.eraseMap))

        # Device info card & keys copy helpers
        self.ui.maskIdsCheck.toggled.connect(self._render_device_metrics)
        for key, btn in self.ui.deviceCopyButtons.items():
            btn.clicked.connect(partial(self._copy_device_metric, key))
        self.ui.copyAllKeysBtn.clicked.connect(self.copy_all_keys)

        self.thread = thread
        self.devhandler = devhandler
        self.monitor = None
        self._connection_active = False  # connection worker is running
        self._restart_pending = False
        self._connected = False
        self._busy = False  # read/write/erase running
        self._closing = False
        self.readflash = None
        self.genkeys = None
        self.unlock = None
        self.eraseflash = None
        self.writeflash = None
        self.daloader = ""
        self.preloader = ""
        self.write_preloader_to_file = False

    def _apply_icons(self, is_dark: bool):
        u = self.ui
        c = palette(is_dark)

        def set_icon(button, name, color, size=17):
            gap = 7 if button.text() else 0  # Qt has no style option for the space next to the label
            button.setIcon(svg_icon(name, size, c[color], c["strong"], gap))
            button.setIconSize(QSize(size + gap, size))

        for button, name in zip(u.navButtons, ("nav_connection", "nav_read", "nav_write", "nav_erase",
                                               "nav_tools", "nav_keys")):
            set_icon(button, name, "muted")
        set_icon(u.themeToggleBtn, "act_sun" if is_dark else "act_moon", "muted")
        for button in (u.clearPreloaderBtn, u.clearLoaderBtn, u.clearSerialBtn, *self._write_clear_btns):
            set_icon(button, "act_clear", "muted", 14)
        for action in self._search_actions:
            action.setIcon(svg_icon("act_search", 15, c["faint"]))
        set_icon(u.readpartitionsbtn, "nav_read", "on_accent", 16)
        set_icon(u.writepartbtn, "nav_write", "on_write", 16)
        set_icon(u.erasepartitionsbtn, "nav_erase", "on_erase", 16)
        set_icon(u.generatekeybtn, "nav_keys", "on_accent", 16)
        set_icon(u.writeselectfromdir, "act_folder", "text", 16)
        set_icon(u.copyAllKeysBtn, "act_copy", "text", 15)
        set_icon(u.unlockbutton, "act_unlock", "write", 15)
        set_icon(u.lockbutton, "act_lock", "write", 15)
        for button in u.deviceCopyButtons.values():
            set_icon(button, "act_copy", "muted", 14)
        set_icon(u.logCollapseBtn, "act_terminal", "muted", 15)
        set_icon(u.logCopyBtn, "act_copy", "muted", 14)
        set_icon(u.logClearBtn, "act_clear", "muted", 14)
        set_icon(u.logSaveBtn, "act_save", "muted", 14)
        for widget in (u.scene, u.steps, u.readMap, u.writeMap, u.eraseMap):
            widget.set_dark(is_dark)

    def _wrap_page_in_scroll(self, index: int, widget: QWidget, scroll_name: str):
        scroll = QScrollArea(self.ui.pageStack)
        scroll.setObjectName("pageScrollArea")
        scroll.setProperty("qcRole", scroll_name)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        widget.setObjectName("pageScrollViewport")
        layout = widget.layout()
        if layout is not None:
            layout.setContentsMargins(0, 0, 0, 0)
        self.ui.pageStack.removeWidget(widget)
        scroll.setWidget(widget)
        self.ui.pageStack.insertWidget(index, scroll)

    def _repolish(self, widget):
        widget.style().unpolish(widget)
        widget.style().polish(widget)

    def _set_status_state(self, state: str, text: str):
        """text: "headline · details"."""
        for w in (self.ui.statusPill, self.ui.statusDot, self.ui.statusText):
            w.setProperty("state", state)
            self._repolish(w)
        headline, _, detail = text.partition(" · ")
        self.ui.statusText.setText(headline)
        self.ui.statusDetail.setText(detail)
        self.ui.statusDetail.setVisible(bool(detail))
        self.ui.scene.set_state(state)
        self.ui.showLogBtn.setVisible(state == "error")

    def openserialportdialog(self):
        port = SerialPortDialog.get_serial_port(self)
        if port != "":
            self.ui.serialBadge.setText(port)
            self.ui.clearSerialBtn.setVisible(True)
            self._change_port(port)

    def clearSerialPort(self):
        self.ui.serialBadge.setText("USB (auto)")
        self.ui.clearSerialBtn.setVisible(False)
        self._change_port(None)

    def _change_port(self, port):
        # USB and serial use different transports, so the connection has to be rebuilt
        self.devhandler.set_option("serialportname", port)
        if self._connected:
            self.sendToLog("The new port is used for the next connection.")
        else:
            self.restart_connection()

    def selectIoT(self):
        self.devhandler.da_handler.mtk.config.iot = self.ui.iotcheck.isChecked()
        self.devhandler.set_option("iot", self.ui.iotcheck.isChecked())

    def _use_new_options(self, name):
        """
        The connection reads the files when it is prepared. Prepare it again as long
        as no phone is involved, but never interrupt one that is being accessed.
        """
        connecting = self.ui.statusPill.property("state") == "connecting" or self.phoneInfo.get("cdcInit")
        if self._connected or (connecting and not self.phoneInfo.get("cantConnect")):
            self.sendToLog(f"{name} is used for the next connection. Unplug the phone and connect it again.")
        elif self._connection_active or self.phoneInfo.get("cantConnect"):
            self.restart_connection()

    def _reject_file(self, title, text):
        self.sendToLog(f"Error: {title} {text}")
        QMessageBox.warning(self, title, text)

    def selectQualcommLoader(self):
        """Pick the signed Firehose programmer used to bring up a Qualcomm EDL device."""
        fname = self.fdialog.open("prog_firehose.elf")
        if not fname or not os.path.exists(fname):
            return
        self.devhandler.set_option("qc_loader", fname)
        self.sendToLog(f"Qualcomm EDL loader set: {os.path.basename(fname)}")
        self._use_new_options("Qualcomm loader")

    def _set_qc_storage(self, storage):
        self.devhandler.set_option("qc_storage", storage)
        self.sendToLog(f"Qualcomm storage type set to {storage}")
        self._use_new_options("Qualcomm storage")

    def selectDaLoader(self):
        fname = self.fdialog.open("MTKAllInOneDA.bin")
        if fname is None or not os.path.exists(fname):
            return
        agents = {}
        if not self.devhandler.da_handler.mtk.daloader.daconfig.parse_da_loader(fname, agents) or not agents:
            self._reject_file(self.tr("This is not a usable DA file."),
                              f"{os.path.basename(fname)} contains no download agent for a supported chip. "
                              "The previous choice stays active.")
            return
        self.daloader = fname
        self.devhandler.set_option("loader", fname)
        self.ui.loaderBadge.setText(os.path.basename(fname))
        self.ui.loaderBadge.setToolTip(f"{fname}\nChips: {', '.join(f'{code:04X}' for code in sorted(agents))}")
        self.ui.clearLoaderBtn.setVisible(True)
        self.sendToLog(f"DA file selected: {os.path.basename(fname)} ({len(agents)} chips)")
        self._use_new_options("The DA file")

    def clearDaLoader(self):
        self.daloader = ""
        self.devhandler.set_option("loader", None)
        self.ui.loaderBadge.setText("Built-in")
        self.ui.loaderBadge.setToolTip("")
        self.ui.clearLoaderBtn.setVisible(False)
        self.sendToLog("Built-in DA files selected.")
        self._use_new_options("The built-in DA")

    def selectPreloader(self):
        fname = self.fdialog.open("preloader.bin")
        if fname is None or not os.path.exists(fname):
            return
        try:
            with open(fname, 'rb') as f:
                data = f.read()
        except OSError as err:
            self._reject_file(self.tr("The preloader couldn't be read."), str(err))
            return
        if data.startswith(b"MTK_DOWNLOAD_AGENT"):
            self._reject_file(self.tr("This is a DA file, not a preloader."),
                              f"Choose {os.path.basename(fname)} under \"DA file\" instead.")
            return
        if b"MMM\x01\x38\x00\x00\x00" not in data and b"MTK_BLOADER_INFO_v" not in data:
            self._reject_file(self.tr("This is not a preloader."),
                              f"{os.path.basename(fname)} doesn't contain a MediaTek preloader. "
                              "The previous choice stays active.")
            return
        self.preloader = fname
        self.devhandler.set_option("preloader_filename", fname)
        self.devhandler.set_option("preloader", data)
        self.ui.preloaderBadge.setText(os.path.basename(fname))
        self.ui.preloaderBadge.setToolTip(fname)
        self.ui.clearPreloaderBtn.setVisible(True)
        self.sendToLog(f"Preloader selected: {os.path.basename(fname)}")
        self._use_new_options("The preloader")

    def clearPreloader(self):
        self.preloader = ""
        self.devhandler.set_option("preloader_filename", None)
        self.devhandler.set_option("preloader", None)
        self.ui.preloaderBadge.setText("Automatic")
        self.ui.preloaderBadge.setToolTip("")
        self.ui.clearPreloaderBtn.setVisible(False)
        self.sendToLog("Automatic preloader selected.")
        self._use_new_options("The automatic preloader")

    def set_log_visible(self, visible: bool):
        """Show or hide the whole log, also the closed drawer."""
        self.ui.logPanel.setVisible(visible)

    def showDebugInfo(self):
        self.ui.action_ShowLog.setChecked(True)
        if not self._log_expanded:
            self.toggle_log_collapsed()

    def toggle_log_collapsed(self):
        if self._log_expanded:
            sizes = self.ui.mainSplitter.sizes()
            if len(sizes) == 2 and sizes[1] > 48:
                self._saved_log_height = sizes[1]
            self.ui.logBox.setVisible(False)
            self.ui.logPanel.setMinimumHeight(41)
            self.ui.logPanel.setMaximumHeight(41)
            self.ui.logCollapseBtn.setText(self.tr("Open log"))
            self._show_log_controls(False)
            self._log_expanded = False
        else:
            self.ui.logPanel.setMinimumHeight(96)
            self.ui.logPanel.setMaximumHeight(16777215)
            self.ui.logBox.setVisible(True)
            self.ui.logCollapseBtn.setText(self.tr("Close log"))
            self._show_log_controls(True)
            self._log_expanded = True
            sizes = self.ui.mainSplitter.sizes()
            total = sum(sizes)
            h = max(140, self._saved_log_height)
            self.ui.mainSplitter.setSizes([max(200, total - h), h])

    def _show_log_controls(self, visible: bool):
        """The closed drawer shows the latest message instead of the controls."""
        for widget in (self.ui.autoScrollCheck, self.ui.logCopyBtn, self.ui.logClearBtn, self.ui.logSaveBtn):
            widget.setVisible(visible)
        self.ui.logLastLine.setText("" if visible else self._last_log_message)

    def copy_log(self):
        QApplication.clipboard().setText(self.ui.logBox.toPlainText())

    def clear_log(self):
        self.ui.logBox.clear()
        self._log_line_count = 0
        self._last_log_message = ""
        self.ui.logCountLabel.setText("0 lines")

    def save_log(self):
        fname, _ = QFileDialog.getSaveFileName(
            self, "Save Log", "flashkit.log", "Log files (*.log *.txt);;All files (*)"
        )
        if fname:
            try:
                with open(fname, "w", encoding="utf-8") as wf:
                    wf.write(self.ui.logBox.toPlainText())
            except OSError as err:
                self.sendToLog(f"Error saving log: {err}")

    def copy_all_keys(self):
        rows = []
        for r in range(self.ui.keytable.rowCount()):
            k_item = self.ui.keytable.item(r, 0)
            v_item = self.ui.keytable.item(r, 1)
            k = k_item.text() if k_item else ""
            v = v_item.text() if v_item else ""
            if k or v:
                rows.append(f"{k}: {v}")
        if rows:
            QApplication.clipboard().setText("\n".join(rows))

    @Slot()
    def updateState(self):
        with lock:
            if not self.Status:
                return
            self._progress_timer.stop()
            self.ui.progressCard.setVisible(True)
            # With a single item the total would only repeat the first bar
            several = "allPartitions" in self.Status and \
                int(self.Status.get("totalsize", 0) or 0) > int(self.Status.get("currentPartitionSize", 0) or 0)
            self.ui.fullProgress.setVisible(several)
            self.ui.fullProgressText.setVisible(several)
            curpart_bytes = int(self.Status.get("currentPartitionSizeDone", self.Status.get("currentPartitionSize", 0)) or 0)
            cur_name = str(self.Status.get("currentPartition") or "")

            if "allPartitions" in self.Status:
                done_bytes = sum(
                    int(info.get('size', 0) or 0)
                    for partition, info in self.Status["allPartitions"].items()
                    if info.get('done') and partition != cur_name
                )
                done_bytes += curpart_bytes
                total_bytes = int(self.Status.get("totalsize", 0) or 0)
            else:
                total_bytes = int(self.Status.get("currentPartitionSize", 0) or 0)
                done_bytes = curpart_bytes

            if total_bytes > 0:
                full_percentage_done = max(0, min(100, int((done_bytes / total_bytes) * 100)))
                self.ui.fullProgress.setValue(full_percentage_done)
                timeinfototal = self.timeEstTotal.update(full_percentage_done, 100)
                eta_total = f"{timeinfototal}{QCoreApplication.translate('main', ' left')}" if timeinfototal else ""
                self.ui.fullProgressText.setText(
                    f"<table width='100%'><tr><td>Total "
                    f"{convert_size(done_bytes)} / {convert_size(total_bytes)}"
                    f"</td><td align='right'>{eta_total}</td></tr></table>"
                )

            part_bytes = int(self.Status.get("currentPartitionSize", 0) or 0)
            if part_bytes > 0:
                part_done = max(0, min(100, int((curpart_bytes / part_bytes) * 100)))
                self.ui.partProgress.setValue(part_done)
                timeinfo = self.timeEst.update(curpart_bytes, part_bytes)
                eta_part = f"{timeinfo}{QCoreApplication.translate('main', ' left')}" if timeinfo else ""
                txt = (
                    f"<table width='100%'><tr><td><b>{cur_name}</b> &nbsp;{part_done}% &nbsp;"
                    f"{convert_size(curpart_bytes)} / {convert_size(part_bytes)}"
                    f"</td><td align='right'>{eta_part}</td></tr></table>"
                )
                self.ui.partProgressText.setText(txt)

    def updateStateAsync(self, toolkit, parameters):
        # Kept for backwards compatibility; buttons are re-enabled safely via
        # enableButtonsSignal on the GUI thread when each worker finishes.
        while not self.Status.get("done", True):
            time.sleep(0.1)

    @Slot(object)
    def updateProgress(self, progress):
        try:
            self.Status["currentPartitionSizeDone"] = progress
            self.updateState()
        except Exception as e:
            print(f"Progress update error: {e}")

    def setdevhandler(self, devhandler):
        self.devhandler = devhandler
        devhandler.sendToProgressSignal.connect(self.updateProgress)
        devhandler.update_status_text.connect(self.update_status_text)
        devhandler.connectionStateSignal.connect(self.on_connection_state)

    # ------------------------------------------------------------------
    # Connection lifecycle: waiting -> detected -> connecting -> connected
    # -> disconnected -> waiting ...
    # ------------------------------------------------------------------
    def start_connection(self):
        """Wait for a phone in the background."""
        if self._connection_active or self._closing:
            return
        self._stop_monitor()
        self._connected = False
        self._restart_pending = False
        self.devhandler.reset()
        self.phoneInfo = {"chipset": "", "bootMode": "", "daInit": False, "cdcInit": False,
                          "cantConnect": False, "family": None}
        thread = asyncThread(parent=self.app, n=0, function=getDevInfo,
                             parameters=[self.loglevel, self.phoneInfo, self.devhandler])
        thread.sendToLogSignal.connect(self.sendToLog)
        thread.sendUpdateSignal.connect(self.updateGui)
        thread.sendToProgressSignal.connect(self.sendToProgress)
        thread.finished.connect(self._connection_finished)
        self.thread = thread
        self._connection_active = True
        self.ui.retryBtn.setVisible(False)
        thread.start()

    @Slot()
    def restart_connection(self):
        """Start over, e.g. after an error or if the port was changed."""
        self.ui.retryBtn.setVisible(False)
        if self._connection_active:
            # start_connection() follows once the worker stopped
            self._restart_pending = True
            self.devhandler.cancel()
        else:
            self._show_waiting()
            self.start_connection()

    @Slot()
    def _connection_finished(self):
        thread, self.thread = self.thread, None
        self._connection_active = False
        if thread is not None:
            thread.deleteLater()
        if self._closing:
            return
        if self._restart_pending:
            self._show_waiting()
            self.start_connection()
        elif self._connected or self.phoneInfo.get("cantConnect"):
            # Connected: detect unplugging. Failed: start over as soon as the phone is unplugged.
            if self.devhandler.da_handler.mtk.port.cdc.usb_identity() is not None or self._connected:
                self._start_monitor()

    def _start_monitor(self):
        self._stop_monitor()
        self.monitor = PresenceMonitor(self.app, self.devhandler.is_present, lambda: self._busy)
        self.monitor.lostSignal.connect(self.on_device_lost)
        self.monitor.start()

    def _stop_monitor(self):
        monitor, self.monitor = self.monitor, None
        if monitor is not None:
            monitor.stop()
            monitor.wait(3000)
            monitor.deleteLater()

    @Slot()
    def on_device_lost(self):
        """The phone was unplugged: lock all functions and wait for it again."""
        if self._closing or self._connection_active:
            return
        was_connected = self._connected
        if was_connected:
            self.sendToLog("Phone disconnected.")
            self.ui.partProgressText.setText(self.tr("Phone disconnected."))
        self._show_waiting(disconnected=was_connected)
        self.start_connection()

    @Slot(str)
    def on_operation_failed(self, message):
        self._progress_timer.stop()
        self.ui.progressCard.setVisible(True)
        self.ui.partProgress.setValue(0)
        self.ui.fullProgress.setValue(0)
        self.ui.partProgressText.setText(message)

    def _show_waiting(self, disconnected=False):
        for btn in self.ui.navButtons[1:]:
            btn.setEnabled(False)
        self.ui.navButtons[0].setChecked(True)
        self.ui.pageStack.setCurrentIndex(0)
        self.ui.deviceCard.setVisible(False)
        self.ui.guideCard.setVisible(True)
        self.ui.retryBtn.setVisible(False)
        self.ui.steps.set_step(0)
        if disconnected:
            self.ui.phoneInfoTextbox.setText(self.tr("Phone disconnected"))
            self._set_status_state("waiting", "Disconnected · Waiting for phone")
        else:
            self.ui.phoneInfoTextbox.setText(self.tr("Waiting for a device"))
            self._set_status_state("waiting", "Waiting for phone")
        self.ui.phoneDebugInfoTextbox.setText(self.tr(
            "MediaTek: power off, hold Vol+ and Vol−, then plug in USB — it connects by itself. "
            "Qualcomm: connect it in EDL (9008) mode."))

    @Slot(str, str, str)
    def on_connection_state(self, state, title, text):
        """Progress of the USB detection, sent by the worker."""
        if self._closing or self._connected or self._restart_pending:
            return
        if state == "waiting":
            if self.phoneInfo.get("cdcInit"):
                # The phone restarts by itself while the security is bypassed
                self._set_status_state("connecting", "Connecting · Phone is restarting")
            else:
                disconnected = self.ui.phoneInfoTextbox.text() == self.tr("Phone disconnected")
                self._show_waiting(disconnected=disconnected)
        elif state == "detected":
            self.ui.steps.set_step(2 if self.phoneInfo.get("cdcInit") else 1)
            self.ui.phoneInfoTextbox.setText(self.tr("Phone found, connecting"))
            self.ui.phoneDebugInfoTextbox.setText(self.tr("Keep the cable connected."))
            self._set_status_state("connecting", "Connecting")
        elif state == "problem":
            self.ui.steps.set_step(self.ui.steps.current, failed=True)
            self.ui.phoneInfoTextbox.setText(title)
            self.ui.phoneDebugInfoTextbox.setText(text)
            self._set_status_state("error", "Action needed")

    # ------------------------------------------------------------------
    # Confirmations for everything that changes the phone
    # ------------------------------------------------------------------
    AREA_NAMES = {"user": "the full flash", "boot1": "the preloader area (boot1)",
                  "boot2": "the boot2 area", "rpmb": "the RPMB area"}

    def _confirm(self, title: str, text: str, action: str) -> bool:
        box = QMessageBox(QMessageBox.Icon.Warning, title, title, parent=self)
        box.setInformativeText(text)
        cancel = box.addButton(QMessageBox.StandardButton.Cancel)
        confirm = box.addButton(action, QMessageBox.ButtonRole.AcceptRole)
        confirm.setProperty("qcRole", "eraseBtn" if action.startswith("Erase") else "writeBtn")
        self._repolish(confirm)
        box.setDefaultButton(cancel)
        box.setEscapeButton(cancel)
        box.exec()
        return box.clickedButton() is confirm

    @staticmethod
    def _checked_partitions(checkboxes) -> list:
        return [name for name, entry in (checkboxes or {}).items()
                if (entry['box'][0] if isinstance(entry['box'], list) else entry['box']).isChecked()]

    @staticmethod
    def _name_list(names, limit=8) -> str:
        text = ", ".join(names[:limit])
        return f"{text} and {len(names) - limit} more" if len(names) > limit else text

    def _partition_warnings(self, names) -> str:
        text = ""
        unique = [n for n in names if n.lower() in UNIQUE_PARTITIONS]
        boot = [n for n in names if n.lower() in BOOT_PARTITIONS]
        if unique:
            text += (f"\n\n{self._name_list(unique)}: holds data that only exists on this phone, such as IMEI, "
                     "calibration or lock state. Make sure you have a backup.")
        if boot:
            text += f"\n\n{self._name_list(boot)}: the phone won't start if this goes wrong."
        return text

    def _erase_partitions(self):
        names = self._checked_partitions(self.erasepartitionCheckboxes)
        if names:
            count = f"{len(names)} partition{'s' if len(names) != 1 else ''}"
            if not self._confirm(f"Erase {count}?", f"{self._name_list(names)}\n\nThis can't be undone."
                                 + self._partition_warnings(names), f"Erase {count}"):
                return
        self.eraseflash.erasePartition()

    def _write_partitions(self):
        names = self._checked_partitions(self.writepartitionCheckboxes)
        if names:
            count = f"{len(names)} partition{'s' if len(names) != 1 else ''}"
            text = (f"{self._name_list(names)}\n\nThe current content is replaced. "
                    "Keep the cable connected until it's done.")
            too_big = []
            for name in names:
                entry = self.writepartitionCheckboxes[name]
                path = entry['box'][1].text().strip()
                if os.path.isfile(path) and os.path.getsize(path) > entry['size']:
                    too_big.append(name)
            if too_big:
                text += f"\n\n{self._name_list(too_big)}: the image is larger than the partition. Is it the right file?"
            if not self._confirm(f"Write {count}?", text + self._partition_warnings(names), f"Write {count}"):
                return
        self.writeflash.writePartition()

    def _erase_area(self, area):
        name = self.AREA_NAMES[area]
        text = "This can't be undone."
        if area == "boot1":
            text += " The phone won't start until a matching preloader is written."
        elif area == "rpmb":
            text += " It holds secure data that only exists on this phone."
        if self._confirm(f"Erase {name}?", text, "Erase"):
            self.eraseflash.eraseFlash(area)

    def _write_area(self, area):
        text = "The current content is replaced. Writing starts right after you choose the file."
        if area == "boot1":
            text += " With a wrong preloader the phone won't start anymore."
        elif area == "user":
            text += " All partitions and user data are overwritten."
        if self._confirm(f"Write {self.AREA_NAMES[area]}?", text, "Choose file and write"):
            self.writeflash.writeFlash(area)

    def _change_lock(self, action):
        if action == "unlock":
            text = ("The phone may erase all user data on the next start, and some apps, such as banking apps, "
                    "may stop working.")
        else:
            text = "With modified firmware installed, the phone won't start after locking."
        if self._confirm(f"{action.capitalize()} the bootloader?", text, action.capitalize()):
            self.unlock.unlock(action)

    # ------------------------------------------------------------------
    # Drop images or folders to assign them to partitions
    # ------------------------------------------------------------------
    def dragEnterEvent(self, event):
        if self._connected and not self._busy and event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        files = []
        for url in event.mimeData().urls():
            path = url.toLocalFile()
            if os.path.isdir(path):
                files += [os.path.join(path, name) for name in sorted(os.listdir(path))]
            elif path:
                files.append(path)
        event.acceptProposedAction()
        self.assign_images(files)

    def assign_images(self, files):
        """Assign images to the partitions named like the file, "boot.img" -> boot."""
        assigned = []
        for path in files:
            name, extension = os.path.splitext(os.path.basename(path))
            entry = (self.writepartitionCheckboxes or {}).get(name)
            if entry is None or extension.lower() not in (".bin", ".img") or not os.path.isfile(path):
                continue
            checkbox, field, _button = entry['box']
            field.setText(os.path.normpath(path))
            field.setDisabled(False)
            checkbox.setChecked(True)
            assigned.append(name)
        if assigned:
            self.sendToLog(f"Images assigned: {', '.join(assigned)}")
            self.ui.navWriteBtn.click()
        else:
            self.sendToLog("No image matches a partition. The file name has to be like the partition, e.g. boot.img.")

    def closeEvent(self, event):
        if self._busy:
            answer = QMessageBox.warning(
                self, self.tr("Operation in progress"),
                self.tr("The phone is still being accessed. Closing now can leave it unable to boot.\n\n"
                        "Do you really want to abort and close?"),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No)
            if answer != QMessageBox.StandardButton.Yes:
                event.ignore()
                return
        self._closing = True
        event.accept()
        super().closeEvent(event)

    def shutdown(self, timeout=5000):
        """Stop all workers and release the USB port, called after the main loop ended."""
        self._closing = True
        self.devhandler.cancel()
        self._stop_monitor()
        workers = [self.thread] + [getattr(tool, "_worker", None) for tool in
                                   (self.readflash, self.genkeys, self.unlock, self.eraseflash, self.writeflash)]
        for worker in workers:
            if worker is not None and worker.isRunning() and not worker.wait(timeout):
                worker.terminate()
                worker.wait()
        self.devhandler.close_port()

    def _rebind_tool(self, tool) -> bool:
        """After a reconnect, the already connected pages only need the new device."""
        if tool is None:
            return False
        backend = self.devhandler.active_backend
        tool.da_handler = backend
        tool.mtkClass = backend.mtk
        return True

    def initread(self):
        if self._rebind_tool(self.readflash):
            return
        self.readflash = ReadFlashWindow(self.ui, self, self.devhandler.active_backend, self.sendToLog)
        self.readflash.enableButtonsSignal.connect(self.enablebuttons)
        self.readflash.disableButtonsSignal.connect(self.disablebuttons)
        self.ui.readpartitionsbtn.clicked.connect(self.readflash.dumpPartition)
        self.ui.readselectallcheckbox.clicked.connect(self.readflash.selectAll)
        self.ui.readpreloaderbtn.clicked.connect(lambda: self.readflash.dumpFlash("boot1"))
        self.ui.readflashbtn.clicked.connect(lambda: self.readflash.dumpFlash("user"))
        self.ui.readrpmbbtn.clicked.connect(lambda: self.readflash.dumpFlash("rpmb"))
        self.ui.readboot2btn.clicked.connect(lambda: self.readflash.dumpFlash("boot2"))

    def initkeys(self):
        if self._rebind_tool(self.genkeys):
            return
        self.genkeys = generateKeysMenu(self.ui, self, self.devhandler.active_backend, self.sendToLog)
        self.ui.generatekeybtn.clicked.connect(self.genkeys.generateKeys)
        self.genkeys.enableButtonsSignal.connect(self.enablebuttons)
        self.genkeys.disableButtonsSignal.connect(self.disablebuttons)

    def initunlock(self):
        if self._rebind_tool(self.unlock):
            return
        self.unlock = UnlockMenu(self.ui, self, self.devhandler.active_backend, self.sendToLog)
        self.ui.unlockbutton.clicked.connect(lambda: self._change_lock("unlock"))
        self.ui.lockbutton.clicked.connect(lambda: self._change_lock("lock"))
        self.unlock.enableButtonsSignal.connect(self.enablebuttons)
        self.unlock.disableButtonsSignal.connect(self.disablebuttons)

    def initerase(self):
        if self._rebind_tool(self.eraseflash):
            return
        self.eraseflash = EraseFlashWindow(self.ui, self, self.devhandler.active_backend, self.sendToLog)
        self.eraseflash.enableButtonsSignal.connect(self.enablebuttons)
        self.eraseflash.disableButtonsSignal.connect(self.disablebuttons)
        self.ui.eraseselectallpartitionscheckbox.clicked.connect(self.eraseflash.selectAll)
        self.ui.erasepartitionsbtn.clicked.connect(self._erase_partitions)
        self.ui.eraserpmbbtn.clicked.connect(lambda: self._erase_area("rpmb"))
        self.ui.erasepreloaderbtn.clicked.connect(lambda: self._erase_area("boot1"))
        self.ui.eraseboot2btn.clicked.connect(lambda: self._erase_area("boot2"))

    def initwrite(self):
        if self._rebind_tool(self.writeflash):
            return
        self.writeflash = WriteFlashWindow(self.ui, self, self.devhandler.active_backend, self.sendToLog)
        self.writeflash.enableButtonsSignal.connect(self.enablebuttons)
        self.writeflash.disableButtonsSignal.connect(self.disablebuttons)
        self.ui.writeselectfromdir.clicked.connect(self.writeflash.selectFiles)
        self.ui.writeflashbtn.clicked.connect(lambda: self._write_area("user"))
        self.ui.writepartbtn.clicked.connect(self._write_partitions)
        self.ui.writeboot2btn.clicked.connect(lambda: self._write_area("boot2"))
        self.ui.writepreloaderbtn.clicked.connect(lambda: self._write_area("boot1"))
        self.ui.writerpmbbtn.clicked.connect(lambda: self._write_area("rpmb"))

    @Slot(str)
    def update_status_text(self, text):
        self.ui.phoneDebugInfoTextbox.setText(text)

    @Slot()
    def disablebuttons(self):
        self._busy = True
        self._progress_timer.stop()
        self.ui.partProgress.setValue(0)
        self.ui.fullProgress.setValue(0)
        self.ui.fullProgress.setVisible(False)
        self.ui.fullProgressText.setVisible(False)
        self.ui.partProgressText.setText(self.tr("Working..."))
        self.ui.progressCard.setVisible(True)
        self.ui.readpreloaderbtn.setEnabled(False)
        self.ui.readpartitionsbtn.setEnabled(False)
        self.ui.readboot2btn.setEnabled(False)
        self.ui.readrpmbbtn.setEnabled(False)
        self.ui.readflashbtn.setEnabled(False)

        self.ui.writeflashbtn.setEnabled(False)
        self.ui.writepartbtn.setEnabled(False)
        self.ui.writepreloaderbtn.setEnabled(False)
        self.ui.writeboot2btn.setEnabled(False)
        self.ui.writerpmbbtn.setEnabled(False)

        self.ui.erasepartitionsbtn.setEnabled(False)
        self.ui.eraseboot2btn.setEnabled(False)
        self.ui.erasepreloaderbtn.setEnabled(False)
        self.ui.eraserpmbbtn.setEnabled(False)

        self.ui.readselectallcheckbox.setEnabled(False)
        self.ui.readDumpGPTCheckbox.setEnabled(False)
        self.ui.writeselectfromdir.setEnabled(False)
        self.ui.eraseselectallpartitionscheckbox.setEnabled(False)
        self.ui.generatekeybtn.setEnabled(False)
        self.ui.unlockbutton.setEnabled(False)
        self.ui.lockbutton.setEnabled(False)

    @Slot()
    def enablebuttons(self):
        self._busy = False
        self.ui.readpreloaderbtn.setEnabled(True)
        self.ui.readpartitionsbtn.setEnabled(True)
        self.ui.readboot2btn.setEnabled(True)
        self.ui.readrpmbbtn.setEnabled(True)
        self.ui.readflashbtn.setEnabled(True)

        self.ui.writeflashbtn.setEnabled(True)
        self.ui.writepartbtn.setEnabled(True)
        self.ui.writepreloaderbtn.setEnabled(True)
        self.ui.writeboot2btn.setEnabled(True)
        self.ui.writerpmbbtn.setEnabled(True)

        self.ui.erasepartitionsbtn.setEnabled(True)
        self.ui.eraseboot2btn.setEnabled(True)
        self.ui.erasepreloaderbtn.setEnabled(True)
        self.ui.eraserpmbbtn.setEnabled(True)

        self.ui.readselectallcheckbox.setEnabled(True)
        self.ui.readDumpGPTCheckbox.setEnabled(True)
        self.ui.writeselectfromdir.setEnabled(True)
        self.ui.eraseselectallpartitionscheckbox.setEnabled(True)
        self.ui.generatekeybtn.setEnabled(True)
        self.ui.unlockbutton.setEnabled(True)
        self.ui.lockbutton.setEnabled(True)
        self.ui.partProgress.setValue(100)
        self.ui.fullProgress.setValue(100)
        self.ui.fullProgressText.setText("")
        self.ui.partProgressText.setText(self.tr("Done."))
        self._progress_timer.start()  # a failure reported afterwards keeps the card open
        self.Status = {}
        self._apply_backend_capabilities()  # don't resurrect unsupported controls

    # Controls with no Qualcomm EDL equivalent (MediaTek-only): full-flash
    # user-area read/write, RPMB, preloader/boot2, and key/unlock operations.
    _MTK_ONLY_WIDGETS = (
        "readpreloaderbtn", "readboot2btn", "readrpmbbtn", "readflashbtn",
        "writepreloaderbtn", "writeboot2btn", "writerpmbbtn", "writeflashbtn",
        "erasepreloaderbtn", "eraseboot2btn", "eraserpmbbtn",
        "generatekeybtn", "unlockbutton", "lockbutton", "copyAllKeysBtn",
    )

    def _apply_backend_capabilities(self):
        """Enable only what the connected backend supports. The Qualcomm EDL
        adapter handles partition read/write/erase and GPT dumps; the MediaTek
        path does everything. Gate the rest so unsupported controls never look
        live on a Qualcomm device."""
        mtk = getattr(self.devhandler, "family", None) != QUALCOMM
        tip = "" if mtk else self.tr("Not available for Qualcomm EDL devices.")
        for name in self._MTK_ONLY_WIDGETS:
            widget = getattr(self.ui, name, None)
            if widget is not None:
                widget.setEnabled(mtk)
                widget.setToolTip(tip)
        # The Keys page is entirely MediaTek-only; keep it off the nav for Qualcomm.
        self.ui.navButtons[5].setEnabled(mtk)

    def _filter_rows(self, rows: dict, query: str, flash_map=None):
        needle = (query or "").strip().lower()
        matching = {name for name in rows if needle in name.lower()}
        for name, row_widget in rows.items():
            row_widget.setVisible(name in matching)
        if flash_map is not None:
            flash_map.set_matching(matching if needle else None)
        for label in self._no_match_labels.get(id(rows), ()):
            label.setText(f"No partition contains “{query.strip()}”.")
            label.setVisible(bool(needle) and not matching)

    def _update_summary(self, checkboxes: dict, rows: dict, label: QLabel, prop_name: str = "selected"):
        count = 0
        total = 0
        names = []
        for name, entry in (checkboxes or {}).items():
            box = entry['box'][0] if isinstance(entry['box'], list) else entry['box']
            checked = box.isChecked()
            if checked:
                count += 1
                total += entry['size']
                names.append(name)
            row = rows.get(name)
            if row is not None and bool(row.property(prop_name)) != checked:
                row.setProperty(prop_name, checked)
                self._repolish(row)
                for child in row.findChildren(QWidget):
                    self._repolish(child)
        label.setText(f"{count} selected · {convert_size(total)}" if count else self.tr("Nothing selected"))
        flash_map = {self.ui.readSummary: self.ui.readMap, self.ui.writeSummary: self.ui.writeMap,
                     self.ui.eraseSummary: self.ui.eraseMap}.get(label)
        if flash_map is not None:
            flash_map.set_selected(names)

    def _toggle_partition(self, checkboxes, name):
        entry = (checkboxes or {}).get(name)
        if entry is not None and entry['box'].isEnabled():
            entry['box'].toggle()
            self._scroll_to(entry['box'])

    def _show_write_row(self, name):
        entry = (self.writepartitionCheckboxes or {}).get(name)
        if entry is not None:
            self._scroll_to(entry['box'][0])
            entry['box'][2].setFocus()

    @staticmethod
    def _scroll_to(widget):
        area = widget.parentWidget()
        while area is not None and not isinstance(area, QScrollArea):
            area = area.parentWidget()
        if area is not None:
            area.ensureWidgetVisible(widget, 0, 60)

    @staticmethod
    def _new_row(parent, mode):
        row = QWidget(parent)
        row.setObjectName("partRow")
        row.setProperty("mode", mode)
        row.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        layout = QHBoxLayout(row)
        layout.setContentsMargins(18, 7, 18, 8)
        layout.setSpacing(10)
        return row, layout

    @staticmethod
    def _partition_label(partition):
        """Row label for a partition; Qualcomm entries show their LUN."""
        lun = getattr(partition, "lun", None)
        return f"{partition.name}   ·   LUN {lun}" if lun is not None else partition.name

    def _build_check_row(self, parent, name: str, size: int, mode: str, on_toggle):
        row, rl = self._new_row(parent, mode)
        cb = QCheckBox(name, row)
        cb.setMinimumHeight(24)
        cb.toggled.connect(on_toggle)
        sz = QLabel(convert_size(size), row)
        sz.setObjectName("partSizeLabel")
        sz.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        rl.addWidget(cb, 1)
        rl.addWidget(sz)
        return row, cb

    def _finish_rows(self, layout, rows):
        label = QLabel()
        label.setProperty("qcRole", "noMatch")
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setVisible(False)
        layout.addWidget(label)
        layout.addStretch(1)
        self._no_match_labels[id(rows)] = [label]

    def getpartitions(self, *gpt):
        # The connection worker already read the table, doing it here would block the window
        guid_gpt = gpt[0] if gpt else self.devhandler.da_handler.mtk.daloader.get_gpt()[1]
        self.ui.readtitle.setText(translate(
            "The partition table couldn't be read. Flash tools still work." if guid_gpt is None
            else "Save partitions from the phone as image files.",
        ))
        entries = guid_gpt.partentries if guid_gpt is not None else []
        sectorsize = guid_gpt.sectorsize if guid_gpt is not None else 0

        partitions = [(entry.name, entry.sectors * sectorsize) for entry in entries]
        for flash_map in (self.ui.readMap, self.ui.writeMap, self.ui.eraseMap):
            flash_map.set_partitions(partitions)
        self._no_match_labels = {}

        # Read partition list
        read_container = QWidget(self.ui.readpartitionList)
        read_container.setObjectName("rowContainer")
        read_vbox = QVBoxLayout(read_container)
        read_vbox.setContentsMargins(0, 0, 0, 0)
        read_vbox.setSpacing(0)
        self.readpartitionCheckboxes = {}
        self._read_rows = {}
        for partition in entries:
            psize = partition.sectors * sectorsize
            row, cb = self._build_check_row(
                read_container,
                self._partition_label(partition),
                psize,
                "read",
                lambda _=False: self._update_summary(
                    self.readpartitionCheckboxes, self._read_rows, self.ui.readSummary, "selected"
                ),
            )
            self.readpartitionCheckboxes[partition.name] = {'size': psize, 'box': cb}
            self._read_rows[partition.name] = row
            read_vbox.addWidget(row)
        self._finish_rows(read_vbox, self._read_rows)
        self.ui.readpartitionList.setWidget(read_container)

        # Write partition list
        write_container = QWidget(self.ui.writepartitionList)
        write_container.setObjectName("rowContainer")
        write_vbox = QVBoxLayout(write_container)
        write_vbox.setContentsMargins(0, 0, 0, 0)
        write_vbox.setSpacing(0)
        self.writepartitionCheckboxes = {}
        self._write_rows = {}
        self._write_clear_btns = []
        self.ui.readselectallcheckbox.setChecked(False)
        self.ui.eraseselectallpartitionscheckbox.setChecked(False)
        for partition in entries:
            psize = partition.sectors * sectorsize
            row, rl = self._new_row(write_container, "write")
            qc = CheckBox(self._partition_label(partition), row)
            qc.setReadOnly(True)  # follows the chosen file
            qc.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            qc.setFixedWidth(180)
            qc.toggled.connect(lambda _=False: self._update_summary(
                self.writepartitionCheckboxes, self._write_rows, self.ui.writeSummary, "selected"
            ))
            sz = QLabel(convert_size(psize), row)
            sz.setObjectName("partSizeLabel")
            sz.setFixedWidth(88)
            sz.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            ll = QLineEdit(row)
            ll.setObjectName("fileField")
            ll.setPlaceholderText(self.tr("No image"))
            ll.setDisabled(True)
            clr = QPushButton("", row)
            clr.setProperty("qcRole", "iconBtn")
            clr.setIcon(svg_icon("act_clear", 14, palette(self._is_dark)["muted"]))
            clr.setToolTip(self.tr("Remove image"))
            clr.setAccessibleName(f"Remove image of {partition.name}")
            clr.setVisible(False)
            clr.clicked.connect(partial(self._clear_write_file, qc, ll))
            ll.textChanged.connect(lambda text, button=clr: button.setVisible(bool(text)))
            self._write_clear_btns.append(clr)
            lb = QPushButton(translate("Choose image"), row)
            lb.setAccessibleName(f"Choose image for {partition.name}")
            lb.clicked.connect(partial(self.selectWriteFile, partition.name, qc, ll))
            rl.addWidget(qc)
            rl.addWidget(sz)
            rl.addSpacing(14)
            rl.addWidget(ll, 1)
            rl.addWidget(clr)
            rl.addWidget(lb)
            self.writepartitionCheckboxes[partition.name] = {'size': psize, 'box': [qc, ll, lb]}
            self._write_rows[partition.name] = row
            write_vbox.addWidget(row)
        self._finish_rows(write_vbox, self._write_rows)
        self.ui.writepartitionList.setWidget(write_container)

        # Erase partition list
        erase_container = QWidget(self.ui.erasepartitionList)
        erase_container.setObjectName("rowContainer")
        erase_vbox = QVBoxLayout(erase_container)
        erase_vbox.setContentsMargins(0, 0, 0, 0)
        erase_vbox.setSpacing(0)
        self.erasepartitionCheckboxes = {}
        self._erase_rows = {}
        for partition in entries:
            psize = partition.sectors * sectorsize
            row, cb = self._build_check_row(
                erase_container,
                self._partition_label(partition),
                psize,
                "erase",
                lambda _=False: self._update_summary(
                    self.erasepartitionCheckboxes, self._erase_rows, self.ui.eraseSummary, "dangerSelected"
                ),
            )
            self.erasepartitionCheckboxes[partition.name] = {'size': psize, 'box': cb}
            self._erase_rows[partition.name] = row
            erase_vbox.addWidget(row)
        self._finish_rows(erase_vbox, self._erase_rows)
        self.ui.erasepartitionList.setWidget(erase_container)

        self._filter_rows(self._read_rows, self.ui.searchRead.text(), self.ui.readMap)
        self._filter_rows(self._write_rows, self.ui.searchWrite.text(), self.ui.writeMap)
        self._filter_rows(self._erase_rows, self.ui.searchErase.text(), self.ui.eraseMap)
        self._update_summary(self.readpartitionCheckboxes, self._read_rows, self.ui.readSummary, "selected")
        self._update_summary(self.writepartitionCheckboxes, self._write_rows, self.ui.writeSummary, "selected")
        self._update_summary(self.erasepartitionCheckboxes, self._erase_rows, self.ui.eraseSummary, "dangerSelected")

    def _clear_write_file(self, checkbox, lineedit):
        checkbox.setChecked(False)
        lineedit.setText("")
        lineedit.setDisabled(True)

    def _populate_device_info(self, phone_info):
        mtk = self.devhandler.da_handler.mtk
        cfg = mtk.config
        storage = mtk.daloader.daconfig.storage
        flashtype = getattr(storage, "flashtype", "") or ""
        flash_id = "—"
        capacity = "—"
        if flashtype == "ufs" and getattr(storage, "ufs", None) is not None:
            ufs = storage.ufs
            cid = getattr(ufs, "cid", b"") or b""
            try:
                flash_id = cid[2:].decode("utf-8", errors="ignore").strip("\x00 ") or hexlify(cid).decode("utf-8")
            except Exception:
                flash_id = "—"
            lu0 = getattr(ufs, "lu0_size", 0) or 0
            if lu0:
                capacity = f"{convert_size(lu0)} (0x{lu0:x})"
        elif flashtype == "emmc" and getattr(storage, "emmc", None) is not None:
            emmc = storage.emmc
            cid = getattr(emmc, "cid", b"") or b""
            try:
                flash_id = cid[3:9].decode("utf-8", errors="ignore").strip("\x00 ") or hexlify(cid).decode("utf-8")
            except Exception:
                flash_id = "—"
            user_size = getattr(emmc, "user_size", 0) or 0
            if user_size:
                capacity = f"{convert_size(user_size)} (0x{user_size:x})"

        meid = cfg.meid
        socid = cfg.socid
        self._device_info_raw = {
            "chipset": phone_info.get("chipset", "—") or "—",
            "hwcode": hex(cfg.hwcode) if cfg.hwcode is not None else "—",
            "bootmode": phone_info.get("bootMode", "—") or "—",
            "storage": flashtype.upper() if flashtype else "—",
            "flash_id": flash_id,
            "capacity": capacity,
            "meid": hexlify(meid).decode("utf-8").upper() if meid else "—",
            "socid": hexlify(socid).decode("utf-8").upper() if socid else "—",
        }
        self._render_device_metrics()

    def _mask_value(self, value: str) -> str:
        if not value or value == "—" or len(value) <= 8:
            return value
        return f"{value[:4]}{'•' * min(12, len(value) - 8)}{value[-4:]}"

    def _render_device_metrics(self):
        masked = self.ui.maskIdsCheck.isChecked()
        for key, label in self.ui.deviceMetricLabels.items():
            raw = self._device_info_raw.get(key, "—")
            if masked and key in ("meid", "socid"):
                label.setText(self._mask_value(raw))
            else:
                label.setText(raw)

    def _copy_device_metric(self, key: str):
        val = self._device_info_raw.get(key, "")
        if val and val != "—":
            QApplication.clipboard().setText(val)

    def selectWriteFile(self, partition, checkbox, lineedit):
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

    def sendToLog(self, info):
        self.ui.logBox.appendPlainText(time.strftime("[%H:%M:%S", time.localtime()) + "]: " + info)
        self._log_line_count += 1
        lines = [line.strip() for line in info.splitlines() if line.strip()]
        if lines:
            self._last_log_message = lines[-1]
            if not self._log_expanded:
                self.ui.logLastLine.setText(self._last_log_message)
        self.ui.logCountLabel.setText(f"{self._log_line_count} {'line' if self._log_line_count == 1 else 'lines'}")
        if self.ui.autoScrollCheck.isChecked():
            sb = self.ui.logBox.verticalScrollBar()
            sb.setValue(sb.maximum())

    def sendToProgress(self, progress):
        return

    @Slot(dict)
    def updateGui(self, phone_info):
        with lock:
            chipset = phone_info.get('chipset', '').replace("()", "").strip()
            phone_info['chipset'] = chipset
            boot_mode = phone_info.get('bootMode', '')

            if phone_info.get('daInit'):
                self._connected = True
                self.ui.retryBtn.setVisible(False)
                self.ui.steps.set_step(4)
                self.ui.guideCard.setVisible(False)
                self.ui.deviceCard.setVisible(True)
                self.ui.phoneInfoTextbox.setText(chipset or "Device connected")
                self.ui.phoneDebugInfoTextbox.setText(
                    f"Connected in {boot_mode[:1].lower() + boot_mode[1:]}. Keep the cable connected while you work.")
                self._populate_device_info(phone_info)
                storage_str = self._device_info_raw.get("storage", "")
                pill_parts = [p for p in (chipset.split(" ")[0], boot_mode.replace(" mode", ""), storage_str) if p and p != "—"]
                self._set_status_state("connected", "Connected · " + " · ".join(pill_parts))
                self.initread()
                self.initkeys()
                self.initunlock()
                self.initerase()
                self.initwrite()
                if "gpt" in phone_info:
                    self.getpartitions(phone_info["gpt"])
                else:
                    self.getpartitions()
                for btn in self.ui.navButtons:
                    btn.setEnabled(True)
                self._apply_backend_capabilities()
                self.ui.navButtons[1].setChecked(True)
                self.ui.pageStack.setCurrentIndex(1)
            elif phone_info.get('family') == QUALCOMM and phone_info.get('cantConnect'):
                self.ui.steps.set_step(min(self.ui.steps.current, 3), failed=True)
                self.ui.phoneInfoTextbox.setText(
                    QCoreApplication.translate("main", "Qualcomm EDL device detected")
                )
                self.ui.phoneDebugInfoTextbox.setText(
                    phone_info.get('errorText') or QUALCOMM_NO_LOADER_HINT
                )
                self.ui.retryBtn.setVisible(True)
                self._set_status_state("error", "Qualcomm EDL")
            elif phone_info.get('cantConnect'):
                self.ui.steps.set_step(min(self.ui.steps.current, 3), failed=True)
                self.ui.phoneInfoTextbox.setText(
                    QCoreApplication.translate("main", "Error: phone couldn't be connected")
                )
                self.ui.phoneDebugInfoTextbox.setText(
                    phone_info.get('errorText') or
                    QCoreApplication.translate("main", "Check USB drivers/cable, then reconnect the phone.")
                )
                self.ui.retryBtn.setVisible(True)
                self._set_status_state("error", "Connection failed")
            elif phone_info.get('cdcInit') and boot_mode == "":
                self.ui.phoneInfoTextbox.setText(
                    QCoreApplication.translate("main", f"Starting {chipset.split(' ')[0] or 'phone'}")
                )
                self.ui.phoneDebugInfoTextbox.setText(self.tr("Loading the download agent. This can take a moment."))
                self.ui.steps.set_step(2)
                self._set_status_state("connecting", "Connecting · Starting agent")
            else:
                if chipset:
                    self.ui.phoneInfoTextbox.setText(
                        QCoreApplication.translate("main", f"Detected: {chipset}")
                    )
                    self._set_status_state("connecting", f"Connecting · {chipset.split(' ')[0]}")
                else:
                    self._set_status_state("waiting", "Waiting for phone")

    def toggle_dark_mode(self, checked: bool):
        self._is_dark = bool(checked)
        self.app.setStyleSheet(DARK_THEME if self._is_dark else LIGHT_THEME)
        self.ui.logHighlighter.set_theme(self._is_dark)
        self._apply_icons(self._is_dark)
        self.dark_mode_action.blockSignals(True)
        self.dark_mode_action.setChecked(self._is_dark)
        self.dark_mode_action.blockSignals(False)
        self.ui.themeToggleBtn.blockSignals(True)
        self.ui.themeToggleBtn.setChecked(self._is_dark)
        self.ui.themeToggleBtn.setText("Light Mode" if self._is_dark else "Dark Mode")
        self.ui.themeToggleBtn.blockSignals(False)


def main():
    # Enable nice 4K Scaling
    os.environ["QT_AUTO_SCREEN_SCALE_FACTOR"] = "1"

    # Init the app window
    app = QApplication(sys.argv)

    # Detect system dark mode preference (Qt.ColorScheme available since Qt 6.5)
    settings = QSettings("MTKClient", "MTKClient")
    is_dark = (app.styleHints().colorScheme() == Qt.ColorScheme.Dark)
    if settings.contains("dark"):  # chosen by the user
        is_dark = settings.value("dark", type=bool)
    app.setStyleSheet(DARK_THEME if is_dark else LIGHT_THEME)

    load_translations(app)

    loglevel = logging.INFO
    devhandler = DeviceHandler(parent=app, preloader=None, loader=None, loglevel=loglevel)
    win = MainWindow(thread=None, app=app, devhandler=devhandler, phoneInfo={}, loglevel=loglevel,
                     is_dark=is_dark)

    icon = app_logo_icon()
    app.setWindowIcon(icon)
    win.setWindowIcon(icon)
    if sys.platform.startswith('win'):
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('MTKTools.Gui')
    dpiMultiplier = win.logicalDpiX()
    if dpiMultiplier == 72:
        dpiMultiplier = 2
    else:
        dpiMultiplier = 1
    win.setWindowTitle("FlashKit - Version 2.1.4")
    if settings.contains("geometry"):
        win.restoreGeometry(settings.value("geometry"))
    if not settings.value("logOpen", False, type=bool):
        win.toggle_log_collapsed()
    win.ui.themeToggleBtn.toggled.connect(lambda dark: settings.setValue("dark", dark))
    win.show()

    # Device setup
    devhandler.sendToLogSignal.connect(win.sendToLog)
    win.setdevhandler(devhandler)
    # Get the device info
    win._show_waiting()
    win.start_connection()

    # Run loop the app
    try:
        app.exec()
    finally:
        settings.setValue("geometry", win.saveGeometry())
        settings.setValue("logOpen", win._log_expanded)
        win.shutdown()


if __name__ == '__main__':
    main()
