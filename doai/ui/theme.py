LIGHT = {"surface": "#E8EAED", "text": "#384350", "placeholder": "#7B8794", "card": "#F7F8FA", "button": "#FFFFFF", "accent": "#667F9C", "selection": "#E1E8F0", "border": "#DCE1E7"}
DARK = {"surface": "#30363F", "text": "#F0F3F7", "placeholder": "#A7B2C0", "card": "#262C34", "button": "#3B4450", "accent": "#AEC3DE", "selection": "#45566C", "border": "#505C6B"}

# Dimensions are logical pixels, so the compact dock also scales with Windows DPI.
PILL_WIDTH = 252
PILL_HEIGHT = 48
PEEK_WIDTH = 64
PEEK_HEIGHT = 30
PEEK_AVATAR_SIZE = 24
AVATAR_SIZE = 32
SMALL_CARD_WIDTH = 300
CARD_WIDTH = 560
CARD_HEIGHT = 380
CARD_RADIUS = 30
SHADOW_MARGIN = 14
CARD_GAP = 14


def palette(theme: str) -> dict[str, str]:
    if theme == "system":
        from PySide6.QtCore import Qt
        from PySide6.QtGui import QGuiApplication
        theme = "dark" if QGuiApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark else "light"
    return DARK if theme == "dark" else LIGHT


def stylesheet(theme: str) -> str:
    c = palette(theme)
    return f"""
    QWidget {{font-family:'Segoe UI Variable','Segoe UI';font-size:14px;color:{c['text']};}}
    #card {{background:qlineargradient(x1:0,y1:0,x2:0.7,y2:1,stop:0 {c['card']},stop:1 {c['surface']});border:1px solid rgba(255,255,255,0.85);border-radius:{CARD_RADIUS}px;}}
    QScrollArea, #cardContent {{background:transparent;border:0;}}
    QLabel {{background:transparent;}}
    QLineEdit, QPlainTextEdit, QComboBox, QSpinBox, QDateTimeEdit {{background:{c['button']};border:1px solid {c['border']};border-radius:11px;padding:8px;selection-background-color:{c['selection']};selection-color:{c['text']};}}
    QLineEdit:focus, QPlainTextEdit:focus, QComboBox:focus, QSpinBox:focus, QDateTimeEdit:focus {{border:1px solid {c['accent']};}}
    QPushButton {{background:{c['button']};border:1px solid rgba(255,255,255,0.5);border-radius:12px;padding:9px 17px;}}
    QPushButton:hover {{background:{c['selection']};color:{c['text']};border:1px solid {c['border']};}}
    QPushButton:pressed {{background:{c['selection']};padding-top:10px;padding-bottom:8px;}}
    QPushButton:focus {{border:1px solid {c['accent']};}}
    QPushButton:disabled {{color:{c['placeholder']};}}
    QPushButton#iconButton {{background:transparent;padding:0;}}
    QPushButton#menuTile {{text-align:left;border-radius:16px;padding:12px;font-size:13px;}}
    QPushButton#primaryButton {{background:{c['accent']};color:{c['card']};border:1px solid {c['accent']};}}
    QLabel#muted {{color:{c['placeholder']};font-size:12px;}}
    QLabel#sectionTitle {{font-size:22px;font-weight:600;}}
    QWidget#entryCard {{background:{c['button']};border:1px solid {c['border']};border-radius:16px;}}
    QPushButton#sectionTab {{padding:8px 10px;font-size:12px;}}
    QPushButton#sectionTab:checked {{background:{c['selection']};color:{c['text']};border:1px solid {c['border']};}}
    QScrollBar:vertical {{width:5px;background:transparent;margin:4px 0;}}
    QScrollBar::handle:vertical {{background:{c['placeholder']};min-height:24px;border-radius:2px;}}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{height:0;}}
    QCheckBox {{spacing:8px;}}
    """
