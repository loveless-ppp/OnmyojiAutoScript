"""改御魂层数的小工具。

OAS 运行中会不断把内存里的配置回写文件，所以改之前必须先停掉任务，
否则改完几秒就被覆盖回去。
"""
import json
import os
import subprocess
import sys

PROJ = os.path.dirname(os.path.abspath(__file__))
CFG = os.path.join(PROJ, 'config', 'oas1.json')

LAYERS = [
    ('壹层', 1), ('贰层', 2), ('叁层', 3), ('肆层', 4), ('伍层', 5),
    ('陆层', 6), ('柒层', 7), ('捌层', 8), ('玖层', 9), ('拾层', 10),
    ('悲鸣', 11), ('神罚', 12), ('虚无', 13),
]


def ask(prompt: str) -> str:
    """安全输入：非交互环境下（管道/重定向）返回空串而不是抛 EOFError。"""
    try:
        return input(prompt)
    except EOFError:
        return ''


def oas_running() -> bool:
    try:
        out = subprocess.run(
            ['powershell', '-NoProfile', '-Command',
             "(Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | "
             "Where-Object { $_.CommandLine -like '*run_script.py*' } | "
             "Measure-Object).Count"],
            capture_output=True, text=True, timeout=20)
        return (out.stdout or '0').strip() not in ('', '0')
    except Exception:
        return False


def main():
    print('=' * 46)
    print('  阴阳师 OAS - 修改御魂层数')
    print('=' * 46)

    if oas_running():
        print()
        print('!! OAS 正在运行，配置会被它覆盖。')
        print('   请先双击「阴阳师停止」，等它停稳再运行本工具。')
        print()
        ask('按回车退出...')
        return

    try:
        with open(CFG, encoding='utf-8') as f:
            d = json.load(f)
        cur = d['orochi']['orochi_config'].get('layer', '?')
    except Exception as e:
        print('读取配置失败:', e)
        ask('按回车退出...')
        return

    print()
    print('当前层数: %s' % cur)
    print()
    for name, num in LAYERS:
        mark = '  <- 当前' if name == cur else ''
        print('  %2d. %s%s' % (num, name, mark))
    print()

    raw = ask('输入序号后回车（直接回车取消）: ').strip()
    if not raw:
        print('已取消')
        ask('按回车退出...')
        return
    if not raw.isdigit() or not (1 <= int(raw) <= len(LAYERS)):
        print('序号无效，退出')
        ask('按回车退出...')
        return

    chosen = LAYERS[int(raw) - 1][0]
    d['orochi']['orochi_config']['layer'] = chosen
    with open(CFG, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=2)

    # 回读校验
    with open(CFG, encoding='utf-8') as f:
        chk = json.load(f)['orochi']['orochi_config']['layer']
    print()
    print('已改为: %s（回读校验: %s）' % (chosen, chk))
    print('现在双击「阴阳师一键托管」即可按新层数开刷。')
    print()
    ask('按回车退出...')


if __name__ == '__main__':
    main()
