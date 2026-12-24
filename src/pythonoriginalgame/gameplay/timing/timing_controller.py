"""障害物への接近に応じて判定円と入力受付を制御する。"""

from ...config import DEFAULT_HOLD_SECONDS, DEFAULT_RAPID_COUNT, DELTA_TIME, TimingParameters
from ...core.input_manager import InputFrame
from ...data.obstacle_data import InputPattern
from .timing_pattern import TimingPattern, TimingProgress, TimingResult, create_pattern, is_in_target


class TimingController:
    """障害物1個につき1回の入力判定を扱う。"""

    def __init__(self, parameters: TimingParameters) -> None:
        self._parameters = parameters
        self._pattern: TimingPattern | None = None
        self._input_pattern: InputPattern | None = None
        self._radius = parameters.max_radius

    @property
    def active(self) -> bool:
        """True: 入力受付中。False: 次の障害物を待つ。"""
        return self._pattern is not None

    @property
    def radius(self) -> float:
        """現在の判定円の半径を返す。"""
        return self._radius

    @property
    def parameters(self) -> TimingParameters:
        """描画などから判定パラメータを参照する。"""
        return self._parameters

    @property
    def input_pattern(self) -> InputPattern | None:
        """受付中の入力方式を返す。受付外ならNone。"""
        return self._input_pattern if self.active else None

    @property
    def progress(self) -> TimingProgress:
        """保持秒数・連打回数等を表示・テスト用に返す。"""
        return self._pattern.progress if self._pattern is not None else TimingProgress()

    @property
    def in_target(self) -> bool:
        """現在半径が許容範囲内かを返す。"""
        return self.active and is_in_target(self._radius, self._parameters)

    def begin(self, pattern: InputPattern, parameters: TimingParameters | None = None,
              *, hold_seconds: float = DEFAULT_HOLD_SECONDS, rapid_count: int = DEFAULT_RAPID_COUNT) -> None:
        """新しい障害物の入力方式と判定設定を適用する。"""
        if parameters is not None:
            self._parameters = parameters

        self._radius = self._parameters.max_radius
        self._input_pattern = pattern
        self._pattern = create_pattern(pattern, hold_seconds=hold_seconds, rapid_count=rapid_count)

    def update_radius(self, remaining_distance: float) -> None:
        """障害物への残り距離から円の半径を線形補間する。"""
        # 近づくほど比率が 1 から 0 に近づき、円が小さくなる。
        ratio = max(0.0, min(1.0, remaining_distance / self._parameters.approach_distance))
        self._radius = self._parameters.min_radius + (
            self._parameters.max_radius - self._parameters.min_radius
        ) * ratio

    def evaluate(self, input_frame: InputFrame, remaining_distance: float,
                 delta_time: float = DELTA_TIME) -> TimingResult:
        """入力受付を進め、通過時には入力なしでも失敗にする。"""
        if self._pattern is None:
            return TimingResult.PENDING
        self.update_radius(remaining_distance)

        if remaining_distance <= 0:
            result = TimingResult.FAILURE
        else:
            result = self._pattern.evaluate(input_frame, self._radius, self._parameters, delta_time)

        if result is not TimingResult.PENDING:
            self._pattern = None  # 1個の障害物に2度成功することを防ぐ。
        return result
