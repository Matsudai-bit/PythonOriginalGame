"""1回のプレイの流れを、各ゲームシステムを組み合わせて管理する。"""

from enum import Enum, auto

from ..config import TIMING, FlightParameters, TimingParameters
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
        flight_parameters: FlightParameters | None = None,
        timing_parameters: TimingParameters = TIMING,
        *, start_distance: float = 0.0, start_speed: float | None = None,
    ) -> None:
        flight = flight_parameters or stage_data.flight
        self._stage = StageManager(stage_data, timing_parameters, flight)
        self._flight = FlightController(flight)
        self._default_timing = timing_parameters
        # 単体テストは選択ギミック直前から開始する。通常プレイは0。
        if not 0 <= start_distance < stage_data.goal_distance:
            raise ValueError("Invalid start distance")
        if start_speed is not None and not flight.minimum_speed <= start_speed <= flight.maximum_speed:
            raise ValueError("Invalid start speed")
        if any(obstacle.distance <= start_distance for obstacle in stage_data.obstacles):
            raise ValueError("Start distance must precede test obstacles")
        self._start_distance = start_distance
        self._start_speed = start_speed
        self._obstacles = ObstacleManager(stage_data.obstacles)
        self._timing = TimingController(timing_parameters)
        self._score = ScoreManager(flight.distance_per_day)
        self._state = GameState.READY
        self._result: GameResult | None = None
        self._last_timing_result = TimingResult.PENDING

    @property
    def launch_speed(self) -> float:
        """発射前に表示する初速。テスト時の上書きも反映する。"""
        return self._flight.parameters.initial_speed if self._start_speed is None else self._start_speed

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
                self._flight.launch(self._start_distance, self._start_speed)
                self._state = GameState.FLYING
                if self._start_distance > 0:
                    self._advance_obstacles()
            return  # 発射の Space をタイミング入力として扱わない。

        # 前回の draw に表示された半径と同じ値で判定してから移動する。
        self._process_timing(input_frame, delta_time)
        self._flight.update(delta_time)
        self._advance_obstacles()

        # 同じフレームでゴール到達と減速終了が起きたらゴールを優先する。
        if self._stage.is_goal(self._flight.distance):
            self._finish(True)
        elif self._flight.stopped:
            self._finish(False)

    def _process_timing(self, input_frame: InputFrame, delta_time: float) -> None:
        """受付中の障害物を一度だけ判定する。"""
        obstacle = self._obstacles.current
        if obstacle is None or not self._timing.active:
            return

        remaining = obstacle.data.distance - self._flight.distance
        result = self._timing.evaluate(input_frame, remaining, delta_time)
        if result is TimingResult.PENDING:
            return

        self._resolve_timing(result)

    def _resolve_timing(self, result: TimingResult) -> None:
        """成功・入力ミス・通過ミスの確定を一箇所に集約し、速度を一度だけ変更する。"""
        obstacle = self._obstacles.current
        if obstacle is None or result is TimingResult.PENDING:
            return
        success = result is TimingResult.SUCCESS
        self._obstacles.resolve_current(success)
        self._last_timing_result = result
        if success:
            self._flight.boost(obstacle.data.boost_speed)
        else:
            self._flight.penalize(obstacle.data.miss_penalty)

    def _advance_obstacles(self) -> None:
        """移動後の距離を使って通過判定と次の入力受付開始を行う。"""
        while self._obstacles.current is not None:
            remaining = self._obstacles.current.data.distance - self._flight.distance
            if remaining <= 0.0:
                # キー入力なしで通過した場合は失敗。大きな dt でも処理する。
                if self._timing.active:
                    self._timing.evaluate(InputFrame(), remaining)
                self._resolve_timing(TimingResult.FAILURE)
                continue

            # 次のギミック固有の受付距離を使う（前の受付設定を流用しない）。
            current = self._obstacles.current.data
            parameters = current.timing or self._default_timing
            if remaining <= parameters.approach_distance:
                if not self._timing.active:
                    self._timing.begin(current.input_pattern, parameters,
                                       hold_seconds=current.hold_seconds, rapid_count=current.rapid_count)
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
