"""Pyxelネイティブウィンドウの設定を扱う。"""

import pyxel

from .game_settings import DisplaySettings


class DisplayManager:
    """ウィンドウ倍率は起動時、フルスクリーンは実行中にも反映する。"""

    def __init__(self, initial: DisplaySettings) -> None:
        self._startup_scale = initial.screen_scale
        self._fullscreen = False

    @property
    def startup_scale(self) -> int:
        """現在のゲーム起動時に適用したウィンドウ倍率。"""
        return self._startup_scale

    def apply(self, settings: DisplaySettings) -> None:
        """フルスクリーンのみ即時反映する。倍率は次回のinitで使用する。"""
        if settings.fullscreen != self._fullscreen:
            pyxel.fullscreen(settings.fullscreen)
            self._fullscreen = settings.fullscreen
