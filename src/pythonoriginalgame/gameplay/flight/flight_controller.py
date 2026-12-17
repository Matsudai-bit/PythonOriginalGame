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

    def launch(self) -> None:
        """飛行距離をリセットし、指定の初速で発射する。"""
        self._distance = 0.0
        self._speed = self._parameters.initial_speed

    def update(self, delta_time: float) -> None:
        """減速しながら、経過時間に応じて飛行距離を更新する。"""
        if delta_time < 0:
            raise ValueError("delta_time must be non-negative")

        # 速度は距離/秒なので、フレーム時間を掛けて移動距離に変換。
        self._speed = max(0.0, self._speed - self._parameters.deceleration * delta_time)
        self._distance += self._speed * delta_time

    def boost(self) -> None:
        """障害物破壊により加速する。最大速度を超えない。"""
        self._speed = min(
            self._parameters.maximum_speed,
            self._speed + self._parameters.boost_speed,
        )
