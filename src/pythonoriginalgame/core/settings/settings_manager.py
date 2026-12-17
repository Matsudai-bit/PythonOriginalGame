"""設定データの参照・更新と保存、実行中の反映を統括する。"""

from dataclasses import replace

from ..audio.audio_manager import AudioManager
from .display_manager import DisplayManager
from .game_settings import GameSettings, MAX_SCALE, MIN_SCALE
from .settings_repository import SettingsRepository


class SettingsManager:
    """設定を変更する唯一の窓口。JSON/音量/表示を一貫して更新する。"""

    def __init__(self, repository: SettingsRepository, audio: AudioManager) -> None:
        self._repository = repository
        self._audio = audio
        self._settings = repository.load()
        self._display = DisplayManager(self._settings.display)
        self._save_failed = False

    @property
    def settings(self) -> GameSettings:
        """現在選択されている設定。"""
        return self._settings

    @property
    def restart_required(self) -> bool:
        """True: 保存された倍率と起動時倍率が異なる。"""
        return self._settings.display.screen_scale != self._display.startup_scale

    @property
    def save_failed(self) -> bool:
        """True: 設定のJSONへの保存に失敗した。"""
        return self._save_failed

    def apply(self) -> None:
        """Pyxel初期化後に音量とフルスクリーンを反映する。"""
        audio = self._settings.audio
        self._audio.set_volumes(audio.master_volume, audio.bgm_volume, audio.se_volume)
        self._display.apply(self._settings.display)

    def _commit(self, settings: GameSettings) -> None:
        """新しい設定を保存し即時反映可能なものを変更する。"""
        if settings == self._settings and not self._save_failed:
            return
        self._settings = settings
        self.apply()
        try:
            self._repository.save(settings)
            self._save_failed = False
        except OSError:
            # 読み取り専用ディレクトリ等でもゲームを停止させない。
            self._save_failed = True

    def change_scale(self, delta: int) -> None:
        """ウィンドウ倍率を1〜5倍の範囲で増減する。"""
        current = self._settings.display
        scale = max(MIN_SCALE, min(MAX_SCALE, current.screen_scale + delta))
        self._commit(replace(self._settings, display=replace(current, screen_scale=scale)))

    def toggle_fullscreen(self) -> None:
        """フルスクリーンのON/OFFを切り替える。"""
        current = self._settings.display
        self._commit(replace(self._settings, display=replace(current, fullscreen=not current.fullscreen)))

    def change_volume(self, category: str, delta: int) -> None:
        """指定カテゴリの音量を0〜100%の範囲で増減する。"""
        if category not in ("master_volume", "bgm_volume", "se_volume"):
            raise ValueError(f"Unknown volume category: {category}")
        current = self._settings.audio
        value = max(0, min(100, getattr(current, category) + delta))
        self._commit(replace(self._settings, audio=replace(current, **{category: value})))

    def reset(self) -> None:
        """設定をデフォルトへ戻し、JSONも更新する。"""
        self._commit(GameSettings())
