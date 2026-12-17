"""ステージ一覧とステージ別の記録を表示する。"""

from collections.abc import Callable
from concurrent.futures import Future

import pyxel

from ..core.draw_utils import draw_centered
from ..core.input_manager import InputFrame
from ..core.scene import Scene
from ..data.stage_data import STAGES, StageData
from ..network.score_service import ScoreFetchResult, ScoreService


class StageSelectScene(Scene):
    """ステージ選択。未完成ステージは選択できるが開始できない。"""

    def __init__(
        self,
        score_service: ScoreService,
        on_start: Callable[[StageData], None],
        on_back: Callable[[], None],
        selected_stage_id: int = 1,
    ) -> None:
        self._score_service = score_service
        self._on_start = on_start
        self._on_back = on_back
        # リザルトから戻ると直前のステージにカーソルを戻す。
        self._selected_index = next(
            (index for index, stage in enumerate(STAGES) if stage.stage_id == selected_stage_id), 0
        )
        self._future: Future[ScoreFetchResult] | None = None
        self._ranking: ScoreFetchResult | None = None

    @property
    def _selected(self) -> StageData:
        """カーソル位置に対応したステージ設定。"""
        return STAGES[self._selected_index]

    def on_enter(self) -> None:
        """シーン開始時に一度ランキング取得を予約する。"""
        self._request_ranking()

    def on_exit(self) -> None:
        """まだ開始していないランキング取得をキャンセルする。"""
        if self._future is not None:
            self._future.cancel()

    def update(self, input_frame: InputFrame) -> None:
        """カーソル移動、決定、非同期通信完了の確認を行う。"""
        if input_frame.back_pressed:
            self._on_back()
            return

        previous_index = self._selected_index
        if input_frame.left_pressed:
            self._selected_index = (self._selected_index - 1) % len(STAGES)
        elif input_frame.right_pressed:
            self._selected_index = (self._selected_index + 1) % len(STAGES)

        if previous_index != self._selected_index:
            self._request_ranking()

        if self._future is not None and self._future.done():
            # done()がTrueのときだけ result() を呼ぶため、更新を停止させない。
            self._ranking = self._future.result()
            self._future = None

        if input_frame.action_pressed and self._selected.playable:
            self._on_start(self._selected)

    def _request_ranking(self) -> None:
        """選択されたプレイ可能ステージのランキングを取得する。"""
        if self._future is not None:
            self._future.cancel()
        self._ranking = None
        self._future = None
        if self._selected.playable:
            self._future = self._score_service.fetch(self._selected.stage_id)

    def draw(self) -> None:
        """ステージカードと記録を仮描画する。"""
        pyxel.cls(1)
        draw_centered(8, "STAGE SELECT", 7)

        for index, stage in enumerate(STAGES):
            x = 8 + index * 80
            selected = index == self._selected_index
            pyxel.rect(x, 25, 76, 42, 5 if selected else 0)
            pyxel.rectb(x, 25, 76, 42, 10 if selected else 5)
            pyxel.text(x + 8, 32, f"STAGE {stage.stage_id}", 7)
            pyxel.text(x + 6, 44, stage.name, 6 if stage.playable else 13)
            pyxel.text(x + 6, 56, "READY" if stage.playable else "COMING SOON", 11 if stage.playable else 13)

        if not self._selected.playable:
            draw_centered(82, "NOT IMPLEMENTED", 13)
        elif self._ranking is None:
            draw_centered(82, "LOADING SCORES...", 6)
        elif self._ranking.error is not None:
            draw_centered(82, "SCORE API OFFLINE", 8)
        elif not self._ranking.scores:
            draw_centered(82, "NO RECORDS YET", 6)
        else:
            for index, score in enumerate(self._ranking.scores[:4]):
                draw_centered(77 + 9 * index, f"{index + 1}. {score} DAYS", 7)

        draw_centered(126, "LEFT/RIGHT: SELECT   SPACE: PLAY   ESC: BACK", 6)
