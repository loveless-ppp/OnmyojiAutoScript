"""以 Per-Monitor DPI 感知模式启动 OAS 主循环。

系统缩放 175% 时，未声明 DPI 感知的 Python 进程会被 GDI 虚拟化：
GetClientRect / BitBlt 拿到的是缩放后的画面，OAS 只能截到游戏窗口左上角一块，
后续页面识别全部失败。这里在进程级先声明感知，再交给 script.py。
"""
import ctypes
import os
import runpy
import sys

PROJ = os.path.dirname(os.path.abspath(__file__))

# 被任务计划（无控制台）拉起时 sys.stdout / sys.stderr 是 None，
# 任何 print 都会抛 AttributeError 让进程秒退。统一重定向到日志文件。
if sys.stdout is None or sys.stderr is None:
    try:
        os.makedirs(os.path.join(PROJ, 'log'), exist_ok=True)
        _f = open(os.path.join(PROJ, 'log', 'console_oas1.txt'), 'a',
                  encoding='utf-8', errors='replace')
        sys.stdout = _f
        sys.stderr = _f
        print('\n=== launcher start %s (no console, redirected) ==='
              % __import__('datetime').datetime.now())
    except Exception:
        pass

try:
    # 2 = PROCESS_PER_MONITOR_DPI_AWARE
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
    print('[launcher] SetProcessDpiAwareness(2) ok')
except Exception as exc:
    print('[launcher] SetProcessDpiAwareness failed:', exc)
    try:
        ctypes.windll.user32.SetProcessDPIAware()
        print('[launcher] fallback SetProcessDPIAware ok')
    except Exception as exc2:
        print('[launcher] fallback failed:', exc2)

os.chdir(PROJ)
sys.path.insert(0, PROJ)

# 打印权限级别：控制游戏窗口需要管理员（游戏是提权进程，UIPI 会挡住普通权限）
try:
    _is_admin = ctypes.windll.shell32.IsUserAnAdmin() != 0
    print('[launcher] IS_ADMIN =', _is_admin)
except Exception as _e:
    print('[launcher] admin check failed:', _e)

# 支持多开：run_script.py oas2 启动指定的实例配置
config_name = sys.argv[1] if len(sys.argv) > 1 else 'oas1'
print('[launcher] starting config:', config_name)

# 单实例锁：同一个配置在机器上只允许一个进程。
# 没有这层保护时，快捷方式被连点（或者启动脚本被重复拉起）会并存多个 OAS 进程，
# 每个都去绑定/拉起同一个游戏客户端，表现为客户端被无限启动、机器被拖死。
from filelock import FileLock, Timeout  # noqa: E402

_lock_dir = os.path.join(PROJ, 'log')
os.makedirs(_lock_dir, exist_ok=True)
_instance_lock = FileLock(os.path.join(_lock_dir, '.oas_%s.lock' % config_name), timeout=0)
try:
    _instance_lock.acquire()
except Timeout:
    print('[launcher] 已有 %s 实例在运行，本次启动退出。'
          '如需重启请先关掉那个窗口（或结束对应的 python 进程）' % config_name)
    sys.exit(2)

if config_name == 'oas1':
    runpy.run_path(os.path.join(PROJ, 'script.py'), run_name='__main__')
else:
    from module.ocr.rpc import ensure_ocr_server_started
    from script import Script
    ensure_ocr_server_started()
    Script(config_name).loop()

