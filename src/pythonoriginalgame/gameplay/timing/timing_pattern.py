"""入力パターンを追加するための共通インターフェースと単押しの実装。"""

from abc import ABC, abstractmethod
from enum import Enum, auto

from ...config import TimingParameters
from ...core.input_manager import InputFrame
from ...data.obstacle_data import InputPattern


class TimingResult(Enum):
    """タイミング入力の結果。"""

    PENDING = auto()
    SUCCESS = auto()
    FAILURE = auto()


class TimingPattern(ABC):
    """単押し・長押し・連打の判定処理を差し替えるための基底クラス。"""

    @abstractmethod
    def evaluate(
        self, input_frame: InputFrame, radius: float, parameters: TimingParameters
    ) -> TimingResult:
        """入力と円の半径を受け取り、判定結果を返す。"""


class SinglePressPattern(TimingPattern):
    """指定された円の大きさになった瞬間に Space を押す。"""

    def evaluate(
        self, input_frame: InputFrame, radius: float, parameters: TimingParameters
    ) -> TimingResult:
        """許容範囲内の単押しなら成功、範囲外の単押しなら失敗。"""
        if not input_frame.action_pressed:
            return TimingResult.PENDING

        # 正解の半径と、今の円の半径の差（絶対値）を判定する。
        deviation = abs(radius - parameters.target_radius)
        if deviation <= parameters.tolerance:
            return TimingResult.SUCCESS
        return TimingResult.FAILURE


def create_pattern(input_pattern: InputPattern) -> TimingPattern:
    """入力パターンの種類から、その障害物専用の判定器を生成する。"""
    if input_pattern is InputPattern.SINGLE_PRESS:
        return SinglePressPattern()

    # TODO: HoldPattern / RapidPressPattern を実装したらここに追加する。
    # 未実装のパターンを単押しとして黙って処理しない。
    raise NotImplementedError(f"Timing pattern is not implemented: {input_pattern.name}")
