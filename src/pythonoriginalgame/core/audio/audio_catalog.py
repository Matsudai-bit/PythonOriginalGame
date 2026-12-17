"""音源の割り当て。音を差し替えるときはこのファイルを編集する。"""

from dataclasses import dataclass
from enum import Enum, auto


class BgmId(Enum):
    """BGMの識別子。"""

    TITLE = auto()
    STAGE_SELECT = auto()
    STAGE_01 = auto()
    STAGE_02 = auto()
    STAGE_03 = auto()
    RESULT = auto()
    GAME_CLEAR = auto()
    GAME_OVER = auto()


class SeId(Enum):
    """SEの識別子。"""

    UI_MOVE = auto()
    UI_DECIDE = auto()
    UI_CANCEL = auto()
    UI_ADJUST = auto()
    LAUNCH = auto()
    ACCELERATION = auto()
    TIMING_START = auto()
    TIMING_SUCCESS = auto()
    TIMING_FAILURE = auto()
    OBSTACLE_BREAK = auto()
    GAME_CLEAR = auto()
    GAME_OVER = auto()
    SCORE_COUNT = auto()
    COUNTDOWN = auto()


@dataclass(frozen=True)
class BgmDefinition:
    """Musicバンクの番号とループ設定。"""

    music_index: int
    loop: bool = True


@dataclass(frozen=True)
class SeDefinition:
    """Soundバンクの番号と再生優先度。"""

    sound_index: int
    priority: int = 0


BGM_DEFINITIONS = {
    BgmId.TITLE: BgmDefinition(0),
    BgmId.STAGE_SELECT: BgmDefinition(1),
    BgmId.STAGE_01: BgmDefinition(2),
    BgmId.STAGE_02: BgmDefinition(3),
    BgmId.STAGE_03: BgmDefinition(4),
    BgmId.RESULT: BgmDefinition(5),
    BgmId.GAME_CLEAR: BgmDefinition(6, False),
    BgmId.GAME_OVER: BgmDefinition(7, False),
}

STAGE_BGM = {1: BgmId.STAGE_01, 2: BgmId.STAGE_02, 3: BgmId.STAGE_03}

SE_DEFINITIONS = {
    SeId.UI_MOVE: SeDefinition(32, 1),
    SeId.UI_DECIDE: SeDefinition(33, 3),
    SeId.UI_CANCEL: SeDefinition(34, 3),
    SeId.UI_ADJUST: SeDefinition(35, 2),
    SeId.LAUNCH: SeDefinition(36, 8),
    SeId.ACCELERATION: SeDefinition(37, 6),
    SeId.TIMING_START: SeDefinition(38, 4),
    SeId.TIMING_SUCCESS: SeDefinition(39, 7),
    SeId.TIMING_FAILURE: SeDefinition(40, 9),
    SeId.OBSTACLE_BREAK: SeDefinition(41, 10),
    SeId.GAME_CLEAR: SeDefinition(42, 12),
    SeId.GAME_OVER: SeDefinition(43, 12),
    SeId.SCORE_COUNT: SeDefinition(44, 2),
    SeId.COUNTDOWN: SeDefinition(45, 4),
}
