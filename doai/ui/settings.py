import copy
import re

from PySide6.QtCore import Signal, Qt
from PySide6.QtWidgets import QCheckBox, QComboBox, QFormLayout, QGridLayout, QLabel, QLineEdit, QPlainTextEdit, QPushButton, QVBoxLayout, QWidget

from ..config import Config
from ..i18n import tr
from ..platform_win import parse_hotkey


class SettingsForm(QWidget):
    saved = Signal(object, str, bool)
    audit_requested = Signal()
    permissions_requested = Signal()
    reset_requested = Signal()
    about_requested = Signal()
    local_check_requested = Signal(str)
    vision_check_requested = Signal(str)

    def __init__(self, config: Config, has_key: bool, onboarding: bool = False) -> None:
        super().__init__()
        self.config = config
        self.onboarding = onboarding
        t = lambda key: tr(key, config.language)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 8, 0)
        if onboarding:
            outer.setSpacing(4)
        title = QLabel(t("onboarding") if onboarding else t("settings"))
        title.setStyleSheet("font-size:20px;font-weight:600;")
        outer.addWidget(title)
        if onboarding:
            hint = QLabel(t("onboarding_hint"))
            hint.setWordWrap(True)
            outer.addWidget(hint)
        form = QFormLayout()
        form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        form.setSpacing(6 if onboarding else 8)
        self.name = QLineEdit(config.name)
        self.name.setMaxLength(24)
        self.personality = QPlainTextEdit(config.personality)
        self.personality.setFixedHeight(40 if onboarding else 75)
        self.key = QLineEdit()
        self.key.setEchoMode(QLineEdit.Password)
        self.key.setPlaceholderText(t("key_hint") if has_key else "")
        self.remove_key = QCheckBox(t("remove_key"))
        self.remove_key.setVisible(has_key)
        self.language = QComboBox()
        for code, label in (("en", "English"), ("ru", "Русский"), ("kk", "Қазақша")):
            self.language.addItem(label, code)
        self.language.setCurrentIndex(self.language.findData(config.language))
        for label, field in (("name", self.name), ("personality", self.personality), ("api_key", self.key), ("language", self.language)):
            form.addRow(t(label), field)
            field.setAccessibleName(t(label))
        form.addRow(self.remove_key)
        self.theme = self.combo(("light", "dark", "system"), config.theme)
        self.avatar = self.combo(("smile", "circle", "spark"), config.avatar)
        self.avatar_color = QLineEdit(config.avatar_color)
        self.model = QLineEdit(config.model)
        self.provider = QComboBox()
        for value in ('ollama', 'anthropic', 'demo'):
            self.provider.addItem(t('provider_' + value), value)
        self.provider.setCurrentIndex(self.provider.findData(config.provider))
        self.models = {'ollama': config.local_model, 'anthropic': config.model, 'demo': config.model}
        self.current_provider = config.provider
        self.model.setText(self.models[config.provider])
        form.insertRow(2, t('provider'), self.provider)
        form.addRow(t('model'), self.model)
        self.local_hint = QLabel()
        self.local_hint.setWordWrap(True)
        self.local_check = QPushButton(t('local_check'))
        self.local_check.clicked.connect(lambda: self.local_check_requested.emit(self.model.text().strip()))
        form.addRow(self.local_hint)
        form.addRow(self.local_check)
        self.vision_model = QLineEdit(config.local_vision_model)
        self.vision_check = QPushButton(t('vision_check'))
        self.vision_check.clicked.connect(lambda: self.vision_check_requested.emit(self.vision_model.text().strip()))
        form.addRow(t('vision_model'), self.vision_model)
        form.addRow(self.vision_check)
        def provider_changed():
            self.models[self.current_provider] = self.model.text().strip()
            self.current_provider = self.provider.currentData()
            self.model.setText(self.models[self.current_provider])
            local = self.current_provider == 'ollama'
            form.setRowVisible(self.key, self.current_provider == 'anthropic')
            form.setRowVisible(self.remove_key, self.current_provider == 'anthropic' and has_key)
            form.setRowVisible(self.local_hint, local)
            form.setRowVisible(self.local_check, local)
            form.setRowVisible(self.vision_model, local)
            form.setRowVisible(self.vision_check, local)
            self.local_hint.setText(t('local_hint'))
        self.provider.currentIndexChanged.connect(provider_changed)
        provider_changed()
        self.hotkey = QLineEdit(config.hotkey)
        self.startup = QCheckBox(t("startup"))
        self.startup.setChecked(config.startup)
        self.preferences = {}
        for key in ('notifications', 'save_history', 'share_personal_context', 'speak_answers', 'wake_word_enabled', 'always_on_top'):
            check = QCheckBox(t(key))
            check.setChecked(getattr(config, key))
            self.preferences[key] = check
        if not onboarding:
            for label, field in (("avatar", self.avatar), ("avatar_color", self.avatar_color), ("theme", self.theme), ("hotkey", self.hotkey)):
                form.addRow(t(label), field)
                field.setAccessibleName(t(label))
            form.addRow(self.startup)
            for check in self.preferences.values():
                form.addRow(check)
        outer.addLayout(form)
        self.error = QLabel()
        self.error.setWordWrap(True)
        self.error.hide()
        outer.addWidget(self.error)
        save = QPushButton(t("continue") if onboarding else t("save"))
        save.clicked.connect(self.commit)
        outer.addWidget(save)
        if not onboarding:
            row = QGridLayout()
            for index, (key, signal) in enumerate((("permissions", self.permissions_requested), ("audit", self.audit_requested), ("about", self.about_requested), ("reset", self.reset_requested))):
                button = QPushButton(t(key))
                button.clicked.connect(lambda checked=False, target=signal: target.emit())
                row.addWidget(button, index // 2, index % 2)
            outer.addLayout(row)

    def combo(self, values: tuple[str, ...], selected: str) -> QComboBox:
        combo = QComboBox()
        for value in values:
            combo.addItem(tr(value, self.config.language), value)
        combo.setCurrentIndex(combo.findData(selected))
        return combo

    def commit(self) -> None:
        candidate = copy.deepcopy(self.config)
        candidate.name = self.name.text().strip()
        candidate.personality = self.personality.toPlainText().strip()
        candidate.language = self.language.currentData()
        candidate.theme = self.theme.currentData()
        candidate.avatar = self.avatar.currentData()
        candidate.avatar_color = self.avatar_color.text().strip()
        candidate.provider = self.provider.currentData()
        self.models[candidate.provider] = self.model.text().strip()
        candidate.model = self.models['anthropic']
        candidate.local_model = self.models['ollama']
        candidate.local_vision_model = self.vision_model.text().strip()
        candidate.hotkey = self.hotkey.text().strip()
        candidate.startup = self.startup.isChecked()
        for key, check in self.preferences.items():
            setattr(candidate, key, check.isChecked())
        if not candidate.name or not candidate.model or not all(re.fullmatch(r'[A-Za-z0-9_./:-]{1,120}', value) for value in (candidate.local_model, candidate.local_vision_model)) or not re.fullmatch(r"#[0-9a-fA-F]{6}", candidate.avatar_color) or not parse_hotkey(candidate.hotkey)[1]:
            self.error.setText(tr("invalid_settings", self.config.language))
            self.error.show()
            return
        self.setEnabled(False)
        self.saved.emit(candidate, self.key.text().strip(), self.remove_key.isChecked())
