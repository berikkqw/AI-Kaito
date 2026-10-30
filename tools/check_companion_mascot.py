"""Render the vector companion and verify movement without accounts or sensors."""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / '.deps'), str(ROOT)]
os.environ.setdefault('QT_QUICK_CONTROLS_STYLE', 'Basic')

from PySide6.QtCore import QObject, QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickWindow
from PySide6.QtTest import QTest

app = QGuiApplication([])
engine = QQmlApplicationEngine()
warnings = []
engine.warnings.connect(lambda errors: warnings.extend(error.toString() for error in errors))
source = '''
import QtQuick
import QtQuick.Window
import "../doai/qml"
Window {
    id: win
    width: 784; height: 568; visible: true; color: "black"
    property color ink: "white"
    property color surface: "black"
    property var skins: ["cat", "ghost", "moth", "nova", "orbit", "seed", "ribbon"]
    property var moods: ["idle", "listening", "laughing", "offended"]
    Repeater {
        model: 28
        Item {
            required property int index
            x: (index % 7) * 112; y: Math.floor(index / 7) * 112
            width: 112; height: 112
            Mascot {
                anchors.horizontalCenter: parent.horizontalCenter
                y: 12; width: 72; height: 72
                skin: win.skins[parent.index % 7]
                mood: win.moods[Math.floor(parent.index / 7)]
                gazeX: 0.6; gazeY: 0.25
            }
            Text {
                anchors.horizontalCenter: parent.horizontalCenter; y: 92
                text: win.skins[parent.index % 7] + " / " + win.moods[Math.floor(parent.index / 7)]
                color: "white"; font.pixelSize: 10
            }
        }
    }
    Mascot { objectName: "testMascot"; x: 24; y: 464; width: 72; height: 72; skin: "cat" }
    Text { x: 120; y: 480; text: "Vector expressions · cursor gaze · speech amplitude\nAnimations stop when hidden or motion is reduced"; color: "white"; font.pixelSize: 14 }
}
'''
engine.loadData(source.encode('utf-8'), QUrl.fromLocalFile(str(ROOT / '.test-data' / 'companion-mascot-preview.qml')))
assert engine.rootObjects(), 'Mascot preview failed to load'
window = engine.rootObjects()[0]
mascot = window.findChild(QObject, 'testMascot')
assert mascot is not None
QTest.qWait(500)
out = ROOT / 'artifacts' / 'companion'
out.mkdir(parents=True, exist_ok=True)
window.grabWindow().save(str(out / 'expressions.png'))

# Gaze converges smoothly in both directions and stays within the face.
mascot.setProperty('gazeX', -4)
mascot.setProperty('gazeY', 3)
QTest.qWait(160)
assert mascot.property('eyeX') == -1
assert mascot.property('eyeY') == 1
mascot.setProperty('gazeX', 1)
mascot.setProperty('gazeY', -1)
QTest.qWait(160)
assert mascot.property('eyeX') == 1
assert mascot.property('eyeY') == -1

# A speaking character closes its mouth in silence instead of looping forever.
mascot.setProperty('mood', 'speaking')
mascot.setProperty('speechLevel', 0.85)
QTest.qWait(100)
assert abs(mascot.property('mouthLevel') - 0.85) < 0.001
open_mouth = window.grabWindow().copy(24, 464, 72, 72)
mascot.setProperty('speechLevel', 0)
QTest.qWait(100)
assert mascot.property('mouthLevel') == 0
closed_mouth = window.grabWindow().copy(24, 464, 72, 72)
assert open_mouth != closed_mouth, 'Mouth amplitude did not reach the rendered character'

# Repeated pokes can replay the reaction even while the same mood remains set.
mascot.setProperty('mood', 'offended')
QTest.qWait(500)
mascot.setProperty('reactionSerial', 1)
QTest.qWait(75)
assert abs(mascot.property('nudge')) > 1
QTest.qWait(500)
assert mascot.property('nudge') == 0

for property_name in ('visible', 'animate'):
    mascot.setProperty(property_name, False)
    QTest.qWait(50)
    assert not mascot.property('live')
    state = tuple(mascot.property(key) for key in ('breath', 'chuckle', 'nudge', 'blink'))
    QTest.qWait(200)
    assert state == tuple(mascot.property(key) for key in ('breath', 'chuckle', 'nudge', 'blink'))
    assert state == (0, 0, 0, False)
    mascot.setProperty(property_name, True)

window.close()
assert not warnings, '\n'.join(warnings)
print('Companion QML: expressions, gaze, speech amplitude, repeated pokes and reduced motion passed.')
