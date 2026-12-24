"""ステージ設定とゴール判定の管理。"""

from ...config import FlightParameters, TimingParameters
from ...data.stage_data import StageData
from ...data.stage_validation import validate_stage


class StageManager:
    """プレイ可能なステージを検証し、ゴール到達を判定する。"""

    def __init__(self, data: StageData, timing: TimingParameters,
                 flight: FlightParameters | None = None) -> None:
        """ステージを検証し、プレイ不可なら例外を送出する。"""
        if not data.playable:
            raise ValueError("This stage cannot be played")

        errors = validate_stage(data, timing, flight)
        if errors:
            raise ValueError(errors[0].message)

        self._data = data

    @property
    def data(self) -> StageData:
        """現在のステージ設定。"""
        return self._data

    def is_goal(self, distance: float) -> bool:
        """True: ゴール到達済み。False: まだ到達していない。"""
        return distance >= self._data.goal_distance
