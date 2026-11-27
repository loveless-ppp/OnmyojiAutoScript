"""「不知火小助手」选择器：选副本 -> 启动 -> 弹出同一个挂机监控窗口。

关掉监控窗口同样会停止挂机，和旧版「开始挂机」行为一致。
"""
import json
import os
import subprocess
import sys
import time
import tkinter as tk
from tkinter import messagebox, ttk

PROJ = os.path.dirname(os.path.abspath(__file__))
TARGET = os.path.join(PROJ, 'config', '_target.json')
LOCK = os.path.join(PROJ, 'log', '.oas_monitor.lock')

TASKS = [
    ('八岐大蛇（魂）', 'Orochi', ['壹层', '贰层', '叁层', '肆层', '伍层', '陆层',
                                 '柒层', '捌层', '玖层', '拾层', '悲鸣', '神罚', '虚无'], 6),
    ('业原火', 'Sougenbi', ['贪', '嗔', '痴'], 6),
    ('日轮之陨', 'FallenSun', ['壹层', '贰层', '叁层', '日蚀'], 6),
    ('永生之海', 'EternitySea', ['壹层', '贰层', '叁层', '肆层'], 6),
    ('六道之门', 'SixRealms', [], 6),
    ('神罚', 'OtherWorldTwilight', [], 6),
    ('契灵（御灵）', 'GoryouRealm', ['随机', '暗神龙', '暗白蔵主', '暗黑豹', '暗孔雀'], 6),
    ('契灵之境（羁绊之境）', 'BondlingFairyland', [], 6),
    ('英杰 · 鬼兵演武', 'HeroTest', ['鬼兵演武'], 0),
    ('英杰 · 兵藏秘境', 'HeroTest', ['兵藏秘境'], 0),
    ('英杰 · 传承试炼', 'HeroTest', ['传承试炼'], 0),
    ('英杰 · 梦虚秘境', 'HeroTest', ['梦虚秘境'], 0),
]

DEFAULT_COUNT = 999



# pythonw 没有控制台，直接 subprocess.run 会为每个子进程弹一个黑窗
_CREATE_NO_WINDOW = 0x08000000


def run_hidden(args, timeout=15, **kwargs):
    """调用外部命令但不弹控制台窗口。"""
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow = 0
    return subprocess.run(args, capture_output=True, timeout=timeout,
                          creationflags=_CREATE_NO_WINDOW, startupinfo=si, **kwargs)


def current_ap():
    """读 _target.json 里用户设定的每场体力，没有就用 6。"""
    try:
        with open(TARGET, encoding='utf-8') as f:
            return int(json.load(f).get('ap_per_round', 6))
    except Exception:
        return 6


def task_running():
    try:
        r = run_hidden(['schtasks', '/query', '/tn', 'OAS-Run', '/fo', 'LIST'],
                       timeout=10)
        out = (r.stdout or b'').decode('gbk', errors='ignore')
        return 'Running' in out or '正在运行' in out
    except Exception:
        return False


def stop_worker():
    ok = True
    for t in ('OAS-Run', 'OAS-Gui'):
        try:
            r = run_hidden(['schtasks', '/end', '/tn', t], timeout=20)
            if r.returncode != 0:
                ok = False
        except Exception:
            ok = False
    for lock in ('.oas_oas1.lock', '.oas_gui.lock'):
        p = os.path.join(PROJ, 'log', lock)
        try:
            if os.path.exists(p):
                os.remove(p)
        except Exception:
            pass
    return ok


