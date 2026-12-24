"""入力方式を独立したクラスで実装する。表示やPyxelには依存しない。"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum, auto

from ...config import DEFAULT_HOLD_SECONDS, DEFAULT_RAPID_COUNT, DELTA_TIME, TimingParameters
from ...core.input_manager import InputFrame
from ...data.obstacle_data import InputPattern


class TimingResult(Enum):
    """タイミング入力の結果。"""

    PENDING = auto()
    SUCCESS = auto()
    FAILURE = auto()


@dataclass(frozen=True)
class TimingProgress:
    """描画と自動テストに渡す、読み取り専用の入力進捗データ。"""

    started: bool = False
    held_seconds: float = 0.0
    required_seconds: float = 0.0
    press_count: int = 0
    required_count: int = 0

    @property
    def ratio(self) -> float:
        """必要時間/必要回数に対する達成率（0〜1）を返す。"""
        if self.required_count > 0:
            return min(1.0, self.press_count / self.required_count)
        if self.required_seconds > 0:
            return min(1.0, self.held_seconds / self.required_seconds)
        return 0.0


def is_in_target(radius: float, parameters: TimingParameters) -> bool:
    """現在半径が目標半径から許容誤差以内かを返す。"""
    return abs(radius - parameters.target_radius) <= parameters.tolerance


class TimingPattern(ABC):
    """入力方式ごとに判定処理を切り替えるための共通インターフェース。"""

    @property
    def progress(self) -> TimingProgress:
        """状態を持たない単押しでは空の進捗を返す。"""
        return TimingProgress()

    @abstractmethod
    def evaluate(self, input_frame: InputFrame, radius: float,
                 parameters: TimingParameters, delta_time: float = DELTA_TIME) -> TimingResult:
        """1フレームの入力・判定半径・設定・経過秒を受け取り判定結果を返す。"""


class SinglePressPattern(TimingPattern):
    """目標円に合わせてSpaceを1回押す。"""

    def evaluate(self, input_frame: InputFrame, radius: float,
                 parameters: TimingParameters, delta_time: float = DELTA_TIME) -> TimingResult:
        """押下した瞬間のみ成功/失敗を返す。押していない間はPENDING。"""
        if not input_frame.action_pressed:
            return TimingResult.PENDING
        return TimingResult.SUCCESS if is_in_target(radius, parameters) else TimingResult.FAILURE


class HoldPattern(TimingPattern):
    """受付開始後に押して保持し、最低時間を満たして目標円で離す。"""

    def __init__(self, required_seconds: float = DEFAULT_HOLD_SECONDS) -> None:
        """必要な連続保持秒数と初期状態を設定する。"""
        self._required_seconds = required_seconds
        self._started = False
        self._held_seconds = 0.0

    @property
    def progress(self) -> TimingProgress:
        """開始フラグ、保持秒数、必要秒数をUIへ返す。"""
        return TimingProgress(started=self._started, held_seconds=self._held_seconds,
                              required_seconds=self._required_seconds)

    def evaluate(self, input_frame: InputFrame, radius: float,
                 parameters: TimingParameters, delta_time: float = DELTA_TIME) -> TimingResult:
        """新しい押下から解放までの連続保持を検証し、成功または失敗を返す。"""
        if not self._started:
            # 受付前から押しっぱなしのSpaceは開始として扱わない。
            if not input_frame.action_pressed:
                return TimingResult.PENDING
            self._started = True

        if input_frame.action_released:
            # 丸め誤差で最小時間ちょうどの操作を失敗にしない。
            enough = self._held_seconds + 1e-9 >= self._required_seconds
            return TimingResult.SUCCESS if enough and is_in_target(radius, parameters) else TimingResult.FAILURE

        if input_frame.action_held or input_frame.action_pressed:
            self._held_seconds += max(0.0, delta_time)
            return TimingResult.PENDING

        # ポーズ中などに離した場合も、連続保持が切れているので失敗。
        return TimingResult.FAILURE


class RapidPressPattern(TimingPattern):
    """障害物を通過する前に指定回数のSpace押下を行う。"""

    def __init__(self, required_count: int = DEFAULT_RAPID_COUNT) -> None:
        """必要押下回数と現在の回数を初期化する。"""
        self._required_count = required_count
        self._count = 0

    @property
    def progress(self) -> TimingProgress:
        """押下回数と必要回数をUIへ返す。"""
        return TimingProgress(started=self._count > 0, press_count=self._count,
                              required_count=self._required_count)

    def evaluate(self, input_frame: InputFrame, radius: float,
                 parameters: TimingParameters, delta_time: float = DELTA_TIME) -> TimingResult:
        """btnp相当の押下エッジのみ加算して達成したら成功を返す。"""
        if input_frame.action_pressed:
            self._count += 1
        return TimingResult.SUCCESS if self._count >= self._required_count else TimingResult.PENDING


def create_pattern(input_pattern: InputPattern, *, hold_seconds: float = DEFAULT_HOLD_SECONDS,
                   rapid_count: int = DEFAULT_RAPID_COUNT) -> TimingPattern:
    """入力方式と個別パラメータに応じた新しい判定器を返す。"""
    if input_pattern is InputPattern.SINGLE_PRESS:
        return SinglePressPattern()
    if input_pattern is InputPattern.HOLD:
        return HoldPattern(hold_seconds)
    if input_pattern is InputPattern.RAPID_PRESS:
        return RapidPressPattern(rapid_count)
    raise ValueError(f"Unknown input pattern: {input_pattern}")
