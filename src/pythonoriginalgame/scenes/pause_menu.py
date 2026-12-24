"""プレイ中のポーズメニュー。GameSessionの所有者はGameSceneのまま。"""

from collections.abc import Callable

from ..core.audio.audio_catalog import SeId
from ..core.audio.audio_manager import AudioManager
import pyxel

from ..core.draw_utils import draw_button, draw_panel
from ..core.input_manager import InputFrame
from ..core.resource_manager import ResourceManager
from ..core.resources.sprite_catalog import SpriteId


class PauseMenu:
    """再開・設定・ステージセレクトへの復帰を選択する。"""

    def __init__(self, audio: AudioManager, resources: ResourceManager,
                 on_resume: Callable[[], None], on_settings: Callable[[], None],
                 on_exit: Callable[[], None], *, exit_label: str = "STAGE SELECT") -> None:
        self._audio = audio
        self._resources = resources
        self._actions = (on_resume, on_settings, on_exit)
        self._exit_label = exit_label
        self._cursor = 0

    def update(self, frame: InputFrame) -> None:
        """ポーズ中の入力。Escは即座にゲームへ戻る。"""
        if frame.back_pressed:
            self._audio.play_se(SeId.UI_CANCEL)
            self._actions[0]()
            return
        move = int(frame.down_pressed) - int(frame.up_pressed)
        if move:
            self._cursor = (self._cursor + move) % len(self._actions)
            self._audio.play_se(SeId.UI_MOVE)
        if frame.action_pressed:
            self._audio.play_se(SeId.UI_DECIDE)
            self._actions[self._cursor]()

    def draw(self) -> None:
        """インゲーム画面の上にポーズパネルを表示する。"""
        draw_panel(64, 25, 128, 94)
        self._resources.center_text(32, "一時停止", 10, fallback="PAUSED")
        for index, label in enumerate(("RESUME", "SETTINGS", self._exit_label)):
            draw_button(self._resources, 78, 48 + index * 20, label, index == self._cursor)
        self._resources.draw_sprite(SpriteId.KEY_ESC, 96, 106)
        pyxel.text(120, 110, "RESUME", 6)
