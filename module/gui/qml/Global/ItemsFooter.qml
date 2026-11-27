pragma Singleton

import QtQuick
import FluentUI
import "../Global/"

FluObject{

    property var navigationView

    id:footer_items

    FluPaneItemSeparator{}

    FluPaneItem{
        title: qsTr("添加")
        icon: FluentIcons.Add
        onTap:{
            MainEvent.addOpen = !MainEvent.addOpen
        }
    }
    FluPaneItem{
        title: qsTr("关于")
        icon:FluentIcons.Contact
        tapFunc:function(){
            MainEvent.runStatus = MainEvent.RunStatus.Error
        }
    }

    FluPaneItem{
        title: qsTr("设置")
        icon:FluentIcons.Settings
        onTap:{
            Qt.Pa
//            navigationView.push(Qt.resolvedUrl("../../qml/Page/O_Settings.qml"))
            navigationView.pushScript(Qt.resolvedUrl("../../qml/Page/O_Settings.qml"), "settings")
        }
    }

}
