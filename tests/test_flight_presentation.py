"""演出状態をPyxelなしで検証し、ゲームロジックへの依存を防ぐ。"""

import unittest

from pythonoriginalgame.core.effects.flight_presentation import (
    FINISH_FRAMES, FlightPresentation, FlightVisualState, health_color,
)


class FlightPresentationTest(unittest.TestCase):
    """速度変化・成功・失敗・終了の表示状態を検証する。"""

    def test_boost_fall_recovery(self) -> None:
        """成功後は噴射、失敗後は落下、再成功したら回復する。"""
        visual = FlightPresentation()
        visual.boost()
        visual.update(0.8, True)
        self.assertIs(visual.state, FlightVisualState.BOOST)
        self.assertLess(visual.y_offset, 0)
        visual.miss()
        for _ in range(8):
            visual.update(0.2, True)
        self.assertIs(visual.state, FlightVisualState.FALLING)
        self.assertGreater(visual.y_offset, 0)
        self.assertGreater(visual.angle, 0)
        self.assertTrue(visual.smoking)
        visual.boost()
        visual.update(0.8, True)
        self.assertTrue(visual.powered)
        self.assertFalse(visual.smoking)

    def test_critical_and_finish(self) -> None:
        """体力30%以下は赤、終了演出は有限フレームで完了する。"""
        visual = FlightPresentation()
        visual.update(0.3, True)
        self.assertIs(visual.state, FlightVisualState.CRITICAL)
        self.assertEqual(health_color(0.3), 8)
        self.assertEqual(health_color(0.5), 10)
        self.assertEqual(health_color(0.9), 11)
        visual.finish(False)
        for _ in range(FINISH_FRAMES):
            visual.update(0, False)
        self.assertTrue(visual.finished)
        self.assertIs(visual.state, FlightVisualState.CRASH)


if __name__ == "__main__":
    unittest.main()
