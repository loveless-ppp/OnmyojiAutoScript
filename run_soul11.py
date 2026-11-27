"""一键挂机入口：固定刷魂十一（八岐大蛇 · 悲鸣），不看界面里的配置。

桌面「OAS 开始挂机」调这个脚本，行为固定：
  1. 把 orochi 的层数强制设成「悲鸣」（第 11 层）
  2. 其余所有副本一律禁用，确保只刷魂十一
  3. 然后交给 run_script.py 正常跑

这样即使配置界面里填了别的副本，点一键挂机也只刷魂十一。
"""
import json
import os
import runpy
import sys

PROJ = os.path.dirname(os.path.abspath(__file__))

# 无控制台时（pythonw）把输出重定向到日志
if sys.stdout is None or sys.stderr is None:
    try:
        os.makedirs(os.path.join(PROJ, 'log'), exist_ok=True)
        _f = open(os.path.join(PROJ, 'log', 'console_oas1.txt'), 'a',
                  encoding='utf-8', errors='replace')
        sys.stdout = _f
        sys.stderr = _f
    except Exception:
        pass

CFG_NAME = sys.argv[1] if len(sys.argv) > 1 else 'oas1'
CFG_PATH = os.path.join(PROJ, 'config', '%s.json' % CFG_NAME)

# 所有带 scheduler 的任务段：除 orochi 外全部关掉
ALL_TASKS = [
    'sougenbi', 'fallen_sun', 'eternity_sea', 'six_realms', 'other_world_twilight',
    'goryou_realm', 'true_orochi', 'orochi_moans', 'area_boss', 'experience_youkai',
    'gold_youkai', 'nian', 'realm_raid', 'ryou_toppa', 'kekkai_utilize',
    'kekkai_activation', 'demon_encounter', 'daily_trifles', 'talisman_pass',
    'pets', 'souls_tidy', 'delegation', 'exploration', 'wanted_quests', 'tako',
    'auto_checkin_big_god', 'meta_demon',
]


def force_soul11():
    try:
        with open(CFG_PATH, encoding='utf-8') as f:
            d = json.load(f)
    except Exception as e:
        print('[soul11] 读配置失败:', e)
        return

    # orochi：层数固定悲鸣，启用，立刻执行
    if 'orochi' in d:
        oc = d['orochi'].get('orochi_config', {})
        oc['layer'] = '悲鸣'
        oc['limit_count'] = 999
        oc['limit_time'] = '12:00:00'
        d['orochi']['orochi_config'] = oc
        sch = d['orochi'].get('scheduler', {})
        sch['enable'] = True
        sch['next_run'] = '2023-01-01 00:00:00'
        d['orochi']['scheduler'] = sch

    # 其他任务全部禁用（restart 留着，那是每日重启游戏用的）
    for key in ALL_TASKS:
        if key in d and isinstance(d[key], dict) and 'scheduler' in d[key]:
            d[key]['scheduler']['enable'] = False

    with open(CFG_PATH, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=2)

    print('[soul11] 已强制：只刷八岐大蛇·悲鸣，其余任务全部禁用')


if __name__ == '__main__':
    force_soul11()
    runpy.run_path(os.path.join(PROJ, 'run_script.py'), run_name='__main__')
