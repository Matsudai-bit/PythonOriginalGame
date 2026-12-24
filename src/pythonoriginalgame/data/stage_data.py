"""JSONから読み込む不変のステージ定義。実行時の状態は含めない。"""

from dataclasses import dataclass, field

from ..config import FlightParameters
from .obstacle_data import ObstacleData


@dataclass(frozen=True)
class StageData:
    """ステージ全体の設定。

    Attributes:
        stage_id: ランキングとJSONを識別する正のID。
        name: 表示名。
        goal_distance: 発射地点からのゴール距離。
        obstacles: 個々のギミックの不変データ。
        playable: 本編で開始可能か。
        flight: ステージ固有の飛行パラメータ。
        bgm: BgmIdの名前。空文字はステージ既定曲。
    """

    stage_id: int
    name: str
    goal_distance: float
    obstacles: tuple[ObstacleData, ...] = ()
    playable: bool = True
    flight: FlightParameters = field(default_factory=FlightParameters)
    bgm: str = ""
