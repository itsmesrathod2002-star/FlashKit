# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'qc_serial_dialog.ui'
##
## Created by: Qt User Interface Compiler version 6.10.1
##
## WARNING! All changes made in this file will be lost when recompiling UI file!
################################################################################

from PySide6.QtCore import (QCoreApplication, QDate, QDateTime, QLocale,
    QMetaObject, QObject, QPoint, QRect,
    QSize, QTime, QUrl, Qt)
from PySide6.QtGui import (QBrush, QColor, QConicalGradient, QCursor,
    QFont, QFontDatabase, QGradient, QIcon,
    QImage, QKeySequence, QLinearGradient, QPainter,
    QPalette, QPixmap, QRadialGradient, QTransform)
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QDialog, QHBoxLayout,
    QLabel, QListWidget, QListWidgetItem, QPushButton,
    QSizePolicy, QSpacerItem, QVBoxLayout, QWidget)

class Ui_SerialPortDialog(object):
    def setupUi(self, SerialPortDialog):
        if not SerialPortDialog.objectName():
            SerialPortDialog.setObjectName(u"SerialPortDialog")
        SerialPortDialog.resize(440, 320)
        self.rootLayout = QVBoxLayout(SerialPortDialog)
        self.rootLayout.setSpacing(10)
        self.rootLayout.setObjectName(u"rootLayout")
        self.rootLayout.setContentsMargins(16, 14, 16, 14)
        self.dialogTitle = QLabel(SerialPortDialog)
        self.dialogTitle.setObjectName(u"dialogTitle")

        self.rootLayout.addWidget(self.dialogTitle)

        self.dialogSubtitle = QLabel(SerialPortDialog)
        self.dialogSubtitle.setObjectName(u"dialogSubtitle")
        self.dialogSubtitle.setWordWrap(True)

        self.rootLayout.addWidget(self.dialogSubtitle)

        self.port_list = QListWidget(SerialPortDialog)
        self.port_list.setObjectName(u"port_list")
        self.port_list.setSelectionMode(QAbstractItemView.SingleSelection)

        self.rootLayout.addWidget(self.port_list)

        self.buttonLayout = QHBoxLayout()
        self.buttonLayout.setSpacing(8)
        self.buttonLayout.setObjectName(u"buttonLayout")
        self.refresh_button = QPushButton(SerialPortDialog)
        self.refresh_button.setObjectName(u"refresh_button")

        self.buttonLayout.addWidget(self.refresh_button)

        self.horizontalSpacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.buttonLayout.addItem(self.horizontalSpacer)

        self.cancel_button = QPushButton(SerialPortDialog)
        self.cancel_button.setObjectName(u"cancel_button")

        self.buttonLayout.addWidget(self.cancel_button)

        self.ok_button = QPushButton(SerialPortDialog)
        self.ok_button.setObjectName(u"ok_button")

        self.buttonLayout.addWidget(self.ok_button)


        self.rootLayout.addLayout(self.buttonLayout)


        self.retranslateUi(SerialPortDialog)

        self.ok_button.setDefault(True)


        QMetaObject.connectSlotsByName(SerialPortDialog)
    # setupUi

    def retranslateUi(self, SerialPortDialog):
        SerialPortDialog.setWindowTitle(QCoreApplication.translate("SerialPortDialog", u"Select Serial Port", None))
        self.dialogTitle.setText(QCoreApplication.translate("SerialPortDialog", u"Select Serial Port", None))
        self.dialogSubtitle.setText(QCoreApplication.translate("SerialPortDialog", u"Choose a MediaTek COM/tty port, or cancel to keep USB auto-detect.", None))
        self.refresh_button.setText(QCoreApplication.translate("SerialPortDialog", u"Refresh", None))
        self.cancel_button.setText(QCoreApplication.translate("SerialPortDialog", u"Cancel", None))
        self.ok_button.setText(QCoreApplication.translate("SerialPortDialog", u"Use Port", None))
    # retranslateUi

