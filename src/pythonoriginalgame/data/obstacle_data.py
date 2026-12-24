"""障害物の種類・出現位置のデータ定義。"""

from dataclasses import dataclass
from enum import Enum, auto

from ..config import TimingParameters


class InputPattern(Enum):
    """タイミング入力の種類。HOLD / RAPID_PRESS は今後実装する。"""

    SINGLE_PRESS = auto()
    HOLD = auto()
    RAPID_PRESS = auto()


class ObstacleType(Enum):
    """ゲーム開発の予定や期限を表す障害物。値は仮表示用の英語名。"""

    SUPERVISOR_REVIEW = "REVIEW"
    REGULAR_MEETING = "MEETING"
    SPECIFICATION = "SPEC"
    FEEDBACK = "FEEDBACK"


@dataclass(frozen=True)
class ObstacleData:
    """障害物1個の設定。実行時の破壊状態は持たない。"""

    obstacle_type: ObstacleType
    distance: float  # 発射地点からのワールド座標
    input_pattern: InputPattern = InputPattern.SINGLE_PRESS
    # None は既存の共通値を使う。JSONでは個別の値を明示する。
    timing: TimingParameters | None = None
    boost_speed: float | None = None
    gimmick_id: str = ""  # 編集時の選択・Undo用。表示順とは独立。
