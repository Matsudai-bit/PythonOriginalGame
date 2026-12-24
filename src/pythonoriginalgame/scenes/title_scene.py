"""タイトル画面。ゲーム開始・設定・終了を選択する。"""

from collections.abc import Callable

import pyxel

from ..core.audio.audio_catalog import BgmId, SeId
from ..core.audio.audio_manager import AudioManager
from ..core.draw_utils import draw_button, draw_centered, draw_panel
from ..core.input_manager import InputFrame
from ..core.resource_manager import ResourceManager
from ..core.resources.sprite_catalog import SpriteId
from ..core.scene import Scene


class TitleScene(Scene):
    """タイトルメニュー。"""

    def __init__(self, on_start: Callable[[], None], on_settings: Callable[[], None],
                 audio: AudioManager, resources: ResourceManager,
                 on_editor: Callable[[], None]) -> None:
        self._actions = (on_start, on_settings, on_editor, pyxel.quit)
        self._audio = audio
        self._resources = resources
        self._cursor = 0

    def on_enter(self) -> None:
        """タイトルBGMを再生する。"""
        self._audio.play_bgm(BgmId.TITLE)

    def update(self, input_frame: InputFrame) -> None:
        """上下キーで選択しSpaceで決定する。"""
        move = int(input_frame.down_pressed) - int(input_frame.up_pressed)
        if move:
            self._cursor = (self._cursor + move) % len(self._actions)
            self._audio.play_se(SeId.UI_MOVE)
        if input_frame.action_pressed:
            self._audio.play_se(SeId.UI_DECIDE)
            self._actions[self._cursor]()

    def draw(self) -> None:
        """オフィス背景、ロゴ、タイトルメニューを描画する。"""
        pyxel.cls(1)
        self._resources.draw_sprite(SpriteId.OFFICE, 0, 0)
        draw_panel(44, 9, 168, 47)
        self._resources.draw_sprite(SpriteId.LOGO, 57, 13)
        self._resources.center_text(40, "納期を吹き飛ばせ！", 10, fallback="SEND DEADLINE FLYING!")
        for index, label in enumerate(("START", "SETTINGS", "STAGE EDITOR", "EXIT")):
            draw_button(self._resources, 78, 58 + index * 17, label, self._cursor == index)
        self._resources.draw_sprite(SpriteId.DEADLINE, 32, 69)
        self._resources.draw_sprite(SpriteId.KEY_ARROW, 49, 126)
        self._resources.draw_sprite(SpriteId.KEY_SPACE, 164, 126)
        pyxel.text(68, 129, "SELECT", 7)
        pyxel.text(197, 129, "OK", 7)
