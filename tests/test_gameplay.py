"""Pyxelなしでゲームロジックを検証する。"""

import unittest
from pathlib import Path

from pythonoriginalgame.config import DELTA_TIME, FLIGHT, TIMING
from pythonoriginalgame.core.input_manager import InputFrame
from pythonoriginalgame.data.obstacle_data import InputPattern, ObstacleData, ObstacleType
from pythonoriginalgame.data.stage_data import StageData
from pythonoriginalgame.data.stage_repository import StageRepository

STAGES = StageRepository(Path(__file__).parent / "fixtures/stages").game_stages()
from pythonoriginalgame.gameplay.flight.flight_controller import FlightController
from pythonoriginalgame.gameplay.game_session import GameSession, GameState
from pythonoriginalgame.gameplay.obstacle.obstacle import ObstacleState
from pythonoriginalgame.gameplay.score.score_manager import ScoreManager
from pythonoriginalgame.gameplay.stage.stage_manager import StageManager
from pythonoriginalgame.gameplay.timing.timing_controller import TimingController
from pythonoriginalgame.gameplay.timing.timing_pattern import TimingResult


class FlightTest(unittest.TestCase):
    """飛行の速度・距離の更新を検証する。"""

    def test_launch_deceleration_and_boost(self) -> None:
        flight = FlightController(FLIGHT)
        flight.launch()
        self.assertEqual(flight.speed, FLIGHT.initial_speed)
        flight.update(0.5)
        self.assertAlmostEqual(flight.speed, FLIGHT.initial_speed - FLIGHT.deceleration * 0.5)
        self.assertGreater(flight.distance, 0)
        for _ in range(10):
            flight.boost()
        self.assertEqual(flight.speed, FLIGHT.maximum_speed)

    def test_penalty_and_health_ratio(self) -> None:
        """速度を体力へ変換し、ペナルティで負数にならない。"""
        flight = FlightController(FLIGHT)
        flight.launch()
        self.assertAlmostEqual(flight.health_ratio, (100 - 8) / (180 - 8))
        flight.penalize(20)
        self.assertEqual(flight.speed, 80)
        flight.penalize(500)
        self.assertEqual(flight.speed, 0)
        self.assertEqual(flight.health_ratio, 0)
        self.assertTrue(flight.stopped)

    def test_score_rounds_down(self) -> None:
        self.assertEqual(ScoreManager(20).calculate(59.9), 2)
        self.assertEqual(ScoreManager(20).calculate(-1), 0)


class TimingTest(unittest.TestCase):
    """入力判定を検証する。"""

    def setUp(self) -> None:
        self.timing = TimingController(TIMING)
        self.timing.begin(InputPattern.SINGLE_PRESS)

    def test_success(self) -> None:
        # 目標円の半径を得るために、補間式を逆算する。
        ratio = (TIMING.target_radius - TIMING.min_radius) / (TIMING.max_radius - TIMING.min_radius)
        remaining = ratio * TIMING.approach_distance
        result = self.timing.evaluate(InputFrame(action_pressed=True), remaining)
        self.assertIs(result, TimingResult.SUCCESS)
        self.assertFalse(self.timing.active)
        self.assertIs(self.timing.evaluate(InputFrame(action_pressed=True), remaining), TimingResult.PENDING)

    def test_early_press_fails(self) -> None:
        result = self.timing.evaluate(InputFrame(action_pressed=True), TIMING.approach_distance)
        self.assertIs(result, TimingResult.FAILURE)

    def test_no_press_and_pass(self) -> None:
        self.assertIs(self.timing.evaluate(InputFrame(action_held=True), 30), TimingResult.PENDING)
        self.assertIs(self.timing.evaluate(InputFrame(), 0), TimingResult.FAILURE)

    def test_hold_requires_new_press_and_release(self) -> None:
        """受付前の押しっぱなしは数えず、必要時間を保持して目標円で離す。"""
        self.timing.begin(InputPattern.HOLD, hold_seconds=0.2)
        remaining = (TIMING.target_radius - TIMING.min_radius) / (TIMING.max_radius - TIMING.min_radius) * TIMING.approach_distance
        self.assertIs(self.timing.evaluate(InputFrame(action_held=True), remaining), TimingResult.PENDING)
        self.assertFalse(self.timing.progress.started)
        self.timing.evaluate(InputFrame(action_pressed=True, action_held=True), remaining, 0.1)
        self.timing.evaluate(InputFrame(action_held=True), remaining, 0.1)
        self.assertAlmostEqual(self.timing.progress.ratio, 1)
        self.assertIs(self.timing.evaluate(InputFrame(action_released=True), remaining), TimingResult.SUCCESS)

    def test_hold_early_release_and_wrong_radius(self) -> None:
        """保持不足、範囲外の解放、無入力の通過はいずれも失敗する。"""
        remaining = (TIMING.target_radius - TIMING.min_radius) / (TIMING.max_radius - TIMING.min_radius) * TIMING.approach_distance
        self.timing.begin(InputPattern.HOLD, hold_seconds=0.2)
        self.timing.evaluate(InputFrame(action_pressed=True), remaining, 0.05)
        self.assertIs(self.timing.evaluate(InputFrame(action_released=True), remaining), TimingResult.FAILURE)
        self.timing.begin(InputPattern.HOLD, hold_seconds=0.2)
        self.timing.evaluate(InputFrame(action_pressed=True), TIMING.approach_distance, 0.3)
        self.assertIs(self.timing.evaluate(InputFrame(action_released=True), TIMING.approach_distance), TimingResult.FAILURE)
        self.timing.begin(InputPattern.HOLD)
        self.assertIs(self.timing.evaluate(InputFrame(), 0), TimingResult.FAILURE)

    def test_rapid_counts_press_edges_only(self) -> None:
        """Spaceを押し直すたびに加算し、保持だけでは連打にしない。"""
        self.timing.begin(InputPattern.RAPID_PRESS, rapid_count=3)
        self.timing.evaluate(InputFrame(action_pressed=True, action_held=True), 80)
        for _ in range(10):
            self.assertIs(self.timing.evaluate(InputFrame(action_held=True), 70), TimingResult.PENDING)
        self.assertEqual(self.timing.progress.press_count, 1)
        self.timing.evaluate(InputFrame(action_released=True), 60)
        self.timing.evaluate(InputFrame(action_pressed=True), 50)
        self.timing.evaluate(InputFrame(action_released=True), 40)
        self.assertIs(self.timing.evaluate(InputFrame(action_pressed=True), 30), TimingResult.SUCCESS)


