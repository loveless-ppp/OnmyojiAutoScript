# -*- coding: utf-8 -*-
"""项目搬家后修复路径引用。

把整个 OnmyojiAutoScript 目录改名/移动后，运行这个脚本：
它会自动把
  1) 任务计划 OAS-Run / OAS-Gui 的 WorkingDirectory
  2) 桌面快捷方式「OAS 快速开打」的参数
更新成本脚本当前所在的目录。

需要管理员权限（改任务计划）。没有权限时会提示。
"""
import ctypes
import os
import subprocess
import sys

PROJ = os.path.dirname(os.path.abspath(__file__))
TASKS = ('OAS-Run', 'OAS-Gui')
SHORTCUT = 'OAS 快速开打.lnk'


def _decode_xml(raw):
    """schtasks /xml 的输出编码不稳定（UTF-16 带/不带 BOM、GBK 都见过），逐个试。"""
    for enc in ('utf-8-sig', 'utf-16', 'utf-16-le', 'gbk', 'mbcs', 'latin-1'):
        try:
            text = raw.decode(enc)
        except (UnicodeError, LookupError):
            continue
        if '<Task' in text or '<task' in text:
            return text
    return ''


def is_admin():
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def fix_tasks():
    ok = True
    for name in TASKS:
        # schtasks 不能直接改 WorkingDirectory，用 XML 重注册
        try:
            q = subprocess.run(['schtasks', '/query', '/tn', name, '/xml'],
                               capture_output=True)
            xml = _decode_xml(q.stdout or b'')
            if not xml.strip():
                print('  [跳过] %s 查不到定义' % name)
                ok = False
                continue
            import re
            old_wd = re.search(r'<WorkingDirectory>(.*?)</WorkingDirectory>', xml)
            script = None
            m = re.search(r'<Arguments>(.*?)</Arguments>', xml)
            if m:
                script = m.group(1).strip()
            if not script:
                script = 'run_task.py' if name == 'OAS-Run' else 'run_gui.py'
            new_xml = re.sub(r'<WorkingDirectory>.*?</WorkingDirectory>',
                             '<WorkingDirectory>%s</WorkingDirectory>' % PROJ, xml)
            if old_wd and old_wd.group(1) == PROJ:
                print('  [不变] %s 已指向当前目录' % name)
                continue
            tmp = os.path.join(os.environ.get('TEMP', PROJ), '_%s_new.xml' % name)
            with open(tmp, 'w', encoding='utf-16') as f:
                f.write(new_xml)
            r = subprocess.run(['schtasks', '/create', '/tn', name, '/xml', tmp, '/f'],
                               capture_output=True, text=True)
            if r.returncode == 0:
                print('  [已修] %s -> %s' % (name, PROJ))
            else:
                print('  [失败] %s: %s' % (name, (r.stderr or r.stdout).strip()[:90]))
                ok = False
            try:
                os.remove(tmp)
            except Exception:
                pass
        except Exception as e:
            print('  [失败] %s: %s' % (name, e))
            ok = False
    return ok


def fix_shortcut():
    try:
        import win32com.client
    except ImportError:
        print('  [跳过] 缺 pywin32，无法改快捷方式')
        return False
    desktop = os.path.join(os.environ['USERPROFILE'], 'Desktop')
    path = os.path.join(desktop, SHORTCUT)
    if not os.path.exists(path):
        print('  [跳过] 桌面没有 %s' % SHORTCUT)
        return True
    shell = win32com.client.Dispatch('WScript.Shell')
    sc = shell.CreateShortCut(path)
    target_py = os.path.join(PROJ, 'pick_task.py')
    if target_py.lower() in sc.Arguments.lower():
        print('  [不变] 快捷方式已指向当前目录')
        return True
    sc.Arguments = '"%s"' % target_py
    sc.WorkingDirectory = PROJ
    sc.save()
    print('  [已修] %s -> %s' % (SHORTCUT, target_py))
    return True


def main():
    print('当前目录: %s' % PROJ)
    print()
    if not os.path.exists(os.path.join(PROJ, 'run_task.py')):
        print('!! 这里不像项目根目录（找不到 run_task.py）')
        input('按回车退出...')
        return 1

    if not is_admin():
        print('!! 需要管理员权限才能改任务计划。')
        print('   请右键本脚本 -> 以管理员身份运行，或从管理员 cmd 执行：')
        print('   python "%s"' % os.path.abspath(__file__))
        print()
        print('   （快捷方式那部分可以先修，任务计划修不了）')
        fix_shortcut()
        input('\n按回车退出...')
        return 1

    print('[1/2] 修复任务计划')
    ok1 = fix_tasks()
    print()
    print('[2/2] 修复桌面快捷方式')
    ok2 = fix_shortcut()
    print()
    print('完成' if ok1 and ok2 else '部分失败，看上面提示')
    input('按回车退出...')
    return 0 if ok1 and ok2 else 1


if __name__ == '__main__':
    sys.exit(main())
