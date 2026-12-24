"""ステージ一覧とステージ別の記録を表示する。"""

from collections.abc import Callable
from concurrent.futures import Future

import pyxel

from ..core.draw_utils import draw_centered, draw_panel
from ..core.audio.audio_catalog import BgmId, SeId
from ..core.audio.audio_manager import AudioManager
from ..core.resource_manager import ResourceManager
from ..core.resources.sprite_catalog import SpriteId
from ..core.input_manager import InputFrame
from ..core.scene import Scene
from ..data.stage_data import StageData
from ..data.stage_repository import StageRepository
from ..network.score_service import ScoreFetchResult, ScoreService


class StageSelectScene(Scene):
    """ステージ選択。未完成ステージは選択できるが開始できない。"""

    def __init__(
        self,
        score_service: ScoreService,
        audio: AudioManager,
        resources: ResourceManager,
        on_start: Callable[[StageData], None],
        on_back: Callable[[], None],
        selected_stage_id: int = 1,
        repository: StageRepository | None = None,
    ) -> None:
        self._score_service = score_service
        self._audio = audio
        self._resources = resources
        self._on_start = on_start
        self._on_back = on_back
        # 公開済みJSONだけを再読み込みし、任意数のステージを表示する。
        self._stages = (repository or StageRepository()).game_stages()
        # リザルトから戻ると直前のステージにカーソルを戻す。
        self._selected_index = next(
            (index for index, stage in enumerate(self._stages) if stage.stage_id == selected_stage_id), 0
        )
        self._future: Future[ScoreFetchResult] | None = None
        self._ranking: ScoreFetchResult | None = None

    @property
    def _selected(self) -> StageData:
        """カーソル位置に対応したステージ設定。"""
        return self._stages[self._selected_index]

    def on_enter(self) -> None:
        """シーン開始時に一度ランキング取得を予約する。"""
        self._audio.play_bgm(BgmId.STAGE_SELECT)
        self._request_ranking()

    def on_exit(self) -> None:
        """まだ開始していないランキング取得をキャンセルする。"""
        if self._future is not None:
            self._future.cancel()

    def update(self, input_frame: InputFrame) -> None:
        """カーソル移動、決定、非同期通信完了の確認を行う。"""
        if input_frame.back_pressed:
            self._audio.play_se(SeId.UI_CANCEL)
            self._on_back()
            return

        if not self._stages:
            return

        previous_index = self._selected_index
        if input_frame.left_pressed:
            self._selected_index = (self._selected_index - 1) % len(self._stages)
        elif input_frame.right_pressed:
            self._selected_index = (self._selected_index + 1) % len(self._stages)

        if previous_index != self._selected_index:
            self._audio.play_se(SeId.UI_MOVE)
            self._request_ranking()

        if self._future is not None and self._future.done():
            # done()がTrueのときだけ result() を呼ぶため、更新を停止させない。
            self._ranking = self._future.result()
            self._future = None

        if input_frame.action_pressed:
            if self._selected.playable:
                self._audio.play_se(SeId.UI_DECIDE)
                self._on_start(self._selected)
            else:
                self._audio.play_se(SeId.UI_CANCEL)

    def _request_ranking(self) -> None:
        """選択されたプレイ可能ステージのランキングを取得する。"""
        if self._future is not None:
            self._future.cancel()
        self._ranking = None
        self._future = None
        if self._stages and self._selected.playable:
            self._future = self._score_service.fetch(self._selected.stage_id)

    def draw(self) -> None:
        """ステージカードと記録を仮描画する。"""
        pyxel.cls(1)
        self._resources.draw_sprite(SpriteId.OFFICE, 0, 0)
        draw_panel(6, 5, 244, 17)
        self._resources.center_text(7, "ステージ選択", 10, fallback="STAGE SELECT")
        draw_panel(20, 82, 216, 42)

        if not self._stages:
            draw_centered(44, "NO PUBLIC STAGES", 8)
            draw_centered(94, "Publish a stage in the editor", 7)
            draw_centered(134, "ESC: BACK", 6)
            return

        # 3件ずつ表示し、左右選択でページも切り替える。
        first = self._selected_index // 3 * 3
        for index, stage in enumerate(self._stages[first:first + 3], start=first):
            x = 8 + (index - first) * 80
            selected = index == self._selected_index
            draw_panel(x, 27, 76, 49, 5 if selected else 1)
            pyxel.rectb(x, 27, 76, 49, 10 if selected else 5)
            pyxel.text(x + 6, 30, f"STAGE {stage.stage_id}", 7)
            icons = (SpriteId.STAGE_1, SpriteId.STAGE_2, SpriteId.STAGE_3)
            self._resources.draw_sprite(icons[(stage.stage_id - 1) % len(icons)], x + 26, 38)
            pyxel.text(x + 6, 61, "READY" if stage.playable else "COMING SOON", 11 if stage.playable else 13)
            name = stage.name if stage.name.isascii() else f"Stage {stage.stage_id}"
            pyxel.text(x + 6, 69, name[:16], 6)
        pyxel.text(203, 17, f"{self._selected_index + 1}/{len(self._stages)}", 6)

        if not self._selected.playable:
            draw_centered(93, "NOT PUBLISHED / INVALID", 13)
        elif self._ranking is None:
            draw_centered(93, "LOADING SCORES...", 6)
        elif self._ranking.error is not None:
            draw_centered(93, "SCORE API OFFLINE", 8)
        elif not self._ranking.scores:
            draw_centered(93, "NO RECORDS YET", 6)
        else:
            for index, score in enumerate(self._ranking.scores[:4]):
                draw_centered(86 + 8 * index, f"{index + 1}. {score} DAYS", 7)

        pyxel.rect(0, 130, 256, 14, 1)
        draw_centered(134, "LEFT/RIGHT: SELECT   SPACE: PLAY   ESC: BACK", 6)
