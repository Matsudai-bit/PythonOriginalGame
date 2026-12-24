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

    def test_unsupported_pattern(self) -> None:
        with self.assertRaises(NotImplementedError):
            self.timing.begin(InputPattern.HOLD)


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