class SessionTest(unittest.TestCase):
    """発射からゲーム終了までのフローを検証する。"""

    def test_waits_for_launch(self) -> None:
        session = GameSession(STAGES[0])
        session.update(InputFrame(), DELTA_TIME)
        self.assertIs(session.state, GameState.READY)
        self.assertEqual(session.flight.distance, 0)
        session.update(InputFrame(action_pressed=True), DELTA_TIME)
        self.assertIs(session.state, GameState.FLYING)
        self.assertEqual(session.flight.distance, 0)
        self.assertFalse(session.timing.active)

    def test_all_success_stage_clear(self) -> None:
        session = GameSession(STAGES[0])
        session.update(InputFrame(action_pressed=True), DELTA_TIME)
        for _ in range(6000):
            # 実際のプレイヤーが見る円の半径を基に Space を押す。
            can_hit = session.timing.active and abs(
                session.timing.radius - TIMING.target_radius
            ) <= TIMING.tolerance
            session.update(InputFrame(action_pressed=can_hit), DELTA_TIME)
            if session.state is GameState.FINISHED:
                break
        self.assertIsNotNone(session.result)
        result = session.result
        assert result is not None
        self.assertTrue(result.cleared)
        self.assertEqual(result.destroyed_count, 4)
        self.assertEqual(result.score, 36)
        self.assertEqual(result.distance, STAGES[0].goal_distance)
        session.update(InputFrame(action_pressed=True), DELTA_TIME)
        self.assertIs(session.result, result)

    def test_failed_gimmick_penalty_once(self) -> None:
        """入力失敗と通過失敗が同じペナルティを一度だけ適用する。"""
        for press_early in (True, False):
            session = GameSession(STAGES[0])
            session.update(InputFrame(action_pressed=True), DELTA_TIME)
            for _ in range(3000):
                old = session.flight.speed
                frame = InputFrame(action_pressed=press_early and session.timing.active)
                session.update(frame, DELTA_TIME)
                if session.obstacles.obstacles[0].state is ObstacleState.MISSED:
                    loss = FLIGHT.deceleration * DELTA_TIME + STAGES[0].obstacles[0].miss_penalty
                    self.assertAlmostEqual(session.flight.speed, max(0, old - loss))
                    old = session.flight.speed
                    session.update(InputFrame(), DELTA_TIME)
                    self.assertAlmostEqual(session.flight.speed, max(0, old - FLIGHT.deceleration * DELTA_TIME))
                    break
            else:
                self.fail("No miss was detected")

    def test_no_input_game_over(self) -> None:
        session = GameSession(STAGES[0])
        session.update(InputFrame(action_pressed=True), DELTA_TIME)
        for _ in range(6000):
            session.update(InputFrame(), DELTA_TIME)
            if session.state is GameState.FINISHED:
                break
        result = session.result
        assert result is not None
        self.assertFalse(result.cleared)
        self.assertEqual(result.destroyed_count, 0)
        self.assertIs(session.obstacles.obstacles[0].state, ObstacleState.MISSED)
        self.assertLess(result.distance, STAGES[0].goal_distance)

    def test_two_and_three_unavailable(self) -> None:
        for stage in STAGES[1:]:
            with self.assertRaises(ValueError):
                GameSession(stage)

    def test_stage_validation(self) -> None:
        invalid = StageData(
            99, "invalid", 150, (ObstacleData(ObstacleType.FEEDBACK, 200),)
        )
        with self.assertRaises(ValueError):
            StageManager(invalid, TIMING)
        overlapping = StageData(
            98, "overlap", 300,
            (ObstacleData(ObstacleType.FEEDBACK, 130), ObstacleData(ObstacleType.SPECIFICATION, 160)),
        )
        with self.assertRaises(ValueError):
            StageManager(overlapping, TIMING)


if __name__ == "__main__":
    unittest.main()
