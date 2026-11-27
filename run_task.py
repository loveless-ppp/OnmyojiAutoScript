"""后台挂机启动器：按 config/_target.json 的设定，只跑指定的那一个副本。

由任务计划 OAS-Run 调用。目标由 pick_task.py（桌面「OAS 开始挂机」）写入。
没有目标文件时默认八岐大蛇·悲鸣（魂十一）。
"""
import json
import os
import runpy
import sys

from module.logger import logger

PROJ = os.path.dirname(os.path.abspath(__file__))
TARGET = os.path.join(PROJ, 'config', '_target.json')

if sys.stdout is None or sys.stderr is None:
    try:
        os.makedirs(os.path.join(PROJ, 'log'), exist_ok=True)
        _f = open(os.path.join(PROJ, 'log', 'console_oas1.txt'), 'a',
                  encoding='utf-8', errors='replace')
        sys.stdout = _f
        sys.stderr = _f
    except Exception:
        pass

CFG_NAME = 'oas1'
CFG_PATH = os.path.join(PROJ, 'config', '%s.json' % CFG_NAME)

# 所有带 scheduler 的任务段（除目标外一律禁用）
ALL_SECTIONS = [
    'orochi', 'sougenbi', 'fallen_sun', 'eternity_sea', 'six_realms',
    'other_world_twilight', 'goryou_realm', 'true_orochi', 'orochi_moans',
    'area_boss', 'experience_youkai', 'gold_youkai', 'nian', 'realm_raid',
    'ryou_toppa', 'kekkai_utilize', 'kekkai_activation', 'demon_encounter',
    'daily_trifles', 'talisman_pass', 'pets', 'souls_tidy', 'delegation',
    'exploration', 'wanted_quests', 'tako', 'auto_checkin_big_god', 'meta_demon',
    'bondling_fairyland', 'hero_test',
]

# 任务类名 -> 配置文件里的段名
CLASS2SECTION = {
    'Orochi': 'orochi',
    'Sougenbi': 'sougenbi',
    'FallenSun': 'fallen_sun',
    'EternitySea': 'eternity_sea',
    'SixRealms': 'six_realms',
    'OtherWorldTwilight': 'other_world_twilight',
    'GoryouRealm': 'goryou_realm',
    'BondlingFairyland': 'bondling_fairyland',
    'HeroTest': 'hero_test',
}

# 段名 -> 层数字段所在的子配置
LAYER_FIELD = {
    'orochi': ('orochi_config', 'layer'),
    'sougenbi': ('sougenbi_config', 'sougenbi_class'),
    'goryou_realm': ('goryou_config', 'goryou_class'),
    'fallen_sun': (None, 'layer'),          # 顶层
    'eternity_sea': (None, 'layer'),
    'six_realms': None,                     # 无层数
    'other_world_twilight': None,           # 无层数
    'bondling_fairyland': None,             # 契灵之境按模式走，无层数概念
    'hero_test': ('herotest', 'layer'),
}

COUNT_FIELD = {
    'orochi': ('orochi_config', 'limit_count'),
    'sougenbi': ('sougenbi_config', 'limit_count'),
    'goryou_realm': ('goryou_config', 'limit_count'),
    'fallen_sun': (None, 'limit_count'),
    'eternity_sea': (None, 'limit_count'),
    'six_realms': ('six_realms_gate', 'limit_count'),
    'other_world_twilight': (None, 'limit_count'),
    'bondling_fairyland': ('bondling_config', 'limit_count'),
    'hero_test': ('herotest', 'limit_count'),
}


def read_target():
    try:
        with open(TARGET, encoding='utf-8') as f:
            t = json.load(f)
        task = t.get('task', 'Orochi')
        if task not in CLASS2SECTION:
            raise ValueError('未知任务 %r' % task)
        return {
            'task': task,
            'layer': t.get('layer', ''),
            'limit_count': int(t.get('limit_count') or 999),
            'soul_buff': t.get('soul_buff'),
            'anti_ban': t.get('anti_ban'),
            'preset_group': int(t.get('preset_group') or 1),
            'preset_team': int(t.get('preset_team') or 1),
        }
    except Exception as e:
        print('[run_task] 目标文件异常，回退到魂十一:', e)
        return {'task': 'Orochi', 'layer': '悲鸣', 'limit_count': 999,
                'soul_buff': None, 'anti_ban': None,
                'preset_group': 1, 'preset_team': 1}


def apply_target(task_cls, layer, count, opts=None):
    opts = opts or {}
    section = CLASS2SECTION[task_cls]
    with open(CFG_PATH, encoding='utf-8') as f:
        d = json.load(f)

    # 目标副本：设层数、次数、启用
    if section in d:
        lf = LAYER_FIELD.get(section)
        if lf:
            group, field = lf
            if group is None:
                if layer:
                    d[section][field] = layer
            elif group in d[section] and layer:
                d[section][group][field] = layer

        cf = COUNT_FIELD.get(section)
        if cf:
            group, field = cf
            if group is None:
                d[section][field] = count
            elif group in d[section]:
                d[section][group][field] = count

        sch = d[section].setdefault('scheduler', {})
        sch['enable'] = True
        sch['next_run'] = '2023-01-01 00:00:00'

        # ---- 常用设置（原来是只能在配置界面改的）----
        # 御魂加成：只有 orochi 有这个字段
        if opts.get('soul_buff') is not None and section == 'orochi':
            if 'orochi_config' in d[section]:
                d[section]['orochi_config']['soul_buff_enable'] = bool(opts['soul_buff'])

        # 队伍预设：各副本的 general_battle_config 里
        for gk in ('general_battle_config', 'general_battle', 'battle_config'):
            if gk not in d[section]:
                continue
            grp = d[section][gk]
            if 'preset_group' in grp:
                grp['preset_group'] = int(opts.get('preset_group') or 1)
                grp['preset_team'] = int(opts.get('preset_team') or 1)
                # [中文补丁 2026-11-23] 不要强制 preset_enable=True。
                # 那样会开启「战斗前切队伍预设」，而预设界面的 OCR 在这个客户端
                # 认不出文字（[PRESET] No text detected in ROI），任务会卡死在
                # 切队伍这一步。用户要的只是"按预设队伍打"，不是"每次战斗都去切预设"。
                # 只写编号，开关保持用户原有设置。
                logger.info(f'preset {grp["preset_group"]},{grp["preset_team"]} '
                            f'(preset_enable untouched: {grp.get("preset_enable")})')
            break

    # 防封（在 script 段下面，不是顶层）
    if opts.get('anti_ban') is not None:
        for path in (('script', 'anti_ban'), ('anti_ban',)):
            node = d
            ok = True
            for k in path:
                if isinstance(node, dict) and k in node:
                    node = node[k]
                else:
                    ok = False
                    break
            if ok and isinstance(node, dict) and 'enable' in node:
                node['enable'] = bool(opts['anti_ban'])
                break

    # 其他任务全部禁用
    for sec in ALL_SECTIONS:
        if sec == section:
            continue
        if sec in d and isinstance(d[sec], dict) and 'scheduler' in d[sec]:
            d[sec]['scheduler']['enable'] = False

    with open(CFG_PATH, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=2)

    print('[run_task] 目标: %s / %s / %d 次（其余任务已禁用）'
          % (task_cls, layer or '-', count))


if __name__ == '__main__':
    target = read_target()
    apply_target(target['task'], target['layer'], target['limit_count'], target)
    runpy.run_path(os.path.join(PROJ, 'run_script.py'), run_name='__main__')
