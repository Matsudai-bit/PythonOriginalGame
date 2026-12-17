"""ステージの設定値と検証用ステージを定義する。"""

from dataclasses import dataclass

from .obstacle_data import ObstacleData, ObstacleType


@dataclass(frozen=True)
class StageData:
    """ステージ名、ゴール距離、障害物配置を保持する読み取り専用データ。"""

    stage_id: int
    name: str
    goal_distance: float
    obstacles: tuple[ObstacleData, ...] = ()
    playable: bool = True


# Stage 1 は操作とバランスを検証するための仮ステージ。
# 障害物は距離の昇順。判定受付範囲が重ならないように配置している。
STAGES = (
    StageData(
        stage_id=1,
        name="Development",
        goal_distance=720.0,
        obstacles=(
            ObstacleData(ObstacleType.SUPERVISOR_REVIEW, 130.0),
            ObstacleData(ObstacleType.REGULAR_MEETING, 270.0),
            ObstacleData(ObstacleType.SPECIFICATION, 420.0),
            ObstacleData(ObstacleType.FEEDBACK, 570.0),
        ),
    ),
    StageData(2, "Stage 2", 0.0, playable=False),
    StageData(3, "Stage 3", 0.0, playable=False),
)
