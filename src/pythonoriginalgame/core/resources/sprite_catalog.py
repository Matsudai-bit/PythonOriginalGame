"""ゲーム内で使用する画像バンクと矩形領域を定義する。"""

from dataclasses import dataclass
from enum import Enum, auto


class SpriteId(Enum):
    """ゲーム内の素材識別子。画像上の座標とは独立させる。"""

    DEADLINE = auto()
    DEADLINE_FLARE = auto()
    REVIEW = auto()
    MEETING = auto()
    SPECIFICATION = auto()
    FEEDBACK = auto()
    STAGE_1 = auto()
    STAGE_2 = auto()
    STAGE_3 = auto()
    KEY_SPACE = auto()
    KEY_ARROW = auto()
    KEY_ESC = auto()
    AUDIO = auto()
    SETTINGS = auto()
    CHECK = auto()
    MISS = auto()
    BUTTON = auto()
    BUTTON_SELECTED = auto()
    PARTICLE = auto()
    TRAIL = auto()
    LOGO = auto()
    CLOUDS = auto()
    DISTANT_CITY = auto()
    NEAR_CITY = auto()
    OFFICE = auto()


@dataclass(frozen=True)
class SpriteDefinition:
    """bltで参照する画像バンク内のピクセル領域。"""

    bank: int
    u: int
    v: int
    width: int
    height: int
    colkey: int | None = 0


# 画像バンク0: スプライト/UI、1: 横ループ背景、2: タイトル背景。
SPRITES = {
    SpriteId.DEADLINE: SpriteDefinition(0, 0, 0, 36, 22),
    SpriteId.DEADLINE_FLARE: SpriteDefinition(0, 36, 0, 36, 22),
    SpriteId.REVIEW: SpriteDefinition(0, 0, 24, 24, 30),
    SpriteId.MEETING: SpriteDefinition(0, 24, 24, 24, 30),
    SpriteId.SPECIFICATION: SpriteDefinition(0, 48, 24, 24, 30),
    SpriteId.FEEDBACK: SpriteDefinition(0, 72, 24, 24, 30),
    SpriteId.STAGE_1: SpriteDefinition(0, 0, 56, 24, 20),
    SpriteId.STAGE_2: SpriteDefinition(0, 24, 56, 24, 20),
    SpriteId.STAGE_3: SpriteDefinition(0, 48, 56, 24, 20),
    SpriteId.KEY_SPACE: SpriteDefinition(0, 0, 80, 30, 12),
    SpriteId.KEY_ARROW: SpriteDefinition(0, 32, 80, 16, 12),
    SpriteId.KEY_ESC: SpriteDefinition(0, 50, 80, 20, 12),
    SpriteId.AUDIO: SpriteDefinition(0, 72, 80, 12, 12),
    SpriteId.SETTINGS: SpriteDefinition(0, 86, 80, 12, 12),
    SpriteId.CHECK: SpriteDefinition(0, 100, 80, 12, 12),
    SpriteId.MISS: SpriteDefinition(0, 114, 80, 12, 12),
    SpriteId.BUTTON: SpriteDefinition(0, 0, 96, 100, 16, None),
    SpriteId.BUTTON_SELECTED: SpriteDefinition(0, 100, 96, 100, 16, None),
    SpriteId.PARTICLE: SpriteDefinition(0, 0, 114, 6, 6),
    SpriteId.TRAIL: SpriteDefinition(0, 8, 114, 16, 8),
    SpriteId.LOGO: SpriteDefinition(0, 0, 128, 144, 26),
    SpriteId.CLOUDS: SpriteDefinition(1, 0, 0, 256, 32),
    SpriteId.DISTANT_CITY: SpriteDefinition(1, 0, 32, 256, 48),
    SpriteId.NEAR_CITY: SpriteDefinition(1, 0, 80, 256, 48),
    SpriteId.OFFICE: SpriteDefinition(2, 0, 0, 256, 144, None),
}
