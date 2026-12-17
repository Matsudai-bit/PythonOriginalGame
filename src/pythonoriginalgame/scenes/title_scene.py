"""タイトル画面。"""

from collections.abc import Callable

import pyxel

from ..core.draw_utils import draw_centered
from ..core.input_manager import InputFrame
from ..core.scene import Scene


class TitleScene(Scene):
    """ゲーム名を表示し、Space押下でステージ選択を開始する。"""

    def __init__(self, on_start: Callable[[], None]) -> None:
        self._on_start = on_start  # App が提供する遷移命令

    def update(self, input_frame: InputFrame) -> None:
        """Spaceを押した瞬間のみ次の画面を予約する。"""
        if input_frame.action_pressed:
            self._on_start()

    def draw(self) -> None:
        """仮のタイトル・操作説明を描画する。"""
        pyxel.cls(1)
        pyxel.rect(18, 32, 220, 50, 5)
        pyxel.rectb(18, 32, 220, 50, 12)
        draw_centered(42, "NOKI EXTENDER", 7)
        draw_centered(61, "SEND YOUR DEADLINE FLYING!", 10)
        draw_centered(96, "SPACE: START", 7)
        draw_centered(114, "Q: QUIT", 6)
