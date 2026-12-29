from PySide6.QtGui import QColor, QSyntaxHighlighter, QTextCharFormat


class LogHighlighter(QSyntaxHighlighter):
    """Syntax highlighter for the MTKClient Live Log console."""

    def __init__(self, document, is_dark: bool = False):
        super().__init__(document)
        self.set_theme(is_dark)

    def set_theme(self, is_dark: bool):
        self.fmt_time = QTextCharFormat()
        self.fmt_time.setForeground(QColor("#6F7E7D" if is_dark else "#73837F"))

        self.fmt_error = QTextCharFormat()
        self.fmt_error.setForeground(QColor("#EC7269" if is_dark else "#B73830"))

        self.fmt_warn = QTextCharFormat()
        self.fmt_warn.setForeground(QColor("#E0975A" if is_dark else "#A2521A"))

        self.fmt_ok = QTextCharFormat()
        self.fmt_ok.setForeground(QColor("#35BDAB" if is_dark else "#0B7568"))
        self.rehighlight()

    def highlightBlock(self, text: str):
        if not text:
            return
        msg_start = 0
        if text.startswith("[") and "]: " in text[:14]:
            end = text.index("]: ") + 2
            self.setFormat(0, end, self.fmt_time)
            msg_start = end + 1

        lower = text[msg_start:].lower()
        if any(k in lower for k in ("error", "failed", "mismatch", "exception")):
            self.setFormat(msg_start, len(text) - msg_start, self.fmt_error)
        elif any(k in lower for k in ("warn", "required", "retry", "hint:", "access denied")):
            self.setFormat(msg_start, len(text) - msg_start, self.fmt_warn)
        elif any(k in lower for k in ("succeeded", "successfully", "detected :)", "passed", "done.", "ok.")):
            self.setFormat(msg_start, len(text) - msg_start, self.fmt_ok)
