"""納期の速度と飛行距離だけを管理する。"""

from ...config import FlightParameters


class FlightController:
    """描画・入力・障害物に依存しない1次元飛行モデル。"""

    def __init__(self, parameters: FlightParameters) -> None:
        self._parameters = parameters
        self._speed = 0.0  # 現在の速度（距離/秒）
        self._distance = 0.0  # 発射地点からの距離

    @property
    def speed(self) -> float:
        """現在の飛行速度を返す。"""
        return self._speed

    @property
    def distance(self) -> float:
        """累積飛行距離を返す。"""
        return self._distance

    @property
    def stopped(self) -> bool:
        """True: 終了速度未満。False: 飛行可能。"""
        return self._speed < self._parameters.minimum_speed

    @property
    def parameters(self) -> FlightParameters:
        """現在の飛行設定を返す。描画のゲージ計算と共有する。"""
        return self._parameters

    def launch(self, distance: float = 0.0, speed: float | None = None) -> None:
        """通常は0地点から発射。エディタの単体テスト時は開始地点と初速を指定する。"""
        self._distance = distance
        self._speed = self._parameters.initial_speed if speed is None else speed

    def update(self, delta_time: float) -> None:
        """減速しながら、経過時間に応じて飛行距離を更新する。"""
        if delta_time < 0:
            raise ValueError("delta_time must be non-negative")

        # 速度は距離/秒なので、フレーム時間を掛けて移動距離に変換。
        self._speed = max(0.0, self._speed - self._parameters.deceleration * delta_time)
        self._distance += self._speed * delta_time

    def boost(self, amount: float | None = None) -> None:
        """個別の加速量を適用する。Noneなら共通値。最大速度は超えない。"""
        self._speed = min(
            self._parameters.maximum_speed,
            self._speed + (self._parameters.boost_speed if amount is None else amount),
        )

    def penalize(self, amount: float) -> None:
        """失敗時の速度減少量を一度だけ引く。速度は0未満にしない。"""
        self._speed = max(0.0, self._speed - max(0.0, amount))

    @property
    def health_ratio(self) -> float:
        """終了速度を0、最大速度を1として体力ゲージの割合を返す。"""
        minimum = self._parameters.minimum_speed
        width = self._parameters.maximum_speed - minimum
        if width <= 0:
            return 0.0
        return max(0.0, min(1.0, (self._speed - minimum) / width))
