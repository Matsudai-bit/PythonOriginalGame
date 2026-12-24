"""インゲーム描画・演出・ポーズ。ゲームロジックは GameSession に委譲する。"""

from collections.abc import Callable
import math

import pyxel

from ..config import DELTA_TIME, FLIGHT_SCREEN_Y, PLAYER_SCREEN_X, SCREEN_WIDTH
from ..core.audio.audio_catalog import STAGE_BGM, BgmId, SeId
from ..core.audio.audio_manager import AudioManager
from ..core.draw_utils import draw_centered, draw_gauge, draw_panel
from ..core.effects.effect_manager import EffectId, EffectManager
from ..core.input_manager import InputFrame
from ..core.resource_manager import ResourceManager
from ..core.resources.sprite_catalog import SpriteId
from ..core.scene import Scene
from ..core.settings.settings_manager import SettingsManager
from ..data.game_result import GameResult
from ..data.obstacle_data import ObstacleType
from ..data.stage_data import StageData
from ..gameplay.game_session import GameSession, GameState
from ..gameplay.obstacle.obstacle import ObstacleState
from ..gameplay.timing.timing_pattern import TimingResult
from .pause_menu import PauseMenu
from .settings_scene import SettingsScene

OBSTACLE_SPRITES = {
    ObstacleType.SUPERVISOR_REVIEW: SpriteId.REVIEW,
    ObstacleType.REGULAR_MEETING: SpriteId.MEETING,
    ObstacleType.SPECIFICATION: SpriteId.SPECIFICATION,
    ObstacleType.FEEDBACK: SpriteId.FEEDBACK,
}
OBSTACLE_LABELS = {
    ObstacleType.SUPERVISOR_REVIEW: "上司確認",
    ObstacleType.REGULAR_MEETING: "定例会議",
    ObstacleType.SPECIFICATION: "仕様期限",
    ObstacleType.FEEDBACK: "修正指示",
}


