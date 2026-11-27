import QtQuick
import QtQuick.Layouts
import QtQuick.Window
import QtQuick.Controls
import FluentUI

import "../Component"


SplitPanel{

    property string configName: ""

    onTitleChanged: {
        if(title === "首页"){
//            const comp = Qt.createComponent("../../qml/Page/Home.qml")
//            if (comp.status === Component.Ready) {
//                setLoader(comp)

//            }
            showDefalut()
        }else if(title === "更新"){
            const updater = Qt.createComponent("../../qml/Page/Update.qml")
            if (updater.status === Component.Ready) {
                setLoader(updater)
            }
        }else if(title === "通知测试"){
            const notify_test = Qt.createComponent("../../qml/Content/NotifyTest.qml")
            if (notify_test.status === Component.Ready) {
                setLoader(notify_test)
            }
        }
    }
    Component.onCompleted:{
        var data = { "首页":[], '更新': [], '通知测试':[]}
        create(data)

        var comp = Qt.createComponent("../../qml/Page/Home.qml")
        if (comp.status === Component.Ready) {
            setDefalut(comp)
        }
    }
}

