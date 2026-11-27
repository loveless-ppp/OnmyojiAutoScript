import QtQuick
import QtQuick.Layouts
import QtQuick.Window
import QtQuick.Controls
import FluentUI

import "../Global/"

FluScrollablePage{
    leftPadding:10
    rightPadding:10
    bottomPadding:20
    spacing: 0

    property string configName: ""

    FluArea{
        Layout.fillWidth: true
        Layout.topMargin: 0
        height: 136
        paddings: 10

        ColumnLayout{
            spacing: 10
            anchors{
                top: parent.top
                left: parent.left
            }
            FluText{
                text: qsTr("深色模式")
                font: FluTextStyle.bodyStrong
                Layout.bottomMargin: 4
            }
            Repeater{
                model: [{title:qsTr("跟随系统"),mode:FluDarkMode.System},{title:qsTr("浅色"),mode:FluDarkMode.Light},{title:qsTr("深色"),mode:FluDarkMode.Dark}]
                delegate:  FluRadioButton{
                    selected : MainEvent.darkMode === modelData.mode
                    text:modelData.title
                    onClicked:{
                        MainEvent.darkMode = modelData.mode
                    }
                }
            }


        }

    }

    FluArea{
        Layout.fillWidth: true
        Layout.topMargin: 20
        height: 168
        paddings: 10

        ColumnLayout{
            spacing: 10
            anchors{
                top: parent.top
                left: parent.left
            }

            FluText{
                text: qsTr("导航栏显示模式")
                font: FluTextStyle.bodyStrong
                Layout.bottomMargin: 4
            }
            Repeater{
                model: [{title:qsTr("打开"),mode:FluNavigationView.Open},{title:qsTr("紧凑"),mode:FluNavigationView.Compact},{title:qsTr("极简"),mode:FluNavigationView.Minimal},{title:qsTr("自动"),mode:FluNavigationView.Auto}]
                delegate:  FluRadioButton{
                    selected : MainEvent.displayMode===modelData.mode
                    text:modelData.title
                    onClicked:{
                        MainEvent.displayMode = modelData.mode
                    }
                }
            }
        }
    }

    FluArea{
        Layout.fillWidth: true
        Layout.topMargin: 20
        height: 160
        paddings: 10
        ColumnLayout{
            spacing:0
            anchors{
                left: parent.left
            }
            FluText{
                text: qsTr("主题色")
                font: FluTextStyle.bodyStrong
                Layout.bottomMargin: 4
            }
            RowLayout{
                Layout.topMargin: 10
                Repeater{
                    model: [FluColors.Yellow,FluColors.Orange,FluColors.Red,FluColors.Magenta,FluColors.Purple,FluColors.Blue,FluColors.Teal,FluColors.Green]
                    delegate:  FluRectangle{
                        width: 42
                        height: 42
                        radius: [4,4,4,4]
                        color: mouse_item.containsMouse ? Qt.lighter(modelData.normal,1.1) : modelData.normal
                        FluIcon {
                            anchors.centerIn: parent
                            iconSource: FluentIcons.AcceptMedium
                            iconSize: 15
                            visible: modelData === FluTheme.primaryColor
                            color: FluTheme.dark ? Qt.rgba(0,0,0,1) : Qt.rgba(1,1,1,1)
                        }
                        MouseArea{
                            id:mouse_item
                            anchors.fill: parent
                            hoverEnabled: true
                            onClicked: {
                                MainEvent.primaryColor = modelData
                            }
                        }
                    }
                }
            }
            FluText{
                text:qsTr("原生文字渲染")
                font: FluTextStyle.bodyStrong
                Layout.topMargin: 20
            }
            FluToggleSwitch{
                Layout.topMargin: 5
                selected: MainEvent.nativeText
                clickFunc:function(){
                    MainEvent.nativeText = !MainEvent.nativeText
                }
            }
        }
    }

    FluArea{
        Layout.fillWidth: true
        Layout.topMargin: 20
        height: 80
        paddings: 10

        ColumnLayout{
            spacing: 10
            anchors{
                top: parent.top
                left: parent.left
            }

            FluText{
                text:qsTr("语言")
                font: FluTextStyle.bodyStrong
                Layout.bottomMargin: 4
            }

            Flow{
                spacing: 5
                Repeater{
                    model: ["简体中文","English"]
                    delegate:  FluRadioButton{
                        selected : MainEvent.language === modelData
                        text:modelData
                        onClicked:{
                            MainEvent.language = modelData
                        }
                    }
                }
            }
        }
    }


    FluArea{
        Layout.fillWidth: true
        Layout.topMargin: 20
        height: 200
        paddings: 10

        ColumnLayout{
            spacing: 10
            anchors{
                top: parent.top
                left: parent.left
            }

            FluText{
                text: qsTr("DPI 缩放策略")
                font: FluTextStyle.bodyStrong
                Layout.bottomMargin: 4
            }
            Repeater{
                model: [{title:qsTr("默认"),mode:"default"},  // 默认不缩放
                        {title:qsTr("向下取整"),mode:"floor"},  // 始终不缩放
                        {title:qsTr("向上取整"),mode:"ceil"},  // 始终缩放
                        {title:qsTr("四舍五入"),mode:"round"}, // 设备像素比0.5及以上的，进行缩放
                        {title:qsTr("四舍五入（偏小）"),mode:"round_prefer_floor"} // 设备像素比0.75及以上的，进行缩放
                        ]
                delegate:  FluRadioButton{
                    selected : MainEvent.dpiStrategy===modelData.mode
                    text:modelData.title
                    onClicked:{
                        MainEvent.dpiStrategy = modelData.mode
                    }
                }
            }
        }
    }


}
