import QtQuick
// A GPU bevel and specular rim over Windows' native transparent backdrop.
// No screenshots, offscreen blur passes or continuous desktop capture.
ShaderEffect {
    property real radius:16
    property real strength:.65
    property real tilt:0
    property vector2d size:Qt.vector2d(width,height)
    fragmentShader:"liquid-glass.frag.qsb"
}