def show_monitor(root, task_label, started=True):
    """把当前窗口改造成挂机监控面板：关掉即停止。

    [中文补丁 2026-11-24] 这里原来新建 tk.Tk()，但调用方提前 destroy 了选择器的
    root —— ttk 的 <<ThemeChanged>> 事件仍挂在已销毁的解释器上，再建 Tk 时 Tk 内部
    直接抛 "can't invoke event command: application has been destroyed"，
    这异常在 C 层，Python 的 try/except 捕不到，进程静默退出。
    用户看到的就是「点开始挂机，窗口全没了」。
    改为复用同一个 root：清空子控件后在原地重建监控面板。
    """
    for w in root.winfo_children():
        w.destroy()

    root.title('不知火小助手 · 挂机中')
    root.geometry('340x345')
    root.resizable(False, False)

    t0 = time.time()
    stopped = {'v': False}
    # [中文补丁 2026-11-25] 场次基线：日志是跨天累积的，直接显示 read_rounds()
    # 会是历史总量。这里记下本次挂机开始时的值，之后显示增量。
    try:
        rounds_base = read_rounds()
    except Exception:
        rounds_base = 0

    tk.Label(root, text='挂机中', font=('Microsoft YaHei UI', 15, 'bold'),
             fg='#2e7d32').pack(pady=(16, 2))
    tk.Label(root, text=task_label, font=('Microsoft YaHei UI', 10)).pack()
    elapsed_var = tk.StringVar(value='已运行 00:00')
    tk.Label(root, textvariable=elapsed_var, font=('Microsoft YaHei UI', 9),
             fg='#555').pack(pady=(8, 2))
    rounds_var = tk.StringVar(value='已刷 0 场 ｜ 约 0 体力')
    tk.Label(root, textvariable=rounds_var, font=('Microsoft YaHei UI', 10, 'bold'),
             fg='#1565c0').pack(pady=(6, 0))
    status_var = tk.StringVar(value='正在启动...' if started else '启动失败，请检查任务计划')
    tk.Label(root, textvariable=status_var, font=('Microsoft YaHei UI', 9),
             fg='#555').pack()
    tk.Frame(root, height=6).pack()
    # [中文补丁 2026-11-25] 监控面板也放一个显式停止按钮。
    # 原来只写"关闭本窗口即停止"，但窗口可能被游戏挡住、或者用户不敢关，
    # 给一个明确的按钮更直观。
    mon_btns = tk.Frame(root)
    mon_btns.pack(pady=(4, 0))
    tk.Button(mon_btns, text='停止挂机', width=10, height=1,
              font=('Microsoft YaHei UI', 9, 'bold'), fg='#c62828',
              command=lambda: on_close()).pack()
    tk.Label(root, text='（关掉窗口同样会停止）',
             font=('Microsoft YaHei UI', 8), fg='#999').pack(pady=(4, 0))

    def tick():
        if stopped['v']:
            return
        sec = int(time.time() - t0)
        elapsed_var.set('已运行 %02d:%02d:%02d' % (sec // 3600, sec % 3600 // 60, sec % 60))
        # [中文补丁 2026-11-25] 场次要扫整份日志（8.9MB 时单次约 52ms），
        # 每秒扫一次白占 5% CPU。改成每 3 秒刷一次，秒表仍然每秒走。
        if sec % 3 == 0:
            rounds = max(0, read_rounds() - rounds_base)
            ap = current_ap()
            if ap > 0:
                rounds_var.set('已刷 %d 场 ｜ 约 %d 体力' % (rounds, rounds * ap))
            else:
                rounds_var.set('已刷 %d 场（该副本不消耗体力）' % rounds)
            status_var.set('后台运行正常' if task_running() else '后台已停止（跑完或出错）')
        root.after(1000, tick)

    def on_close():
        if stopped['v']:
            root.destroy()
            return
        stopped['v'] = True
        status_var.set('正在停止...')
        root.update()
        ok = stop_worker()
        try:
            if os.path.exists(LOCK):
                os.remove(LOCK)
        except Exception:
            pass
        status_var.set('已停止' if ok else '部分任务未能停止')
        root.update()
        root.after(600, root.destroy)

    root.protocol('WM_DELETE_WINDOW', on_close)
    root.after(200, tick)


def load_last():
    try:
        return json.load(open(TARGET, encoding='utf-8'))
    except Exception:
        return {}



LOG_PATH = os.path.join(PROJ, 'log', 'console_oas1.txt')


def read_rounds():
    """当前副本累计打了几场。

    [中文补丁 2026-11-25] 日志里每次任务启动（包括 Restart 自愈后重启）都会
    从 `Current count: 1` 重新计数。旧实现只看"最后一次 Current task 之后"的
    那一段，所以挂机久了、中间自愈过几次，面板上就只显示最后一轮的场次
    （用户实测挂一下午显示 20 多场）。

    现在按任务名分段累加：属于"当前副本"的所有段求和，换副本才重置。
    同时把读取行数从 800 放宽到 50000 —— 8.9MB 日志跑一下午很容易超过 800 行。
    """
    try:
        with open(LOG_PATH, encoding='utf-8', errors='replace') as f:
            tail = f.readlines()[-50000:]
    except Exception:
        return 0

    # 1) 找当前副本名（最后一次出现的 Current task）
    current_task = None
    for line in reversed(tail):
        if 'Current task:' in line:
            current_task = line.split('Current task:')[-1].strip()
            break
    if not current_task:
        return 0

    # 2) 遍历全部日志，把「任务名 == 当前副本」的每一段最大值累加
    total = 0
    seg_max = 0
    seg_task = None
    for line in tail:
        if 'Current task:' in line:
            if seg_task == current_task:
                total += seg_max
            seg_max = 0
            seg_task = line.split('Current task:')[-1].strip()
        elif 'Current count' in line:
            try:
                seg_max = max(seg_max, int(line.rsplit(':', 1)[-1].strip()))
            except ValueError:
                pass
    if seg_task == current_task:
        total += seg_max
    return total


class Picker:
    def __init__(self, root):
        self.root = root
        root.title('不知火小助手')
        root.geometry('470x430')   # 加了加成/防封/队伍/体力四行，需要更高
        root.resizable(False, False)
        try:
            root.iconbitmap(os.path.join(PROJ, 'deploy', 'launcher', 'logo.ico'))
        except Exception:
            pass

        last = load_last()
        last_task = last.get('task', 'Orochi')
        last_layer = last.get('layer', '悲鸣')
        last_count = last.get('limit_count', DEFAULT_COUNT)

        tk.Label(root, text='选择要刷的副本', font=('Microsoft YaHei UI', 12, 'bold')).pack(pady=(14, 10))
        grid = tk.Frame(root)
        grid.pack(padx=24, fill='x')

        tk.Label(grid, text='副本', font=('Microsoft YaHei UI', 10)).grid(row=0, column=0, sticky='w', pady=6)
        self.cb_task = ttk.Combobox(grid, state='readonly', width=22,
                                    values=[t[0] for t in TASKS], font=('Microsoft YaHei UI', 10))
        self.cb_task.grid(row=0, column=1, padx=(10, 0), pady=6)
        idx = next((i for i, t in enumerate(TASKS) if t[1] == last_task), 0)
        self.cb_task.current(idx)
        self.cb_task.bind('<<ComboboxSelected>>', self.on_task_change)

        tk.Label(grid, text='层数', font=('Microsoft YaHei UI', 10)).grid(row=1, column=0, sticky='w', pady=6)
        self.cb_layer = ttk.Combobox(grid, state='readonly', width=22, font=('Microsoft YaHei UI', 10))
        self.cb_layer.grid(row=1, column=1, padx=(10, 0), pady=6)

        tk.Label(grid, text='次数', font=('Microsoft YaHei UI', 10)).grid(row=2, column=0, sticky='w', pady=6)
        self.ent_count = tk.Entry(grid, width=24, font=('Microsoft YaHei UI', 10))
        self.ent_count.insert(0, str(last_count))
        self.ent_count.grid(row=2, column=1, padx=(10, 0), pady=6)

        tk.Frame(root, height=1, bg='#d0d0d0').pack(fill='x', padx=22, pady=(10, 8))

        opt = tk.Frame(root)
        opt.pack(padx=22, fill='x')

        self.var_buff = tk.BooleanVar(value=bool(last.get('soul_buff', False)))
        tk.Checkbutton(opt, text='开启御魂加成', variable=self.var_buff,
                       font=('Microsoft YaHei UI', 10)).grid(row=0, column=0, sticky='w', pady=3)

        self.var_antiban = tk.BooleanVar(value=bool(last.get('anti_ban', True)))
        tk.Checkbutton(opt, text='启用防封（停机时段 + 每日上限）',
                       variable=self.var_antiban,
                       font=('Microsoft YaHei UI', 9)).grid(row=1, column=0, sticky='w', pady=3)

        ap_row = tk.Frame(opt)
        ap_row.grid(row=2, column=0, sticky='w', pady=5)
        tk.Label(ap_row, text='每场体力', font=('Microsoft YaHei UI', 10)).pack(side='left')
        self.ent_ap = tk.Entry(ap_row, width=5, font=('Microsoft YaHei UI', 10))
        self.ent_ap.insert(0, str(last.get('ap_per_round', 6)))
        self.ent_ap.pack(side='left', padx=(10, 6))


        self.on_task_change(preset=last_layer)

        btns = tk.Frame(root)
        btns.pack(pady=16)
        tk.Button(btns, text='开始挂机', width=12, height=2, font=('Microsoft YaHei UI', 10, 'bold'),
                  bg='#ffd54f', command=self.start).pack(side='left', padx=8)
        tk.Button(btns, text='取消', width=8, height=2,
                  font=('Microsoft YaHei UI', 10), command=root.destroy).pack(side='left', padx=8)

        # [中文补丁 2026-11-25] 停止按钮改成按需显示：
        # 挂机前没有后台任务，摆着个"停止挂机"让人莫名其妙；
        # 只有检测到 worker 真在跑时才创建它（比如上次挂机没关干净）。
        self.btn_stop = None
        try:
            if task_running():
                self._show_stop_button(btns)
        except Exception:
            pass

        self.status = tk.Label(root, text='', fg='#666', font=('Microsoft YaHei UI', 9))
        self.status.pack()

        # [中文补丁 2026-11-24] 选择器原来没设 WM_DELETE_WINDOW，点 X 直接退，
        # 后台 worker 继续跑且再无停止入口（用户看到的"进程停不掉"）。
        # 现在关闭时先检查后台，在跑就一并停掉。
        root.protocol('WM_DELETE_WINDOW', self.on_picker_close)

    def on_picker_close(self):
        """关闭选择器：后台还在跑就一起停掉，不留孤儿进程。"""
        try:
            self.status.config(text='正在停止后台...')
            self.root.update()
        except Exception:
            pass
        try:
            if task_running():
                stop_worker()
        except Exception:
            pass
        try:
            if os.path.exists(LOCK):
                os.remove(LOCK)
        except Exception:
            pass
        try:
            self.root.destroy()
        except Exception:
            pass

    def _show_stop_button(self, parent):
        """在指定容器里挂一个「停止挂机」按钮（已存在则不重复创建）。"""
        if self.btn_stop is not None:
            try:
                if self.btn_stop.winfo_exists():
                    return
            except Exception:
                pass
        self.btn_stop = tk.Button(parent, text='停止挂机', width=9, height=2,
                                  font=('Microsoft YaHei UI', 9), fg='#c62828',
                                  command=self.stop_now)
        self.btn_stop.pack(side='left', padx=8)

    def stop_now(self):
        """手动停止后台，不关窗口；停完把按钮撤掉。"""
        self.status.config(text='正在停止...')
        self.root.update()
        try:
            if task_running():
                ok = stop_worker()
            else:
                ok = True
        except Exception:
            ok = False
        try:
            if os.path.exists(LOCK):
                os.remove(LOCK)
        except Exception:
            pass
        self.status.config(text='已停止' if ok else '部分任务未能停止',
                           fg='#2e7d32' if ok else '#c62828')
        # 停了就把按钮收起来，避免"明明没在跑还摆个停止"
        try:
            if self.btn_stop is not None and self.btn_stop.winfo_exists():
                self.btn_stop.destroy()
        except Exception:
            pass
        self.btn_stop = None

    def current_task(self):
        name = self.cb_task.get()
        return next(t for t in TASKS if t[0] == name)

    def on_task_change(self, event=None, preset=None):
        _n, _c, options, ap = self.current_task()
        try:
            self.ent_ap.delete(0, 'end')
            self.ent_ap.insert(0, str(ap))
        except AttributeError:
            pass
        if options:
            self.cb_layer['values'] = options
            self.cb_layer['state'] = 'readonly'
            if preset in options:
                self.cb_layer.current(options.index(preset))
            else:
                self.cb_layer.current(len(options) - 1)
        else:
            self.cb_layer['values'] = ['（此副本无层数）']
            self.cb_layer.set('（此副本无层数）')
            self.cb_layer['state'] = 'disabled'

    def start(self):
        name, task_cls, options, ap_default = self.current_task()
        layer = self.cb_layer.get() if options else ''
        try:
            count = int(self.ent_count.get())
        except ValueError:
            count = DEFAULT_COUNT
        try:
            ap = int(self.ent_ap.get())
        except ValueError:
            ap = ap_default

        payload = {
            'task': task_cls,
            'layer': layer,
            'limit_count': count,
            'soul_buff': bool(self.var_buff.get()),
            'anti_ban': bool(self.var_antiban.get()),
            'preset_group': 1,
            'preset_team': 1,
            'ap_per_round': ap,
        }
        os.makedirs(os.path.dirname(TARGET), exist_ok=True)
        with open(TARGET, 'w', encoding='utf-8') as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)

        try:
            r = run_hidden(['schtasks', '/run', '/tn', 'OAS-Run'], timeout=20)
            ok = r.returncode == 0
        except Exception:
            ok = False

        label = name + ((' · ' + layer) if layer else '')

        # [中文补丁 2026-11-24] 不再 destroy 后新建 Tk，改为原地把窗口改造成监控面板。
        # destroy 后 ttk 的 <<ThemeChanged>> 会挂在废解释器上，再建 Tk 必崩（C 层异常）。
        try:
            show_monitor(self.root, label, ok)
        except Exception:
            import traceback
            tb = traceback.format_exc()
            err_log = os.path.join(PROJ, 'log', 'pick_task_error.txt')
            try:
                os.makedirs(os.path.dirname(err_log), exist_ok=True)
                with open(err_log, 'a', encoding='utf-8') as fh:
                    fh.write(time.strftime('%Y-%m-%d %H:%M:%S') + chr(10) + tb + chr(10))
            except Exception:
                err_log = '(日志写入失败)'
            try:
                import tkinter.messagebox as mb
                mb.showerror('不知火小助手',
                             '启动监控窗口失败，详情见：' + err_log
                             + chr(10) + chr(10) + tb[-400:])
            except Exception:
                pass


if __name__ == '__main__':
    root = tk.Tk()
    Picker(root)
    root.mainloop()
