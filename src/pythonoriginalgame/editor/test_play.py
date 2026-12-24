"""本編と同じGameSessionを使うテスト・自動シミュレーション。"""

from dataclasses import replace

from ..config import DELTA_TIME, FPS, TIMING
from ..core.input_manager import InputFrame
from ..data.game_result import GameResult
from ..data.obstacle_data import InputPattern, ObstacleData
from ..data.stage_data import StageData
from ..gameplay.game_session import GameSession, GameState

SIMULATION_LIMIT = FPS * 180  # 長大なステージでも有限時間で終了
SIMULATION_BATCH = 180  # 1画面フレームあたりの計算上限


def make_test_session(stage: StageData, gimmick: ObstacleData | None = None,
                      speed: float | None = None) -> GameSession:
    """未保存のスナップショットから通常/単体テスト用セッションを生成する。

    Args:
        stage: エディタが保持する不変なステージ設定。
        gimmick: 指定時はそのギミックだけを判定する。
        speed: テスト用初速。Noneならステージの初速。
    Returns:
        本編と同じGameSession。スコア通信はこのクラスには存在しない。
    """
    stage = replace(stage, playable=True)
    if gimmick is None:
        return GameSession(stage, start_speed=speed)

    timing = gimmick.timing or TIMING
    start = max(0.0, gimmick.distance - timing.approach_distance)
    # 選択ギミックを過ぎるまでを短い検証区間とする。
    goal = min(stage.goal_distance, gimmick.distance + 30)
    test = replace(stage, goal_distance=goal, obstacles=(gimmick,))
    return GameSession(test, start_distance=start, start_speed=speed)


class AutoInputDriver:
    """成功を狙う実入力相当の押下・保持・解放を自動生成する。"""

    def __init__(self) -> None:
        """Spaceの物理的な保持フラグを初期化する。"""
        self._held = False

    def capture(self, session: GameSession) -> InputFrame:
        """現在の受付状態に合わせた1フレームの入力を返す。"""
        timing = session.timing
        pattern = timing.input_pattern
        progress = timing.progress
        if self._held:
            # HOLDは必要時間を満たすまで保持し、目標円に入ったら離す。
            if pattern is InputPattern.HOLD and progress.started:
                if not (timing.in_target and progress.held_seconds + 1e-9 >= progress.required_seconds):
                    return InputFrame(action_held=True)
            self._held = False
            return InputFrame(action_released=True)

        # RAPIDは1フレーム押下、1フレーム解放を繰り返す。
        should_press = (pattern is InputPattern.HOLD or pattern is InputPattern.RAPID_PRESS
                        or (pattern is InputPattern.SINGLE_PRESS and timing.in_target))
        self._held = should_press
        return InputFrame(action_pressed=should_press, action_held=should_press)


class Simulation:
    """成功範囲内で自動入力する試行と無入力の試行を少しずつ実行する。"""

    def __init__(self, stage: StageData) -> None:
        """2つの独立したセッションを用意する。実行中に編集されても影響しない。"""
        self.sessions = (
            make_test_session(stage),
            make_test_session(stage),
        )
        self.frames = 0
        self._driver = AutoInputDriver()
        for session in self.sessions:
            session.update(InputFrame(action_pressed=True), DELTA_TIME)

    @property
    def done(self) -> bool:
        """両方終了、または制限フレーム数到達でTrue。"""
        return self.frames >= SIMULATION_LIMIT or all(s.state is GameState.FINISHED for s in self.sessions)

    def update(self) -> None:
        """画面に負荷を掛けすぎないように一定回数ずつ進める。"""
        for _ in range(SIMULATION_BATCH):
            if self.done:
                return
            for index, session in enumerate(self.sessions):
                frame = self._driver.capture(session) if index == 0 else InputFrame()
                session.update(frame, DELTA_TIME)
            self.frames += 1

    @property
    def results(self) -> tuple[GameResult | None, GameResult | None]:
        """成功入力試行と無入力試行の結果を返す。制限時間到達時はNoneもある。"""
        return self.sessions[0].result, self.sessions[1].result
