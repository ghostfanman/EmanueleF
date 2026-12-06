/* EmanueleF installer slideshow, based on the Debian Calamares slideshow.
 * SPDX-License-Identifier: GPL-3.0-or-later
 */

import QtQuick 2.0;
import calamares.slideshow 1.0;

Presentation
{
    id: presentation

    // Covers the white default background around the slide area.
    Rectangle {
        anchors.fill: parent
        color: "#0f1730"
        z: -1
    }

    Timer {
        interval: 20000
        repeat: true
        onTriggered: presentation.goToNextSlide()
    }

    Slide {
        Rectangle {
            anchors.fill: parent
            color: "#0f1730"
        }
        Image {
            id: background1
            source: "fanizzae-welcome.png"
            width: 467; height: 280
            fillMode: Image.PreserveAspectFit
            anchors.centerIn: parent
            anchors.verticalCenterOffset: -24
        }
        Text {
            anchors.horizontalCenter: background1.horizontalCenter
            anchors.top: background1.bottom
            anchors.topMargin: 14
            text: "Willkommen bei EmanueleF.<br/>Die Installation läuft."
            color: "#e6ecff"
            font.pixelSize: 15
            wrapMode: Text.WordWrap
            width: 600
            horizontalAlignment: Text.Center
        }
    }
}
