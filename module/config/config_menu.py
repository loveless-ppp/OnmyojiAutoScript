# This Python file uses the following encoding: utf-8
# @author runhey
# github https://github.com/runhey
import json

from cached_property import cached_property
from pydantic import BaseModel, ValidationError, validator, Field

from module.config.utils import *
import json

# [中文补丁 2026-11-13]
# 原来的菜单是硬编码英文，QML 直接拿来当显示文本，所以界面永远是英文。
# 翻译成中文后，界面上显示中文，但后台查配置仍然需要英文任务名/分组名，
# 因此额外维护一份「中文 -> 英文」反查表，QML 在调用 gui_args / gui_task /
# gui_set_task 之前先用它换回英文键。
MENU_ZH = {
    "总览": [],
    "任务列表": [],
    "脚本设置": ["脚本设置", "重启游戏", "全局设置"],
    "御魂副本": ["八岐大蛇", "业原火", "日轮之陨", "永生之海", "六道之门", "神罚"],
    "日常任务": ["每日琐事", "地域鬼王", "金币妖怪", "经验妖怪", "年兽",
                "花合战", "逢魔之时", "小动物", "御魂整理", "委托", "悬赏封印",
                "章鱼", "大神签到"],
    "肝帝专属": ["羁绊之境", "觉醒", "御灵", "探索", "百鬼夜行",
                "式神挑战", "找勾玉", "记忆绘卷"],
    "阴阳寮": ["结界寄养", "结界突破", "阴界之门", "寮突破", "道馆", "集体任务",
               "狩猎战", "深渊暗影", "寮宴会", "退治", "寮活跃监控"],
    "每周任务": ["真·八岐大蛇", "富甲一方", "秘闻副本", "每周琐事", "神秘商店", "斗技"],
    "活动任务": ["活动式神", "超鬼王", "青蛙瓷器", "浮世行", "答题", "猫猫商店",
                 "染色试炼", "武斗大会"],
    "开发工具": ["图像规则", "OCR 规则", "点击规则", "长按规则", "滑动规则", "列表规则"],
}

# 中文 -> 英文（配置键），供 QML 反查
KEY_MAP = {
    "总览": "Overview", "任务列表": "TaskList",
    "脚本设置": "Script", "重启游戏": "Restart", "全局设置": "GlobalGame",
    "御魂副本": "Soul Zones",
    "八岐大蛇": "Orochi", "业原火": "Sougenbi", "日轮之陨": "FallenSun",
    "永生之海": "EternitySea", "六道之门": "SixRealms", "神罚": "OtherWorldTwilight",
    "日常任务": "Daily Task",
    "每日琐事": "DailyTrifles", "地域鬼王": "AreaBoss", "金币妖怪": "GoldYoukai",
    "经验妖怪": "ExperienceYoukai", "年兽": "Nian", "花合战": "TalismanPass",
    "逢魔之时": "DemonEncounter", "小动物": "Pets", "御魂整理": "SoulsTidy",
    "委托": "Delegation", "悬赏封印": "WantedQuests", "章鱼": "Tako",
    "大神签到": "AutoCheckinBigGod",
    "肝帝专属": "Liver Emperor Exclusive",
    "羁绊之境": "BondlingFairyland", "觉醒": "EvoZone", "御灵": "GoryouRealm",
    "探索": "Exploration", "百鬼夜行": "Hyakkiyakou", "式神挑战": "HeroTest",
    "找勾玉": "FindJade", "记忆绘卷": "MemoryScrolls",
    "阴阳寮": "Guild",
    "结界寄养": "KekkaiUtilize", "结界突破": "KekkaiActivation", "阴界之门": "RealmRaid",
    "寮突破": "RyouToppa", "道馆": "Dokan", "集体任务": "CollectiveMissions",
    "狩猎战": "Hunt", "深渊暗影": "AbyssShadows", "寮宴会": "GuildBanquet",
    "退治": "DemonRetreat", "寮活跃监控": "GuildActivityMonitor",
    "每周任务": "Weekly Task",
    "真·八岐大蛇": "TrueOrochi", "富甲一方": "RichMan", "秘闻副本": "Secret",
    "每周琐事": "WeeklyTrifles", "神秘商店": "MysteryShop", "斗技": "Duel",
    "活动任务": "Activity Task",
    "活动式神": "ActivityShikigami", "超鬼王": "MetaDemon", "青蛙瓷器": "FrogBoss",
    "浮世行": "FloatParade", "答题": "Quiz", "猫猫商店": "KittyShop",
    "染色试炼": "DyeTrials", "武斗大会": "BudokaiTournament",
    "开发工具": "Tools",
    "图像规则": "Image Rule", "OCR 规则": "Ocr Rule", "点击规则": "Click Rule",
    "长按规则": "Long Click Rule", "滑动规则": "Swipe Rule", "列表规则": "List Rule",
}


class ConfigMenu:
    # 手动的代码配置菜单
    def __init__(self) -> None:
        self.menu = {k: list(v) for k, v in MENU_ZH.items()}

    @cached_property
    def gui_menu(self) -> str:
        """
        生成的是json字符串
        :return:
        """
        return json.dumps(self.menu, ensure_ascii=False, sort_keys=False, default=str)

    @cached_property
    def gui_menu_keymap(self) -> str:
        """中文 -> 英文配置键，QML 拿它把界面上的中文换回后台认的键。"""
        return json.dumps(KEY_MAP, ensure_ascii=False, sort_keys=False, default=str)

    @cached_property
    def gui_menu_list(self) -> dict:
        del self.menu['任务列表']
        del self.menu['开发工具']
        return self.menu


if __name__ == "__main__":
    try:
        m = ConfigMenu()
        print(m.gui_menu)
    except:
        print('weih')
