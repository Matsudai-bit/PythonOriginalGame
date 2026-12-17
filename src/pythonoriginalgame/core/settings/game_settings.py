"""変更可能なプレイヤー設定と既定値。"""

from dataclasses import dataclass, field

MIN_SCALE = 1
MAX_SCALE = 5
MIN_VOLUME = 0
MAX_VOLUME = 100
VOLUME_STEP = 10


@dataclass(frozen=True)
class DisplaySettings:
    """内部解像度と独立したウィンドウの設定。"""

    screen_scale: int = 3
    fullscreen: bool = False


@dataclass(frozen=True)
class AudioSettings:
    """各音量のパーセンテージ。"""

    master_volume: int = 80
    bgm_volume: int = 80
    se_volume: int = 100


@dataclass(frozen=True)
class GameSettings:
    """読み取り専用の設定スナップショット。"""

    display: DisplaySettings = field(default_factory=DisplaySettings)
    audio: AudioSettings = field(default_factory=AudioSettings)
