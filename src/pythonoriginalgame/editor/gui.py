"""エディタ専用の小さなGUI部品。Pyxel上でヒット領域と描画を共用する。"""

from collections.abc import Callable
from dataclasses import dataclass

import pyxel


@dataclass(frozen=True)
class Rect:
    """論理画面の矩形。マウス判定にも同じ寸法を使用する。"""

    x: int
    y: int
    w: int
    h: int

    def contains(self, x: int, y: int) -> bool:
        """座標が矩形内部ならTrue。右端・下端は含めない。"""
        return self.x <= x < self.x + self.w and self.y <= y < self.y + self.h


@dataclass(frozen=True)
class Button:
    """クリック領域、ラベル、処理を持つ再利用可能なGUIボタン。"""

    rect: Rect
    label: str
    action: Callable[[], None]
    active: bool = False
    enabled: bool = True
    accent: bool = False
    font: pyxel.Font | None = None

    def draw(self, mouse_x: int, mouse_y: int) -> None:
        """ホバーと選択状態を色分けしてボタンを描く。"""
        r = self.rect
        hover = self.enabled and r.contains(mouse_x, mouse_y)
        background = 5 if self.active else 1
        if self.accent:
            background = 3 if self.enabled else 1
        if hover:
            background = 13
        pyxel.rect(r.x, r.y, r.w, r.h, background)
        pyxel.rectb(r.x, r.y, r.w, r.h, 10 if self.active else 12 if hover else 5)
        label = self.label[:max(1, (r.w - 4) // 4)]
        color = 10 if self.active else 7 if self.enabled else 5
        if self.font is not None and not self.label.isascii():
            label = self.label
            while label and self.font.text_width(label) > r.w - 4:
                label = label[:-1]
            pyxel.text(r.x + (r.w - self.font.text_width(label)) // 2, r.y + 3, label, color, self.font)
        else:
            pyxel.text(r.x + (r.w - len(label) * 4) // 2, r.y + (r.h - 5) // 2, label, color)


def panel(rect: Rect, title: str, color: int = 1) -> None:
    """ツール領域を同じスタイルで区切り、見出しを描画する。"""
    pyxel.rect(rect.x, rect.y, rect.w, rect.h, color)
    pyxel.rectb(rect.x, rect.y, rect.w, rect.h, 5)
    pyxel.rect(rect.x + 1, rect.y + 1, rect.w - 2, 12, 0)
    pyxel.text(rect.x + 5, rect.y + 4, title, 6)


def short(text: str, count: int) -> str:
    """長いラベルを領域内へ収める。"""
    return text if len(text) <= count else text[:max(0, count - 3)] + "..."
