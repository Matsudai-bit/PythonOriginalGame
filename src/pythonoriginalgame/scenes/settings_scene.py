"""タイトルとポーズメニューの両方から使用する設定画面。"""

from collections.abc import Callable

import pyxel

from ..config import SCREEN_HEIGHT, SCREEN_WIDTH
from ..core.audio.audio_catalog import SeId
from ..core.audio.audio_manager import AudioManager
from ..core.draw_utils import draw_centered, draw_gauge, draw_panel
from ..core.input_manager import InputFrame
from ..core.resource_manager import ResourceManager
from ..core.resources.sprite_catalog import SpriteId
from ..core.scene import Scene
from ..core.settings.game_settings import VOLUME_STEP
from ..core.settings.settings_manager import SettingsManager


class SettingsScene(Scene):
    """表示設定・音量を編集して保存する。"""

    ROWS = ("Screen size", "Fullscreen", "Master", "BGM", "SE", "Reset settings", "Back")

    def __init__(
        self, settings: SettingsManager, audio: AudioManager, resources: ResourceManager,
        on_back: Callable[[], None],
    ) -> None:
        self._settings = settings
        self._audio = audio
        self._resources = resources
        self._on_back = on_back
        self._cursor = 0

    def update(self, input_frame: InputFrame) -> None:
        """上下で項目移動、左右で変更、決定/戻るを処理する。"""
        if input_frame.back_pressed:
            self._audio.play_se(SeId.UI_CANCEL)
            self._on_back()
            return
        move = int(input_frame.down_pressed) - int(input_frame.up_pressed)
        if move:
            self._cursor = (self._cursor + move) % len(self.ROWS)
            self._audio.play_se(SeId.UI_MOVE)
        step = int(input_frame.right_pressed) - int(input_frame.left_pressed)
        old = self._settings.settings
        if self._cursor == 0 and step:
            self._settings.change_scale(step)
        elif self._cursor == 1 and (step or input_frame.action_pressed):
            self._settings.toggle_fullscreen()
        elif 2 <= self._cursor <= 4 and step:
            category = ("master_volume", "bgm_volume", "se_volume")[self._cursor - 2]
            self._settings.change_volume(category, step * VOLUME_STEP)
        elif self._cursor == 5 and input_frame.action_pressed:
            self._settings.reset()
        elif self._cursor == 6 and input_frame.action_pressed:
            self._audio.play_se(SeId.UI_DECIDE)
            self._on_back()
            return
        if self._settings.settings != old:
            self._audio.play_se(SeId.UI_ADJUST)

    def draw(self) -> None:
        """設定値をゲージ・現在値・変更結果とともに描画する。"""
        pyxel.cls(1)
        self._resources.draw_sprite(SpriteId.OFFICE, 0, 0)
        draw_panel(12, 6, 232, 130)
        self._resources.draw_sprite(SpriteId.SETTINGS, 18, 9)
        self._resources.draw_sprite(SpriteId.AUDIO, 226, 9)
        self._resources.center_text(9, "設定", 10, fallback="SETTINGS")
        settings = self._settings.settings
        scale = settings.display.screen_scale
        values = (
            f"{scale}x ({SCREEN_WIDTH * scale}x{SCREEN_HEIGHT * scale})",
            "ON" if settings.display.fullscreen else "OFF",
            settings.audio.master_volume, settings.audio.bgm_volume, settings.audio.se_volume,
            "SPACE", "SPACE",
        )
        for i, (label, value) in enumerate(zip(self.ROWS, values)):
            y = 23 + i * 13
            selected = i == self._cursor
            if selected:
                pyxel.rect(18, y - 2, 220, 12, 5)
                pyxel.text(20, y, ">", 10)
            pyxel.text(29, y, label, 10 if selected else 7)
            if isinstance(value, int):
                draw_gauge(131, y, 78, 6, value / 100, 11 if selected else 12)
                pyxel.text(214, y, f"{value:3}%", 7)
            else:
                pyxel.text(235 - len(value) * 4, y, value, 7)
        if self._settings.save_failed:
            draw_centered(116, "SAVE FAILED - CHANGES ARE TEMPORARY", 8)
        elif self._settings.restart_required:
            draw_centered(116, "WINDOW SCALE APPLIES AFTER RESTART", 10)
        else:
            draw_centered(116, "SETTINGS SAVED AUTOMATICALLY", 6)
        draw_centered(127, "UP/DOWN SELECT  LEFT/RIGHT CHANGE  ESC BACK", 7)
