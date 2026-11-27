import os
import sys
import ctypes
import runpy

PROJ = os.path.dirname(os.path.abspath(__file__))

# 任务计划启动时没有控制台，sys.stdout/stderr 为 None，print 会直接抛异常。
if sys.stdout is None or sys.stderr is None:
    try:
        os.makedirs(os.path.join(PROJ, 'log'), exist_ok=True)
        _f = open(os.path.join(PROJ, 'log', 'console_gui.txt'), 'a',
                  encoding='utf-8', errors='replace')
        sys.stdout = _f
        sys.stderr = _f
    except Exception:
        pass
FUI = os.path.join(PROJ, 'module', 'gui', 'FluentUI')
SP = os.path.join(
    os.environ['LOCALAPPDATA'], 'Programs', 'Python', 'Python310',
    'Lib', 'site-packages', 'PySide6')

os.add_dll_directory(SP)
plugins = os.path.join(SP, 'plugins')
if os.path.isdir(plugins):
    os.add_dll_directory(plugins)
os.environ['PATH'] = SP + os.pathsep + os.environ.get('PATH', '')

# 预热：先让 Qt 的 Quick/Qml 运行库进入进程，再预加载 FluentUI 后端库，
# 否则 QML 引擎在解析 app.qml 的 import 时会因为依赖未就绪而加载失败
from PySide6 import QtCore, QtGui, QtQml  # noqa: E402,F401
try:
    from PySide6 import QtQuick  # noqa: E402,F401
except Exception as exc:  # pragma: no cover
    print('[launcher] QtQuick preload skipped:', exc)

for dll in ('Qt6Quick.dll', 'fluentui.dll'):
    path = os.path.join(SP, dll) if dll.startswith('Qt6') else os.path.join(FUI, dll)
    if os.path.isfile(path):
        try:
            ctypes.WinDLL(path)
        except OSError as exc:
            print('[launcher] preload failed:', dll, exc)

os.chdir(PROJ)
sys.path.insert(0, PROJ)

# 把 QML 的 console.log / 报错统一写到 log/qml.log：
# QML 层的问题不会进 Python 的日志文件，界面空白时没有任何线索。
try:
    from PySide6.QtCore import qInstallMessageHandler
    _qml_log = os.path.join(PROJ, 'log', 'qml.log')

    def _qml_handler(mode, context, message):
        try:
            with open(_qml_log, 'a', encoding='utf-8') as f:
                f.write(str(message) + '\n')
        except Exception:
            pass

    qInstallMessageHandler(_qml_handler)
except Exception as _exc:
    print('[launcher] qml message handler skipped:', _exc)

# GUI 也做单实例：连点快捷方式会开出多个 GUI，每个都会 create_all() 拉起脚本进程
from filelock import FileLock, Timeout  # noqa: E402

os.makedirs(os.path.join(PROJ, 'log'), exist_ok=True)
_gui_lock = FileLock(os.path.join(PROJ, 'log', '.oas_gui.lock'), timeout=0)
try:
    _gui_lock.acquire()
except Timeout:
    # [中文补丁 2026-11-21] 已经有实例在跑时，不能只是静默退出 ——
    # 用户点快捷方式看到的是「什么都没发生」，以为是打不开。
    # 改成把已有窗口拉回前台。
    print('[launcher] OAS 图形界面已在运行，激活已有窗口')
    try:
        import ctypes
        from ctypes import wintypes

        _u = ctypes.windll.user32
        _found = []

        @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        def _enum_cb(hwnd, _lparam):
            n = _u.GetWindowTextLengthW(hwnd)
            if n > 0:
                buf = ctypes.create_unicode_buffer(n + 1)
                _u.GetWindowTextW(hwnd, buf, n + 1)
                title = buf.value.strip().lower()
                if title == 'oas' and _u.IsWindowVisible(hwnd):
                    _found.append(hwnd)
            return True

        _u.EnumWindows(_enum_cb, 0)
        if _found:
            hwnd = _found[0]
            _u.ShowWindow(hwnd, 9)              # SW_RESTORE
            _u.SetForegroundWindow(hwnd)
            print('[launcher] 已激活窗口 hwnd=%d' % hwnd)
        else:
            print('[launcher] 未找到可见窗口，可能有进程残留')
    except Exception as _e:
        print('[launcher] 激活失败:', _e)
    sys.exit(0)

runpy.run_path(os.path.join(PROJ, 'gui.py'), run_name='__main__')

