"""Layout of the main window. Colours and fonts are defined in themes.py."""
from PySide6.QtCore import QCoreApplication, Qt
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import (
    QAbstractItemView, QCheckBox, QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QMenuBar, QPlainTextEdit, QProgressBar,
    QPushButton, QScrollArea, QSizePolicy, QSplitter, QStackedWidget, QTableWidget, QTableWidgetItem, QVBoxLayout,
    QWidget)

from flashkit.gui.widgets import ConnectionScene, ConnectionSteps, FlashMap


# Texts of earlier versions the translations (i18n/*.ts) already contain
_KNOWN_TEXTS = {
    "Read selected": ("MainWindow", "Read partition(s)"),
    "Write selected": ("MainWindow", "Write partition(s)"),
    "Erase selected": ("MainWindow", "Erase partition(s)"),
    "Read partitions": ("MainWindow", "Read partition(s)"),
    "Write partitions": ("MainWindow", "Write partition(s)"),
    "Erase partitions": ("MainWindow", "Erase partition(s)"),
    "Save partitions from the phone as image files.": ("MainWindow", "Select partitions to read"),
    "The partition table couldn't be read. Flash tools still work.": ("main", "Error reading gpt"),
    "Select all": ("MainWindow", "Select all partitions"),
    "Include partition table (GPT)": ("MainWindow", "Dump GPT"),
    "Load folder": ("MainWindow", "Select from directory"),
    "Choose image": ("main", "Set"),
    "Flash tools": ("MainWindow", "Flash Tools"),
    "Unlock": ("UnlockWindow", "Unlock"),
    "Lock": ("UnlockWindow", "Lock"),
    "Generate keys": ("MainWindow", "Generate Keys"),
    "Key": ("MainWindow", "Type"),
    "Show log": ("MainWindow", "Show Debug Log"),
}


def _tr(text):
    translated = QCoreApplication.translate("MainWindow", text)
    if translated == text and text in _KNOWN_TEXTS:
        context, known = _KNOWN_TEXTS[text]
        other = QCoreApplication.translate(context, known)
        if other != known:
            return other
    return translated


translate = _tr


def _label(text="", role=None, name=None, wrap=False):
    label = QLabel(_tr(text) if text else "")
    if role:
        label.setProperty("qcRole", role)
    if name:
        label.setObjectName(name)
    label.setWordWrap(wrap)
    return label


def _button(text="", role=None, name=None, tip=None, checkable=False):
    button = QPushButton(_tr(text) if text else "")
    if role:
        button.setProperty("qcRole", role)
    if name:
        button.setObjectName(name)
    if tip:
        button.setToolTip(_tr(tip))
        button.setAccessibleName(_tr(tip))
    button.setCheckable(checkable)
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    return button


def _frame(role=None, name=None):
    frame = QFrame()
    if role:
        frame.setProperty("qcRole", role)
    if name:
        frame.setObjectName(name)
    return frame


def _box(cls, parent=None, margins=(0, 0, 0, 0), spacing=0):
    layout = cls(parent) if parent is not None else cls()
    layout.setContentsMargins(*margins)
    layout.setSpacing(spacing)
    return layout


