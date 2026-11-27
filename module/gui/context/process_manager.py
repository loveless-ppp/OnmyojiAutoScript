# This Python file uses the following encoding: utf-8
# @author runhey
# github https://github.com/runhey
import socket
import random
import enum
import zerorpc
import asyncio
import cv2
import msgpack
import numpy as np
import io
import json

from typing import Union, Any, Dict
from cached_property import cached_property
from PySide6.QtCore import QObject, Slot, Signal, Property
from PySide6.QtGui import QImage
from queue import Queue, Empty
from rich.console import Console
from multiprocessing.managers import SyncManager
# from multiprocessing import Queue
from threading import Thread

from module.base.log_highlighter import highlight_text
from module.gui.process.script_process import ScriptProcess
from module.config.config_menu import ConfigMenu
from module.config.config_modify import ConfigModify
from module.config.utils import convert_to_underscore
from module.gui.context.add import Add
from module.logger import logger


def is_port_in_use(ip, port) -> bool:
    """
    检查端口是否被占用
    :param ip:
    :param port:
    :return:
    """
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.connect((ip, port))
        s.shutdown(2)
        logger.info(f'Port {port} is in use')
        return True
    except:
        logger.info(f'Port {port} is not in use')
        return False




class ProcessManager(QObject):
    """
    进程管理
    """
    log_signal = Signal(str, str)  # 日志信号
    sig_update_task = Signal(str, str)  # 更新当前运行的任务任务信号
    sig_update_pending = Signal(str, str)  # 更新等待运行的任务信号
    sig_update_waiting = Signal(str, str)  # 更新等待运行的任务信号

    def __init__(self) -> None:
        """
        init
        """
        super().__init__()
        self.processes: Dict[str, ScriptProcess] = {}  # 持有所有的进程
        self.configs: Dict[str, ConfigModify] = {}  # 持有所有的配置, 权宜之计
        self.ports: Dict[str, int] = {}  # 持有所有的端口
        self.clients = {}  # zerorpc连接的客户端

        self.manager = SyncManager()  # 管理器
        self.manager.start()
        self.log_queue: Dict[str, Queue] = {}  # 日志队列
        self.log_thread: Dict[str, Thread] = {}  # 日志线程

        self.update_queue: Queue = None  # 每次更新任务的时候push进来给gui显示
        self.update_thread: Thread = None  # 更新线程
        self.start_update_tasks()  # 启动更新线程

        # self.event_loop = asyncio.get_event_loop()  # 事件循环



    @Slot()
    def create_all(self) -> None:
        """
        创建所有的配置实例
        :return:
        """
        configs = Add().all_script_files()
        for config in configs:
            self.add(config)

    @Slot(str)
    def add(self, config: str) -> None:
        """
        add
        :param config: 如oas1
        :return:
        """
        if config not in self.processes:
            # 初始化端口
            port = 40000 + random.randint(0, 200)
            while is_port_in_use('127.0.0.1', port):
                port = 40000 + random.randint(0, 200)
            self.ports[config] = port
            # 初始化日志队列
            q = self.start_log(config)

            # 初始化启动进程
            self.processes[config] = ScriptProcess(config, port, q, update_queue=self.update_queue)
            self.log_thread[config].start()

            # 下面是启动 zerorpc 客户端
            # [中文补丁 2026-11-13] 原来先 connect 再 start 进程，且 Client 用默认
            # 30 秒超时：点开任一任务节点都会同步调用 gui_args，此时 worker 还没
            # 开始 listen，界面就卡住 30 秒不响应，看起来像死机。
            # 改成先起进程，并把超时压到 3 秒——失败就退回本地 ConfigModify。
            logger.info(f'Create script {config} on port {port}')
            try:
                self.processes[config].start()
                self.clients[config] = zerorpc.Client(timeout=3)
                self.clients[config].connect(f'tcp://127.0.0.1:{self.ports[config]}')
            except:
                logger.exception(f'Connect to script {config} error')
                raise
            logger.info(f'Add script {config}')
        else:
            logger.info(f'Script {config} is already running')

    def remove(self, config: str) -> None:
        """
        remove
        :param config:
        :return:
        """
        if config in self.processes:
            self.processes[config].stop()
            del self.processes[config]
            del self.ports[config]
            del self.clients[config]
            logger.info(f'Remove script {config}')
            logger.info(f'Port {config} is released')
        else:
            logger.info(f'Script {config} is not running')

    @Slot(str)
    def restart(self, config: str) -> None:
        """
        restart  重启某个进程（会重启zerorpc），但是ports、clients、log_queue、log_thread不会重启
        :param config:
        :return:
        """
        if config in self.processes:
            if not self.processes[config].is_alive():  # 如果进程已经死亡，那么就重新启动
                logger.info(f'{config} process is dead, restart it')


            self.processes[config].terminate()  # 强制结束进程
            if self.ports[config] is None:
                logger.error(f'{config} port {config} is None')
            if self.clients[config] is None:
                logger.error(f'{config} client {config} is None')
            if self.log_queue[config] is None:
                logger.info(f'{config} log_queue {config} is None')
                self.log_queue[config] = self.manager.Queue()
            if self.log_thread[config] is None or self.log_thread[config].is_alive() is False:
                logger.info(f'{config} log_thread {config} is None')

            self.processes[config] = ScriptProcess(config=config,
                                                   port=self.ports[config],
                                                   log_queue=self.log_queue[config],
                                                   update_queue=self.update_queue)
            self.processes[config].start()
            logger.info(f'Restart script {config}')
        else:
            logger.info(f'Script {config} is not running')

    def stop_all(self) -> None:
        """停掉所有挂机进程。

        [中文补丁 2026-11-21] 除了 self.processes 里 GUI 自己起的进程，
        还要结束通过任务计划拉起的 worker —— 后者的进程树不在 GUI 手里，
        只遍历 self.processes 会漏掉它，表现就是「关了界面后台还在跑」。
        """
        for config in self.processes:
            try:
                self.processes[config].stop()
            except Exception as e:
                logger.warning(f'stop {config} failed: {e}')

        try:
            import subprocess
            subprocess.run(['schtasks', '/end', '/tn', 'OAS-Run'],
                           capture_output=True, timeout=15)
            logger.info('Stop scheduled task OAS-Run')
        except Exception as e:
            logger.warning(f'end task OAS-Run failed: {e}')

        logger.info(f'Stop all script')

    def restart_all(self) -> None:
        """
        restart_all
        :return:
        """
        for config in self.processes:
            self.processes[config].restart()
        logger.info(f'Restart all script')

    def get_client(self, config: str) -> zerorpc.Client:
        """
        get_client
        :param config:
        :return:
        """
        if config in self.clients:
            return self.clients[config]
        else:
            logger.info(f'Script {config} is not running')
            return None

    @Slot(result="QString")
    def gui_menu(self) -> str:
        """
        get_gui_menu
        :param config:
        :return:
        """
        menu = ConfigMenu()
        return menu.gui_menu

    @Slot(result="QString")
    def gui_menu_keymap(self) -> str:
        """中文 -> 英文配置键映射：界面显示中文，查询配置时换回英文键。"""
        menu = ConfigMenu()
        return menu.gui_menu_keymap

    def check_script(self, config: str):
        """
        检查脚本是否存在
        :param config:
        :return:
        """
        if config in self.processes and self.processes[config].is_alive():  # 如果脚本进程存在
            if config in self.configs:
                del self.configs[config]
            return self.clients[config]
        else:
            if config not in self.configs:
                self.configs[config] = ConfigModify(config)  # 初始化一个
            return self.configs[config]

    @Slot(str, str, result="QString")
    def gui_args(self, config: str, task: str) -> str:
        """
        获取显示task的gui参数

        [中文补丁 2026-11-13] 原来这里把请求转给 worker 进程（zerorpc），
        worker 没就绪时返回 None，QML 拿不到数据，右侧参数页就一片空白。
        参数 schema 和当前值都能直接在本地读 config json，没必要依赖 worker，
        改为本地 ConfigModify，保证有数据。
        """
        logger.info(f'Gui get args of {config} {task} (local)')
        try:
            return ConfigModify(config).gui_args(task)
        except Exception as e:
            logger.exception(f'gui_args failed for {config}/{task}: {e}')
            return ''

    @Slot(str, str, result="QString")
    def gui_task(self, config: str, task: str) -> str:
        """
        获取显示task的gui
        :param config:
        :param task:
        :return:
        """
        logger.info(f'Gui get value of {config} {task} (local)')
        try:
            return ConfigModify(config).gui_task(task)
        except Exception as e:
            logger.exception(f'gui_task failed for {config}/{task}: {e}')
            return '{}'

    @Slot(str, str, str, str, str, result="bool")
    def gui_set_task(self, config: str, task: str, group: str, arg: str, value) -> bool:
        """
        设置task的gui   是string类型的
        :param config:
        :param task:
        :param group:
        :param arg:
        :param value:
        :return:
        """
        if config in self.clients:
            logger.info(f'Gui set value of {config} {task}')
            if ConfigModify(config).gui_set_task(task, group, arg, value):
                return True
            else:
                return False
        else:
            logger.info(f'Script {config} is not running')
            return False

    @Slot(str, str, result="QString")
    def quick_read(self, config: str, task: str) -> str:
        """读取某个任务当前配置，返回扁平 JSON。不依赖 worker 进程。

        给「快速开打」页面用：界面只关心层数和次数，不需要完整的 schema。
        """
        try:
            obj = getattr(ConfigModify(config).model, convert_to_underscore(task), None)
            if obj is None:
                logger.warning(f'quick_read: task {task} not found in {config}')
                return '{}'
            data = obj.dict() if hasattr(obj, 'dict') else {}
        except Exception as e:
            logger.error(f'quick_read failed: {e}')
            return '{}'

        # 把 layer / limit_count 从任意层级里挖出来，压成一层
        flat = {'layer': '', 'limit_count': 0}
        for _group, value in data.items():
            if not isinstance(value, dict):
                # 顶层直接就是字段（FallenSun / EternitySea / OtherWorldTwilight）
                if _group == 'limit_count':
                    flat['limit_count'] = value
                elif _group == 'layer':
                    flat['layer'] = value
                continue
            for k, v in value.items():
                if k in ('layer', 'limit_count', 'sougenbi_class', 'goryou_class'):
                    if k == 'limit_count':
                        flat['limit_count'] = v
                    else:
                        flat['layer'] = v
        return json.dumps(flat, ensure_ascii=False)

    @Slot(str, str, str, result="bool")
    def quick_write(self, config: str, task: str, payload: str) -> bool:
        """写回层数与次数。payload 形如 {"layer":"捌层","limit_count":999}。

        自动定位字段所在的分组（不同副本的结构不一样），并按字段原有类型转换。
        """
        try:
            body = json.loads(payload)
        except Exception as e:
            logger.error(f'quick_write: bad payload {payload!r}: {e}')
            return False

        try:
            cfg = ConfigModify(config)
            task_key = convert_to_underscore(task)
            obj = getattr(cfg.model, task_key, None)
            if obj is None:
                logger.error(f'quick_write: task {task} missing')
                return False

            target_value = {
                'layer': body.get('layer'),
                'limit_count': body.get('limit_count'),
            }

            written = []
            for group_name in list(obj.dict().keys()):
                group = getattr(obj, group_name, None)
                if group is None or not hasattr(group, '__dict__'):
                    # 顶层字段
                    for field, want in (('layer', 'layer'), ('limit_count', 'limit_count')):
                        if hasattr(obj, field) and target_value[want] not in (None, ''):
                            old = getattr(obj, field)
                            setattr(obj, field, int(target_value[want]) if isinstance(old, int)
                                    else str(target_value[want]))
                            written.append(f'{field}={getattr(obj, field)}')
                    continue
                for attr, want in (('layer', 'layer'), ('limit_count', 'limit_count'),
                                   ('sougenbi_class', 'layer'), ('goryou_class', 'layer')):
                    if not hasattr(group, attr):
                        continue
                    val = target_value[want]
                    if val in (None, ''):
                        continue
                    old = getattr(group, attr)
                    if isinstance(old, int):
                        new = int(val)
                    elif isinstance(old, enum.Enum):
                        # 枚举字段必须传枚举实例，直接塞字符串会触发
                        # "Expected enum but got str" 序列化警告
                        new = type(old)(val)
                    else:
                        new = str(val)
                    setattr(group, attr, new)
                    written.append(f'{group_name}.{attr}={getattr(group, attr)}')

            cfg.save()
            logger.info('quick_write ok: ' + ', '.join(written))

            # [中文补丁 2026-11-21] 光写层数和次数没有用 —— 调度器只认
            # scheduler.enable。原来这里不碰 enable，导致界面上填了 6 个副本、
            # 点「开始执行」却只有之前手动启用过的那个会跑。
            # 规则：次数 > 0 就启用并让 next_run 落到过去（立即排队），
            # 次数为 0 就关掉，避免空跑。
            sched = getattr(obj, 'scheduler', None)
            if sched is not None:
                count = 0
                try:
                    count = int(body.get('limit_count') or 0)
                except (TypeError, ValueError):
                    count = 0
                sched.enable = count > 0
                if count > 0:
                    try:
                        from datetime import datetime as _dt
                        sched.next_run = _dt(2023, 1, 1, 0, 0, 0)
                    except Exception:
                        sched.next_run = '2023-01-01 00:00:00'
                cfg.save()
                logger.info(f'quick_write: {task} scheduler.enable={sched.enable} '
                            f'count={count}')
            return True
        except Exception as e:
            logger.error(f'quick_write failed: {e}')
            return False

    @Slot(str, result="bool")
    def quick_start(self, config: str) -> bool:
        """点「开始执行」：通过任务计划拉起后台挂机进程。

        [中文补丁 2026-11-21] 不再从 GUI 里直接 add() 起子进程。
        原因：GUI 现在以普通权限运行（不再要求管理员），而操控游戏窗口
        必须提权（游戏进程是提权的，UIPI 会丢弃普通权限的点击消息）。
        worker 交给预先注册好的任务计划启动 —— 它本身就是最高权限，
        而且启动时不弹 UAC。
        """
        try:
            import subprocess
            r = subprocess.run(['schtasks', '/run', '/tn', 'OAS-Run'],
                               capture_output=True, timeout=20)
            out = (r.stdout or b'').decode('gbk', errors='ignore')
            logger.info(f'quick_start: schtasks /run OAS-Run -> {out.strip()}')
            return r.returncode == 0
        except Exception as e:
            logger.error(f'quick_start failed: {e}')
            return False

    @Slot(str, str, str, str, bool, result="bool")
    def gui_set_task_bool(self, config: str, task: str, group: str, arg: str, value: bool) -> bool:
        """
        设置task的gui   是bool类型的
        :param config:
        :param task:
        :param group:
        :param arg:
        :param value:
        :return:
        """
        if config in self.clients:
            logger.info(f'Gui set value of {config} {task}')
            if ConfigModify(config).gui_set_task(task, group, arg, value):
                return True
            else:
                return False
        else:
            logger.info(f'Script {config} is not running')
            return False

    @Slot(str, str, str, str, float, result="bool")
    def gui_set_task_number(self, config: str, task: str, group: str, arg: str, value) -> bool:
        """
        设置task的gui   是float类型的或者是int
        :param config:
        :param task:
        :param group:
        :param arg:
        :param value:
        :return:
        """
        if config in self.clients:
            logger.info(f'Gui set value of {config} {task}')
            if ConfigModify(config).gui_set_task(task, group, arg, value):
                return True
            else:
                return False
        else:
            logger.info(f'Script {config} is not running')
            return False

    @Slot(str, result="QImage")
    def gui_mirror_image(self, config: str) -> QImage:
        """
        :param config:
        :return:
        """
        if config in self.clients:
            logger.info(f'Gui get mirror image of {config}')
            # 接收流对象
            stream = self.clients[config].gui_mirror_image()
            # 创建 BytesIO 对象来存储图像数据
            buffer = io.BytesIO()
            for data in stream:
                buffer.write(data)
            # 将 BytesIO 对象的内容作为字节流解码为 cv2 图像
            buffer.seek(0)  # 将读取位置重置为起始位置
            image_data = np.frombuffer(buffer.getvalue(), dtype=np.uint8)
            image = cv2.imdecode(image_data, cv2.IMREAD_COLOR)

            height, width, _ = image.shape
            image_qt = QImage(image.data, width, height, QImage.Format_RGB888).rgbSwapped()
            return image_qt



        else:
            logger.info(f'Script {config} is not running')
            return None



    @Slot(str, result="QString")
    def gui_task_list(self, config: str) -> str:
        """任务列表同样本地读取，不依赖 worker 是否就绪。"""
        logger.info(f'Gui get {config} task list (local)')
        try:
            return ConfigModify(config).gui_task_list()
        except Exception as e:
            logger.exception(f'gui_task_list failed for {config}: {e}')
            return '{}'




    def start_log(self, config_name: str) -> Queue:
        """
        启动某个脚本实例config_name的log: 具体为创建一个queue信息队列，然后创建一个log线程，将queue传入log线程
        :param config_name:
        :return:
        """
        # if config_name not in self.processes:
        #     logger.error(f'Process manager has no config {config_name}')
        #     logger.info(f'Script {config_name} is not running')
        #     return None

        if config_name not in self.log_queue:
            self.log_queue[config_name] = self.manager.Queue()


        if config_name not in self.log_thread:
            self.log_thread[config_name] = Thread(target=self.log_thread_func, args=(config_name,), daemon=True)

        return self.log_queue[config_name]

    def log_thread_func(self, config_name: str) -> None:
        """
        log线程函数，将queue中的信息解析
        :param config_name:
        :return:
        """
        q = self.log_queue[config_name] if config_name in self.log_queue else None
        if q is None:
            logger.error(f'Process manager has no config {config_name}')
            logger.info(f'Script {config_name} is not running')
            return

        while self.log_thread[config_name].is_alive():
            try:
                log = q.get(timeout=1)
                if log is None:
                    continue
                log = highlight_text(str(log))
                self.log_signal.emit(config_name, log)

            except Empty:
                continue
            except Exception as e:
                logger.error(f'Log thread of {config_name} error: {e}')
                break

    def start_update_tasks(self) -> None:
        """
        启动更新任务的线程
        :return:
        """
        if self.update_queue is not None and self.update_thread is not None:
            logger.error(f'Update thread has already started')

        self.update_queue = self.manager.Queue()
        self.update_thread = Thread(target=self.update_thread_func, daemon=True)
        self.update_thread.start()

    def update_thread_func(self) -> None:
        """
        更新 任务的 线程函数
        从self.update_queue中获取信息，然后解析, 推送到gui
        :return:
        """
        logger.info(f'Update thread start')
        while self.update_thread.is_alive():
            try:
                update = self.update_queue.get(timeout=1)
                if update is None:
                    continue
                if not isinstance(update, dict):
                    continue

                logger.info(f'Update thread get')
                for key, value in update.items():
                    if "task" and "pending" and "waiting" in value:
                        self.sig_update_task.emit(key, json.dumps(value["task"]))
                        self.sig_update_pending.emit(key, json.dumps(value["pending"]))
                        self.sig_update_waiting.emit(key, json.dumps(value["waiting"]))

            except Empty:
                continue
            except Exception as e:
                logger.error(f'Update thread error: {e}')
                break

    @Slot(str)
    def start_script(self, config: str) -> None:
        """
        启动脚本的loop
        :param config:
        :return:
        """
        if not self.processes[config].is_alive():
            logger.info(f'Start script {config}')
            return self.restart(config)

        logger.info(f'Script {config} is already running')

        self.clients[config].start_loop()

    @Slot(str)
    def stop_script(self, config: str) -> None:
        """
        停止脚本的loop
        :param config:
        :return:
        """
        if config in self.processes:
            logger.info(f'Stop script {config}')
            self.processes[config].stop()
        else:
            logger.info(f'Script {config} is not running')

