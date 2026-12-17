"""ステージデータから生成される、実行時の障害物。"""

from enum import Enum, auto

from ...data.obstacle_data import ObstacleData


class ObstacleState(Enum):
    """障害物の状態。"""

    WAITING = auto()
    DESTROYED = auto()
    MISSED = auto()


class Obstacle:
    """設定値とプレイ中の状態を分離して保持する。"""

    def __init__(self, data: ObstacleData) -> None:
        self._data = data
        self._state = ObstacleState.WAITING

    @property
    def data(self) -> ObstacleData:
        """ステージに設定された障害物データを返す。"""
        return self._data

    @property
    def state(self) -> ObstacleState:
        """現在の障害物の状態を返す。"""
        return self._state

    def resolve(self, success: bool) -> None:
        """判定結果に応じて破壊済み、または失敗済みにする。"""
        if self._state is not ObstacleState.WAITING:
            return
        self._state = ObstacleState.DESTROYED if success else ObstacleState.MISSED
