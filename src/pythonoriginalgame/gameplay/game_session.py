"""1回のプレイの流れを、各ゲームシステムを組み合わせて管理する。"""

from enum import Enum, auto

from ..config import FLIGHT, TIMING, FlightParameters, TimingParameters
from ..core.input_manager import InputFrame
from ..data.game_result import GameResult
from ..data.stage_data import StageData
from .flight.flight_controller import FlightController
from .obstacle.obstacle_manager import ObstacleManager
from .score.score_manager import ScoreManager
from .stage.stage_manager import StageManager
from .timing.timing_controller import TimingController
from .timing.timing_pattern import TimingResult


class GameState(Enum):
    """ゲーム内での進行状態。"""

    READY = auto()
    FLYING = auto()
    FINISHED = auto()


class GameSession:
    """Pyxel に依存しない、インゲームの進行処理。"""

    def __init__(
        self,
        stage_data: StageData,
        flight_parameters: FlightParameters = FLIGHT,
        timing_parameters: TimingParameters = TIMING,
    ) -> None:
        self._stage = StageManager(stage_data, timing_parameters)
        self._flight = FlightController(flight_parameters)
        self._obstacles = ObstacleManager(stage_data.obstacles)
        self._timing = TimingController(timing_parameters)
        self._score = ScoreManager(flight_parameters.distance_per_day)
        self._state = GameState.READY
        self._result: GameResult | None = None
        self._last_timing_result = TimingResult.PENDING

    @property
    def stage(self) -> StageManager:
        """ステージ情報を参照する。"""
        return self._stage

    @property
    def flight(self) -> FlightController:
        """速度・距離情報を参照する。"""
        return self._flight

    @property
    def obstacles(self) -> ObstacleManager:
        """障害物の配置と状態を参照する。"""
        return self._obstacles

    @property
    def timing(self) -> TimingController:
        """タイミング入力の状態を参照する。"""
        return self._timing

    @property
    def score(self) -> int:
        """現在の延長日数を返す。"""
        return self._score.calculate(min(self._flight.distance, self._stage.data.goal_distance))

    @property
    def state(self) -> GameState:
        """プレイ中の状態を返す。"""
        return self._state

    @property
    def result(self) -> GameResult | None:
        """終了済みなら結果を返す。プレイ中は None。"""
        return self._result

    @property
    def last_timing_result(self) -> TimingResult:
        """最後に確定した入力結果（次の受付開始まで保持）。"""
        return self._last_timing_result

    def update(self, input_frame: InputFrame, delta_time: float) -> None:
        """入力・飛行・終了条件を順番に処理する。"""
        if self._state is GameState.FINISHED:
            return  # 終了結果を何度も更新しない。
        if self._state is GameState.READY:
            if input_frame.action_pressed:
                self._flight.launch()
                self._state = GameState.FLYING
            return  # 発射の Space をタイミング入力として扱わない。

        # 前回の draw に表示された半径と同じ値で判定してから移動する。
        self._process_timing(input_frame)
        self._flight.update(delta_time)
        self._advance_obstacles()

        # 同じフレームでゴール到達と減速終了が起きたらゴールを優先する。
        if self._stage.is_goal(self._flight.distance):
            self._finish(True)
        elif self._flight.stopped:
            self._finish(False)

    def _process_timing(self, input_frame: InputFrame) -> None:
        """受付中の障害物を一度だけ判定する。"""
        obstacle = self._obstacles.current
        if obstacle is None or not self._timing.active:
            return

        remaining = obstacle.data.distance - self._flight.distance
        result = self._timing.evaluate(input_frame, remaining)
        if result is TimingResult.PENDING:
            return

        success = result is TimingResult.SUCCESS
        self._obstacles.resolve_current(success)
        self._last_timing_result = result
        if success:
            self._flight.boost()

    def _advance_obstacles(self) -> None:
        """移動後の距離を使って通過判定と次の入力受付開始を行う。"""
        while self._obstacles.current is not None:
            remaining = self._obstacles.current.data.distance - self._flight.distance
            if remaining <= 0.0:
                # キー入力なしで通過した場合は失敗。大きな dt でも処理する。
                if self._timing.active:
                    self._timing.evaluate(InputFrame(), remaining)
                self._obstacles.resolve_current(False)
                self._last_timing_result = TimingResult.FAILURE
                continue

            if remaining <= self._timing.parameters.approach_distance:
                if not self._timing.active:
                    self._timing.begin(self._obstacles.current.data.input_pattern)
                    self._last_timing_result = TimingResult.PENDING
                self._timing.update_radius(remaining)
            break

    def _finish(self, cleared: bool) -> None:
        """結果を1回だけ確定する。ゴール超過分のスコアは加算しない。"""
        self._result = GameResult(
            stage_id=self._stage.data.stage_id,
            score=self.score,
            distance=min(self._flight.distance, self._stage.data.goal_distance),
            destroyed_count=self._obstacles.destroyed_count,
            cleared=cleared,
        )
        self._state = GameState.FINISHED
