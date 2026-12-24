"""ゲーム終了結果とスコア登録・ランキング表示。"""

from collections.abc import Callable
from concurrent.futures import Future

import pyxel

from ..core.draw_utils import draw_centered, draw_panel
from ..core.audio.audio_catalog import BgmId, SeId
from ..core.audio.audio_manager import AudioManager
from ..core.effects.effect_manager import EffectId, EffectManager
from ..core.resource_manager import ResourceManager
from ..core.resources.sprite_catalog import SpriteId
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
        audio: AudioManager,
        resources: ResourceManager,
        on_continue: Callable[[int], None],
        on_title: Callable[[], None],
    ) -> None:
        self._result = result
        self._score_service = score_service
        self._audio = audio
        self._resources = resources
        self._effects = EffectManager()
        self._jingle_playing = True
        self._animation_frame = 0
        self._on_continue = on_continue
        self._on_title = on_title
        self._future: Future[ScoreSubmitResult] | None = None
        self._response: ScoreSubmitResult | None = None

    def on_enter(self) -> None:
        """1プレイのスコア登録とランキング取得を一度だけ開始する。"""
        self._audio.play_bgm(BgmId.GAME_CLEAR if self._result.cleared else BgmId.GAME_OVER, restart=True)
        self._audio.play_se(SeId.GAME_CLEAR if self._result.cleared else SeId.GAME_OVER)
        effect = EffectId.CLEAR if self._result.cleared else EffectId.GAME_OVER
        for x in (10, 128, 246):
            self._effects.play(effect, x, 67 if self._result.cleared else 125)
        if self._future is None and self._response is None:
            self._future = self._score_service.submit_result(self._result)

    def update(self, input_frame: InputFrame) -> None:
        """通信結果を確認し、次の画面へ遷移する。"""
        self._animation_frame += 1
        self._effects.update()
        if self._jingle_playing and not self._audio.bgm_playing:
            self._jingle_playing = False
            self._audio.play_bgm(BgmId.RESULT)
        if self._future is not None and self._future.done():
            self._response = self._future.result()
            self._future = None

        # 画面を離れても登録タスクは取り消さない。
        if input_frame.back_pressed:
            self._audio.play_se(SeId.UI_CANCEL)
            self._on_title()
        elif input_frame.action_pressed:
            self._audio.play_se(SeId.UI_DECIDE)
            self._on_continue(self._result.stage_id)

    def draw(self) -> None:
        """クリアの成否、延長日数、破壊数、ランキングを描画する。"""
        pyxel.cls(1)
        self._resources.draw_sprite(SpriteId.OFFICE, 0, 0)
        self._effects.draw()
        draw_panel(12, 5, 232, 60)
        self._resources.draw_sprite(SpriteId.CHECK if self._result.cleared else SpriteId.MISS, 25, 9)
        self._resources.center_text(8, "納期延長成功！" if self._result.cleared else "ゲームオーバー", 11 if self._result.cleared else 8, fallback="STAGE CLEAR!" if self._result.cleared else "GAME OVER")
        # 終了演出は結果パネル右端に収め、スコアのテキストを遮らない。
        if self._result.cleared:
            # クリア時は納期を上昇させ、成功のドットを点滅させる。
            self._resources.draw_sprite(SpriteId.DEADLINE_FLARE, 202, max(28, 43 - self._animation_frame // 2), scale=0.8)
            if self._animation_frame // 8 % 2 == 0:
                self._resources.draw_sprite(SpriteId.PARTICLE, 198, 26)
        else:
            # ゲームオーバー時には納期が落下する。見た目だけの座標変化。
            y = min(43, 20 + self._animation_frame ** 2 * 0.025)
            self._resources.draw_sprite(SpriteId.DEADLINE, 202, y, scale=0.8, rotate=12)
        draw_panel(24, 69, 208, 54)
        # 確定したスコアは変更せず、表示値だけを段階的に増やす。
        displayed_score = int(self._result.score * min(1, self._animation_frame / 24))
        draw_centered(28, f"DEADLINE EXTENDED: +{displayed_score} DAYS", 10)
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

        pyxel.rect(0, 128, 256, 16, 1)
        draw_centered(133, "SPACE: STAGE SELECT   ESC: TITLE", 6)
