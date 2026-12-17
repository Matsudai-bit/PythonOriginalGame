"""飛行距離を企画書の延長日数へ変換する。"""


class ScoreManager:
    """スコア換算処理を飛行と描画から独立させる。"""

    def __init__(self, distance_per_day: float) -> None:
        if distance_per_day <= 0:
            raise ValueError("distance_per_day must be positive")
        self._distance_per_day = distance_per_day

    def calculate(self, distance: float) -> int:
        """飛行距離から整数の日数を算出する（小数点以下切り捨て）。"""
        return int(max(0.0, distance) / self._distance_per_day)