class GameScene(Scene):
    """ゲームセッションの状態から画像・エフェクト・音を制御する。"""

    def __init__(
        self, stage: StageData, resources: ResourceManager, audio: AudioManager,
        settings: SettingsManager, on_result: Callable[[GameResult], None],
        on_back: Callable[[], None],
        *, test_session: GameSession | None = None,
    ) -> None:
        self._session = test_session or GameSession(stage)
        self._test_mode = test_session is not None
        self._resources = resources
        self._audio = audio
        self._settings = settings
        self._on_result = on_result
        self._on_back = on_back
        self._effects = EffectManager()
        self._show_debug = False
        self._animation_frame = 0  # ポーズ中に増やさないため、pyxel.frame_countを使わない。
        self._pause: PauseMenu | None = None
        self._pause_settings: SettingsScene | None = None
        self._feedback_frames = 0
        self._feedback: TimingResult = TimingResult.PENDING

    def on_enter(self) -> None:
        """ステージごとのBGMを再生する。"""
        stage = self._session.stage.data
        bgm = BgmId[stage.bgm] if stage.bgm else STAGE_BGM.get(stage.stage_id, BgmId.STAGE_01)
        self._audio.play_bgm(bgm)

    def _open_pause(self) -> None:
        """ゲームセッションを破棄せずポーズメニューを作成する。"""
        self._audio.play_se(SeId.UI_CANCEL)
        self._pause = PauseMenu(
            self._audio, self._resources, self._resume,
            self._open_settings, self._on_back, exit_label="EDITOR" if self._test_mode else "STAGE SELECT",
        )

    def _resume(self) -> None:
        """ポーズを解除する。同じGameSessionの状態を再開する。"""
        self._pause = None
        self._pause_settings = None

    def _open_settings(self) -> None:
        """ポーズ内から共通設定画面を表示する。"""
        self._pause_settings = SettingsScene(
            self._settings, self._audio, self._resources, self._close_settings
        )

    def _close_settings(self) -> None:
        """設定からポーズに戻る。フライトは依然停止中。"""
        self._pause_settings = None

    def update(self, input_frame: InputFrame) -> None:
        """通常時のみロジック・アニメーション・粒子を更新する。"""
        if self._pause_settings is not None:
            self._pause_settings.update(input_frame)
            return
        if self._pause is not None:
            self._pause.update(input_frame)
            return
        if input_frame.back_pressed:
            self._open_pause()
            return
        if input_frame.debug_pressed:
            self._show_debug = not self._show_debug

        # 更新前後の状態差を使うことで、決定音を毎フレーム再生しない。
        old_state = self._session.state
        old_active = self._session.timing.active
        old_target = self._session.obstacles.current
        old_score = self._session.score
        old_states = tuple(obstacle.state for obstacle in self._session.obstacles.obstacles)
        self._session.update(input_frame, DELTA_TIME)
        self._animation_frame += 1
        self._effects.update()
        self._feedback_frames = max(0, self._feedback_frames - 1)
        if old_state is GameState.READY and self._session.state is GameState.FLYING:
            self._audio.play_se(SeId.LAUNCH)
            self._effects.play(EffectId.LAUNCH, PLAYER_SCREEN_X - 14, FLIGHT_SCREEN_Y)
        if self._session.score > old_score:
            self._audio.play_se(SeId.SCORE_COUNT)

        for before, obstacle in zip(old_states, self._session.obstacles.obstacles):
            if before is obstacle.state:
                continue
            x = self._world_to_screen_x(obstacle.data.distance)
            self._feedback_frames = 35
            if obstacle.state is ObstacleState.DESTROYED:
                # 破壊音1つに成功音・加速感を合成。SEチャンネルでの競合を避ける。
                self._audio.play_se(SeId.OBSTACLE_BREAK)
                self._effects.play(EffectId.OBSTACLE_BREAK, x, FLIGHT_SCREEN_Y)
                self._effects.play(EffectId.ACCELERATION, PLAYER_SCREEN_X, FLIGHT_SCREEN_Y)
                self._feedback = TimingResult.SUCCESS
            elif obstacle.state is ObstacleState.MISSED:
                self._audio.play_se(SeId.TIMING_FAILURE)
                self._effects.play(EffectId.MISS, x, FLIGHT_SCREEN_Y)
                self._feedback = TimingResult.FAILURE
        if self._session.timing.active and (not old_active or old_target is not self._session.obstacles.current):
            self._audio.play_se(SeId.TIMING_START)

        if self._session.result is not None:
            self._on_result(self._session.result)

    def draw(self) -> None:
        """描画だけを行う。設定・ポーズ中もフライト状態を変更しない。"""
        if self._pause_settings is not None:
            self._pause_settings.draw()
            return
        pyxel.cls(12)
        self._draw_background()
        self._draw_obstacles()
        self._draw_player()
        self._effects.draw()
        self._draw_timing()
        self._draw_hud()

        if self._show_debug:
            self._draw_debug()
        if self._pause is not None:
            self._pause.draw()

    def _world_to_screen_x(self, distance: float) -> float:
        """ワールド座標と現在の飛行距離との差分から描画座標を計算する。"""
        return PLAYER_SCREEN_X + distance - self._session.flight.distance

    def _draw_background(self) -> None:
        """雲・遠景・近景を異なる速度でスクロールさせる。"""
        distance = self._session.flight.distance
        pyxel.rect(0, 30, SCREEN_WIDTH, 104, 12)
        pyxel.rect(0, 100, SCREEN_WIDTH, 34, 6)
        self._resources.draw_tiled(SpriteId.CLOUDS, distance * 0.17, 35)
        self._resources.draw_tiled(SpriteId.DISTANT_CITY, distance * 0.45, 77)
        self._resources.draw_tiled(SpriteId.NEAR_CITY, distance * 0.85, 90)
        # スピードに応じて速度線の本数を増やす。座標は描画時の決定的な値。
        speed_ratio = self._session.flight.speed / self._session.flight.parameters.maximum_speed
        if self._session.state is GameState.FLYING:
            for index in range(int(12 * speed_ratio)):
                x = (index * 37 - self._animation_frame * 6) % SCREEN_WIDTH
                y = 39 + index * 7 % 77
                pyxel.line(x, y, x + 5 + speed_ratio * 13, y, 7)

    def _draw_obstacles(self) -> None:
        """障害物タイプごとのスプライトと、未処理/失敗状態を表示する。"""
        for obstacle in self._session.obstacles.obstacles:
            if obstacle.state is ObstacleState.DESTROYED:
                continue
            x = int(self._world_to_screen_x(obstacle.data.distance))
            if x < -30 or x > SCREEN_WIDTH + 30:
                continue
            kind = obstacle.data.obstacle_type
            self._resources.draw_sprite(OBSTACLE_SPRITES[kind], x - 12, FLIGHT_SCREEN_Y - 15)
            if obstacle.state is ObstacleState.MISSED:
                self._resources.draw_sprite(SpriteId.MISS, x - 6, FLIGHT_SCREEN_Y + 6)
            else:
                pyxel.rect(x - 21, FLIGHT_SCREEN_Y - 28, 42, 12, 1)
                self._resources.text(x - 20, FLIGHT_SCREEN_Y - 28, OBSTACLE_LABELS[kind],
                                     7, fallback=kind.value)

    def _draw_player(self) -> None:
        """飛行中の軽い上下動とスプライトの差分アニメーション。"""
        flying = self._session.state is GameState.FLYING
        # 判定円は固定位置も重要なので、揺れは見た目の±2pxだけ。
        y = FLIGHT_SCREEN_Y - 11 + (math.sin(self._animation_frame / 7) * 2 if flying else 0)
        frame = (self._animation_frame // 5) % 2
        sprite = SpriteId.DEADLINE_FLARE if flying and frame else SpriteId.DEADLINE
        if flying:
            self._resources.draw_sprite(SpriteId.TRAIL, PLAYER_SCREEN_X - 29, y + 7)
        self._resources.draw_sprite(sprite, PLAYER_SCREEN_X - 18, y)

    def _draw_timing(self) -> None:
        """固定の目標円と現在の半径を描く。判定ロジック自体は変更しない。"""
        timing = self._session.timing
        if not timing.active:
            return
        params = timing.parameters
        valid = abs(timing.radius - params.target_radius) <= params.tolerance
        pyxel.circb(PLAYER_SCREEN_X + 1, FLIGHT_SCREEN_Y + 1, params.target_radius, 1)
        pyxel.circb(PLAYER_SCREEN_X, FLIGHT_SCREEN_Y, params.target_radius, 7)
        pyxel.circb(PLAYER_SCREEN_X, FLIGHT_SCREEN_Y, timing.radius, 11 if valid else 8)
        if valid:
            pyxel.circb(PLAYER_SCREEN_X, FLIGHT_SCREEN_Y, timing.radius + 1, 10)
        draw_panel(84, 111, 88, 17)
        draw_centered(116, "SPACE NOW!" if valid else "MATCH RINGS", 11 if valid else 7)

    def _draw_hud(self) -> None:
        """速度、延長日数、破壊数、ゴール進捗。"""
        session = self._session
        pyxel.rect(0, 0, SCREEN_WIDTH, 30, 1)
        pyxel.line(0, 30, SCREEN_WIDTH - 1, 30, 5)
        pyxel.text(5, 4, f"SPEED {session.flight.speed:5.1f}", 7)
        draw_gauge(5, 12, 83, 7, session.flight.speed / session.flight.parameters.maximum_speed, 10)
        pyxel.text(95, 4, f"DAYS +{session.score:02}", 10)
        pyxel.text(182, 4, f"BREAK {session.obstacles.destroyed_count}", 7)
        pyxel.text(95, 13, f"DIST {int(session.flight.distance)} / {int(session.stage.data.goal_distance)}", 6)
        draw_gauge(5, 22, 246, 5, session.flight.distance / session.stage.data.goal_distance, 11)
        if session.state is GameState.READY:
            draw_panel(80, 109, 96, 18)
            draw_centered(115, "SPACE: LAUNCH", 10)
        elif self._feedback_frames > 0 and not session.timing.active:
            color = 11 if self._feedback is TimingResult.SUCCESS else 8
            text = "BREAK! SPEED UP" if self._feedback is TimingResult.SUCCESS else "MISS"
            self._resources.draw_sprite(SpriteId.CHECK if self._feedback is TimingResult.SUCCESS else SpriteId.MISS,
                                        75, 111)
            draw_panel(88, 109, 95, 18)
            draw_centered(115, text, color)
        pyxel.rect(0, 132, SCREEN_WIDTH, 12, 1)
        draw_centered(135, "TEST - SPACE: ACTION   ESC: PAUSE" if self._test_mode else "SPACE: ACTION   F3: DEBUG   ESC: PAUSE", 7)

    def _draw_debug(self) -> None:
        """F3で検証用データを表示する。"""
        target = self._session.obstacles.current
        remaining = None if target is None else target.data.distance - self._session.flight.distance
        remaining_text = "-" if remaining is None else f"{remaining:.1f}"
        draw_panel(126, 35, 125, 31)
        pyxel.text(129, 39, "DEBUG", 10)
        pyxel.text(129, 48, f"NEXT DIST: {remaining_text}", 7)
        pyxel.text(129, 57, f"RADIUS: {self._session.timing.radius:.1f}", 7)
