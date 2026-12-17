"""障害物の生成、判定対象の取得、破壊数の管理を担当する。"""

from ...data.obstacle_data import ObstacleData
from .obstacle import Obstacle, ObstacleState


class ObstacleManager:
    """1プレイ分の障害物を距離の昇順で管理する。"""

    def __init__(self, data: tuple[ObstacleData, ...]) -> None:
        self._obstacles = [Obstacle(item) for item in sorted(data, key=lambda item: item.distance)]
        self._index = 0  # 次に判定する障害物のインデックス
        self._destroyed_count = 0

    @property
    def obstacles(self) -> tuple[Obstacle, ...]:
        """描画で参照するための障害物一覧を返す。"""
        return tuple(self._obstacles)

    @property
    def destroyed_count(self) -> int:
        """破壊に成功した障害物の数を返す。"""
        return self._destroyed_count

    @property
    def current(self) -> Obstacle | None:
        """次の判定対象。すべて処理済みなら None。"""
        if self._index >= len(self._obstacles):
            return None
        return self._obstacles[self._index]

    def resolve_current(self, success: bool) -> None:
        """現在の障害物を確定させ、次の障害物へ進む。"""
        obstacle = self.current
        if obstacle is None:
            return

        obstacle.resolve(success)
        if obstacle.state is ObstacleState.DESTROYED:
            self._destroyed_count += 1
        self._index += 1
