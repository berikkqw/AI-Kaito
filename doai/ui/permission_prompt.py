from PySide6.QtCore import Signal, Qt
from PySide6.QtWidgets import QCheckBox, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from ..i18n import tr


class PermissionPrompt(QWidget):
    decided = Signal(bool, bool)

    def __init__(self, name: str, description: str, language: str, remember_allowed: bool) -> None:
        super().__init__()
        box = QVBoxLayout(self)
        box.setContentsMargins(0, 0, 8, 0)
        label = QLabel(tr("permission", language, name=name, action=description) if name else description)
        label.setTextFormat(Qt.PlainText)
        label.setWordWrap(True)
        label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        box.addWidget(label)
        self.always = QCheckBox(tr("always", language))
        self.always.setVisible(remember_allowed)
        self.always.setToolTip(tr("permission_scope", language))
        box.addWidget(self.always)
        row = QHBoxLayout()
        row.addStretch()
        self.deny = QPushButton(tr("deny", language))
        self.allow = QPushButton(tr("allow", language))
        self.deny.clicked.connect(lambda: self.decided.emit(False, False))
        self.allow.clicked.connect(lambda: self.decided.emit(True, self.always.isChecked()))
        row.addWidget(self.deny)
        row.addWidget(self.allow)
        box.addLayout(row)

