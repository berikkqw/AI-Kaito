"""Local planner, memory and reminder forms. They never call an AI service."""
from datetime import datetime

from PySide6.QtCore import QDateTime, Qt, Signal
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QFormLayout, QLabel,
    QLineEdit, QPlainTextEdit, QComboBox, QDateTimeEdit, QSpinBox, QCheckBox, QPushButton)

from ..i18n import tr


def label(text):
    widget = QLabel(text)
    widget.setTextFormat(Qt.PlainText)
    widget.setWordWrap(True)
    return widget


def local_date(value):
    return datetime.fromisoformat(value).astimezone().strftime('%d.%m.%Y %H:%M') if value else '—'


class Organizer(QWidget):
    requested = Signal(str, object)

    def __init__(self, language, section, items):
        super().__init__()
        self.t = lambda key, **args: tr(key, language, **args)
        box = QVBoxLayout(self)
        box.setContentsMargins(0, 0, 8, 0)
        nav = QHBoxLayout()
        for key in ('planner', 'memory', 'reminders', 'history'):
            button = QPushButton(self.t(key))
            button.setObjectName('sectionTab')
            button.setCheckable(True)
            button.setChecked(key == section)
            button.clicked.connect(lambda checked=False, key=key: self.requested.emit('view', key))
            nav.addWidget(button)
        box.addLayout(nav)
        hint = label(self.t('local_data_hint'))
        hint.setObjectName('muted')
        box.addWidget(hint)
        if section != 'history':
            new = QPushButton(self.t('add'))
            new.setObjectName('primaryButton')
            new.clicked.connect(lambda: self.requested.emit('edit_' + section, {}))
            box.addWidget(new)
        elif items:
            clear = QPushButton(self.t('clear_chat'))
            clear.clicked.connect(lambda: self.requested.emit('clear_history', {}))
            box.addWidget(clear)
        if not items:
            box.addWidget(label(self.t('nothing_here')))
        for item in items:
            if section == 'planner':
                text = f"{item['title']}\n{self.t(item['status'])} · {self.t(item['priority'])} · {item['duration']} {self.t('minutes')} · {local_date(item['deadline'])}"
                if item['category']:
                    text += '\n' + item['category']
            elif section == 'memory':
                text = item['title'] + '\n' + item['text']
            elif section == 'reminders':
                text = item['text'] + '\n' + local_date(item['due_at']) + (' · ' + self.t('delivered') if item['delivered_at'] else '')
            else:
                text = local_date(item['created_at']) + '\n' + item['message'] + '\n\n' + item['answer']
            entry = QWidget()
            entry.setObjectName('entryCard')
            entry.setAttribute(Qt.WA_StyledBackground)
            entry_box = QVBoxLayout(entry)
            entry_box.setContentsMargins(14, 12, 14, 12)
            entry_box.setSpacing(12)
            entry_box.addWidget(label(text))
            row = QHBoxLayout()
            if section == 'planner':
                edit = QPushButton(self.t('edit'))
                edit.clicked.connect(lambda checked=False, item=item: self.requested.emit('edit_planner', item))
                row.addWidget(edit)
                complete = QPushButton(self.t('done') if item['status'] != 'done' else self.t('reopen'))
                complete.clicked.connect(lambda checked=False, item=item: self.requested.emit('toggle_task', item))
                row.addWidget(complete)
            if section != 'history':
                delete = QPushButton(self.t('delete'))
                delete.clicked.connect(lambda checked=False, item=item: self.requested.emit('delete_' + section, item))
                row.addWidget(delete)
            entry_box.addLayout(row)
            box.addWidget(entry)
        box.addStretch()


class OrganizerEditor(QWidget):
    saved = Signal(object)
    cancelled = Signal()

    def __init__(self, language, section, item):
        super().__init__()
        self.section, self.item = section, item
        self.t = lambda key: tr(key, language)
        box = QVBoxLayout(self)
        box.addWidget(label(self.t('edit') + ' · ' + self.t(section)))
        form = QFormLayout()
        self.title = QLineEdit(item.get('title', ''))
        self.title.setMaxLength(200)
        self.text = QPlainTextEdit(item.get('description', item.get('text', '')))
        self.text.setFixedHeight(70)
        if section != 'reminders':
            form.addRow(self.t('title'), self.title)
        form.addRow(self.t('description'), self.text)
        self.deadline = QDateTimeEdit()
        self.deadline.setCalendarPopup(True)
        self.deadline.setDisplayFormat('dd.MM.yyyy HH:mm')
        value = item.get('deadline') or item.get('due_at')
        self.deadline.setDateTime(QDateTime.fromString(local_date(value), 'dd.MM.yyyy HH:mm') if value else QDateTime.currentDateTime().addSecs(3600))
        self.has_deadline = QCheckBox(self.t('deadline'))
        self.has_deadline.setChecked(bool(value))
        self.deadline.setEnabled(bool(value) or section == 'reminders')
        self.has_deadline.toggled.connect(self.deadline.setEnabled)
        self.priority = QComboBox()
        self.status = QComboBox()
        for field, values, selected in ((self.priority, ('low', 'normal', 'high'), item.get('priority', 'normal')), (self.status, ('todo', 'doing', 'done'), item.get('status', 'todo'))):
            for v in values:
                field.addItem(self.t(v), v)
            field.setCurrentIndex(field.findData(selected))
        self.duration = QSpinBox()
        self.duration.setRange(0, 10080)
        self.duration.setValue(item.get('duration', 30))
        self.category = QLineEdit(item.get('category', ''))
        if section == 'planner':
            for key, field in (('priority', self.priority), ('status', self.status), ('duration', self.duration), ('category', self.category)):
                form.addRow(self.t(key), field)
            form.addRow(self.has_deadline, self.deadline)
        elif section == 'reminders':
            form.addRow(self.t('deadline'), self.deadline)
        box.addLayout(form)
        box.addWidget(label(self.t('reminder_hint') if section in {'planner', 'reminders'} else self.t('local_data_hint')))
        self.error = label('')
        box.addWidget(self.error)
        row = QHBoxLayout()
        save, cancel = QPushButton(self.t('save')), QPushButton(self.t('cancel'))
        save.clicked.connect(self.commit)
        cancel.clicked.connect(self.cancelled)
        row.addWidget(save)
        row.addWidget(cancel)
        box.addLayout(row)

    def commit(self):
        title, text = self.title.text().strip(), self.text.toPlainText().strip()
        if (self.section != 'reminders' and not title) or (self.section != 'planner' and not text):
            self.error.setText(self.t('required_fields'))
            return
        value = self.deadline.dateTime().toPython().astimezone().isoformat()
        if self.section == 'planner':
            result = dict(title=title, description=text, priority=self.priority.currentData(), status=self.status.currentData(), deadline=value if self.has_deadline.isChecked() else '', duration=str(self.duration.value()), category=self.category.text().strip())
        elif self.section == 'memory':
            result = dict(title=title, text=text)
        else:
            result = dict(text=text, due_at=value)
        if self.item.get('id'):
            result['id'] = self.item['id']
        self.setEnabled(False)
        self.saved.emit(result)
