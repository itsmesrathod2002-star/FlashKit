# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'qc_main.ui'
##
## Created by: Qt User Interface Compiler version 6.10.1
##
## WARNING! All changes made in this file will be lost when recompiling UI file!
################################################################################

from PySide6.QtCore import (QCoreApplication, QDate, QDateTime, QLocale,
    QMetaObject, QObject, QPoint, QRect,
    QSize, QTime, QUrl, Qt)
from PySide6.QtGui import (QAction, QBrush, QColor, QConicalGradient,
    QCursor, QFont, QFontDatabase, QGradient,
    QIcon, QImage, QKeySequence, QLinearGradient,
    QPainter, QPalette, QPixmap, QRadialGradient,
    QTransform)
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QCheckBox, QFrame,
    QGridLayout, QHBoxLayout, QHeaderView, QLabel,
    QLineEdit, QMainWindow, QMenu, QMenuBar,
    QPlainTextEdit, QProgressBar, QPushButton, QScrollArea,
    QSizePolicy, QSpacerItem, QSplitter, QStackedWidget,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

class Ui_MainWindow(object):
    def setupUi(self, MainWindow):
        if not MainWindow.objectName():
            MainWindow.setObjectName(u"MainWindow")
        MainWindow.resize(1160, 750)
        MainWindow.setMinimumSize(QSize(960, 640))
        self.action_Quit = QAction(MainWindow)
        self.action_Quit.setObjectName(u"action_Quit")
        self.centralwidget = QWidget(MainWindow)
        self.centralwidget.setObjectName(u"centralwidget")
        self.rootLayout = QVBoxLayout(self.centralwidget)
        self.rootLayout.setSpacing(0)
        self.rootLayout.setObjectName(u"rootLayout")
        self.rootLayout.setContentsMargins(0, 0, 0, 0)
        self.headerBar = QWidget(self.centralwidget)
        self.headerBar.setObjectName(u"headerBar")
        self.headerLayout = QHBoxLayout(self.headerBar)
        self.headerLayout.setSpacing(10)
        self.headerLayout.setObjectName(u"headerLayout")
        self.headerLayout.setContentsMargins(16, 8, 16, 8)
        self.logoPic = QLabel(self.headerBar)
        self.logoPic.setObjectName(u"logoPic")
        self.logoPic.setMinimumSize(QSize(32, 32))
        self.logoPic.setMaximumSize(QSize(32, 32))
        self.logoPic.setScaledContents(True)

        self.headerLayout.addWidget(self.logoPic)

        self.appTitle = QLabel(self.headerBar)
        self.appTitle.setObjectName(u"appTitle")

        self.headerLayout.addWidget(self.appTitle)

        self.versionBadge = QLabel(self.headerBar)
        self.versionBadge.setObjectName(u"versionBadge")

        self.headerLayout.addWidget(self.versionBadge)

        self.headerLeftSpacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.headerLayout.addItem(self.headerLeftSpacer)

        self.statusPill = QFrame(self.headerBar)
        self.statusPill.setObjectName(u"statusPill")
        self.statusPill.setFrameShape(QFrame.NoFrame)
        self.statusPillLayout = QHBoxLayout(self.statusPill)
        self.statusPillLayout.setSpacing(7)
        self.statusPillLayout.setObjectName(u"statusPillLayout")
        self.statusPillLayout.setContentsMargins(10, 4, 12, 4)
        self.statusDot = QLabel(self.statusPill)
        self.statusDot.setObjectName(u"statusDot")

        self.statusPillLayout.addWidget(self.statusDot)

        self.statusText = QLabel(self.statusPill)
        self.statusText.setObjectName(u"statusText")

        self.statusPillLayout.addWidget(self.statusText)


        self.headerLayout.addWidget(self.statusPill)

        self.headerRightSpacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.headerLayout.addItem(self.headerRightSpacer)

        self.themeToggleBtn = QPushButton(self.headerBar)
        self.themeToggleBtn.setObjectName(u"themeToggleBtn")
        self.themeToggleBtn.setCheckable(True)

        self.headerLayout.addWidget(self.themeToggleBtn)

        self.logHeaderToggleBtn = QPushButton(self.headerBar)
        self.logHeaderToggleBtn.setObjectName(u"logHeaderToggleBtn")
        self.logHeaderToggleBtn.setCheckable(True)
        self.logHeaderToggleBtn.setChecked(True)

        self.headerLayout.addWidget(self.logHeaderToggleBtn)


        self.rootLayout.addWidget(self.headerBar)

        self.bodyLayout = QHBoxLayout()
        self.bodyLayout.setSpacing(0)
        self.bodyLayout.setObjectName(u"bodyLayout")
        self.sidebar = QWidget(self.centralwidget)
        self.sidebar.setObjectName(u"sidebar")
        self.sidebarLayout = QVBoxLayout(self.sidebar)
        self.sidebarLayout.setSpacing(4)
        self.sidebarLayout.setObjectName(u"sidebarLayout")
        self.sidebarLayout.setContentsMargins(12, 14, 12, 12)
        self.navSection = QLabel(self.sidebar)
        self.navSection.setObjectName(u"navSection")

        self.sidebarLayout.addWidget(self.navSection)

        self.navConnectionBtn = QPushButton(self.sidebar)
        self.navConnectionBtn.setObjectName(u"navConnectionBtn")
        self.navConnectionBtn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.navConnectionBtn.setCheckable(True)
        self.navConnectionBtn.setChecked(True)

        self.sidebarLayout.addWidget(self.navConnectionBtn)

        self.navReadBtn = QPushButton(self.sidebar)
        self.navReadBtn.setObjectName(u"navReadBtn")
        self.navReadBtn.setEnabled(False)
        self.navReadBtn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.navReadBtn.setCheckable(True)

        self.sidebarLayout.addWidget(self.navReadBtn)

        self.navWriteBtn = QPushButton(self.sidebar)
        self.navWriteBtn.setObjectName(u"navWriteBtn")
        self.navWriteBtn.setEnabled(False)
        self.navWriteBtn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.navWriteBtn.setCheckable(True)

        self.sidebarLayout.addWidget(self.navWriteBtn)

        self.navEraseBtn = QPushButton(self.sidebar)
        self.navEraseBtn.setObjectName(u"navEraseBtn")
        self.navEraseBtn.setEnabled(False)
        self.navEraseBtn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.navEraseBtn.setCheckable(True)

        self.sidebarLayout.addWidget(self.navEraseBtn)

        self.navToolsBtn = QPushButton(self.sidebar)
        self.navToolsBtn.setObjectName(u"navToolsBtn")
        self.navToolsBtn.setEnabled(False)
        self.navToolsBtn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.navToolsBtn.setCheckable(True)

        self.sidebarLayout.addWidget(self.navToolsBtn)

        self.navKeysBtn = QPushButton(self.sidebar)
        self.navKeysBtn.setObjectName(u"navKeysBtn")
        self.navKeysBtn.setEnabled(False)
        self.navKeysBtn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.navKeysBtn.setCheckable(True)

        self.sidebarLayout.addWidget(self.navKeysBtn)

        self.sidebarMidSpacer = QSpacerItem(20, 8, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed)

        self.sidebarLayout.addItem(self.sidebarMidSpacer)

        self.sidebarDivider = QFrame(self.sidebar)
        self.sidebarDivider.setObjectName(u"sidebarDivider")
        self.sidebarDivider.setFrameShape(QFrame.HLine)

        self.sidebarLayout.addWidget(self.sidebarDivider)

        self.optionsSection = QLabel(self.sidebar)
        self.optionsSection.setObjectName(u"optionsSection")

        self.sidebarLayout.addWidget(self.optionsSection)

        self.preloaderRow = QHBoxLayout()
        self.preloaderRow.setSpacing(4)
        self.preloaderRow.setObjectName(u"preloaderRow")
        self.consettings2btn = QPushButton(self.sidebar)
        self.consettings2btn.setObjectName(u"consettings2btn")

        self.preloaderRow.addWidget(self.consettings2btn)

        self.clearPreloaderBtn = QPushButton(self.sidebar)
        self.clearPreloaderBtn.setObjectName(u"clearPreloaderBtn")
        self.clearPreloaderBtn.setVisible(False)

        self.preloaderRow.addWidget(self.clearPreloaderBtn)


        self.sidebarLayout.addLayout(self.preloaderRow)

        self.preloaderBadge = QLabel(self.sidebar)
        self.preloaderBadge.setObjectName(u"preloaderBadge")

        self.sidebarLayout.addWidget(self.preloaderBadge)

        self.loaderRow = QHBoxLayout()
        self.loaderRow.setSpacing(4)
        self.loaderRow.setObjectName(u"loaderRow")
        self.consettingsbtn = QPushButton(self.sidebar)
        self.consettingsbtn.setObjectName(u"consettingsbtn")

        self.loaderRow.addWidget(self.consettingsbtn)

        self.clearLoaderBtn = QPushButton(self.sidebar)
        self.clearLoaderBtn.setObjectName(u"clearLoaderBtn")
        self.clearLoaderBtn.setVisible(False)

        self.loaderRow.addWidget(self.clearLoaderBtn)


        self.sidebarLayout.addLayout(self.loaderRow)

        self.loaderBadge = QLabel(self.sidebar)
        self.loaderBadge.setObjectName(u"loaderBadge")

        self.sidebarLayout.addWidget(self.loaderBadge)

        self.serialRow = QHBoxLayout()
        self.serialRow.setSpacing(4)
        self.serialRow.setObjectName(u"serialRow")
        self.serialportbtn = QPushButton(self.sidebar)
        self.serialportbtn.setObjectName(u"serialportbtn")

        self.serialRow.addWidget(self.serialportbtn)

        self.clearSerialBtn = QPushButton(self.sidebar)
        self.clearSerialBtn.setObjectName(u"clearSerialBtn")
        self.clearSerialBtn.setVisible(False)

        self.serialRow.addWidget(self.clearSerialBtn)


        self.sidebarLayout.addLayout(self.serialRow)

        self.serialBadge = QLabel(self.sidebar)
        self.serialBadge.setObjectName(u"serialBadge")

        self.sidebarLayout.addWidget(self.serialBadge)

        self.iotcheck = QCheckBox(self.sidebar)
        self.iotcheck.setObjectName(u"iotcheck")

        self.sidebarLayout.addWidget(self.iotcheck)

        self.sidebarBottomSpacer = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.sidebarLayout.addItem(self.sidebarBottomSpacer)

        self.footerDivider = QFrame(self.sidebar)
        self.footerDivider.setObjectName(u"footerDivider")
        self.footerDivider.setFrameShape(QFrame.HLine)

        self.sidebarLayout.addWidget(self.footerDivider)

        self.sidebarFooter = QLabel(self.sidebar)
        self.sidebarFooter.setObjectName(u"sidebarFooter")

        self.sidebarLayout.addWidget(self.sidebarFooter)


        self.bodyLayout.addWidget(self.sidebar)

        self.contentArea = QWidget(self.centralwidget)
        self.contentArea.setObjectName(u"contentArea")
        self.contentLayout = QVBoxLayout(self.contentArea)
        self.contentLayout.setSpacing(0)
        self.contentLayout.setObjectName(u"contentLayout")
        self.contentLayout.setContentsMargins(0, 0, 0, 0)
        self.mainSplitter = QSplitter(self.contentArea)
        self.mainSplitter.setObjectName(u"mainSplitter")
        self.mainSplitter.setOrientation(Qt.Vertical)
        self.mainSplitter.setChildrenCollapsible(False)
        self.pageContainer = QWidget(self.mainSplitter)
        self.pageContainer.setObjectName(u"pageContainer")
        self.upperLayout = QVBoxLayout(self.pageContainer)
        self.upperLayout.setSpacing(12)
        self.upperLayout.setObjectName(u"upperLayout")
        self.upperLayout.setContentsMargins(18, 16, 18, 10)
        self.pageStack = QStackedWidget(self.pageContainer)
        self.pageStack.setObjectName(u"pageStack")
        self.connectPage = QWidget()
        self.connectPage.setObjectName(u"connectPage")
        self.connectPageLayout = QVBoxLayout(self.connectPage)
        self.connectPageLayout.setSpacing(12)
        self.connectPageLayout.setObjectName(u"connectPageLayout")
        self.connectPageLayout.setContentsMargins(0, 0, 0, 0)
        self.connectHeader = QVBoxLayout()
        self.connectHeader.setSpacing(2)
        self.connectHeader.setObjectName(u"connectHeader")
        self.connectPageTitle = QLabel(self.connectPage)
        self.connectPageTitle.setObjectName(u"connectPageTitle")

        self.connectHeader.addWidget(self.connectPageTitle)

        self.connectPageSubtitle = QLabel(self.connectPage)
        self.connectPageSubtitle.setObjectName(u"connectPageSubtitle")

        self.connectHeader.addWidget(self.connectPageSubtitle)


        self.connectPageLayout.addLayout(self.connectHeader)

        self.heroCard = QFrame(self.connectPage)
        self.heroCard.setObjectName(u"heroCard")
        self.heroCard.setFrameShape(QFrame.NoFrame)
        self.heroLayout = QHBoxLayout(self.heroCard)
        self.heroLayout.setSpacing(16)
        self.heroLayout.setObjectName(u"heroLayout")
        self.heroLayout.setContentsMargins(18, 14, 18, 14)
        self.heroIconBox = QWidget(self.heroCard)
        self.heroIconBox.setObjectName(u"heroIconBox")
        self.heroIconBox.setMinimumSize(QSize(76, 76))
        self.heroIconBox.setMaximumSize(QSize(76, 76))
        self.pic = QLabel(self.heroIconBox)
        self.pic.setObjectName(u"pic")
        self.pic.setGeometry(QRect(0, 0, 76, 76))
        self.pic.setScaledContents(True)
        self.pic.setAlignment(Qt.AlignCenter)
        self.spinner_pic = QLabel(self.heroIconBox)
        self.spinner_pic.setObjectName(u"spinner_pic")
        self.spinner_pic.setGeometry(QRect(14, 14, 48, 48))
        self.spinner_pic.setScaledContents(True)
        self.spinner_pic.setAlignment(Qt.AlignCenter)

        self.heroLayout.addWidget(self.heroIconBox)

        self.heroTextCol = QVBoxLayout()
        self.heroTextCol.setSpacing(3)
        self.heroTextCol.setObjectName(u"heroTextCol")
        self.phoneInfoTextbox = QLabel(self.heroCard)
        self.phoneInfoTextbox.setObjectName(u"phoneInfoTextbox")
        self.phoneInfoTextbox.setWordWrap(True)

        self.heroTextCol.addWidget(self.phoneInfoTextbox)

        self.phoneDebugInfoTextbox = QLabel(self.heroCard)
        self.phoneDebugInfoTextbox.setObjectName(u"phoneDebugInfoTextbox")
        self.phoneDebugInfoTextbox.setWordWrap(True)

        self.heroTextCol.addWidget(self.phoneDebugInfoTextbox)


        self.heroLayout.addLayout(self.heroTextCol)


        self.connectPageLayout.addWidget(self.heroCard)

        self.guideCard = QFrame(self.connectPage)
        self.guideCard.setObjectName(u"guideCard")
        self.guideCardLayout = QVBoxLayout(self.guideCard)
        self.guideCardLayout.setSpacing(12)
        self.guideCardLayout.setObjectName(u"guideCardLayout")
        self.guideCardLayout.setContentsMargins(16, 14, 16, 16)
        self.guideCardTitle = QLabel(self.guideCard)
        self.guideCardTitle.setObjectName(u"guideCardTitle")

        self.guideCardLayout.addWidget(self.guideCardTitle)

        self.stepsRow = QHBoxLayout()
        self.stepsRow.setSpacing(12)
        self.stepsRow.setObjectName(u"stepsRow")
        self.stepCard1 = QFrame(self.guideCard)
        self.stepCard1.setObjectName(u"stepCard1")
        self.step1Layout = QVBoxLayout(self.stepCard1)
        self.step1Layout.setSpacing(8)
        self.step1Layout.setObjectName(u"step1Layout")
        self.step1Layout.setContentsMargins(14, 16, 14, 16)
        self.step1Icon = QLabel(self.stepCard1)
        self.step1Icon.setObjectName(u"step1Icon")
        self.step1Icon.setMinimumSize(QSize(60, 60))
        self.step1Icon.setMaximumSize(QSize(60, 60))
        self.step1Icon.setAlignment(Qt.AlignCenter)
        self.step1Icon.setScaledContents(True)

        self.step1Layout.addWidget(self.step1Icon, 0, Qt.AlignHCenter)

        self.step1Title = QLabel(self.stepCard1)
        self.step1Title.setObjectName(u"step1Title")
        self.step1Title.setAlignment(Qt.AlignCenter)

        self.step1Layout.addWidget(self.step1Title)

        self.step1Desc = QLabel(self.stepCard1)
        self.step1Desc.setObjectName(u"step1Desc")
        self.step1Desc.setAlignment(Qt.AlignCenter)
        self.step1Desc.setWordWrap(True)

        self.step1Layout.addWidget(self.step1Desc)


        self.stepsRow.addWidget(self.stepCard1)

        self.stepCard2 = QFrame(self.guideCard)
        self.stepCard2.setObjectName(u"stepCard2")
        self.step2Layout = QVBoxLayout(self.stepCard2)
        self.step2Layout.setSpacing(8)
        self.step2Layout.setObjectName(u"step2Layout")
        self.step2Layout.setContentsMargins(14, 16, 14, 16)
        self.step2Icon = QLabel(self.stepCard2)
        self.step2Icon.setObjectName(u"step2Icon")
        self.step2Icon.setMinimumSize(QSize(60, 60))
        self.step2Icon.setMaximumSize(QSize(60, 60))
        self.step2Icon.setAlignment(Qt.AlignCenter)
        self.step2Icon.setScaledContents(True)

        self.step2Layout.addWidget(self.step2Icon, 0, Qt.AlignHCenter)

        self.step2Title = QLabel(self.stepCard2)
        self.step2Title.setObjectName(u"step2Title")
        self.step2Title.setAlignment(Qt.AlignCenter)

        self.step2Layout.addWidget(self.step2Title)

        self.step2Desc = QLabel(self.stepCard2)
        self.step2Desc.setObjectName(u"step2Desc")
        self.step2Desc.setAlignment(Qt.AlignCenter)
        self.step2Desc.setWordWrap(True)

        self.step2Layout.addWidget(self.step2Desc)


        self.stepsRow.addWidget(self.stepCard2)

        self.stepCard3 = QFrame(self.guideCard)
        self.stepCard3.setObjectName(u"stepCard3")
        self.step3Layout = QVBoxLayout(self.stepCard3)
        self.step3Layout.setSpacing(8)
        self.step3Layout.setObjectName(u"step3Layout")
        self.step3Layout.setContentsMargins(14, 16, 14, 16)
        self.step3Icon = QLabel(self.stepCard3)
        self.step3Icon.setObjectName(u"step3Icon")
        self.step3Icon.setMinimumSize(QSize(60, 60))
        self.step3Icon.setMaximumSize(QSize(60, 60))
        self.step3Icon.setAlignment(Qt.AlignCenter)
        self.step3Icon.setScaledContents(True)

        self.step3Layout.addWidget(self.step3Icon, 0, Qt.AlignHCenter)

        self.step3Title = QLabel(self.stepCard3)
        self.step3Title.setObjectName(u"step3Title")
        self.step3Title.setAlignment(Qt.AlignCenter)

        self.step3Layout.addWidget(self.step3Title)

        self.step3Desc = QLabel(self.stepCard3)
        self.step3Desc.setObjectName(u"step3Desc")
        self.step3Desc.setAlignment(Qt.AlignCenter)
        self.step3Desc.setWordWrap(True)

        self.step3Layout.addWidget(self.step3Desc)


        self.stepsRow.addWidget(self.stepCard3)


        self.guideCardLayout.addLayout(self.stepsRow)


        self.connectPageLayout.addWidget(self.guideCard)

        self.deviceCard = QFrame(self.connectPage)
        self.deviceCard.setObjectName(u"deviceCard")
        self.deviceCard.setVisible(False)
        self.deviceCardLayout = QVBoxLayout(self.deviceCard)
        self.deviceCardLayout.setSpacing(10)
        self.deviceCardLayout.setObjectName(u"deviceCardLayout")
        self.deviceCardLayout.setContentsMargins(16, 14, 16, 14)
        self.deviceCardHeader = QHBoxLayout()
        self.deviceCardHeader.setObjectName(u"deviceCardHeader")
        self.deviceCardTitle = QLabel(self.deviceCard)
        self.deviceCardTitle.setObjectName(u"deviceCardTitle")

        self.deviceCardHeader.addWidget(self.deviceCardTitle)

        self.deviceHeadSpacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.deviceCardHeader.addItem(self.deviceHeadSpacer)

        self.maskIdsCheck = QCheckBox(self.deviceCard)
        self.maskIdsCheck.setObjectName(u"maskIdsCheck")

        self.deviceCardHeader.addWidget(self.maskIdsCheck)


        self.deviceCardLayout.addLayout(self.deviceCardHeader)

        self.deviceDivider = QFrame(self.deviceCard)
        self.deviceDivider.setObjectName(u"deviceDivider")
        self.deviceDivider.setFrameShape(QFrame.HLine)

        self.deviceCardLayout.addWidget(self.deviceDivider)

        self.deviceMetricsGrid = QGridLayout()
        self.deviceMetricsGrid.setObjectName(u"deviceMetricsGrid")
        self.deviceMetricsGrid.setHorizontalSpacing(10)
        self.deviceMetricsGrid.setVerticalSpacing(8)
        self.cellChipset = QFrame(self.deviceCard)
        self.cellChipset.setObjectName(u"cellChipset")
        self.clChipset = QVBoxLayout(self.cellChipset)
        self.clChipset.setSpacing(1)
        self.clChipset.setObjectName(u"clChipset")
        self.clChipset.setContentsMargins(10, 6, 10, 6)
        self.lblChipset = QLabel(self.cellChipset)
        self.lblChipset.setObjectName(u"lblChipset")

        self.clChipset.addWidget(self.lblChipset)

        self.valChipset = QLabel(self.cellChipset)
        self.valChipset.setObjectName(u"valChipset")
        self.valChipset.setTextInteractionFlags(Qt.TextSelectableByMouse)

        self.clChipset.addWidget(self.valChipset)


        self.deviceMetricsGrid.addWidget(self.cellChipset, 0, 0, 1, 1)

        self.cellHwcode = QFrame(self.deviceCard)
        self.cellHwcode.setObjectName(u"cellHwcode")
        self.clHwcode = QVBoxLayout(self.cellHwcode)
        self.clHwcode.setSpacing(1)
        self.clHwcode.setObjectName(u"clHwcode")
        self.clHwcode.setContentsMargins(10, 6, 10, 6)
        self.lblHwcode = QLabel(self.cellHwcode)
        self.lblHwcode.setObjectName(u"lblHwcode")

        self.clHwcode.addWidget(self.lblHwcode)

        self.valHwcode = QLabel(self.cellHwcode)
        self.valHwcode.setObjectName(u"valHwcode")
        self.valHwcode.setTextInteractionFlags(Qt.TextSelectableByMouse)

        self.clHwcode.addWidget(self.valHwcode)


        self.deviceMetricsGrid.addWidget(self.cellHwcode, 0, 1, 1, 1)

        self.cellBootmode = QFrame(self.deviceCard)
        self.cellBootmode.setObjectName(u"cellBootmode")
        self.clBootmode = QVBoxLayout(self.cellBootmode)
        self.clBootmode.setSpacing(1)
        self.clBootmode.setObjectName(u"clBootmode")
        self.clBootmode.setContentsMargins(10, 6, 10, 6)
        self.lblBootmode = QLabel(self.cellBootmode)
        self.lblBootmode.setObjectName(u"lblBootmode")

        self.clBootmode.addWidget(self.lblBootmode)

        self.valBootmode = QLabel(self.cellBootmode)
        self.valBootmode.setObjectName(u"valBootmode")
        self.valBootmode.setTextInteractionFlags(Qt.TextSelectableByMouse)

        self.clBootmode.addWidget(self.valBootmode)


        self.deviceMetricsGrid.addWidget(self.cellBootmode, 1, 0, 1, 1)

        self.cellStorage = QFrame(self.deviceCard)
        self.cellStorage.setObjectName(u"cellStorage")
        self.clStorage = QVBoxLayout(self.cellStorage)
        self.clStorage.setSpacing(1)
        self.clStorage.setObjectName(u"clStorage")
        self.clStorage.setContentsMargins(10, 6, 10, 6)
        self.lblStorage = QLabel(self.cellStorage)
        self.lblStorage.setObjectName(u"lblStorage")

        self.clStorage.addWidget(self.lblStorage)

        self.valStorage = QLabel(self.cellStorage)
        self.valStorage.setObjectName(u"valStorage")
        self.valStorage.setTextInteractionFlags(Qt.TextSelectableByMouse)

        self.clStorage.addWidget(self.valStorage)


        self.deviceMetricsGrid.addWidget(self.cellStorage, 1, 1, 1, 1)

        self.cellFlashId = QFrame(self.deviceCard)
        self.cellFlashId.setObjectName(u"cellFlashId")
        self.clFlashId = QVBoxLayout(self.cellFlashId)
        self.clFlashId.setSpacing(1)
        self.clFlashId.setObjectName(u"clFlashId")
        self.clFlashId.setContentsMargins(10, 6, 10, 6)
        self.lblFlashId = QLabel(self.cellFlashId)
        self.lblFlashId.setObjectName(u"lblFlashId")

        self.clFlashId.addWidget(self.lblFlashId)

        self.valFlashId = QLabel(self.cellFlashId)
        self.valFlashId.setObjectName(u"valFlashId")
        self.valFlashId.setTextInteractionFlags(Qt.TextSelectableByMouse)

        self.clFlashId.addWidget(self.valFlashId)


        self.deviceMetricsGrid.addWidget(self.cellFlashId, 2, 0, 1, 1)

        self.cellCapacity = QFrame(self.deviceCard)
        self.cellCapacity.setObjectName(u"cellCapacity")
        self.clCapacity = QVBoxLayout(self.cellCapacity)
        self.clCapacity.setSpacing(1)
        self.clCapacity.setObjectName(u"clCapacity")
        self.clCapacity.setContentsMargins(10, 6, 10, 6)
        self.lblCapacity = QLabel(self.cellCapacity)
        self.lblCapacity.setObjectName(u"lblCapacity")

        self.clCapacity.addWidget(self.lblCapacity)

        self.valCapacity = QLabel(self.cellCapacity)
        self.valCapacity.setObjectName(u"valCapacity")
        self.valCapacity.setTextInteractionFlags(Qt.TextSelectableByMouse)

        self.clCapacity.addWidget(self.valCapacity)


        self.deviceMetricsGrid.addWidget(self.cellCapacity, 2, 1, 1, 1)

        self.cellMeid = QFrame(self.deviceCard)
        self.cellMeid.setObjectName(u"cellMeid")
        self.hlMeid = QHBoxLayout(self.cellMeid)
        self.hlMeid.setObjectName(u"hlMeid")
        self.hlMeid.setContentsMargins(10, 6, 10, 6)
        self.vlMeid = QVBoxLayout()
        self.vlMeid.setSpacing(1)
        self.vlMeid.setObjectName(u"vlMeid")
        self.lblMeid = QLabel(self.cellMeid)
        self.lblMeid.setObjectName(u"lblMeid")

        self.vlMeid.addWidget(self.lblMeid)

        self.valMeid = QLabel(self.cellMeid)
        self.valMeid.setObjectName(u"valMeid")
        self.valMeid.setTextInteractionFlags(Qt.TextSelectableByMouse)

        self.vlMeid.addWidget(self.valMeid)


        self.hlMeid.addLayout(self.vlMeid)

        self.spMeid = QSpacerItem(10, 10, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.hlMeid.addItem(self.spMeid)

        self.copyMeidBtn = QPushButton(self.cellMeid)
        self.copyMeidBtn.setObjectName(u"copyMeidBtn")

        self.hlMeid.addWidget(self.copyMeidBtn)


        self.deviceMetricsGrid.addWidget(self.cellMeid, 3, 0, 1, 2)

        self.cellSocid = QFrame(self.deviceCard)
        self.cellSocid.setObjectName(u"cellSocid")
        self.hlSocid = QHBoxLayout(self.cellSocid)
        self.hlSocid.setObjectName(u"hlSocid")
        self.hlSocid.setContentsMargins(10, 6, 10, 6)
        self.vlSocid = QVBoxLayout()
        self.vlSocid.setSpacing(1)
        self.vlSocid.setObjectName(u"vlSocid")
        self.lblSocid = QLabel(self.cellSocid)
        self.lblSocid.setObjectName(u"lblSocid")

        self.vlSocid.addWidget(self.lblSocid)

        self.valSocid = QLabel(self.cellSocid)
        self.valSocid.setObjectName(u"valSocid")
        self.valSocid.setTextInteractionFlags(Qt.TextSelectableByMouse)

        self.vlSocid.addWidget(self.valSocid)


        self.hlSocid.addLayout(self.vlSocid)

        self.spSocid = QSpacerItem(10, 10, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.hlSocid.addItem(self.spSocid)

        self.copySocidBtn = QPushButton(self.cellSocid)
        self.copySocidBtn.setObjectName(u"copySocidBtn")

        self.hlSocid.addWidget(self.copySocidBtn)


        self.deviceMetricsGrid.addWidget(self.cellSocid, 4, 0, 1, 2)


        self.deviceCardLayout.addLayout(self.deviceMetricsGrid)


        self.connectPageLayout.addWidget(self.deviceCard)

        self.connectBottomSpacer = QSpacerItem(20, 20, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.connectPageLayout.addItem(self.connectBottomSpacer)

        self.pageStack.addWidget(self.connectPage)
        self.readtab = QWidget()
        self.readtab.setObjectName(u"readtab")
        self.readLayout = QVBoxLayout(self.readtab)
        self.readLayout.setSpacing(10)
        self.readLayout.setObjectName(u"readLayout")
        self.readLayout.setContentsMargins(0, 0, 0, 0)
        self.readHeader = QVBoxLayout()
        self.readHeader.setSpacing(2)
        self.readHeader.setObjectName(u"readHeader")
        self.readPageTitle = QLabel(self.readtab)
        self.readPageTitle.setObjectName(u"readPageTitle")

        self.readHeader.addWidget(self.readPageTitle)

        self.readtitle = QLabel(self.readtab)
        self.readtitle.setObjectName(u"readtitle")

        self.readHeader.addWidget(self.readtitle)


        self.readLayout.addLayout(self.readHeader)

        self.readToolbar = QHBoxLayout()
        self.readToolbar.setSpacing(8)
        self.readToolbar.setObjectName(u"readToolbar")
        self.searchRead = QLineEdit(self.readtab)
        self.searchRead.setObjectName(u"searchRead")
        self.searchRead.setClearButtonEnabled(True)

        self.readToolbar.addWidget(self.searchRead)

        self.readselectallcheckbox = QCheckBox(self.readtab)
        self.readselectallcheckbox.setObjectName(u"readselectallcheckbox")

        self.readToolbar.addWidget(self.readselectallcheckbox)

        self.readDumpGPTCheckbox = QCheckBox(self.readtab)
        self.readDumpGPTCheckbox.setObjectName(u"readDumpGPTCheckbox")
        self.readDumpGPTCheckbox.setChecked(True)

        self.readToolbar.addWidget(self.readDumpGPTCheckbox)

        self.readSummary = QLabel(self.readtab)
        self.readSummary.setObjectName(u"readSummary")

        self.readToolbar.addWidget(self.readSummary)

        self.readpartitionsbtn = QPushButton(self.readtab)
        self.readpartitionsbtn.setObjectName(u"readpartitionsbtn")

        self.readToolbar.addWidget(self.readpartitionsbtn)


        self.readLayout.addLayout(self.readToolbar)

        self.readTableCard = QFrame(self.readtab)
        self.readTableCard.setObjectName(u"readTableCard")
        self.readCardLayout = QVBoxLayout(self.readTableCard)
        self.readCardLayout.setSpacing(0)
        self.readCardLayout.setObjectName(u"readCardLayout")
        self.readCardLayout.setContentsMargins(0, 0, 0, 0)
        self.readTableHeaderBar = QWidget(self.readTableCard)
        self.readTableHeaderBar.setObjectName(u"readTableHeaderBar")
        self.readHdrLayout = QHBoxLayout(self.readTableHeaderBar)
        self.readHdrLayout.setObjectName(u"readHdrLayout")
        self.readHdrLayout.setContentsMargins(12, 4, 14, 4)
        self.readColPart = QLabel(self.readTableHeaderBar)
        self.readColPart.setObjectName(u"readColPart")

        self.readHdrLayout.addWidget(self.readColPart)

        self.readHdrSpacer = QSpacerItem(40, 10, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.readHdrLayout.addItem(self.readHdrSpacer)

        self.readColSize = QLabel(self.readTableHeaderBar)
        self.readColSize.setObjectName(u"readColSize")
        self.readColSize.setAlignment(Qt.AlignRight|Qt.AlignVCenter)

        self.readHdrLayout.addWidget(self.readColSize)


        self.readCardLayout.addWidget(self.readTableHeaderBar)

        self.readpartitionList = QScrollArea(self.readTableCard)
        self.readpartitionList.setObjectName(u"readpartitionList")
        self.readpartitionList.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.readpartitionList.setWidgetResizable(True)
        self.readScrollContents = QWidget()
        self.readScrollContents.setObjectName(u"readScrollContents")
        self.readpartitionList.setWidget(self.readScrollContents)

        self.readCardLayout.addWidget(self.readpartitionList)


        self.readLayout.addWidget(self.readTableCard)

        self.pageStack.addWidget(self.readtab)
        self.writetab = QWidget()
        self.writetab.setObjectName(u"writetab")
        self.writeLayout = QVBoxLayout(self.writetab)
        self.writeLayout.setSpacing(10)
        self.writeLayout.setObjectName(u"writeLayout")
        self.writeLayout.setContentsMargins(0, 0, 0, 0)
        self.writeHeader = QVBoxLayout()
        self.writeHeader.setSpacing(2)
        self.writeHeader.setObjectName(u"writeHeader")
        self.writePageTitle = QLabel(self.writetab)
        self.writePageTitle.setObjectName(u"writePageTitle")

        self.writeHeader.addWidget(self.writePageTitle)

        self.writetitle = QLabel(self.writetab)
        self.writetitle.setObjectName(u"writetitle")

        self.writeHeader.addWidget(self.writetitle)


        self.writeLayout.addLayout(self.writeHeader)

        self.writeToolbar = QHBoxLayout()
        self.writeToolbar.setSpacing(8)
        self.writeToolbar.setObjectName(u"writeToolbar")
        self.searchWrite = QLineEdit(self.writetab)
        self.searchWrite.setObjectName(u"searchWrite")
        self.searchWrite.setClearButtonEnabled(True)

        self.writeToolbar.addWidget(self.searchWrite)

        self.writeselectfromdir = QPushButton(self.writetab)
        self.writeselectfromdir.setObjectName(u"writeselectfromdir")

        self.writeToolbar.addWidget(self.writeselectfromdir)

        self.writeSummary = QLabel(self.writetab)
        self.writeSummary.setObjectName(u"writeSummary")

        self.writeToolbar.addWidget(self.writeSummary)

        self.writepartbtn = QPushButton(self.writetab)
        self.writepartbtn.setObjectName(u"writepartbtn")

        self.writeToolbar.addWidget(self.writepartbtn)


        self.writeLayout.addLayout(self.writeToolbar)

        self.writeTableCard = QFrame(self.writetab)
        self.writeTableCard.setObjectName(u"writeTableCard")
        self.writeCardLayout = QVBoxLayout(self.writeTableCard)
        self.writeCardLayout.setSpacing(0)
        self.writeCardLayout.setObjectName(u"writeCardLayout")
        self.writeCardLayout.setContentsMargins(0, 0, 0, 0)
        self.writeTableHeaderBar = QWidget(self.writeTableCard)
        self.writeTableHeaderBar.setObjectName(u"writeTableHeaderBar")
        self.writeHdrLayout = QHBoxLayout(self.writeTableHeaderBar)
        self.writeHdrLayout.setObjectName(u"writeHdrLayout")
        self.writeHdrLayout.setContentsMargins(12, 4, 14, 4)
        self.writeColPart = QLabel(self.writeTableHeaderBar)
        self.writeColPart.setObjectName(u"writeColPart")
        self.writeColPart.setMinimumSize(QSize(185, 0))
        self.writeColPart.setMaximumSize(QSize(185, 16777215))

        self.writeHdrLayout.addWidget(self.writeColPart)

        self.writeColSize = QLabel(self.writeTableHeaderBar)
        self.writeColSize.setObjectName(u"writeColSize")
        self.writeColSize.setMinimumSize(QSize(82, 0))
        self.writeColSize.setMaximumSize(QSize(82, 16777215))
        self.writeColSize.setAlignment(Qt.AlignRight|Qt.AlignVCenter)

        self.writeHdrLayout.addWidget(self.writeColSize)

        self.writeColFile = QLabel(self.writeTableHeaderBar)
        self.writeColFile.setObjectName(u"writeColFile")

        self.writeHdrLayout.addWidget(self.writeColFile)


        self.writeCardLayout.addWidget(self.writeTableHeaderBar)

        self.writepartitionList = QScrollArea(self.writeTableCard)
        self.writepartitionList.setObjectName(u"writepartitionList")
        self.writepartitionList.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.writepartitionList.setWidgetResizable(True)
        self.writeScrollContents = QWidget()
        self.writeScrollContents.setObjectName(u"writeScrollContents")
        self.writepartitionList.setWidget(self.writeScrollContents)

        self.writeCardLayout.addWidget(self.writepartitionList)


        self.writeLayout.addWidget(self.writeTableCard)

        self.pageStack.addWidget(self.writetab)
        self.erasetab = QWidget()
        self.erasetab.setObjectName(u"erasetab")
        self.eraseLayout = QVBoxLayout(self.erasetab)
        self.eraseLayout.setSpacing(10)
        self.eraseLayout.setObjectName(u"eraseLayout")
        self.eraseLayout.setContentsMargins(0, 0, 0, 0)
        self.eraseHeader = QVBoxLayout()
        self.eraseHeader.setSpacing(2)
        self.eraseHeader.setObjectName(u"eraseHeader")
        self.erasePageTitle = QLabel(self.erasetab)
        self.erasePageTitle.setObjectName(u"erasePageTitle")

        self.eraseHeader.addWidget(self.erasePageTitle)

        self.erasetitle = QLabel(self.erasetab)
        self.erasetitle.setObjectName(u"erasetitle")

        self.eraseHeader.addWidget(self.erasetitle)


        self.eraseLayout.addLayout(self.eraseHeader)

        self.eraseToolbar = QHBoxLayout()
        self.eraseToolbar.setSpacing(8)
        self.eraseToolbar.setObjectName(u"eraseToolbar")
        self.searchErase = QLineEdit(self.erasetab)
        self.searchErase.setObjectName(u"searchErase")
        self.searchErase.setClearButtonEnabled(True)

        self.eraseToolbar.addWidget(self.searchErase)

        self.eraseselectallpartitionscheckbox = QCheckBox(self.erasetab)
        self.eraseselectallpartitionscheckbox.setObjectName(u"eraseselectallpartitionscheckbox")

        self.eraseToolbar.addWidget(self.eraseselectallpartitionscheckbox)

        self.eraseSummary = QLabel(self.erasetab)
        self.eraseSummary.setObjectName(u"eraseSummary")

        self.eraseToolbar.addWidget(self.eraseSummary)

        self.erasepartitionsbtn = QPushButton(self.erasetab)
        self.erasepartitionsbtn.setObjectName(u"erasepartitionsbtn")

        self.eraseToolbar.addWidget(self.erasepartitionsbtn)


        self.eraseLayout.addLayout(self.eraseToolbar)

        self.eraseTableCard = QFrame(self.erasetab)
        self.eraseTableCard.setObjectName(u"eraseTableCard")
        self.eraseCardLayout = QVBoxLayout(self.eraseTableCard)
        self.eraseCardLayout.setSpacing(0)
        self.eraseCardLayout.setObjectName(u"eraseCardLayout")
        self.eraseCardLayout.setContentsMargins(0, 0, 0, 0)
        self.eraseTableHeaderBar = QWidget(self.eraseTableCard)
        self.eraseTableHeaderBar.setObjectName(u"eraseTableHeaderBar")
        self.eraseHdrLayout = QHBoxLayout(self.eraseTableHeaderBar)
        self.eraseHdrLayout.setObjectName(u"eraseHdrLayout")
        self.eraseHdrLayout.setContentsMargins(12, 4, 14, 4)
        self.eraseColPart = QLabel(self.eraseTableHeaderBar)
        self.eraseColPart.setObjectName(u"eraseColPart")

        self.eraseHdrLayout.addWidget(self.eraseColPart)

        self.eraseHdrSpacer = QSpacerItem(40, 10, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.eraseHdrLayout.addItem(self.eraseHdrSpacer)

        self.eraseColSize = QLabel(self.eraseTableHeaderBar)
        self.eraseColSize.setObjectName(u"eraseColSize")
        self.eraseColSize.setAlignment(Qt.AlignRight|Qt.AlignVCenter)

        self.eraseHdrLayout.addWidget(self.eraseColSize)


        self.eraseCardLayout.addWidget(self.eraseTableHeaderBar)

        self.erasepartitionList = QScrollArea(self.eraseTableCard)
        self.erasepartitionList.setObjectName(u"erasepartitionList")
        self.erasepartitionList.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.erasepartitionList.setWidgetResizable(True)
        self.eraseScrollContents = QWidget()
        self.eraseScrollContents.setObjectName(u"eraseScrollContents")
        self.erasepartitionList.setWidget(self.eraseScrollContents)

        self.eraseCardLayout.addWidget(self.erasepartitionList)


        self.eraseLayout.addWidget(self.eraseTableCard)

        self.pageStack.addWidget(self.erasetab)
        self.tab = QWidget()
        self.tab.setObjectName(u"tab")
        self.toolsLayout = QVBoxLayout(self.tab)
        self.toolsLayout.setSpacing(12)
        self.toolsLayout.setObjectName(u"toolsLayout")
        self.toolsLayout.setContentsMargins(0, 0, 0, 0)
        self.toolsHeader = QVBoxLayout()
        self.toolsHeader.setSpacing(2)
        self.toolsHeader.setObjectName(u"toolsHeader")
        self.toolsPageTitle = QLabel(self.tab)
        self.toolsPageTitle.setObjectName(u"toolsPageTitle")

        self.toolsHeader.addWidget(self.toolsPageTitle)

        self.toolsPageSubtitle = QLabel(self.tab)
        self.toolsPageSubtitle.setObjectName(u"toolsPageSubtitle")

        self.toolsHeader.addWidget(self.toolsPageSubtitle)


        self.toolsLayout.addLayout(self.toolsHeader)

        self.toolsGrid = QGridLayout()
        self.toolsGrid.setObjectName(u"toolsGrid")
        self.toolsGrid.setHorizontalSpacing(14)
        self.toolsGrid.setVerticalSpacing(14)
        self.readToolsCard = QFrame(self.tab)
        self.readToolsCard.setObjectName(u"readToolsCard")
        self.rtLayout = QVBoxLayout(self.readToolsCard)
        self.rtLayout.setSpacing(8)
        self.rtLayout.setObjectName(u"rtLayout")
        self.rtLayout.setContentsMargins(16, 14, 16, 14)
        self.rtHead = QHBoxLayout()
        self.rtHead.setObjectName(u"rtHead")
        self.rtTitle = QLabel(self.readToolsCard)
        self.rtTitle.setObjectName(u"rtTitle")

        self.rtHead.addWidget(self.rtTitle)

        self.rtSp = QSpacerItem(20, 10, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.rtHead.addItem(self.rtSp)

        self.rtBadge = QLabel(self.readToolsCard)
        self.rtBadge.setObjectName(u"rtBadge")

        self.rtHead.addWidget(self.rtBadge)


        self.rtLayout.addLayout(self.rtHead)

        self.rtDiv = QFrame(self.readToolsCard)
        self.rtDiv.setObjectName(u"rtDiv")
        self.rtDiv.setFrameShape(QFrame.HLine)

        self.rtLayout.addWidget(self.rtDiv)

        self.readflashbtn = QPushButton(self.readToolsCard)
        self.readflashbtn.setObjectName(u"readflashbtn")

        self.rtLayout.addWidget(self.readflashbtn)

        self.readpreloaderbtn = QPushButton(self.readToolsCard)
        self.readpreloaderbtn.setObjectName(u"readpreloaderbtn")

        self.rtLayout.addWidget(self.readpreloaderbtn)

        self.readboot2btn = QPushButton(self.readToolsCard)
        self.readboot2btn.setObjectName(u"readboot2btn")

        self.rtLayout.addWidget(self.readboot2btn)

        self.readrpmbbtn = QPushButton(self.readToolsCard)
        self.readrpmbbtn.setObjectName(u"readrpmbbtn")

        self.rtLayout.addWidget(self.readrpmbbtn)

        self.rtBot = QSpacerItem(10, 10, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.rtLayout.addItem(self.rtBot)


        self.toolsGrid.addWidget(self.readToolsCard, 0, 0, 1, 1)

        self.writeToolsCard = QFrame(self.tab)
        self.writeToolsCard.setObjectName(u"writeToolsCard")
        self.wtLayout = QVBoxLayout(self.writeToolsCard)
        self.wtLayout.setSpacing(8)
        self.wtLayout.setObjectName(u"wtLayout")
        self.wtLayout.setContentsMargins(16, 14, 16, 14)
        self.wtHead = QHBoxLayout()
        self.wtHead.setObjectName(u"wtHead")
        self.wtTitle = QLabel(self.writeToolsCard)
        self.wtTitle.setObjectName(u"wtTitle")

        self.wtHead.addWidget(self.wtTitle)

        self.wtSp = QSpacerItem(20, 10, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.wtHead.addItem(self.wtSp)

        self.wtBadge = QLabel(self.writeToolsCard)
        self.wtBadge.setObjectName(u"wtBadge")

        self.wtHead.addWidget(self.wtBadge)


        self.wtLayout.addLayout(self.wtHead)

        self.wtDiv = QFrame(self.writeToolsCard)
        self.wtDiv.setObjectName(u"wtDiv")
        self.wtDiv.setFrameShape(QFrame.HLine)

        self.wtLayout.addWidget(self.wtDiv)

        self.writeflashbtn = QPushButton(self.writeToolsCard)
        self.writeflashbtn.setObjectName(u"writeflashbtn")

        self.wtLayout.addWidget(self.writeflashbtn)

        self.writepreloaderbtn = QPushButton(self.writeToolsCard)
        self.writepreloaderbtn.setObjectName(u"writepreloaderbtn")

        self.wtLayout.addWidget(self.writepreloaderbtn)

        self.writeboot2btn = QPushButton(self.writeToolsCard)
        self.writeboot2btn.setObjectName(u"writeboot2btn")

        self.wtLayout.addWidget(self.writeboot2btn)

        self.writerpmbbtn = QPushButton(self.writeToolsCard)
        self.writerpmbbtn.setObjectName(u"writerpmbbtn")

        self.wtLayout.addWidget(self.writerpmbbtn)

        self.wtBot = QSpacerItem(10, 10, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.wtLayout.addItem(self.wtBot)


        self.toolsGrid.addWidget(self.writeToolsCard, 0, 1, 1, 1)

        self.eraseToolsCard = QFrame(self.tab)
        self.eraseToolsCard.setObjectName(u"eraseToolsCard")
        self.etLayout = QVBoxLayout(self.eraseToolsCard)
        self.etLayout.setSpacing(8)
        self.etLayout.setObjectName(u"etLayout")
        self.etLayout.setContentsMargins(16, 14, 16, 14)
        self.etHead = QHBoxLayout()
        self.etHead.setObjectName(u"etHead")
        self.etTitle = QLabel(self.eraseToolsCard)
        self.etTitle.setObjectName(u"etTitle")

        self.etHead.addWidget(self.etTitle)

        self.etSp = QSpacerItem(20, 10, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.etHead.addItem(self.etSp)

        self.etBadge = QLabel(self.eraseToolsCard)
        self.etBadge.setObjectName(u"etBadge")

        self.etHead.addWidget(self.etBadge)


        self.etLayout.addLayout(self.etHead)

        self.etDiv = QFrame(self.eraseToolsCard)
        self.etDiv.setObjectName(u"etDiv")
        self.etDiv.setFrameShape(QFrame.HLine)

        self.etLayout.addWidget(self.etDiv)

        self.erasepreloaderbtn = QPushButton(self.eraseToolsCard)
        self.erasepreloaderbtn.setObjectName(u"erasepreloaderbtn")

        self.etLayout.addWidget(self.erasepreloaderbtn)

        self.eraseboot2btn = QPushButton(self.eraseToolsCard)
        self.eraseboot2btn.setObjectName(u"eraseboot2btn")

        self.etLayout.addWidget(self.eraseboot2btn)

        self.eraserpmbbtn = QPushButton(self.eraseToolsCard)
        self.eraserpmbbtn.setObjectName(u"eraserpmbbtn")

        self.etLayout.addWidget(self.eraserpmbbtn)

        self.etBot = QSpacerItem(10, 10, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.etLayout.addItem(self.etBot)


        self.toolsGrid.addWidget(self.eraseToolsCard, 1, 0, 1, 1)

        self.bootToolsCard = QFrame(self.tab)
        self.bootToolsCard.setObjectName(u"bootToolsCard")
        self.btLayout = QVBoxLayout(self.bootToolsCard)
        self.btLayout.setSpacing(8)
        self.btLayout.setObjectName(u"btLayout")
        self.btLayout.setContentsMargins(16, 14, 16, 14)
        self.btHead = QHBoxLayout()
        self.btHead.setObjectName(u"btHead")
        self.btTitle = QLabel(self.bootToolsCard)
        self.btTitle.setObjectName(u"btTitle")

        self.btHead.addWidget(self.btTitle)

        self.btSp = QSpacerItem(20, 10, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.btHead.addItem(self.btSp)

        self.btBadge = QLabel(self.bootToolsCard)
        self.btBadge.setObjectName(u"btBadge")

        self.btHead.addWidget(self.btBadge)


        self.btLayout.addLayout(self.btHead)

        self.btDiv = QFrame(self.bootToolsCard)
        self.btDiv.setObjectName(u"btDiv")
        self.btDiv.setFrameShape(QFrame.HLine)

        self.btLayout.addWidget(self.btDiv)

        self.unlockbutton = QPushButton(self.bootToolsCard)
        self.unlockbutton.setObjectName(u"unlockbutton")

        self.btLayout.addWidget(self.unlockbutton)

        self.lockbutton = QPushButton(self.bootToolsCard)
        self.lockbutton.setObjectName(u"lockbutton")

        self.btLayout.addWidget(self.lockbutton)

        self.btBot = QSpacerItem(10, 10, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.btLayout.addItem(self.btBot)


        self.toolsGrid.addWidget(self.bootToolsCard, 1, 1, 1, 1)


        self.toolsLayout.addLayout(self.toolsGrid)

        self.toolsBotSpacer = QSpacerItem(20, 20, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.toolsLayout.addItem(self.toolsBotSpacer)

        self.pageStack.addWidget(self.tab)
        self.keytab = QWidget()
        self.keytab.setObjectName(u"keytab")
        self.keysLayout = QVBoxLayout(self.keytab)
        self.keysLayout.setSpacing(10)
        self.keysLayout.setObjectName(u"keysLayout")
        self.keysLayout.setContentsMargins(0, 0, 0, 0)
        self.keysHeader = QVBoxLayout()
        self.keysHeader.setSpacing(2)
        self.keysHeader.setObjectName(u"keysHeader")
        self.keysPageTitle = QLabel(self.keytab)
        self.keysPageTitle.setObjectName(u"keysPageTitle")

        self.keysHeader.addWidget(self.keysPageTitle)

        self.keysPageSubtitle = QLabel(self.keytab)
        self.keysPageSubtitle.setObjectName(u"keysPageSubtitle")

        self.keysHeader.addWidget(self.keysPageSubtitle)


        self.keysLayout.addLayout(self.keysHeader)

        self.keysToolbar = QHBoxLayout()
        self.keysToolbar.setSpacing(8)
        self.keysToolbar.setObjectName(u"keysToolbar")
        self.generatekeybtn = QPushButton(self.keytab)
        self.generatekeybtn.setObjectName(u"generatekeybtn")

        self.keysToolbar.addWidget(self.generatekeybtn)

        self.copyAllKeysBtn = QPushButton(self.keytab)
        self.copyAllKeysBtn.setObjectName(u"copyAllKeysBtn")

        self.keysToolbar.addWidget(self.copyAllKeysBtn)

        self.keystatuslabel = QLabel(self.keytab)
        self.keystatuslabel.setObjectName(u"keystatuslabel")

        self.keysToolbar.addWidget(self.keystatuslabel)

        self.keysSp = QSpacerItem(20, 10, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.keysToolbar.addItem(self.keysSp)


        self.keysLayout.addLayout(self.keysToolbar)

        self.keytable = QTableWidget(self.keytab)
        if (self.keytable.columnCount() < 2):
            self.keytable.setColumnCount(2)
        __qtablewidgetitem = QTableWidgetItem()
        self.keytable.setHorizontalHeaderItem(0, __qtablewidgetitem)
        __qtablewidgetitem1 = QTableWidgetItem()
        self.keytable.setHorizontalHeaderItem(1, __qtablewidgetitem1)
        self.keytable.setObjectName(u"keytable")
        self.keytable.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.keytable.setAlternatingRowColors(True)
        self.keytable.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.keytable.setSortingEnabled(True)
        self.keytable.setWordWrap(False)
        self.keytable.horizontalHeader().setStretchLastSection(True)
        self.keytable.verticalHeader().setVisible(False)

        self.keysLayout.addWidget(self.keytable)

        self.pageStack.addWidget(self.keytab)

        self.upperLayout.addWidget(self.pageStack)

        self.progressCard = QFrame(self.pageContainer)
        self.progressCard.setObjectName(u"progressCard")
        self.progressCard.setVisible(False)
        self.progLayout = QVBoxLayout(self.progressCard)
        self.progLayout.setSpacing(5)
        self.progLayout.setObjectName(u"progLayout")
        self.progLayout.setContentsMargins(14, 10, 14, 10)
        self.partProgressText = QLabel(self.progressCard)
        self.partProgressText.setObjectName(u"partProgressText")
        self.partProgressText.setTextFormat(Qt.RichText)

        self.progLayout.addWidget(self.partProgressText)

        self.partProgress = QProgressBar(self.progressCard)
        self.partProgress.setObjectName(u"partProgress")
        self.partProgress.setValue(0)

        self.progLayout.addWidget(self.partProgress)

        self.fullProgressText = QLabel(self.progressCard)
        self.fullProgressText.setObjectName(u"fullProgressText")
        self.fullProgressText.setTextFormat(Qt.RichText)

        self.progLayout.addWidget(self.fullProgressText)

        self.fullProgress = QProgressBar(self.progressCard)
        self.fullProgress.setObjectName(u"fullProgress")
        self.fullProgress.setValue(0)

        self.progLayout.addWidget(self.fullProgress)


        self.upperLayout.addWidget(self.progressCard)

        self.mainSplitter.addWidget(self.pageContainer)
        self.logPanel = QWidget(self.mainSplitter)
        self.logPanel.setObjectName(u"logPanel")
        self.logPanelLayout = QVBoxLayout(self.logPanel)
        self.logPanelLayout.setSpacing(0)
        self.logPanelLayout.setObjectName(u"logPanelLayout")
        self.logPanelLayout.setContentsMargins(0, 0, 0, 0)
        self.logHeader = QWidget(self.logPanel)
        self.logHeader.setObjectName(u"logHeader")
        self.logHeader.setMinimumSize(QSize(0, 34))
        self.logHeader.setMaximumSize(QSize(16777215, 34))
        self.logHeaderLayout = QHBoxLayout(self.logHeader)
        self.logHeaderLayout.setSpacing(8)
        self.logHeaderLayout.setObjectName(u"logHeaderLayout")
        self.logHeaderLayout.setContentsMargins(10, 2, 12, 2)
        self.logCollapseBtn = QPushButton(self.logHeader)
        self.logCollapseBtn.setObjectName(u"logCollapseBtn")

        self.logHeaderLayout.addWidget(self.logCollapseBtn)

        self.logCountLabel = QLabel(self.logHeader)
        self.logCountLabel.setObjectName(u"logCountLabel")

        self.logHeaderLayout.addWidget(self.logCountLabel)

        self.logHdrSpacer = QSpacerItem(40, 10, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.logHeaderLayout.addItem(self.logHdrSpacer)

        self.autoScrollCheck = QCheckBox(self.logHeader)
        self.autoScrollCheck.setObjectName(u"autoScrollCheck")
        self.autoScrollCheck.setChecked(True)

        self.logHeaderLayout.addWidget(self.autoScrollCheck)

        self.logCopyBtn = QPushButton(self.logHeader)
        self.logCopyBtn.setObjectName(u"logCopyBtn")

        self.logHeaderLayout.addWidget(self.logCopyBtn)

        self.logClearBtn = QPushButton(self.logHeader)
        self.logClearBtn.setObjectName(u"logClearBtn")

        self.logHeaderLayout.addWidget(self.logClearBtn)

        self.logSaveBtn = QPushButton(self.logHeader)
        self.logSaveBtn.setObjectName(u"logSaveBtn")

        self.logHeaderLayout.addWidget(self.logSaveBtn)


        self.logPanelLayout.addWidget(self.logHeader)

        self.logBox = QPlainTextEdit(self.logPanel)
        self.logBox.setObjectName(u"logBox")
        self.logBox.setReadOnly(True)
        self.logBox.setLineWrapMode(QPlainTextEdit.NoWrap)
        self.logBox.setMaximumBlockCount(10000)

        self.logPanelLayout.addWidget(self.logBox)

        self.mainSplitter.addWidget(self.logPanel)

        self.contentLayout.addWidget(self.mainSplitter)


        self.bodyLayout.addWidget(self.contentArea)


        self.rootLayout.addLayout(self.bodyLayout)

        MainWindow.setCentralWidget(self.centralwidget)
        self.menubar = QMenuBar(MainWindow)
        self.menubar.setObjectName(u"menubar")
        self.menuFile = QMenu(self.menubar)
        self.menuFile.setObjectName(u"menuFile")
        MainWindow.setMenuBar(self.menubar)

        self.menubar.addAction(self.menuFile.menuAction())
        self.menuFile.addAction(self.action_Quit)

        self.retranslateUi(MainWindow)

        self.pageStack.setCurrentIndex(0)


        QMetaObject.connectSlotsByName(MainWindow)
    # setupUi

    def retranslateUi(self, MainWindow):
        MainWindow.setWindowTitle(QCoreApplication.translate("MainWindow", u"MTKClient - Version 2.1.4", None))
        self.action_Quit.setText(QCoreApplication.translate("MainWindow", u"&Quit", None))
        self.appTitle.setText(QCoreApplication.translate("MainWindow", u"MTKClient", None))
        self.versionBadge.setText(QCoreApplication.translate("MainWindow", u"v2.1.4", None))
        self.statusText.setText(QCoreApplication.translate("MainWindow", u"Waiting for device...", None))
        self.themeToggleBtn.setText(QCoreApplication.translate("MainWindow", u"Dark Mode", None))
        self.logHeaderToggleBtn.setText(QCoreApplication.translate("MainWindow", u"Log", None))
        self.navSection.setText(QCoreApplication.translate("MainWindow", u"NAVIGATION", None))
        self.navConnectionBtn.setText(QCoreApplication.translate("MainWindow", u"Connection", None))
        self.navReadBtn.setText(QCoreApplication.translate("MainWindow", u"Read Partitions", None))
        self.navWriteBtn.setText(QCoreApplication.translate("MainWindow", u"Write Partitions", None))
        self.navEraseBtn.setText(QCoreApplication.translate("MainWindow", u"Erase Partitions", None))
        self.navToolsBtn.setText(QCoreApplication.translate("MainWindow", u"Flash Tools", None))
        self.navKeysBtn.setText(QCoreApplication.translate("MainWindow", u"Keys", None))
        self.optionsSection.setText(QCoreApplication.translate("MainWindow", u"CONNECTION OPTIONS", None))
        self.consettings2btn.setText(QCoreApplication.translate("MainWindow", u"Preloader...", None))
#if QT_CONFIG(tooltip)
        self.clearPreloaderBtn.setToolTip(QCoreApplication.translate("MainWindow", u"Clear preloader file", None))
#endif // QT_CONFIG(tooltip)
        self.clearPreloaderBtn.setText("")
        self.preloaderBadge.setText(QCoreApplication.translate("MainWindow", u"Auto (from RAM)", None))
        self.consettingsbtn.setText(QCoreApplication.translate("MainWindow", u"DA Loader...", None))
#if QT_CONFIG(tooltip)
        self.clearLoaderBtn.setToolTip(QCoreApplication.translate("MainWindow", u"Clear DA loader file", None))
#endif // QT_CONFIG(tooltip)
        self.clearLoaderBtn.setText("")
        self.loaderBadge.setText(QCoreApplication.translate("MainWindow", u"Auto (built-in)", None))
        self.serialportbtn.setText(QCoreApplication.translate("MainWindow", u"Serial Port...", None))
#if QT_CONFIG(tooltip)
        self.clearSerialBtn.setToolTip(QCoreApplication.translate("MainWindow", u"Switch back to USB auto-detect", None))
#endif // QT_CONFIG(tooltip)
        self.clearSerialBtn.setText("")
        self.serialBadge.setText(QCoreApplication.translate("MainWindow", u"USB Auto", None))
        self.iotcheck.setText(QCoreApplication.translate("MainWindow", u"IoT Mode", None))
        self.sidebarFooter.setText(QCoreApplication.translate("MainWindow", u"MTKClient v2.1.4 \u00b7 Local USB", None))
        self.connectPageTitle.setText(QCoreApplication.translate("MainWindow", u"Device Connection", None))
        self.connectPageSubtitle.setText(QCoreApplication.translate("MainWindow", u"Connect a MediaTek device in BROM or Preloader mode to unlock partition tools.", None))
        self.phoneInfoTextbox.setText(QCoreApplication.translate("MainWindow", u"Waiting for MediaTek device", None))
        self.phoneDebugInfoTextbox.setText(QCoreApplication.translate("MainWindow", u"Power off the phone, hold Vol+ / Vol\u2212 (BROM mode), and plug in the USB cable.", None))
        self.guideCardTitle.setText(QCoreApplication.translate("MainWindow", u"How to Connect", None))
        self.step1Title.setText(QCoreApplication.translate("MainWindow", u"1. Power Off", None))
        self.step1Desc.setText(QCoreApplication.translate("MainWindow", u"Shut down the phone completely. If stuck, hold Power for 10s.", None))
        self.step2Title.setText(QCoreApplication.translate("MainWindow", u"2. Hold Buttons", None))
        self.step2Desc.setText(QCoreApplication.translate("MainWindow", u"Hold Vol+ / Vol\u2212 for BROM mode, or no buttons for Preloader.", None))
        self.step3Title.setText(QCoreApplication.translate("MainWindow", u"3. Plug USB", None))
        self.step3Desc.setText(QCoreApplication.translate("MainWindow", u"Connect a direct data cable and release buttons once detected.", None))
        self.deviceCardTitle.setText(QCoreApplication.translate("MainWindow", u"Device Information", None))
        self.maskIdsCheck.setText(QCoreApplication.translate("MainWindow", u"Mask IDs", None))
        self.lblChipset.setText(QCoreApplication.translate("MainWindow", u"Chipset", None))
        self.valChipset.setText(QCoreApplication.translate("MainWindow", u"\u2014", None))
        self.lblHwcode.setText(QCoreApplication.translate("MainWindow", u"HW Code", None))
        self.valHwcode.setText(QCoreApplication.translate("MainWindow", u"\u2014", None))
        self.lblBootmode.setText(QCoreApplication.translate("MainWindow", u"Boot Mode", None))
        self.valBootmode.setText(QCoreApplication.translate("MainWindow", u"\u2014", None))
        self.lblStorage.setText(QCoreApplication.translate("MainWindow", u"Storage", None))
        self.valStorage.setText(QCoreApplication.translate("MainWindow", u"\u2014", None))
        self.lblFlashId.setText(QCoreApplication.translate("MainWindow", u"Flash ID / Part", None))
        self.valFlashId.setText(QCoreApplication.translate("MainWindow", u"\u2014", None))
        self.lblCapacity.setText(QCoreApplication.translate("MainWindow", u"User Capacity", None))
        self.valCapacity.setText(QCoreApplication.translate("MainWindow", u"\u2014", None))
        self.lblMeid.setText(QCoreApplication.translate("MainWindow", u"ME_ID", None))
        self.valMeid.setText(QCoreApplication.translate("MainWindow", u"\u2014", None))
        self.copyMeidBtn.setText(QCoreApplication.translate("MainWindow", u"Copy", None))
        self.lblSocid.setText(QCoreApplication.translate("MainWindow", u"SOC_ID", None))
        self.valSocid.setText(QCoreApplication.translate("MainWindow", u"\u2014", None))
        self.copySocidBtn.setText(QCoreApplication.translate("MainWindow", u"Copy", None))
        self.readPageTitle.setText(QCoreApplication.translate("MainWindow", u"Read Partitions", None))
        self.readtitle.setText(QCoreApplication.translate("MainWindow", u"Select partitions to dump", None))
        self.searchRead.setPlaceholderText(QCoreApplication.translate("MainWindow", u"Search partitions...", None))
        self.readselectallcheckbox.setText(QCoreApplication.translate("MainWindow", u"Select all", None))
        self.readDumpGPTCheckbox.setText(QCoreApplication.translate("MainWindow", u"Dump GPT", None))
        self.readSummary.setText(QCoreApplication.translate("MainWindow", u"0 selected \u00b7 0B", None))
        self.readpartitionsbtn.setText(QCoreApplication.translate("MainWindow", u"Read Selected", None))
        self.readColPart.setText(QCoreApplication.translate("MainWindow", u"PARTITION", None))
        self.readColSize.setText(QCoreApplication.translate("MainWindow", u"SIZE", None))
        self.writePageTitle.setText(QCoreApplication.translate("MainWindow", u"Write Partitions", None))
        self.writetitle.setText(QCoreApplication.translate("MainWindow", u"Assign image files (.bin / .img) manually or load a full folder automatically.", None))
        self.searchWrite.setPlaceholderText(QCoreApplication.translate("MainWindow", u"Search partitions...", None))
        self.writeselectfromdir.setText(QCoreApplication.translate("MainWindow", u"Load Folder...", None))
        self.writeSummary.setText(QCoreApplication.translate("MainWindow", u"0 selected \u00b7 0B", None))
        self.writepartbtn.setText(QCoreApplication.translate("MainWindow", u"Write Selected", None))
        self.writeColPart.setText(QCoreApplication.translate("MainWindow", u"PARTITION", None))
        self.writeColSize.setText(QCoreApplication.translate("MainWindow", u"SIZE", None))
        self.writeColFile.setText(QCoreApplication.translate("MainWindow", u"IMAGE FILE", None))
        self.erasePageTitle.setText(QCoreApplication.translate("MainWindow", u"Erase Partitions", None))
        self.erasetitle.setText(QCoreApplication.translate("MainWindow", u"Select flash partitions to erase directly.", None))
        self.searchErase.setPlaceholderText(QCoreApplication.translate("MainWindow", u"Search partitions...", None))
        self.eraseselectallpartitionscheckbox.setText(QCoreApplication.translate("MainWindow", u"Select all", None))
        self.eraseSummary.setText(QCoreApplication.translate("MainWindow", u"0 selected \u00b7 0B", None))
        self.erasepartitionsbtn.setText(QCoreApplication.translate("MainWindow", u"Erase Selected", None))
        self.eraseColPart.setText(QCoreApplication.translate("MainWindow", u"PARTITION", None))
        self.eraseColSize.setText(QCoreApplication.translate("MainWindow", u"SIZE", None))
        self.toolsPageTitle.setText(QCoreApplication.translate("MainWindow", u"Flash Tools", None))
        self.toolsPageSubtitle.setText(QCoreApplication.translate("MainWindow", u"Direct full-flash, boot area, RPMB, and bootloader actions.", None))
        self.rtTitle.setText(QCoreApplication.translate("MainWindow", u"Read Raw Areas", None))
        self.rtBadge.setText(QCoreApplication.translate("MainWindow", u"READ", None))
        self.readflashbtn.setText(QCoreApplication.translate("MainWindow", u"Read Full Flash (user)", None))
        self.readpreloaderbtn.setText(QCoreApplication.translate("MainWindow", u"Read Preloader (boot1 / LU1)", None))
        self.readboot2btn.setText(QCoreApplication.translate("MainWindow", u"Read Boot2 (boot2 / LU2)", None))
        self.readrpmbbtn.setText(QCoreApplication.translate("MainWindow", u"Read RPMB", None))
        self.wtTitle.setText(QCoreApplication.translate("MainWindow", u"Write Raw Areas", None))
        self.wtBadge.setText(QCoreApplication.translate("MainWindow", u"WRITE", None))
        self.writeflashbtn.setText(QCoreApplication.translate("MainWindow", u"Write Full Flash (user)", None))
        self.writepreloaderbtn.setText(QCoreApplication.translate("MainWindow", u"Write Preloader (boot1 / LU1)", None))
        self.writeboot2btn.setText(QCoreApplication.translate("MainWindow", u"Write Boot2 (boot2 / LU2)", None))
        self.writerpmbbtn.setText(QCoreApplication.translate("MainWindow", u"Write RPMB", None))
        self.etTitle.setText(QCoreApplication.translate("MainWindow", u"Erase Raw Areas", None))
        self.etBadge.setText(QCoreApplication.translate("MainWindow", u"ERASE", None))
        self.erasepreloaderbtn.setText(QCoreApplication.translate("MainWindow", u"Erase Preloader (boot1 / LU1)", None))
        self.eraseboot2btn.setText(QCoreApplication.translate("MainWindow", u"Erase Boot2 (boot2 / LU2)", None))
        self.eraserpmbbtn.setText(QCoreApplication.translate("MainWindow", u"Erase RPMB", None))
        self.btTitle.setText(QCoreApplication.translate("MainWindow", u"Bootloader", None))
        self.btBadge.setText(QCoreApplication.translate("MainWindow", u"SECCFG", None))
        self.unlockbutton.setText(QCoreApplication.translate("MainWindow", u"Unlock Bootloader", None))
        self.lockbutton.setText(QCoreApplication.translate("MainWindow", u"Lock Bootloader", None))
        self.keysPageTitle.setText(QCoreApplication.translate("MainWindow", u"Device Keys", None))
        self.keysPageSubtitle.setText(QCoreApplication.translate("MainWindow", u"Generate and export device-specific keys to a local hwparam.json file.", None))
        self.generatekeybtn.setText(QCoreApplication.translate("MainWindow", u"Generate Keys", None))
        self.copyAllKeysBtn.setText(QCoreApplication.translate("MainWindow", u"Copy All", None))
        self.keystatuslabel.setText(QCoreApplication.translate("MainWindow", u"Ready.", None))
        ___qtablewidgetitem = self.keytable.horizontalHeaderItem(0)
        ___qtablewidgetitem.setText(QCoreApplication.translate("MainWindow", u"Type", None));
        ___qtablewidgetitem1 = self.keytable.horizontalHeaderItem(1)
        ___qtablewidgetitem1.setText(QCoreApplication.translate("MainWindow", u"Value", None));
        self.logCollapseBtn.setText(QCoreApplication.translate("MainWindow", u"\u25be Live Log", None))
        self.logCountLabel.setText(QCoreApplication.translate("MainWindow", u"0 lines", None))
        self.autoScrollCheck.setText(QCoreApplication.translate("MainWindow", u"Auto-scroll", None))
        self.logCopyBtn.setText(QCoreApplication.translate("MainWindow", u"Copy", None))
        self.logClearBtn.setText(QCoreApplication.translate("MainWindow", u"Clear", None))
        self.logSaveBtn.setText(QCoreApplication.translate("MainWindow", u"Save...", None))
        self.menuFile.setTitle(QCoreApplication.translate("MainWindow", u"&File", None))
    # retranslateUi

