"""Pyxelの仮描画で共通利用する小さな関数。"""

import pyxel

from ..config import SCREEN_WIDTH

# Pyxelの組み込みフォントは1文字の表示幅が4ピクセル。
CHAR_WIDTH = 4


def draw_centered(y: int, text: str, color: int) -> None:
    """ASCIIテキストを画面の中央に描画する。"""
    x = (SCREEN_WIDTH - len(text) * CHAR_WIDTH) // 2
    pyxel.text(x, y, text, color)
