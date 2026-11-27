import QtQuick
import QtQuick.Controls
import FluentUI
import "../Component"
import "../Global"

SplitPanel{
    id: root

    property string configName: ""  //这个东西会在Nav内部赋值

    // 菜单在界面上显示中文，但后台查配置用的是英文键（Orochi / Soul Zones ...）。
    // 这份表把界面标题换回英文，只在调用 process_manager 时使用。
    property var keyMap: {
        try {
            return JSON.parse(process_manager.gui_menu_keymap())
        } catch (e) {
            console.error("keyMap parse error:", e)
            return ({})
        }
    }
    function toKey(name) {
        return keyMap[name] !== undefined ? keyMap[name] : name
    }

    Timer{
        id: startPython
        interval: 400
        repeat: false
        onTriggered: {
            // [中文补丁 2026-11-21] 原来这里进入页面 400ms 后自动 add()，
            // 等于「只要点开配置页就开始操控游戏」。改成必须显式点
            // 「开始执行」才启动，避免只是看一眼配置就把脚本跑起来。
            // process_manager.add(root.configName)
            startPython.stop()
        }
    }

    onTitleChanged: {
        // 如果是总览
        if(title === "总览"){
            showDefalut()
        }
        //如果是其他的开发的工具
        else if(title === "图像规则"){
            const component = Qt.createComponent("../../qml/Content/ImageRule.qml")
            if(component.status !== Component.Ready){
                console.error("image rule component is not ready")
                return
            }
            setLoader(component)
        }
        else if(title === "OCR 规则"){
            const component = Qt.createComponent("../../qml/Content/OcrRule.qml")
            if(component.status !== Component.Ready){
                console.error("ocr rule component is not ready")
                return
            }
            setLoader(component)
        }
        else if(title === "点击规则"){
            const component = Qt.createComponent("../../qml/Content/ClickRule.qml")
            if(component.status !== Component.Ready){
                console.error("click rule component is not ready")
                return
            }
            setLoader(component)
        }
        else if(title === "长按规则"){
            const component = Qt.createComponent("../../qml/Content/LongClickRule.qml")
            if(component.status !== Component.Ready){
                console.error("long click rule component is not ready")
                return
            }
            setLoader(component)
        }
        else if(title === "滑动规则"){
            const component = Qt.createComponent("../../qml/Content/SwipeRule.qml")
            if(component.status !== Component.Ready){
                console.error("swipe rule component is not ready")
                return
            }
            setLoader(component)
        }
        else if(title === "列表规则"){
            const component = Qt.createComponent("../../qml/Content/ListRule.qml")
            if(component.status !== Component.Ready){
                console.error("ListRule rule component is not ready")
                return
            }
            setLoader(component)
        }
        else if(title === "任务列表"){
            const component = Qt.createComponent("../../qml/Content/TaskList.qml")
            if(component.status !== Component.Ready){
                console.error("TaskList component is not ready")
                return
            }
            setLoader(component)
        }


        //最后才是一般的参数页面
        else{
            const component = Qt.createComponent("../../qml/Component/Args.qml")
            if (component.status === Component.Ready) {
                setLoader(component)
                const args = process_manager.gui_args(configName, toKey(title))
                const value = process_manager.gui_task(configName, toKey(title))
                setLoaderData(args, value)
                setLoaderContext(configName, toKey(title))
            }else{
                // 组件加载失败
            }
        }
    }

    onConfigNameChanged: {
        if(configName === ""){
            console.info('configname is emtry')
            return
        }

        //创建左边的菜单
        const data = JSON.parse(process_manager.gui_menu())
        if(MainEvent.branch == 'master'){
            if('Tools' in data){
                delete data['Tools']
            }
        }

        create(data)

        // 点击的时候顺带创建 python 进程
        setDefalutConfig(configName)
        startPython.start()
    }


    Component.onCompleted:{

        const component = Qt.createComponent("../../qml/Component/Overview.qml")
        if (component.status === Component.Ready) {
            setDefalut(component)

        } else {
            // 组件加载失败
            console.debug('组件!加载失败')
        }
    }
}