class Ui_MainWindow:
    def setupUi(self, window):
        window.setObjectName("MainWindow")
        window.resize(1180, 780)
        window.setMinimumSize(980, 640)
        self.centralwidget = QWidget(window)
        root = _box(QHBoxLayout, self.centralwidget)
        root.addWidget(self._build_sidebar())

        self.contentArea = QWidget()
        self.contentArea.setObjectName("contentArea")
        content = _box(QVBoxLayout, self.contentArea)
        self.mainSplitter = QSplitter(Qt.Orientation.Vertical)
        self.mainSplitter.setChildrenCollapsible(False)
        content.addWidget(self.mainSplitter)
        root.addWidget(self.contentArea, 1)

        self.pageContainer = QWidget()
        self.pageContainer.setObjectName("pageContainer")
        upper = _box(QVBoxLayout, self.pageContainer, (28, 22, 28, 16), 14)
        self.pageStack = QStackedWidget()
        upper.addWidget(self.pageStack, 1)
        self._build_connect_page()
        self._build_partition_page("read", "Read partitions", "Save partitions from the phone as image files.",
                                   "accent", "Read selected", "primaryBtn")
        self._build_partition_page("write", "Write partitions",
                                   "Choose an image for each partition, or drop files and folders anywhere on this window.",
                                   "write", "Write selected", "writeBtn")
        self._build_partition_page("erase", "Erase partitions",
                                   "Erased data can't be recovered. Read a backup of the partition first.",
                                   "erase", "Erase selected", "eraseBtn")
        self._build_tools_page()
        self._build_keys_page()
        upper.addWidget(self._build_progress())
        self.mainSplitter.addWidget(self.pageContainer)
        self.mainSplitter.addWidget(self._build_log())
        window.setCentralWidget(self.centralwidget)
        self._build_menu(window)

    def _build_menu(self, window):
        def action(text, shortcut=None, checkable=False):
            entry = QAction(_tr(text), window)
            entry.setCheckable(checkable)
            if shortcut:
                entry.setShortcut(QKeySequence(shortcut))
            return entry

        self.menubar = QMenuBar(window)
        self.menubar.setObjectName("menubar")
        self.menuFile = self.menubar.addMenu(_tr("&File"))
        self.action_Preloader = action("Choose preloader file...")
        self.action_Loader = action("Choose DA file...")
        self.action_Port = action("Select port...")
        self.action_SaveLog = action("Save log...", "Ctrl+S")
        self.action_Quit = action("&Quit", "Ctrl+Q")
        self.menuFile.addActions([self.action_Preloader, self.action_Loader, self.action_Port])
        self.menuFile.addSeparator()
        self.menuFile.addAction(self.action_SaveLog)
        self.menuFile.addSeparator()
        self.menuFile.addAction(self.action_Quit)
        self.menuView = self.menubar.addMenu(_tr("&View"))
        self.action_ShowLog = action("Show log panel", checkable=True)
        self.action_ShowLog.setChecked(True)
        self.menuView.addAction(self.action_ShowLog)
        window.setMenuBar(self.menubar)

    # ------------------------------------------------------------- sidebar
    def _build_sidebar(self):
        self.sidebar = QWidget()
        self.sidebar.setObjectName("sidebar")
        self.sidebar.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.sidebar.setFixedWidth(224)
        side = _box(QVBoxLayout, self.sidebar, (14, 20, 14, 14), 4)

        brand = _box(QHBoxLayout, margins=(4, 0, 0, 0), spacing=11)
        self.logoPic = QLabel()
        self.logoPic.setFixedSize(34, 34)
        self.logoPic.setScaledContents(True)
        brand.addWidget(self.logoPic)
        names = _box(QVBoxLayout)
        self.appTitle = _label("FlashKit", name="appTitle")
        self.appVersion = _label("Version 2.1.4", name="appVersion")
        names.addWidget(self.appTitle)
        names.addWidget(self.appVersion)
        brand.addLayout(names, 1)
        side.addLayout(brand)
        side.addSpacing(16)

        self.statusPill = _button(name="statusPill", tip="Show the connection page")
        self.statusPill.setProperty("state", "waiting")
        pill = _box(QHBoxLayout, self.statusPill, (13, 6, 10, 6), 11)
        self.statusDot = _label(name="statusDot")
        self.statusDot.setProperty("state", "waiting")
        texts = _box(QVBoxLayout)
        self.statusText = _label("Waiting for phone", name="statusText")
        self.statusDetail = _label(name="statusDetail")
        for label in (self.statusDot, self.statusText, self.statusDetail):
            label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        texts.addStretch(1)
        texts.addWidget(self.statusText)
        texts.addWidget(self.statusDetail)
        texts.addStretch(1)
        pill.addWidget(self.statusDot)
        pill.addLayout(texts, 1)
        side.addWidget(self.statusPill)
        side.addSpacing(16)

        self.navConnectionBtn = _button("Connection", "navBtn", checkable=True)
        self.navReadBtn = _button("Read", "navBtn", checkable=True)
        self.navWriteBtn = _button("Write", "navBtn", checkable=True)
        self.navEraseBtn = _button("Erase", "navBtn", checkable=True)
        self.navToolsBtn = _button("Flash tools", "navBtn", checkable=True)
        self.navKeysBtn = _button("Keys", "navBtn", checkable=True)
        self.navButtons = [self.navConnectionBtn, self.navReadBtn, self.navWriteBtn, self.navEraseBtn,
                           self.navToolsBtn, self.navKeysBtn]
        for index, button in enumerate(self.navButtons):
            button.setEnabled(index == 0)
            button.setShortcut(f"Ctrl+{index + 1}")
            side.addWidget(button)
        self.navConnectionBtn.setChecked(True)
        side.addStretch(1)

        self.themeToggleBtn = _button("Dark Mode", "sideBtn", tip="Switch between dark and light (Ctrl+D)",
                                      checkable=True)
        self.themeToggleBtn.setShortcut("Ctrl+D")
        side.addWidget(self.themeToggleBtn)
        return self.sidebar

    # ---------------------------------------------------------- connection
    def _build_connect_page(self):
        self.connectPage = QWidget()
        page = _box(QVBoxLayout, self.connectPage, spacing=14)

        self.heroCard = _frame(name="heroCard")
        hero = _box(QHBoxLayout, self.heroCard, (26, 18, 30, 0), 30)
        self.scene = ConnectionScene()
        hero.addWidget(self.scene, 0, Qt.AlignmentFlag.AlignBottom)
        column = _box(QVBoxLayout, margins=(0, 0, 0, 18), spacing=8)
        column.addStretch(1)
        self.phoneInfoTextbox = _label("Waiting for MediaTek device", "heroHeadline", wrap=True)
        self.phoneDebugInfoTextbox = _label(role="heroSubtitle", wrap=True)
        self.phoneDebugInfoTextbox.setMinimumHeight(38)
        self.phoneDebugInfoTextbox.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.steps = ConnectionSteps()
        column.addWidget(self.phoneInfoTextbox)
        column.addWidget(self.phoneDebugInfoTextbox)
        column.addSpacing(6)
        column.addWidget(self.steps)
        actions = _box(QHBoxLayout, spacing=8)
        self.retryBtn = _button("Retry", "primaryBtn")
        self.showLogBtn = _button("Show log")
        self.retryBtn.setVisible(False)
        self.showLogBtn.setVisible(False)
        actions.addWidget(self.retryBtn)
        actions.addWidget(self.showLogBtn)
        actions.addStretch(1)
        column.addLayout(actions)
        column.addStretch(1)
        hero.addLayout(column, 1)
        page.addWidget(self.heroCard)

        # Instructions, replaced by the device details once connected
        self.guideCard = _frame("card")
        guide = _box(QHBoxLayout, self.guideCard, (26, 18, 26, 20), 28)
        for number, title, text in (
                ("1", "Power off", "Shut the phone down completely. If it hangs, hold power for 10 seconds."),
                ("2", "Hold the volume keys", "Vol+ and Vol\u2212 start BROM mode. For preloader mode, don't press any key."),
                ("3", "Plug in USB", "Use a data cable, directly at the computer. Release the keys once the phone is found.")):
            step = _box(QHBoxLayout, spacing=12)
            step.addWidget(_label(number, "stepNumber"), 0, Qt.AlignmentFlag.AlignTop)
            words = _box(QVBoxLayout, spacing=3)
            words.addWidget(_label(title, "rowTitle"))
            words.addWidget(_label(text, "subtitle", wrap=True))
            words.addStretch(1)
            step.addLayout(words, 1)
            guide.addLayout(step, 1)
        page.addWidget(self.guideCard)

        self.deviceCard = _frame("card")
        self.deviceCard.setVisible(False)
        device = _box(QVBoxLayout, self.deviceCard, (26, 16, 26, 18), 12)
        head = _box(QHBoxLayout)
        head.addWidget(_label("Device details", "cardTitle"), 1)
        self.maskIdsCheck = QCheckBox(_tr("Mask IDs"))
        self.maskIdsCheck.setToolTip(_tr("Hide most of ME_ID and SOC_ID, e.g. for screenshots"))
        head.addWidget(self.maskIdsCheck)
        device.addLayout(head)
        grid = QGridLayout()
        grid.setHorizontalSpacing(28)
        grid.setVerticalSpacing(12)
        fields = (("Chipset", "valChipset"), ("Boot mode", "valBootmode"), ("HW code", "valHwcode"),
                  ("Storage", "valStorage"), ("Flash ID", "valFlashId"), ("Capacity", "valCapacity"))
        for index, (title, attribute) in enumerate(fields):
            grid.addLayout(self._field(title, attribute), index // 3, index % 3)
        for column_index in range(3):
            grid.setColumnStretch(column_index, 1)
        device.addLayout(grid)
        device.addWidget(_frame("divider"))
        for title, attribute, button in (("ME_ID", "valMeid", "copyMeidBtn"), ("SOC_ID", "valSocid", "copySocidBtn")):
            row = _box(QHBoxLayout, spacing=10)
            row.addLayout(self._field(title, attribute), 1)
            copy = _button("Copy", "quietBtn")
            setattr(self, button, copy)
            row.addWidget(copy)
            device.addLayout(row)
        page.addWidget(self.deviceCard)

        self.optionsCard = _frame("card")
        options = _box(QHBoxLayout, self.optionsCard, (26, 14, 26, 14), 24)
        options.addLayout(self._option("Preloader file", "preloaderBadge", "Automatic", "consettings2btn", "Choose",
                                       "clearPreloaderBtn", "Use the automatic preloader"), 1)
        options.addLayout(self._option("DA file", "loaderBadge", "Built-in", "consettingsbtn", "Choose",
                                       "clearLoaderBtn", "Use the built-in DA files"), 1)
        options.addLayout(self._option("Port", "serialBadge", "USB (auto)", "serialportbtn", "Change",
                                       "clearSerialBtn", "Switch back to USB auto-detect"), 1)
        self.iotcheck = QCheckBox(_tr("IoT device"))
        self.iotcheck.setToolTip(_tr("For feature phones and IoT chips such as MT6261 or MT2503"))
        options.addWidget(self.iotcheck)
        page.addWidget(self.optionsCard)
        page.addStretch(1)
        self.pageStack.addWidget(self.connectPage)

    def _field(self, title, attribute):
        layout = _box(QVBoxLayout, spacing=1)
        layout.addWidget(_label(title, "metricLabel"))
        value = _label("\u2014", "metricValue")
        value.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        value.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        setattr(self, attribute, value)
        layout.addWidget(value)
        return layout

    def _option(self, title, badge, value, button, action, clear, clear_tip):
        layout = _box(QHBoxLayout, spacing=6)
        words = _box(QVBoxLayout, spacing=1)
        words.addWidget(_label(title, "metricLabel"))
        value_label = _label(value)
        value_label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        words.addWidget(value_label)
        layout.addLayout(words, 1)
        clear_button = _button(role="iconBtn", tip=clear_tip)
        clear_button.setVisible(False)
        choose = _button(action)
        choose.setAccessibleName(f"{_tr(action)}: {_tr(title)}")
        layout.addWidget(clear_button)
        layout.addWidget(choose)
        setattr(self, badge, value_label)
        setattr(self, clear, clear_button)
        setattr(self, button, choose)
        return layout

    # ---------------------------------------------------------- partitions
    def _page_header(self, layout, title, subtitle):
        """Returns the row, to add controls at the right."""
        row = _box(QHBoxLayout, spacing=10)
        words = _box(QVBoxLayout, spacing=1)
        words.addWidget(_label(title, "pageTitle"))
        subtitle_label = _label(subtitle, "subtitle", wrap=True)
        words.addWidget(subtitle_label)
        row.addLayout(words, 1)
        layout.addLayout(row)
        return row, subtitle_label

    def _build_partition_page(self, kind, title, subtitle, color, action, role):
        page = QWidget()
        layout = _box(QVBoxLayout, page, spacing=12)
        header, subtitle_label = self._page_header(layout, title, subtitle)
        search = QLineEdit()
        search.setPlaceholderText(_tr("Search partitions"))
        search.setClearButtonEnabled(True)
        search.setFixedWidth(230)
        header.addWidget(search, 0, Qt.AlignmentFlag.AlignBottom)

        flash_map = FlashMap(color=color)
        flash_map.setVisible(False)
        layout.addWidget(flash_map)

        table = _frame("tableCard")
        table_layout = _box(QVBoxLayout, table, (1, 4, 1, 4))
        area = QScrollArea()
        area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        area.setWidgetResizable(True)
        table_layout.addWidget(area)
        layout.addWidget(table, 1)

        bar = _box(QHBoxLayout, spacing=18)
        if kind == "read":
            self.readselectallcheckbox = QCheckBox(_tr("Select all"))
            self.readDumpGPTCheckbox = QCheckBox(_tr("Include partition table (GPT)"))
            self.readDumpGPTCheckbox.setChecked(True)
            bar.addWidget(self.readselectallcheckbox)
            bar.addWidget(self.readDumpGPTCheckbox)
        elif kind == "erase":
            self.eraseselectallpartitionscheckbox = QCheckBox(_tr("Select all"))
            bar.addWidget(self.eraseselectallpartitionscheckbox)
        else:
            self.writeselectfromdir = _button("Load folder")
            self.writeselectfromdir.setToolTip(_tr("Assign all images whose file name matches a partition"))
            bar.addWidget(self.writeselectfromdir)
        bar.addStretch(1)
        summary = _label("Nothing selected", "summary")
        bar.addWidget(summary)
        button = _button(action, role)
        bar.addWidget(button)
        layout.addLayout(bar)

        names = {"read": ("readtab", "readtitle", "readpartitionsbtn"),
                 "write": ("writetab", "writetitle", "writepartbtn"),
                 "erase": ("erasetab", "erasetitle", "erasepartitionsbtn")}[kind]
        setattr(self, names[0], page)
        setattr(self, names[1], subtitle_label)
        setattr(self, names[2], button)
        setattr(self, f"search{kind.capitalize()}", search)
        setattr(self, f"{kind}Map", flash_map)
        setattr(self, f"{kind}partitionList", area)
        setattr(self, f"{kind}Summary", summary)
        self.pageStack.addWidget(page)

    # --------------------------------------------------------------- tools
    def _build_tools_page(self):
        self.tab = QWidget()
        page = _box(QVBoxLayout, self.tab, spacing=14)
        self._page_header(page, "Flash tools", "Work on whole memory areas instead of single partitions.")

        card = _frame("card")
        grid = QGridLayout(card)
        grid.setContentsMargins(24, 10, 24, 12)
        grid.setHorizontalSpacing(8)
        grid.setVerticalSpacing(9)
        grid.setColumnStretch(0, 1)
        areas = (("Full flash", "The complete user area with all partitions",
                  "readflashbtn", "writeflashbtn", None),
                 ("Preloader", "boot1 / LU1, starts the phone",
                  "readpreloaderbtn", "writepreloaderbtn", "erasepreloaderbtn"),
                 ("Boot2", "boot2 / LU2, second boot area",
                  "readboot2btn", "writeboot2btn", "eraseboot2btn"),
                 ("RPMB", "Protected storage for keys and secure data",
                  "readrpmbbtn", "writerpmbbtn", "eraserpmbbtn"))
        for index, (title, text, read, write, erase) in enumerate(areas):
            if index:
                grid.addWidget(_frame("divider"), index * 2 - 1, 0, 1, 4)
            words = _box(QVBoxLayout, margins=(0, 4, 0, 4), spacing=1)
            words.addWidget(_label(title, "rowTitle"))
            words.addWidget(_label(text, "subtitle"))
            grid.addLayout(words, index * 2, 0)
            for column, (attribute, action, role) in enumerate(((read, "Read", "readAction"),
                                                                (write, "Write", "writeAction"),
                                                                (erase, "Erase", "eraseAction")), start=1):
                if attribute is None:
                    continue
                button = _button(action, role)
                button.setMinimumWidth(96)
                button.setAccessibleName(f"{_tr(action)}: {_tr(title)}")
                setattr(self, attribute, button)
                grid.addWidget(button, index * 2, column, Qt.AlignmentFlag.AlignVCenter)
        page.addWidget(card)

        boot = _frame("card")
        row = _box(QHBoxLayout, boot, (24, 14, 24, 14), 8)
        words = _box(QVBoxLayout, spacing=1)
        words.addWidget(_label("Bootloader lock", "rowTitle"))
        words.addWidget(_label("Unlock to start modified images. Lock only with original firmware installed.",
                               "subtitle", wrap=True))
        row.addLayout(words, 1)
        self.unlockbutton = _button("Unlock", "writeAction")
        self.lockbutton = _button("Lock", "writeAction")
        for button in (self.unlockbutton, self.lockbutton):
            button.setMinimumWidth(96)
            row.addWidget(button)
        page.addWidget(boot)
        page.addStretch(1)
        self.pageStack.addWidget(self.tab)

    def _build_keys_page(self):
        self.keytab = QWidget()
        page = _box(QVBoxLayout, self.keytab, spacing=12)
        self._page_header(page, "Keys", "Derive the keys of this phone and save them as hwparam.json.")
        self.keytable = QTableWidget(0, 2)
        for column, title in enumerate(("Key", "Value")):
            item = QTableWidgetItem(_tr(title))
            item.setTextAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
            self.keytable.setHorizontalHeaderItem(column, item)
        self.keytable.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.keytable.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.keytable.setAlternatingRowColors(True)
        self.keytable.setShowGrid(False)
        self.keytable.setSortingEnabled(True)
        self.keytable.setWordWrap(False)
        self.keytable.horizontalHeader().setStretchLastSection(True)
        self.keytable.horizontalHeader().resizeSection(0, 200)
        self.keytable.verticalHeader().setVisible(False)
        self.keytable.verticalHeader().setDefaultSectionSize(34)
        table = _frame("tableCard")
        _box(QVBoxLayout, table, (6, 6, 6, 6)).addWidget(self.keytable)
        self.keytable.setObjectName("keytable")
        page.addWidget(table, 1)
        bar = _box(QHBoxLayout, spacing=10)
        self.keystatuslabel = _label("No keys generated yet.", "subtitle")
        self.copyAllKeysBtn = _button("Copy all")
        self.generatekeybtn = _button("Generate keys", "primaryBtn")
        bar.addWidget(self.keystatuslabel, 1)
        bar.addWidget(self.copyAllKeysBtn)
        bar.addWidget(self.generatekeybtn)
        page.addLayout(bar)
        self.pageStack.addWidget(self.keytab)

    # ------------------------------------------------------ progress and log
    def _build_progress(self):
        self.progressCard = _frame(name="progressCard")
        self.progressCard.setVisible(False)
        layout = _box(QVBoxLayout, self.progressCard, (18, 12, 18, 14), 7)
        for text, bar in (("partProgressText", "partProgress"), ("fullProgressText", "fullProgress")):
            label = QLabel()
            label.setTextFormat(Qt.TextFormat.RichText)
            progress = QProgressBar()
            progress.setValue(0)
            progress.setTextVisible(False)
            setattr(self, text, label)
            setattr(self, bar, progress)
            layout.addWidget(label)
            layout.addWidget(progress)
        return self.progressCard

    def _build_log(self):
        self.logPanel = QWidget()
        self.logPanel.setObjectName("logPanel")
        self.logPanel.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        layout = _box(QVBoxLayout, self.logPanel)
        self.logHeader = QWidget()
        self.logHeader.setObjectName("logHeader")
        self.logHeader.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.logHeader.setFixedHeight(40)
        header = _box(QHBoxLayout, self.logHeader, (18, 0, 18, 0), 6)
        self.logCollapseBtn = _button("Close log", "quietBtn", tip="Open or close the log (Ctrl+L)")
        self.logCollapseBtn.setShortcut("Ctrl+L")
        self.logCountLabel = _label("0 lines", name="logCountLabel")
        self.logLastLine = _label(name="logLastLine")
        self.logLastLine.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.autoScrollCheck = QCheckBox(_tr("Auto-scroll"))
        self.autoScrollCheck.setChecked(True)
        self.logCopyBtn = _button("Copy", "quietBtn")
        self.logClearBtn = _button("Clear", "quietBtn")
        self.logSaveBtn = _button("Save", "quietBtn")
        header.addWidget(self.logCollapseBtn)
        header.addWidget(self.logCountLabel)
        header.addSpacing(10)
        header.addWidget(self.logLastLine, 1)
        for widget in (self.autoScrollCheck, self.logCopyBtn, self.logClearBtn, self.logSaveBtn):
            header.addWidget(widget)
        layout.addWidget(self.logHeader)
        self.logBox = QPlainTextEdit()
        self.logBox.setObjectName("logBox")
        self.logBox.setReadOnly(True)
        self.logBox.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.logBox.setMaximumBlockCount(10000)
        layout.addWidget(self.logBox)
        return self.logPanel
