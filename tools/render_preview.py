"""Render the actual Windows widgets as a white reference sheet."""
import argparse
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
if (ROOT / ".deps").exists():
    sys.path.insert(0, str(ROOT / ".deps"))

from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPainter, QTextCursor
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from doai.app import Window


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--name", required=True)
    args = parser.parse_args()
    destination = ROOT / "artifacts"
    destination.mkdir(exist_ok=True)
    os.environ["DOAI_DATA_DIR"] = str(destination / "preview-data")
    app = QApplication([])
    window = Window(app, integration=False)
    window.config.name = args.name
    window.config.language = "kk"
    window.apply_config()
    images: list[QImage] = []

    def capture() -> None:
        QTest.qWait(220)
        images.append(window.grab().toImage())

    window.collapse()
    capture()
    window.show_text("Бүгінгі жоспар\n\nМаңызды істі аяқтау\n\nЖаңа ойларды жазу\n\nЕртеңгі күнге дайындалу", False)
    capture()
    window.show_text("", True)
    capture()
    window.collapse()
    capture()
    window.activate()
    window.pill.input.setPlainText("text")
    window.pill.input.moveCursor(QTextCursor.End)
    capture()
    window.pill.input.clear()
    capture()

    width = 760
    heights = [round(image.height() / image.devicePixelRatio()) for image in images]
    canvas = QImage(width * 2, (sum(heights) + 7 * 28) * 2, QImage.Format_ARGB32_Premultiplied)
    canvas.setDevicePixelRatio(2)
    canvas.fill(Qt.white)
    painter = QPainter(canvas)
    y = 28
    for image, height in zip(images, heights):
        painter.drawImage(round((width - image.width() / image.devicePixelRatio()) / 2), y, image)
        y += height + 28
    painter.end()
    canvas.save(str(destination / "design-preview.png"))

    window.show_settings(True)
    QTest.qWait(220)
    screenshot = window.grab().toImage()
    screenshot.save(str(destination / "onboarding-updated.png"))
    window.closing = True
    window.close()
    print(destination / "design-preview.png")


if __name__ == "__main__":
    main()
