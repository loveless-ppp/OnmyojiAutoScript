# This Python file uses the following encoding: utf-8
# @author runhey
# github https://github.com/runhey

from module.gui.utils import check_admin
from module.gui.context.add import Add
from module.gui.context.settings import Setting
from module.gui.context.process_manager import ProcessManager
from module.gui.context.utils import Utils
from module.gui.register_type.paint_image import PaintImage
from module.gui.register_type.rule_file import RuleFile
from module.gui.fluent_app import FluentApp
from module.ocr.rpc import ensure_ocr_server_started

if __name__ == "__main__":
    ensure_ocr_server_started()
    # 检查是不是以管理员身份运行，脚本启动的其他进程会继承权限
    # 但是貌似有问题的这个函数
    # check_admin()
    # 启动一个UI交互的线程，因为信号槽不可跨进程
    # 后面选择注入上下文快
    app = FluentApp()
    add_config = Add()
    setting = Setting()
    process_manager = ProcessManager()
    utils = Utils()

    app.set_context_property(setting, 'setting')
    app.set_context_property(add_config, 'add_config')
    app.set_context_property(process_manager, 'process_manager')
    app.set_context_property(utils, 'utils')
    app.qml_register_type(PaintImage, 'PaintImage')
    app.qml_register_type(RuleFile, 'RuleFile')

    # [中文补丁 2026-11-21] 关掉界面时把后台挂机一起停掉。
    # 原版退出只关窗口，worker 留在后台继续操控游戏，看起来像“关了还在跑”。
    def _shutdown_workers():
        try:
            process_manager.stop_all()
            print('[gui] 已停止所有后台脚本进程')
        except Exception as exc:
            print('[gui] 停止后台进程失败:', exc)

    try:
        app.app.aboutToQuit.connect(_shutdown_workers)
    except Exception as exc:
        print('[gui] 注册退出清理失败:', exc)

    # 启动一个GUI
    app.run()
