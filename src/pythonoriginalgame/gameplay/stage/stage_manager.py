"""ステージ設定とゴール判定の管理。"""

from ...config import TimingParameters
from ...data.stage_data import StageData
from ..timing.timing_pattern import create_pattern


class StageManager:
    """プレイ可能なステージを検証し、ゴール到達を判定する。"""

    def __init__(self, data: StageData, timing: TimingParameters) -> None:
        if not data.playable or data.goal_distance <= 0:
            raise ValueError("This stage cannot be played")
        last_distance = 0.0
        for obstacle in sorted(data.obstacles, key=lambda item: item.distance):
            if not 0 < obstacle.distance < data.goal_distance:
                raise ValueError("Obstacle must be between launch and goal")
            # この基盤は1度に1つの入力受付を行う。
            if obstacle.distance - last_distance < timing.approach_distance:
                raise ValueError("Obstacle timing windows must not overlap")
            # 未実装パターンをステージ開始時に検出する。
            # 追加時にこのクラスを編集せず、パターン生成関数だけ拡張すればよい。
            create_pattern(obstacle.input_pattern)
            last_distance = obstacle.distance
        self._data = data

    @property
    def data(self) -> StageData:
        """現在のステージ設定。"""
        return self._data

    def is_goal(self, distance: float) -> bool:
        """True: ゴール到達済み。False: まだ到達していない。"""
        return distance >= self._data.goal_distance
