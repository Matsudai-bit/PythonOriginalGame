"""ゲーム終了結果とスコア登録・ランキング表示。"""

from collections.abc import Callable
from concurrent.futures import Future

import pyxel

from ..core.draw_utils import draw_centered
from ..core.input_manager import InputFrame
from ..core.scene import Scene
from ..data.game_result import GameResult
from ..network.score_service import ScoreService, ScoreSubmitResult


class ResultScene(Scene):
    """確定した GameResult を受け取る。スコアを再計算しない。"""

    def __init__(
        self,
        result: GameResult,
        score_service: ScoreService,
        on_continue: Callable[[int], None],
        on_title: Callable[[], None],
    ) -> None:
        self._result = result
        self._score_service = score_service
        self._on_continue = on_continue
        self._on_title = on_title
        self._future: Future[ScoreSubmitResult] | None = None
        self._response: ScoreSubmitResult | None = None

    def on_enter(self) -> None:
        """1プレイのスコア登録とランキング取得を一度だけ開始する。"""
        if self._future is None and self._response is None:
            self._future = self._score_service.submit_result(self._result)

    def update(self, input_frame: InputFrame) -> None:
        """通信結果を確認し、次の画面へ遷移する。"""
        if self._future is not None and self._future.done():
            self._response = self._future.result()
            self._future = None

        # 画面を離れても登録タスクは取り消さない。
        if input_frame.back_pressed:
            self._on_title()
        elif input_frame.action_pressed:
            self._on_continue(self._result.stage_id)

    def draw(self) -> None:
        """クリアの成否、延長日数、破壊数、ランキングを描画する。"""
        pyxel.cls(1)
        draw_centered(8, "STAGE CLEAR!" if self._result.cleared else "GAME OVER", 11 if self._result.cleared else 8)
        pyxel.rect(12, 22, 232, 42, 5)
        draw_centered(28, f"DEADLINE EXTENDED: +{self._result.score} DAYS", 10)
        draw_centered(42, f"DISTANCE {self._result.distance:.1f}", 7)
        draw_centered(54, f"OBSTACLES BROKEN: {self._result.destroyed_count}", 7)

        if self._response is None:
            draw_centered(71, "SAVING SCORE...", 6)
        else:
            draw_centered(71, "SCORE SAVED" if self._response.saved else "SAVE FAILED / API OFFLINE", 11 if self._response.saved else 8)
            if self._response.ranking.error is not None:
                draw_centered(85, "RANKING UNAVAILABLE", 8)
            elif not self._response.ranking.scores:
                draw_centered(85, "NO RECORDS YET", 6)
            else:
                for index, score in enumerate(self._response.ranking.scores[:4]):
                    draw_centered(83 + 9 * index, f"{index + 1}. {score} DAYS", 7)

        draw_centered(130, "SPACE: STAGE SELECT   ESC: TITLE", 6)
