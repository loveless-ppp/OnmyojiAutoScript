# This Python file uses the following encoding: utf-8
# @author runhey
# github https://github.com/runhey
from module.atom.image import RuleImage
from module.logger import logger

from tasks.base_task import BaseTask
from tasks.GameUi.game_ui import GameUi
from tasks.GameUi.page import page_main
from tasks.Component.RightActivity.assets import RightActivityAssets


class RightActivity(GameUi, RightActivityAssets):
    def enter(self, target: RuleImage):
        self.goto_page(page_main)

        # [中文补丁 2026-11-16] 原来无条件先点 I_TOGGLE_BUTTON 再点目标。
        # 这个「展开/收起」模板是按标准版做的，在 MuMu 专版客户端上匹配到了
        # 一个带倒计时的活动图标（位置 1193,527），点 4 次没反应，
        # 直接 GameTooManyClickError 把任务打挂。
        # 实测右侧活动栏本来就是展开的，目标图标直接可见 —— 先试直接点，
        # 只有目标确实不在画面上时才去点那个开关。
        if not self.appear(target):
            logger.info('Target not visible, try expand right activity bar')
            self.ui_click(self.I_TOGGLE_BUTTON, target, interval=2)
        self.ui_click_until_disappear(target, interval=3)

    def right_open(self):
        self.ui_click(self.I_RA_CLOSE, self.I_RA_OPEN, interval=2)

    def right_close(self):
        self.ui_click(self.I_RA_OPEN, self.I_RA_CLOSE, interval=2)

