"""ゲーム全体で使うパネル、ゲージ、テキスト描画。"""

import pyxel

from ..config import SCREEN_WIDTH
from .resource_manager import ResourceManager
from .resources.sprite_catalog import SpriteId

CHAR_WIDTH = 4


def draw_centered(y: int, text: str, color: int) -> None:
    """組み込みASCIIフォントで画面中央に描画する。"""
    x = (SCREEN_WIDTH - len(text) * CHAR_WIDTH) // 2
    pyxel.text(x, y, text, color)


def draw_panel(x: int, y: int, width: int, height: int, color: int = 1) -> None:
    """影・枠・上辺のハイライトを持つ共通UIパネル。"""
    pyxel.rect(x + 2, y + 2, width, height, 0)
    pyxel.rect(x, y, width, height, color)
    pyxel.rectb(x, y, width, height, 5)
    pyxel.line(x + 1, y + 1, x + width - 2, y + 1, 6)


def draw_button(resources: ResourceManager, x: int, y: int, label: str, selected: bool) -> None:
    """通常/選択状態のボタン素材を描画し、ラベルを重ねる。"""
    resources.draw_sprite(SpriteId.BUTTON_SELECTED if selected else SpriteId.BUTTON, x, y)
    pyxel.text(x + (100 - len(label) * CHAR_WIDTH) // 2, y + 5, label, 10 if selected else 7)
    if selected:
        # 選択中だけ光点を動かし、現在フォーカスしている操作を分かりやすくする。
        offset = (pyxel.frame_count // 3) % 3
        pyxel.tri(x + 5 + offset, y + 4, x + 5 + offset, y + 10, x + 10 + offset, y + 7, 10)


def draw_gauge(x: int, y: int, width: int, height: int, ratio: float, color: int) -> None:
    """値を0〜1へクランプし、残量ゲージを描画する。"""
    ratio = max(0.0, min(1.0, ratio))
    pyxel.rect(x, y, width, height, 0)
    filled = int((width - 2) * ratio)
    if filled > 0:
        pyxel.rect(x + 1, y + 1, filled, height - 2, color)
    pyxel.rectb(x, y, width, height, 5)
