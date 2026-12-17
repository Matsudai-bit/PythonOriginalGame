"""JSON設定の読み込みと安全な書き込み。"""

from dataclasses import asdict
import json
from pathlib import Path

from .game_settings import AudioSettings, DisplaySettings, GameSettings, MAX_SCALE, MIN_SCALE


def _int_value(value: object, default: int, minimum: int, maximum: int) -> int:
    """JSONの型と数値範囲を確認し、不正な値は既定値へ戻す。"""
    if type(value) is not int or not minimum <= value <= maximum:
        return default
    return value


class SettingsRepository:
    """runtime_data/settings.json を管理する。"""

    def __init__(self, path: Path) -> None:
        self._path = path

    def load(self) -> GameSettings:
        """未作成・破損した設定は既定値で起動する。個別の項目も検証する。"""
        defaults = GameSettings()
        try:
            data = json.loads(self._path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return defaults
        if not isinstance(data, dict):
            return defaults
        display = data.get("display")
        audio = data.get("audio")
        display = display if isinstance(display, dict) else {}
        audio = audio if isinstance(audio, dict) else {}
        fullscreen = display.get("fullscreen")
        return GameSettings(
            DisplaySettings(
                _int_value(display.get("screen_scale"), defaults.display.screen_scale, MIN_SCALE, MAX_SCALE),
                fullscreen if type(fullscreen) is bool else defaults.display.fullscreen,
            ),
            AudioSettings(
                _int_value(audio.get("master_volume"), defaults.audio.master_volume, 0, 100),
                _int_value(audio.get("bgm_volume"), defaults.audio.bgm_volume, 0, 100),
                _int_value(audio.get("se_volume"), defaults.audio.se_volume, 0, 100),
            ),
        )

    def save(self, settings: GameSettings) -> None:
        """一時ファイルへ出力して置き換える。書き込み失敗は呼出側へ知らせる。"""
        self._path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self._path.with_suffix(".tmp")
        temporary.write_text(json.dumps(asdict(settings), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        temporary.replace(self._path)
